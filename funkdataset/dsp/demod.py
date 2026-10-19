"""NFM-Demodulation der PMR446-Kanäle.

Übernommen aus dem PMR446-Recorder, angepasst für den Datensatz:
Ausgaberate 48 kHz (gleich wie das Mikrofon) und **keine** AGC – das
demodulierte Audio wird roh gespeichert.

Signalkette pro IQ-Block (Zustände bleiben über Blockgrenzen erhalten):

    250-kHz-IQ
      -> FIR-Tiefpass (Kanalfilter, lfilter mit Zustand)
      -> Dezimation x10 -> 25-kHz-Kanal-IQ
      -> Polar-Diskriminator (NFM-Demod)
      -> De-Emphasis (optional, Standard aus)
      -> Resample 25 kHz -> 48 kHz (resample_poly, 48/25)
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction

import numpy as np
from scipy import signal

from .. import config


@dataclass
class DemodResult:
    """Ergebnis eines demodulierten Blocks."""

    audio: np.ndarray        # float32, AUDIO_RATE, Bereich [-1, 1]
    channel_iq: np.ndarray   # complex64, IQ_SAMPLE_RATE – Kanalausschnitt
    level_db: float          # mittlere Kanalleistung dieses Blocks in dBFS


class NfmDemodulator:
    """Zustandsbehafteter NFM-Demodulator für einen einzelnen Kanal."""

    def __init__(self) -> None:
        fs = config.SAMPLE_RATE
        self._lp_b = signal.firwin(
            config.CHANNEL_FILTER_TAPS,
            cutoff=config.CHANNEL_FILTER_CUTOFF,
            fs=fs,
        ).astype(np.float64)
        self._lp_zi = np.zeros(len(self._lp_b) - 1, dtype=np.complex128)

        if config.DEEMPHASIS_ENABLED:
            alpha = math.exp(-1.0 / (config.IQ_SAMPLE_RATE * config.DEEMPHASIS_TAU))
            self._de_b = np.array([1.0 - alpha], dtype=np.float64)
            self._de_a = np.array([1.0, -alpha], dtype=np.float64)
            self._de_zi = np.zeros(1, dtype=np.float64)
        else:
            self._de_b = self._de_a = None
            self._de_zi = None

        ratio = Fraction(config.AUDIO_RATE, config.IQ_SAMPLE_RATE)
        self._up, self._down = ratio.numerator, ratio.denominator

        self._prev_sample = 0.0 + 0.0j
        self._consumed = 0
        self._fm_gain = config.IQ_SAMPLE_RATE / (2.0 * math.pi * config.DEVIATION_HZ)

    def reset(self) -> None:
        self._lp_zi[:] = 0
        if self._de_zi is not None:
            self._de_zi[:] = 0
        self._prev_sample = 0.0 + 0.0j
        self._consumed = 0

    def process(self, iq: np.ndarray) -> DemodResult:
        iq = np.asarray(iq, dtype=np.complex128)

        # 1) Kanalfilter (zustandsbehaftet)
        filtered, self._lp_zi = signal.lfilter(self._lp_b, [1.0], iq, zi=self._lp_zi)

        # 2) Dezimation mit über Blöcke konsistenter Phase
        start = (-self._consumed) % config.DECIMATION
        channel_iq = filtered[start:: config.DECIMATION]
        self._consumed += len(iq)

        if channel_iq.size == 0:
            return DemodResult(
                audio=np.zeros(0, dtype=np.float32),
                channel_iq=channel_iq.astype(np.complex64),
                level_db=-120.0,
            )

        # 3) Signalstärke des Kanalausschnitts
        power = float(np.mean(np.abs(channel_iq) ** 2))
        level_db = 10.0 * math.log10(power + 1e-12)

        # 4) Polar-Diskriminator
        ext = np.empty(channel_iq.size + 1, dtype=np.complex128)
        ext[0] = self._prev_sample
        ext[1:] = channel_iq
        self._prev_sample = channel_iq[-1]
        audio = np.angle(ext[1:] * np.conj(ext[:-1])) * self._fm_gain

        # 5) De-Emphasis (optional)
        if self._de_b is not None:
            audio, self._de_zi = signal.lfilter(
                self._de_b, self._de_a, audio, zi=self._de_zi
            )

        # 6) Resample 25 kHz -> 48 kHz
        audio_out = signal.resample_poly(audio, self._up, self._down)
        np.clip(audio_out, -1.0, 1.0, out=audio_out)

        return DemodResult(
            audio=audio_out.astype(np.float32),
            channel_iq=channel_iq.astype(np.complex64),
            level_db=level_db,
        )


def iq_to_cu8(iq: np.ndarray) -> np.ndarray:
    """Komplexe RTL-SDR-Samples zurück in das native Format (interleaved uint8).

    pyrtlsdr normiert die Rohbytes als ``b / 127.5 - 1``; die Umkehrung ist für
    echte Hardware verlustfrei. Werte außerhalb werden begrenzt.
    """
    iq = np.asarray(iq)
    out = np.empty(iq.size * 2, dtype=np.float64)
    out[0::2] = iq.real
    out[1::2] = iq.imag
    out = np.rint((out + 1.0) * 127.5)
    np.clip(out, 0, 255, out=out)
    return out.astype(np.uint8)


def cu8_to_iq(raw: np.ndarray) -> np.ndarray:
    """Interleaved uint8 (``.cu8``) -> complex64 im Bereich [-1, 1]."""
    f = raw.astype(np.float32) / 127.5 - 1.0
    return (f[0::2] + 1j * f[1::2]).astype(np.complex64)
