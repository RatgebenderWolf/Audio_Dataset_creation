"""Squelch: schließt/öffnet anhand der Signalstärke, mit Hysterese."""

from __future__ import annotations

from .. import config


class Squelch:
    """Schwellwert-Squelch mit Hysterese.

    ``update`` erhält die aktuelle Signalstärke in dBFS und liefert zurück, ob
    der Squelch offen ist (Signal durchgelassen wird). Die Hysterese verhindert
    schnelles Flattern an der Schwelle.
    """

    def __init__(
        self,
        threshold_db: float = config.SQUELCH_DEFAULT_DB,
        hysteresis_db: float = config.SQUELCH_HYSTERESIS_DB,
    ) -> None:
        self._threshold = threshold_db
        self._hysteresis = hysteresis_db
        self._open = False

    def set_threshold(self, threshold_db: float) -> None:
        self._threshold = float(threshold_db)

    @property
    def threshold(self) -> float:
        return self._threshold

    @property
    def is_open(self) -> bool:
        return self._open

    def update(self, level_db: float) -> bool:
        if self._open:
            # Erst unter (Schwelle - Hysterese) wieder schließen.
            if level_db < self._threshold - self._hysteresis:
                self._open = False
        else:
            if level_db >= self._threshold:
                self._open = True
        return self._open
