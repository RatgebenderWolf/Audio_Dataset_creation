"""Zeitgesteuertes Schreiben eines kontinuierlichen Datenstroms.

Mikrofon und SDR laufen dauerhaft (für die Pegelanzeigen). Jede Quelle liefert
zeitgestempelte Blöcke an einen :class:`StreamRecorder`. Dieser

* hält die letzten Blöcke als **Vorlauf** vor (so geht der Satzanfang nicht
  verloren, wenn der Sprecher direkt nach dem Tastendruck losspricht),
* schreibt ab einem Startzeitpunkt alle Daten **samplegenau beschnitten** in
  die Ausgabedateien,
* beendet die Aufnahme exakt zum Stoppzeitpunkt (inkl. Nachlauf).

Ein Block kann mehrere parallele Darstellungen desselben Zeitraums enthalten
(beim SDR: Roh-IQ 250 kHz, Kanal-IQ 25 kHz, Audio 48 kHz); alle werden
anteilig gleich beschnitten. Die Klasse ist Qt-frei.
"""

from __future__ import annotations

import threading
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Protocol

import numpy as np
import soundfile as sf


@dataclass
class Block:
    t_start: float                       # time.monotonic() des ersten Samples
    duration: float                      # Sekunden
    data: dict[str, np.ndarray]          # Senkenname -> Samples (gleicher Zeitraum)

    @property
    def t_end(self) -> float:
        return self.t_start + self.duration


class Sink(Protocol):
    def write(self, samples: np.ndarray) -> None: ...
    def close(self) -> None: ...


class WavSink:
    """Mono-WAV-Datei (float-Samples in [-1, 1])."""

    def __init__(self, path: Path, rate: int, subtype: str) -> None:
        self._f = sf.SoundFile(str(path), mode="w", samplerate=rate,
                               channels=1, subtype=subtype)

    def write(self, samples: np.ndarray) -> None:
        if samples.size:
            self._f.write(np.asarray(samples, dtype=np.float32))

    def close(self) -> None:
        self._f.close()


class BinarySink:
    """Rohe Binärdatei; ``convert`` wandelt die Samples vor dem Schreiben."""

    def __init__(self, path: Path, convert: Callable[[np.ndarray], np.ndarray]) -> None:
        self._f = open(path, "wb")
        self._convert = convert

    def write(self, samples: np.ndarray) -> None:
        if samples.size:
            self._f.write(self._convert(samples).tobytes())

    def close(self) -> None:
        self._f.flush()
        self._f.close()


@dataclass
class StreamStats:
    """Was tatsächlich geschrieben wurde (für Metadaten/Synchronisierung)."""

    first_t: float | None = None         # Zeitstempel des ersten geschriebenen Samples
    last_t: float | None = None          # Zeitstempel nach dem letzten Sample
    samples: dict[str, int] = field(default_factory=dict)
    extra: dict[str, float] = field(default_factory=dict)  # quellenspezifisch

    @property
    def duration(self) -> float:
        if self.first_t is None or self.last_t is None:
            return 0.0
        return self.last_t - self.first_t


class StreamRecorder:
    """Schreibt Blöcke eines Datenstroms im Zeitfenster [t_from, t_until)."""

    def __init__(self, preroll_seconds: float) -> None:
        self._preroll = preroll_seconds
        self._lock = threading.Lock()
        self._pre: deque[Block] = deque()
        self._sinks: dict[str, Sink] | None = None
        self._t_from = 0.0
        self._t_until: float | None = None
        self._on_slice: Callable[[dict[str, np.ndarray], StreamStats], None] | None = None
        self._stats = StreamStats()
        self._done = threading.Event()
        self._done.set()
        self._last_block_end = 0.0

    # -- Steuerung (beliebiger Thread) --------------------------------------
    @property
    def active(self) -> bool:
        return not self._done.is_set()

    def start(
        self,
        t_from: float,
        sinks: dict[str, Sink],
        on_slice: Callable[[dict[str, np.ndarray], StreamStats], None] | None = None,
    ) -> None:
        with self._lock:
            if self._sinks is not None:
                raise RuntimeError("Aufnahme läuft bereits.")
            self._done.clear()
            self._sinks = sinks
            self._t_from = t_from
            self._t_until = None
            self._on_slice = on_slice
            self._stats = StreamStats(samples={k: 0 for k in sinks})
            for block in list(self._pre):
                self._write(block)

    def stop(self, t_until: float) -> None:
        """Aufnahme endet, sobald Daten bis ``t_until`` geschrieben sind."""
        with self._lock:
            if self._sinks is None:
                return
            self._t_until = t_until
            if self._last_block_end >= t_until:
                self._finish()

    def abort(self) -> None:
        """Sofort beenden (z. B. Geräteverlust) – geschriebene Daten bleiben."""
        with self._lock:
            if self._sinks is not None:
                self._finish()

    def wait(self, timeout: float | None = None) -> bool:
        return self._done.wait(timeout)

    @property
    def stats(self) -> StreamStats:
        return self._stats

    # -- Datenzufuhr (Quell-Thread) -----------------------------------------
    def feed(self, block: Block) -> None:
        with self._lock:
            self._last_block_end = block.t_end
            self._pre.append(block)
            # Vorlauf begrenzen: nur Blöcke behalten, die noch im Fenster liegen.
            limit = block.t_end - self._preroll
            while self._pre and self._pre[0].t_end < limit:
                self._pre.popleft()
            if self._sinks is not None:
                self._write(block)

    # -- intern (Lock gehalten) ---------------------------------------------
    def _write(self, block: Block) -> None:
        t0, t1 = block.t_start, block.t_end
        lo = max(t0, self._t_from)
        hi = t1 if self._t_until is None else min(t1, self._t_until)
        if hi > lo and block.duration > 0:
            f0 = (lo - t0) / block.duration
            f1 = (hi - t0) / block.duration
            sliced: dict[str, np.ndarray] = {}
            for name, arr in block.data.items():
                n = len(arr)
                part = arr[int(round(f0 * n)): int(round(f1 * n))]
                sliced[name] = part
                sink = self._sinks.get(name)
                if sink is not None:
                    sink.write(part)
                    self._stats.samples[name] = self._stats.samples.get(name, 0) + part.size
            if self._stats.first_t is None:
                self._stats.first_t = lo
            self._stats.last_t = hi
            if self._on_slice is not None:
                self._on_slice(sliced, self._stats)
        if self._t_until is not None and t1 >= self._t_until:
            self._finish()

    def _finish(self) -> None:
        sinks, self._sinks = self._sinks, None
        for sink in (sinks or {}).values():
            try:
                sink.close()
            except Exception:  # noqa: BLE001 – Schließen darf nicht blockieren
                pass
        self._done.set()
