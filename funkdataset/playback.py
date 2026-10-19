"""Wiedergabe eines Takes zum Anhören (Mikrofon- oder Funkspur)."""

from __future__ import annotations

import numpy as np
import soundfile as sf

from . import qc
from .dataset.store import SUFFIX_IQ25K, SUFFIX_MIC, SUFFIX_SDR, Take


def load_for_listening(take: Take, source: str) -> tuple[np.ndarray, int]:
    """Audio eines Takes; die Funkspur wird außerhalb des Trägers stummgeschaltet
    (wie bei einem echten Funkgerät mit Squelch – sonst lautes FM-Rauschen)."""
    if source == "mic":
        data, rate = sf.read(str(take.path(SUFFIX_MIC)), dtype="float32")
        return data, rate
    data, rate = sf.read(str(take.path(SUFFIX_SDR)), dtype="float32")
    iq_path = take.path(SUFFIX_IQ25K)
    if iq_path.exists():
        iq = np.fromfile(iq_path, dtype=np.complex64)
        squelch = take.meta.get("sdr", {}).get("squelch_db", -40.0)
        mask, _ = qc.detect_carrier(iq, squelch)
        data = data * qc.mask_to_samples(mask, data.size, rate)
    return data.astype(np.float32), rate


def play(data: np.ndarray, rate: int) -> None:
    import sounddevice as sd
    sd.stop()
    sd.play(data, rate)


def stop() -> None:
    import sounddevice as sd
    sd.stop()


def is_playing() -> bool:
    import sounddevice as sd
    try:
        return sd.get_stream().active
    except Exception:  # noqa: BLE001 – kein Stream vorhanden
        return False
