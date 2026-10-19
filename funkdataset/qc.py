"""Qualitätsprüfung (QC) eines Takes und Synchronisierung Mikro <-> SDR.

Nach jeder Aufnahme wird geprüft:

* Mikrofon: Übersteuerung, zu leise, Sprache erkannt (VAD, Sprachbeginn/-ende)
* SDR: Träger empfangen (Sendetaste gedrückt?), Übersteuerung des Empfängers
* Versatz: um wie viele Sekunden die SDR-Spur gegenüber der Mikrofonspur
  verschoben ist (Kreuzkorrelation; erst grob über die Hüllkurve, dann fein
  über die Wellenform)
* Sendetaste zu spät gedrückt / zu früh losgelassen (Sprache außerhalb des
  Trägers)

Konvention: Ein Ereignis zur Zeit τ in der Mikrofondatei liegt in der
SDR-Datei bei τ + ``sdr_offset_s``.

Das Modul ist Qt-frei und wird auch vom Export genutzt.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from scipy import signal

from . import config, texts

ANALYSIS_RATE = 8_000
ENVELOPE_RATE = 400


# ---------------------------------------------------------------------------
# Grundbausteine
# ---------------------------------------------------------------------------
def resample(x: np.ndarray, rate_in: int, rate_out: int) -> np.ndarray:
    if rate_in == rate_out:
        return np.asarray(x, dtype=np.float64)
    r = Fraction(int(rate_out), int(rate_in))
    return signal.resample_poly(np.asarray(x, dtype=np.float64), r.numerator, r.denominator)


def frame_db(x: np.ndarray, rate: int, frame_s: float = config.QC_FRAME_SECONDS) -> np.ndarray:
    """Leistung pro Rahmen in dB (reell oder komplex)."""
    n = max(1, int(round(rate * frame_s)))
    frames = len(x) // n
    if frames == 0:
        return np.zeros(0)
    p = np.abs(np.asarray(x[: frames * n])) ** 2
    return 10.0 * np.log10(p.reshape(frames, n).mean(axis=1) + 1e-12)


def _fill_gaps(mask: np.ndarray, max_gap: int) -> np.ndarray:
    """Kurze Lücken (≤ max_gap Rahmen) zwischen aktiven Bereichen schließen."""
    out = mask.copy()
    idx = np.flatnonzero(mask)
    if idx.size < 2:
        return out
    gaps = np.diff(idx)
    for i in np.flatnonzero((gaps > 1) & (gaps <= max_gap + 1)):
        out[idx[i]: idx[i + 1]] = True
    return out


def _remove_short(mask: np.ndarray, min_len: int) -> np.ndarray:
    out = mask.copy()
    edges = np.diff(np.concatenate(([0], mask.astype(np.int8), [0])))
    starts, ends = np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)
    for s, e in zip(starts, ends):
        if e - s < min_len:
            out[s:e] = False
    return out


def detect_speech(x: np.ndarray, rate: int) -> tuple[float, float] | None:
    """Energiebasierte Sprachaktivität: (Beginn, Ende) in Sekunden oder None."""
    if x.size == 0:
        return None
    # Brummen/Trittschall ausblenden
    sos = signal.butter(4, 120, "highpass", fs=rate, output="sos")
    db = frame_db(signal.sosfilt(sos, x), rate)
    if db.size == 0:
        return None
    floor = float(np.percentile(db, 10))
    threshold = max(floor + config.QC_VAD_ABOVE_FLOOR_DB, config.QC_VAD_MIN_DBFS)
    frame = config.QC_FRAME_SECONDS
    mask = db >= threshold
    mask = _fill_gaps(mask, int(config.QC_VAD_HANGOVER_SECONDS / frame))
    mask = _remove_short(mask, int(0.08 / frame))
    idx = np.flatnonzero(mask)
    if idx.size == 0:
        return None
    return idx[0] * frame, (idx[-1] + 1) * frame


def detect_carrier(iq25k: np.ndarray, threshold_db: float) -> tuple[np.ndarray, tuple[float, float] | None]:
    """Trägermaske (pro 10-ms-Rahmen) und (Beginn, Ende) des Trägers in Sekunden."""
    db = frame_db(iq25k, config.IQ_SAMPLE_RATE)
    mask = db >= threshold_db
    mask = _fill_gaps(mask, int(0.05 / config.QC_FRAME_SECONDS))
    idx = np.flatnonzero(mask)
    if idx.size == 0:
        return mask, None
    f = config.QC_FRAME_SECONDS
    return mask, (idx[0] * f, (idx[-1] + 1) * f)


def mask_to_samples(mask: np.ndarray, length: int, rate: int) -> np.ndarray:
    """Rahmenmaske auf Samplelänge ``length`` bei ``rate`` aufziehen."""
    n = int(round(rate * config.QC_FRAME_SECONDS))
    full = np.repeat(mask, n)
    if full.size < length:
        full = np.concatenate((full, np.zeros(length - full.size, dtype=bool)))
    return full[:length]


def _bandpass(x: np.ndarray, rate: int) -> np.ndarray:
    sos = signal.butter(4, (300, 3000), "bandpass", fs=rate, output="sos")
    return signal.sosfiltfilt(sos, x)


def _envelope(x: np.ndarray, rate: int) -> np.ndarray:
    sos = signal.butter(2, 40, "lowpass", fs=rate, output="sos")
    env = signal.sosfiltfilt(sos, np.abs(x))
    env = env[:: rate // ENVELOPE_RATE]
    env = env - env.mean()
    norm = np.linalg.norm(env)
    return env / norm if norm > 0 else env


def _xcorr_lags(a: np.ndarray, b: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Korrelation c[lag] = Σ a[n] · b[n + lag] (b gegenüber a verschoben)."""
    c = signal.correlate(b, a, mode="full", method="fft")
    lags = signal.correlation_lags(len(b), len(a), mode="full")
    return c, lags


