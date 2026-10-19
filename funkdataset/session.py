"""Aufnahme eines Takes: Mikrofon + SDR gleichzeitig, danach Metadaten + QC.

Qt-frei, damit headless testbar (``tests/test_session.py``).

Ablauf:
    start()  -> beide Streams schreiben ab (jetzt − Vorlauf)
    stop()   -> beide Streams schreiben bis (jetzt + Nachlauf), danach
                werden die Dateien geschlossen, QC ausgeführt und die
                JSON-Metadaten geschrieben.
"""

from __future__ import annotations

import shutil
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import numpy as np

from . import __version__, config, qc
from .capture.mic_capture import MicCapture
from .capture.sdr_capture import SdrCapture
from .capture.stream_recorder import BinarySink, WavSink
from .dataset.scenario import Line
from .dataset.store import (
    SUFFIX_IQ25K, SUFFIX_IQ250K, SUFFIX_META, SUFFIX_MIC, SUFFIX_SDR,
    Dataset, Take, atomic_write_json, take_base,
)
from .dsp.demod import iq_to_cu8


class SessionError(Exception):
    pass


@dataclass
class _Pending:
    scenario: str
    line: Line
    speaker: str
    variant: str
    cast: str
    number: int
    directory: Path
    started_at: datetime
    t_from: float

    @property
    def base(self) -> str:
        return take_base(self.scenario, self.line.nr, self.speaker, self.variant, self.number)

    def path(self, suffix: str) -> Path:
        return self.directory / (self.base + suffix)


