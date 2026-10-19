"""Mikrofon-Erfassung (USB-Mikrofon über sounddevice/PortAudio).

Der PortAudio-Callback kopiert nur die Samples in eine Queue; ein eigener
Worker-Thread berechnet daraus die Pegelanzeige und füttert den
:class:`StreamRecorder` (Dateizugriffe gehören nicht in den Audio-Callback).
"""

from __future__ import annotations

import math
import queue
import threading
import time
from dataclasses import dataclass
from typing import Callable, Protocol

import numpy as np

from .. import config
from .stream_recorder import Block, StreamRecorder, StreamStats

BlockCallback = Callable[[np.ndarray, float], None]   # (samples float32, t_start)


class MicError(Exception):
    """Mikrofon konnte nicht geöffnet werden."""


@dataclass
class MicDevice:
    index: int
    name: str
    default_rate: float


def list_input_devices() -> list[MicDevice]:
    import sounddevice as sd
    devices = []
    for idx, dev in enumerate(sd.query_devices()):
        if dev.get("max_input_channels", 0) > 0:
            devices.append(MicDevice(idx, dev["name"], float(dev["default_samplerate"])))
    return devices


class MicInput(Protocol):
    rate: int
    name: str

    def start(self, callback: BlockCallback) -> None: ...
    def stop(self) -> None: ...


class SoundDeviceInput:
    """Echtes Eingabegerät. ``device_name=None`` = Systemstandard."""

    def __init__(self, device_name: str | None) -> None:
        self._device_name = device_name
        self._stream = None
        self.rate = config.AUDIO_RATE
        self.name = device_name or "Standardgerät"
        self.overflows = 0

    def _resolve(self) -> int | None:
        if not self._device_name:
            return None
        for dev in list_input_devices():
            if dev.name == self._device_name:
                return dev.index
        raise MicError(f"Mikrofon „{self._device_name}“ nicht gefunden.")

    def start(self, callback: BlockCallback) -> None:
        import sounddevice as sd

        device = self._resolve()

        def _cb(indata, frames, time_info, status):  # noqa: ANN001
            if status.input_overflow:
                self.overflows += 1
            callback(indata[:, 0].copy(), time.monotonic() - frames / self.rate)

        rates = [config.AUDIO_RATE]
        try:
            info = sd.query_devices(device, "input")
            rates.append(int(info["default_samplerate"]))
            self.name = info["name"]
        except Exception:  # noqa: BLE001
            pass
        last_exc: Exception | None = None
        for rate in dict.fromkeys(rates):
            try:
                self._stream = sd.InputStream(
                    samplerate=rate, channels=config.MIC_CHANNELS, dtype="float32",
                    blocksize=config.MIC_BLOCKSIZE, device=device, callback=_cb,
                )
                self.rate = rate
                self._stream.start()
                return
            except Exception as exc:  # noqa: BLE001
                last_exc = exc
                self._stream = None
        raise MicError(f"Mikrofon konnte nicht geöffnet werden: {last_exc}")

    def stop(self) -> None:
        if self._stream is not None:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception:  # noqa: BLE001
                pass
            self._stream = None


@dataclass
class MicStatus:
    peak_db: float = -120.0
    clipping: bool = False
    last_block_t: float = 0.0     # time.monotonic() des letzten Blocks


class MicCapture:
    def __init__(self, mic_input: MicInput) -> None:
        self._input = mic_input
        self.recorder = StreamRecorder(config.PREROLL_SECONDS + 0.3)
        self._queue: queue.Queue = queue.Queue()
        self._thread: threading.Thread | None = None
        self._running = threading.Event()
        self._status = MicStatus()
        self._peak_hold = (-120.0, 0.0)
        self._clip_until = 0.0

    @property
    def rate(self) -> int:
        return int(self._input.rate)

    @property
    def device_name(self) -> str:
        return self._input.name

    def open(self) -> None:
        self._running.set()
        self._thread = threading.Thread(target=self._run, name="mic", daemon=True)
        self._thread.start()
        try:
            self._input.start(lambda x, t: self._queue.put((x, t)))
        except Exception:
            self.close()
            raise

    def close(self) -> None:
        self._input.stop()
        self._running.clear()
        self._queue.put(None)
        if self._thread is not None:
            self._thread.join(timeout=2.0)
            self._thread = None
        self.recorder.abort()

    def status(self) -> MicStatus:
        return self._status

    @staticmethod
    def on_slice(sliced: dict[str, np.ndarray], stats: StreamStats) -> None:
        x = sliced.get("mic")
        if x is not None and x.size:
            peak = float(np.max(np.abs(x)))
            stats.extra["peak"] = max(stats.extra.get("peak", 0.0), peak)
            stats.extra["clipped"] = stats.extra.get("clipped", 0) + int(
                np.count_nonzero(np.abs(x) >= config.QC_MIC_CLIP_LEVEL)
            )

    def _run(self) -> None:
        rate = float(self.rate)
        while self._running.is_set():
            item = self._queue.get()
            if item is None:
                break
            samples, t_start = item
            now = time.monotonic()
            peak = float(np.max(np.abs(samples))) if samples.size else 0.0
            peak_db = 20.0 * math.log10(peak + 1e-9)
            # Spitzenwert kurz halten, damit die Anzeige ruhig bleibt.
            held, held_t = self._peak_hold
            if peak_db >= held or now - held_t > 0.3:
                self._peak_hold = (peak_db, now)
            if peak >= config.QC_MIC_CLIP_LEVEL:
                self._clip_until = now + 1.0
            self._status = MicStatus(
                peak_db=self._peak_hold[0], clipping=now < self._clip_until,
                last_block_t=now,
            )
            self.recorder.feed(Block(t_start, samples.size / rate, {"mic": samples}))
