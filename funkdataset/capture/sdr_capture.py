"""SDR-Empfang im eigenen Thread.

Liest IQ-Blöcke, demoduliert, bestimmt Signalstärke/Träger/Übersteuerung für
die Live-Anzeige und reicht jeden Block zeitgestempelt an den
:class:`StreamRecorder` weiter. Alle Gerätezugriffe laufen ausschließlich in
diesem Thread; Einstellungen aus der UI werden über eine Queue eingereiht
(Prinzip aus dem PMR446-Recorder übernommen).
"""

from __future__ import annotations

import queue
import threading
import time
from dataclasses import dataclass

import numpy as np

from .. import config
from ..dsp.demod import NfmDemodulator
from ..dsp.squelch import Squelch
from ..sdr.source import SdrError, SdrSource
from .stream_recorder import Block, StreamRecorder, StreamStats

# Betrag, ab dem ein normiertes RTL-Sample als Vollaussteuerung (Byte 0/255) gilt.
_FULL_SCALE = 0.996


@dataclass
class SdrStatus:
    level_db: float = -120.0
    carrier: bool = False
    overload: bool = False
    error: str | None = None


def count_overload(iq: np.ndarray) -> int:
    """Anzahl Samples, bei denen I oder Q an der Aussteuerungsgrenze liegt."""
    if iq.size == 0:
        return 0
    return int(np.count_nonzero(
        (np.abs(iq.real) >= _FULL_SCALE) | (np.abs(iq.imag) >= _FULL_SCALE)
    ))


class SdrCapture:
    def __init__(self, source: SdrSource) -> None:
        self._source = source
        self._demod = NfmDemodulator()
        self._squelch = Squelch()
        self.recorder = StreamRecorder(config.PREROLL_SECONDS + 0.3)

        self._commands: queue.Queue = queue.Queue()
        self._thread: threading.Thread | None = None
        self._running = threading.Event()
        self._status = SdrStatus()
        self._overload_until = 0.0

        self.frequency_hz: int = 0
        self.gain_mode = "manual"
        self.gain_db: float | None = None

    # -- Lebenszyklus (UI-Thread) -------------------------------------------
    def open(self, frequency_hz: int, gain_auto: bool, gain_db: float,
             squelch_db: float) -> None:
        """Öffnet das Gerät; wirft SdrError/NoDeviceError."""
        self._source.open()
        self._source.set_sample_rate(config.SAMPLE_RATE)
        self._source.set_center_freq(frequency_hz)
        self.frequency_hz = int(frequency_hz)
        self._apply_gain("auto" if gain_auto else "manual", gain_db)
        self._squelch.set_threshold(squelch_db)

        self._running.set()
        self._thread = threading.Thread(target=self._run, name="sdr", daemon=True)
        self._thread.start()

    def close(self) -> None:
        self._running.clear()
        if self._thread is not None:
            self._thread.join(timeout=3.0)
            self._thread = None
        self.recorder.abort()
        self._source.close()

    @property
    def device_info(self) -> str:
        return self._source.get_device_info()

    def valid_gains_db(self) -> list[float]:
        return self._source.get_valid_gains_db()

    # -- Einstellungen (thread-sicher eingereiht) ---------------------------
    def set_frequency(self, freq_hz: int) -> None:
        self._commands.put(("freq", int(freq_hz)))

    def set_gain(self, auto: bool, gain_db: float | None) -> None:
        self._commands.put(("gain", "auto" if auto else "manual", gain_db))

    def set_squelch(self, threshold_db: float) -> None:
        self._squelch.set_threshold(threshold_db)

    @property
    def squelch_db(self) -> float:
        return self._squelch.threshold

    def status(self) -> SdrStatus:
        return self._status

    # -- Statistik der laufenden Aufnahme ------------------------------------
    @staticmethod
    def on_slice(sliced: dict[str, np.ndarray], stats: StreamStats) -> None:
        raw = sliced.get("iq250k")
        if raw is not None:
            stats.extra["raw_samples"] = stats.extra.get("raw_samples", 0) + raw.size
            stats.extra["overload_samples"] = (
                stats.extra.get("overload_samples", 0) + count_overload(raw)
            )
        ch = sliced.get("iq25k")
        if ch is not None and ch.size:
            stats.extra["power_sum"] = (
                stats.extra.get("power_sum", 0.0) + float(np.sum(np.abs(ch) ** 2))
            )
            stats.extra["power_n"] = stats.extra.get("power_n", 0) + ch.size

    # -- Capture-Thread ------------------------------------------------------
    def _run(self) -> None:
        fs = float(config.SAMPLE_RATE)
        while self._running.is_set():
            try:
                self._drain_commands()
                iq = self._source.read_samples(config.READ_SIZE)
            except SdrError as exc:
                self._fail(str(exc))
                return
            except Exception as exc:  # noqa: BLE001 – Gerät/Bibliothek
                self._fail(f"Fehler beim Lesen vom SDR: {exc}")
                return

            t_end = time.monotonic()
            duration = len(iq) / fs
            result = self._demod.process(iq)
            carrier = self._squelch.update(result.level_db)

            overloaded = count_overload(iq) > config.SDR_OVERLOAD_FRACTION * len(iq)
            if overloaded:
                self._overload_until = t_end + 1.0   # Anzeige 1 s halten
            self._status = SdrStatus(
                level_db=result.level_db,
                carrier=carrier,
                overload=t_end < self._overload_until,
            )

            self.recorder.feed(Block(
                t_start=t_end - duration,
                duration=duration,
                data={
                    "audio": result.audio,
                    "iq25k": result.channel_iq,
                    "iq250k": iq,
                },
            ))

    def _drain_commands(self) -> None:
        while True:
            try:
                cmd = self._commands.get_nowait()
            except queue.Empty:
                return
            if cmd[0] == "freq":
                self._source.set_center_freq(cmd[1])
                self.frequency_hz = cmd[1]
                self._demod.reset()
            elif cmd[0] == "gain":
                self._apply_gain(cmd[1], cmd[2])

    def _apply_gain(self, mode: str, value: float | None) -> None:
        if mode == "auto":
            self._source.set_gain_auto()
            self.gain_mode, self.gain_db = "auto", None
        else:
            self._source.set_gain_manual(float(value))
            self.gain_mode, self.gain_db = "manual", float(value)

    def _fail(self, message: str) -> None:
        self._running.clear()
        self.recorder.abort()
        self._status = SdrStatus(error=message)
