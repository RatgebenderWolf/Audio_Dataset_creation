"""RTL-SDR-Quelle auf Basis von :mod:`pyrtlsdr`."""

from __future__ import annotations

import numpy as np

from .source import SdrSource, SdrError, NoDeviceError


class RtlSdrSource(SdrSource):
    """Konkrete Quelle für genau ein angeschlossenes RTL-SDR-Gerät."""

    def __init__(self, device_index: int = 0) -> None:
        self._device_index = device_index
        self._sdr = None  # rtlsdr.RtlSdr
        self._valid_gains: list[float] = []
        self._info = "RTL-SDR"

    # -- Lebenszyklus -------------------------------------------------------
    def open(self) -> None:
        try:
            from rtlsdr import RtlSdr
        except ImportError as exc:  # pragma: no cover - Installationsproblem
            raise SdrError(
                "Die Bibliothek 'pyrtlsdr' ist nicht installiert."
            ) from exc

        try:
            device_count = RtlSdr.get_device_count()
        except Exception:
            device_count = None
        if device_count == 0:
            raise NoDeviceError("Kein RTL-SDR-Gerät gefunden.")

        try:
            self._sdr = RtlSdr(device_index=self._device_index)
        except Exception as exc:
            # z. B. Gerät belegt, Rechte, Kabel abgezogen
            msg = str(exc) or exc.__class__.__name__
            if "usb" in msg.lower() and "open" in msg.lower():
                raise NoDeviceError("Kein RTL-SDR-Gerät gefunden.") from exc
            raise SdrError(msg) from exc

        try:
            self._valid_gains = list(self._sdr.valid_gains_db)
        except Exception:
            self._valid_gains = []
        self._info = self._query_info()

    def close(self) -> None:
        if self._sdr is not None:
            try:
                self._sdr.close()
            except Exception:
                pass
            self._sdr = None

    # -- Datenerfassung -----------------------------------------------------
    def read_samples(self, num_samples: int) -> np.ndarray:
        if self._sdr is None:
            raise SdrError("SDR ist nicht geöffnet.")
        try:
            return self._sdr.read_samples(num_samples)
        except Exception as exc:
            # Geräteverlust während des Betriebs
            raise SdrError(
                f"Fehler beim Lesen vom RTL-SDR: {exc}"
            ) from exc

    # -- Einstellungen ------------------------------------------------------
    def set_center_freq(self, freq_hz: float) -> None:
        self._require().center_freq = freq_hz

    def set_sample_rate(self, rate_hz: float) -> None:
        self._require().sample_rate = rate_hz

    def set_gain_manual(self, gain_db: float) -> None:
        sdr = self._require()
        try:
            sdr.set_manual_gain_enabled(True)
        except Exception:
            pass
        sdr.gain = float(gain_db)

    def set_gain_auto(self) -> None:
        sdr = self._require()
        # 'auto' schaltet den manuellen Gain ab -> Tuner-AGC übernimmt.
        sdr.gain = "auto"

    def get_valid_gains_db(self) -> list[float]:
        return list(self._valid_gains)

    def get_device_info(self) -> str:
        return self._info

    # -- intern -------------------------------------------------------------
    def _require(self):
        if self._sdr is None:
            raise SdrError("SDR ist nicht geöffnet.")
        return self._sdr

    def _query_info(self) -> str:
        name = "RTL-SDR"
        try:
            from rtlsdr.librtlsdr import librtlsdr
            raw = librtlsdr.rtlsdr_get_device_name(self._device_index)
            if raw:
                name = raw.decode(errors="replace")
        except Exception:
            pass
        serial = None
        try:
            from rtlsdr import RtlSdr
            serials = RtlSdr.get_device_serial_addresses()
            if serials and self._device_index < len(serials):
                serial = serials[self._device_index]
        except Exception:
            pass
        return f"{name} (SN: {serial})" if serial else name
