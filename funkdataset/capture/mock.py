"""Test-Umgebung ohne Hardware: synthetischer Sprecher, Mikrofon und Funkstrecke.

Eine gemeinsame :class:`MockWorld` erzeugt ein sprachähnliches Signal
(Grundton + Obertöne, Silbenrhythmus). Das Mock-Mikrofon nimmt es direkt auf,
die Mock-SDR-Quelle empfängt es als NFM-Funkspruch – mit Funklatenz und mit
gedrückter „Sendetaste“ etwas vor bzw. nach der Sprache. So lassen sich
Aufnahme, Synchronisierung (Versatz Mikro/SDR), QC und Export ohne Mikrofon
und RTL-SDR durchtesten.

Zeitmuster (Periode ``cycle``): Sendetaste ab 0,35 s, Sprache 0,6–2,8 s,
Sendetaste los bei 3,1 s.
"""

from __future__ import annotations

import threading
import time

import numpy as np

from .. import config
from ..sdr.source import SdrSource
from .mic_capture import BlockCallback


class MockWorld:
    def __init__(self, cycle: float = 4.0, radio_latency: float = 0.08,
                 seed: int = 1234) -> None:
        self.epoch = time.monotonic()
        self.cycle = cycle
        self.radio_latency = radio_latency
        self.speech_window = (0.6, 2.8)
        self.ptt_window = (0.35, 3.1)
        self.rng = np.random.default_rng(seed)

    def speech(self, t: np.ndarray) -> np.ndarray:
        """Sprachähnliches Signal (Amplitude ~0..1) zu Weltzeiten ``t`` (s)."""
        ph = t % self.cycle
        a, b = self.speech_window
        active = np.clip(np.minimum(ph - a, b - ph) / 0.05, 0.0, 1.0)
        syllables = 0.5 * (1.0 - np.cos(2 * np.pi * 3.7 * t))
        # Grundfrequenz 110–150 Hz, analytisch integrierte Phase
        phase = 2 * np.pi * (130.0 * t - 20.0 / (2 * np.pi * 0.6) * np.cos(2 * np.pi * 0.6 * t))
        voiced = np.zeros_like(t)
        for k, w in ((1, 1.0), (2, 0.7), (3, 0.9), (4, 0.5), (5, 0.6),
                     (7, 0.35), (9, 0.25), (13, 0.15), (17, 0.1)):
            voiced += w * np.sin(k * phase)
        return 0.22 * voiced * syllables * active

    def ptt(self, t: np.ndarray) -> np.ndarray:
        ph = t % self.cycle
        return (ph >= self.ptt_window[0]) & (ph < self.ptt_window[1])


class MockMicInput:
    """Liefert Echtzeit-Blöcke wie ein Mikrofon (eigener Thread)."""

    def __init__(self, world: MockWorld) -> None:
        self._world = world
        self.rate = config.AUDIO_RATE
        self.name = "Mock-Mikrofon (Testsignal)"
        self._thread: threading.Thread | None = None
        self._running = threading.Event()

    def start(self, callback: BlockCallback) -> None:
        self._running.set()
        self._thread = threading.Thread(target=self._run, args=(callback,),
                                        name="mock-mic", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._running.clear()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
            self._thread = None

    def _run(self, callback: BlockCallback) -> None:
        n = config.MIC_BLOCKSIZE
        rate = float(self.rate)
        t0 = time.monotonic()
        count = 0
        while self._running.is_set():
            t_start = t0 + count / rate
            wait = t_start + n / rate - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            t = (t_start - self._world.epoch) + np.arange(n) / rate
            x = self._world.speech(t) + 0.002 * self._world.rng.standard_normal(n)
            count += n
            callback(x.astype(np.float32), t_start)


class MockSdrSource(SdrSource):
    """Synthetischer Empfänger: NFM-Träger nur bei gedrückter Sendetaste."""

    def __init__(self, world: MockWorld | None = None) -> None:
        self._world = world or MockWorld()
        self._fs = float(config.SAMPLE_RATE)
        self._center = 0.0
        self._gain_db = 20.0
        self._t0: float | None = None
        self._count = 0
        self._fm_phase = 0.0

    def open(self) -> None:
        pass

    def close(self) -> None:
        pass

    def read_samples(self, num_samples: int) -> np.ndarray:
        n = num_samples
        if self._t0 is None:
            self._t0 = time.monotonic()
        t_start = self._t0 + self._count / self._fs
        wait = t_start + n / self._fs - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        self._count += n

        w = self._world
        t = (t_start - w.epoch) + np.arange(n) / self._fs
        msg = w.speech(t - w.radio_latency)
        inst = 2 * np.pi * config.DEVIATION_HZ * np.clip(msg / 0.6, -1, 1) / self._fs
        phase = self._fm_phase + np.cumsum(inst)
        self._fm_phase = float(phase[-1] % (2 * np.pi))
        carrier = 0.5 * w.ptt(t) * np.exp(1j * phase)
        noise = 0.01 * (w.rng.standard_normal(n) + 1j * w.rng.standard_normal(n))
        return (carrier + noise).astype(np.complex128)

    def set_center_freq(self, freq_hz: float) -> None:
        self._center = float(freq_hz)

    def set_sample_rate(self, rate_hz: float) -> None:
        self._fs = float(rate_hz)

    def set_gain_manual(self, gain_db: float) -> None:
        self._gain_db = float(gain_db)

    def set_gain_auto(self) -> None:
        pass

    def get_valid_gains_db(self) -> list[float]:
        return [0.0, 0.9, 1.4, 2.7, 3.7, 7.7, 8.7, 12.5, 14.4, 15.7, 16.6, 19.7,
                20.7, 22.9, 25.4, 28.0, 29.7, 32.8, 33.8, 36.4, 37.2, 38.6,
                40.2, 42.1, 43.4, 43.9, 44.5, 48.0, 49.6]

    def get_device_info(self) -> str:
        return "Mock-SDR (Testsignal, keine Hardware)"