def estimate_offset(
    mic: np.ndarray, mic_rate: int, sdr: np.ndarray, sdr_rate: int,
    sdr_valid: np.ndarray | None = None,
    max_lag_s: float = config.QC_MAX_LAG_SECONDS,
) -> tuple[float | None, float]:
    """Versatz der SDR-Spur gegenüber dem Mikrofon in Sekunden + Güte (0..1).

    ``sdr_valid`` (bool je SDR-Sample) blendet Bereiche ohne Träger aus – dort
    liefert der FM-Demodulator nur Rauschen, das die Korrelation stören würde.
    """
    if mic.size == 0 or sdr.size == 0:
        return None, 0.0
    if sdr_valid is not None:
        sdr = np.where(sdr_valid, sdr, 0.0)
    m = _bandpass(resample(mic, mic_rate, ANALYSIS_RATE), ANALYSIS_RATE)
    s = _bandpass(resample(sdr, sdr_rate, ANALYSIS_RATE), ANALYSIS_RATE)
    if np.linalg.norm(m) == 0 or np.linalg.norm(s) == 0:
        return None, 0.0

    # 1) grob: Hüllkurven (robust gegen Phasen-/Filtereffekte der Funkstrecke)
    em, es = _envelope(m, ANALYSIS_RATE), _envelope(s, ANALYSIS_RATE)
    c, lags = _xcorr_lags(em, es)
    max_lag = int(max_lag_s * ENVELOPE_RATE)
    sel = np.abs(lags) <= max_lag
    if not np.any(sel):
        return None, 0.0
    best = int(lags[sel][np.argmax(c[sel])])
    coarse = best * (ANALYSIS_RATE // ENVELOPE_RATE)

    # 2) fein: Wellenform im Bereich ±10 ms um den Grobwert (Polarität egal)
    c2, lags2 = _xcorr_lags(m, s)
    win = int(0.010 * ANALYSIS_RATE)
    sel2 = np.abs(lags2 - coarse) <= win
    if not np.any(sel2):
        return coarse / ANALYSIS_RATE, 0.0
    i = int(np.argmax(np.abs(c2[sel2])))
    fine = int(lags2[sel2][i])
    confidence = float(abs(c2[sel2][i]) / (np.linalg.norm(m) * np.linalg.norm(s)))
    return fine / ANALYSIS_RATE, min(1.0, confidence)


# ---------------------------------------------------------------------------
# Take-Analyse
# ---------------------------------------------------------------------------
@dataclass
class TakeAudio:
    mic: np.ndarray
    mic_rate: int
    sdr: np.ndarray
    sdr_rate: int
    iq25k: np.ndarray


def load_take_audio(mic_path: Path, sdr_path: Path, iq_path: Path) -> TakeAudio:
    mic, mic_rate = sf.read(str(mic_path), dtype="float64", always_2d=False)
    sdr, sdr_rate = sf.read(str(sdr_path), dtype="float64", always_2d=False)
    iq = np.fromfile(iq_path, dtype=np.complex64) if iq_path.exists() else np.zeros(0, np.complex64)
    return TakeAudio(mic, int(mic_rate), sdr, int(sdr_rate), iq)


def analyze(audio: TakeAudio, squelch_db: float, sdr_overload_fraction: float = 0.0) -> dict[str, Any]:
    """Führt alle Prüfungen durch und liefert das ``qc``-Dict für die Metadaten."""
    msgs_err: list[str] = []
    msgs_warn: list[str] = []
    mic_dur = audio.mic.size / audio.mic_rate if audio.mic_rate else 0.0

    # Mikrofon
    peak = float(np.max(np.abs(audio.mic))) if audio.mic.size else 0.0
    peak_db = 20.0 * math.log10(peak + 1e-9)
    clip_frac = (float(np.mean(np.abs(audio.mic) >= config.QC_MIC_CLIP_LEVEL))
                 if audio.mic.size else 0.0)
    if clip_frac > config.QC_MIC_CLIP_FRACTION:
        msgs_warn.append(texts.QC_MIC_CLIPPING)
    elif peak_db < config.QC_MIC_MIN_PEAK_DBFS:
        msgs_warn.append(texts.QC_MIC_QUIET)
    speech = detect_speech(audio.mic, audio.mic_rate)
    if speech is None:
        msgs_err.append(texts.QC_NO_SPEECH)

    # SDR
    carrier_mask, carrier = detect_carrier(audio.iq25k, squelch_db)
    if carrier is None:
        msgs_err.append(texts.QC_NO_CARRIER)
    if sdr_overload_fraction > config.SDR_OVERLOAD_FRACTION:
        msgs_warn.append(texts.QC_SDR_OVERLOAD)

    # Versatz
    offset, confidence = None, 0.0
    if speech is not None and carrier is not None:
        valid = mask_to_samples(carrier_mask, audio.sdr.size, audio.sdr_rate)
        offset, confidence = estimate_offset(
            audio.mic, audio.mic_rate, audio.sdr, audio.sdr_rate, valid
        )
        if offset is None or confidence < 0.15:
            msgs_warn.append(texts.QC_OFFSET_UNSURE)

    # Sendetaste / Ränder
    tol = config.QC_CUT_TOLERANCE_SECONDS
    if speech is not None:
        if speech[0] < 0.05:
            msgs_warn.append(texts.QC_SPEECH_AT_START)
        if speech[1] > mic_dur - 0.05:
            msgs_warn.append(texts.QC_SPEECH_AT_END)
        if carrier is not None and offset is not None:
            if carrier[0] > speech[0] + offset + tol:
                msgs_warn.append(texts.QC_PTT_LATE)
            if carrier[1] < speech[1] + offset - tol:
                msgs_warn.append(texts.QC_PTT_EARLY)

    status = "error" if msgs_err else ("warn" if msgs_warn else "ok")
    return {
        "status": status,
        "messages": msgs_err + msgs_warn,
        "mic_peak_dbfs": round(peak_db, 1),
        "mic_clip_fraction": round(clip_frac, 6),
        "speech_start_s": None if speech is None else round(speech[0], 3),
        "speech_end_s": None if speech is None else round(speech[1], 3),
        "carrier_start_s": None if carrier is None else round(carrier[0], 3),
        "carrier_end_s": None if carrier is None else round(carrier[1], 3),
        "sdr_offset_s": None if offset is None else round(offset, 5),
        "offset_confidence": round(confidence, 3),
        "sdr_overload_fraction": round(sdr_overload_fraction, 6),
    }
