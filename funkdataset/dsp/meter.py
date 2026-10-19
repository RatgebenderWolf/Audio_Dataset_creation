"""Signalstärke-Berechnung (dBFS) und laufender Mittelwert."""

from __future__ import annotations

import math

import numpy as np


def power_to_dbfs(iq: np.ndarray) -> float:
    """Mittlere Leistung eines IQ-Blocks in dBFS (0 dBFS = Vollaussteuerung).

    Bezugsgröße ist ein Betrag von 1,0 (RTL-SDR-Samples sind auf [-1, 1]
    normiert). Ein leerer Block liefert einen sehr niedrigen Wert.
    """
    if iq.size == 0:
        return -120.0
    power = float(np.mean(np.abs(iq) ** 2))
    return 10.0 * math.log10(power + 1e-12)


class LevelAccumulator:
    """Sammelt die lineare Leistung über eine Aufnahme für den dBFS-Mittelwert.

    Die Mittelung erfolgt korrekt in der linearen Leistungsdomäne und wird erst
    am Ende in dB umgerechnet (Anf. 4.8: Mittelwert über die Aufnahmedauer).
    """

    def __init__(self) -> None:
        self._power_sum = 0.0
        self._count = 0

    def add_block(self, iq: np.ndarray) -> None:
        if iq.size:
            self._power_sum += float(np.sum(np.abs(iq) ** 2))
            self._count += iq.size

    def average_dbfs(self) -> float:
        if self._count == 0:
            return -120.0
        mean_power = self._power_sum / self._count
        return 10.0 * math.log10(mean_power + 1e-12)

    def reset(self) -> None:
        self._power_sum = 0.0
        self._count = 0