class RecordingSession:
    def __init__(self, dataset: Dataset, mic: MicCapture, sdr: SdrCapture,
                 channel: int) -> None:
        self.dataset = dataset
        self.mic = mic
        self.sdr = sdr
        self.channel = channel
        self._pending: _Pending | None = None

    @property
    def recording(self) -> bool:
        return self._pending is not None

    def elapsed(self) -> float:
        if self._pending is None:
            return 0.0
        return time.monotonic() - self._pending.t_from - config.PREROLL_SECONDS

    def free_disk_mb(self) -> float:
        try:
            return shutil.disk_usage(self.dataset.root).free / (1024 * 1024)
        except OSError:
            return float("inf")

    # -- Start -----------------------------------------------------------------
    def start(self, scenario: str, line: Line, speaker: str, variant: str, cast: str) -> None:
        if self._pending is not None:
            raise SessionError("Es läuft bereits eine Aufnahme.")
        directory = self.dataset.take_dir(scenario, speaker, variant)
        directory.mkdir(parents=True, exist_ok=True)
        number = self.dataset.next_take_number(scenario, line.nr, speaker, variant)
        p = _Pending(scenario, line, speaker, variant, cast, number, directory,
                     datetime.now(), time.monotonic() - config.PREROLL_SECONDS)

        try:
            mic_sinks = {"mic": WavSink(p.path(SUFFIX_MIC), self.mic.rate, config.MIC_SUBTYPE)}
            sdr_sinks = {
                "audio": WavSink(p.path(SUFFIX_SDR), config.AUDIO_RATE, config.SDR_AUDIO_SUBTYPE),
                "iq25k": BinarySink(p.path(SUFFIX_IQ25K),
                                    lambda x: np.asarray(x, dtype=np.complex64)),
            }
            if config.SAVE_FULL_IQ:
                sdr_sinks["iq250k"] = BinarySink(p.path(SUFFIX_IQ250K), iq_to_cu8)
        except OSError as exc:
            raise SessionError(str(exc)) from exc

        self.mic.recorder.start(p.t_from, mic_sinks, MicCapture.on_slice)
        self.sdr.recorder.start(p.t_from, sdr_sinks, SdrCapture.on_slice)
        self._pending = p

    # -- Stopp -------------------------------------------------------------------
    def stop(self) -> Take:
        """Beendet die Aufnahme (blockiert ~Nachlauf + QC, im Worker aufrufen)."""
        p = self._pending
        if p is None:
            raise SessionError("Es läuft keine Aufnahme.")
        t_until = time.monotonic() + config.POSTROLL_SECONDS
        self.mic.recorder.stop(t_until)
        self.sdr.recorder.stop(t_until)
        timeout = config.POSTROLL_SECONDS + 3.0
        if not self.mic.recorder.wait(timeout):
            self.mic.recorder.abort()
        if not self.sdr.recorder.wait(timeout):
            self.sdr.recorder.abort()
        self._pending = None
        return self._finalize(p)

    def cancel(self) -> None:
        """Aufnahme abbrechen und Dateien löschen."""
        p = self._pending
        if p is None:
            return
        self.mic.recorder.abort()
        self.sdr.recorder.abort()
        self._pending = None
        for f in p.directory.glob(p.base + ".*"):
            f.unlink(missing_ok=True)

    # -- Metadaten + QC ------------------------------------------------------------
    def _finalize(self, p: _Pending) -> Take:
        ms, ss = self.mic.recorder.stats, self.sdr.recorder.stats
        raw_n = ss.extra.get("raw_samples", 0)
        overload = ss.extra.get("overload_samples", 0) / raw_n if raw_n else 0.0
        power_n = ss.extra.get("power_n", 0)
        level = (10 * np.log10(ss.extra["power_sum"] / power_n + 1e-12)) if power_n else -120.0
        squelch_db = self.sdr.squelch_db

        meta = {
            "schema": 1,
            "software": f"funkdataset {__version__}",
            "scenario": p.scenario,
            "nr": p.line.nr,
            "speaker": p.speaker,
            "variant": p.variant,
            "take": p.number,
            "cast": p.cast,
            "rolle": p.line.rolle,
            "funkstelle": p.line.funkstelle,
            "funkverkehr": p.line.funkverkehr,
            "text": p.line.text,
            "recorded_at": p.started_at.isoformat(timespec="seconds"),
            "rejected": False,
            "mic": {
                "file": p.path(SUFFIX_MIC).name,
                "device": self.mic.device_name,
                "rate": self.mic.rate,
                "format": config.MIC_SUBTYPE,
                "samples": ms.samples.get("mic", 0),
                "duration_s": round(ms.samples.get("mic", 0) / self.mic.rate, 3),
                "peak_dbfs": round(20 * np.log10(ms.extra.get("peak", 0.0) + 1e-9), 1),
            },
            "sdr": {
                "device": self.sdr.device_info,
                "channel": self.channel,
                "frequency_hz": self.sdr.frequency_hz,
                "sample_rate": config.SAMPLE_RATE,
                "gain_mode": self.sdr.gain_mode,
                "gain_db": self.sdr.gain_db,
                "squelch_db": squelch_db,
                "audio_file": p.path(SUFFIX_SDR).name,
                "audio_rate": config.AUDIO_RATE,
                "audio_format": config.SDR_AUDIO_SUBTYPE,
                "audio_processing": "NFM-Diskriminator, keine AGC, keine De-Emphasis",
                "iq25k_file": p.path(SUFFIX_IQ25K).name,
                "iq25k_rate": config.IQ_SAMPLE_RATE,
                "iq25k_format": "complex64 (cf32, interleaved float32 I/Q), Kanalfilter 7 kHz",
                "iq250k_file": p.path(SUFFIX_IQ250K).name if config.SAVE_FULL_IQ else None,
                "iq250k_format": "cu8 (interleaved uint8 I/Q, RTL-SDR-Rohformat)",
                "duration_s": round(ss.samples.get("audio", 0) / config.AUDIO_RATE, 3),
                "level_dbfs_avg": round(float(level), 1),
            },
            # Zeitstempel-Differenz der Dateianfänge (grob, ohne Funklatenz)
            "coarse_offset_s": (
                round(ss.first_t - ms.first_t, 4)
                if ss.first_t is not None and ms.first_t is not None else None
            ),
        }

        try:
            audio = qc.load_take_audio(p.path(SUFFIX_MIC), p.path(SUFFIX_SDR), p.path(SUFFIX_IQ25K))
            meta["qc"] = qc.analyze(audio, squelch_db, overload)
        except Exception as exc:  # noqa: BLE001 – Daten bleiben trotzdem erhalten
            meta["qc"] = {"status": "error", "messages": [f"QC fehlgeschlagen: {exc}"]}

        atomic_write_json(p.path(SUFFIX_META), meta)
        return Take(p.scenario, p.line.nr, p.speaker, p.variant, p.number, p.directory, meta)
