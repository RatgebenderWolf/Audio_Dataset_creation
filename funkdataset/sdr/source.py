"""Abstrakte SDR-Quelle.

Trennt die Signalverarbeitung/UI vom konkreten Empfänger. So lassen sich echte
Hardware (:class:`RtlSdrSource`) und ein synthetischer Test-Empfänger
(:class:`MockSdrSource`) austauschbar verwenden.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np


class SdrError(Exception):
    """Allgemeiner SDR-Fehler (nutzerverständliche Meldung im ``args[0]``)."""


class NoDeviceError(SdrError):
    """Kein SDR-Gerät gefunden."""


class SdrSource(ABC):
    """Gemeinsame Schnittstelle aller SDR-Quellen."""

    @abstractmethod
    def open(self) -> None:
        """Gerät öffnen / Quelle initialisieren."""

    @abstractmethod
    def close(self) -> None:
        """Gerät schließen und Ressourcen freigeben."""

    @abstractmethod
    def read_samples(self, num_samples: int) -> np.ndarray:
        """Liefert ``num_samples`` komplexe IQ-Werte (dtype complex)."""

    @abstractmethod
    def set_center_freq(self, freq_hz: float) -> None:
        """Mittenfrequenz einstellen."""

    @abstractmethod
    def set_sample_rate(self, rate_hz: float) -> None:
        """Samplerate einstellen."""

    @abstractmethod
    def set_gain_manual(self, gain_db: float) -> None:
        """Manuellen Tuner-Gain in dB setzen."""

    @abstractmethod
    def set_gain_auto(self) -> None:
        """Automatischen Gain (Tuner-AGC) aktivieren."""

    @abstractmethod
    def get_valid_gains_db(self) -> list[float]:
        """Liste der unterstützten Gain-Stufen in dB."""

    @abstractmethod
    def get_device_info(self) -> str:
        """Anzeigename des Geräts (Name/Seriennummer)."""
