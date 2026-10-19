"""Persistente Benutzereinstellungen (JSON in ~/.config/funkdataset)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from . import config

CONFIG_DIR = Path(os.path.expanduser("~/.config/funkdataset"))
CONFIG_FILE = CONFIG_DIR / "config.json"

DEFAULTS: dict[str, Any] = {
    "legal_accepted": False,
    "dataset_dir": str(config.DEFAULT_DATASET_DIR),
    "scenario": "",
    "cast": "A",
    "speaker": "",
    "variant": "std",
    "mic_device": "",          # leer = Systemstandard
    "channel": 1,
    "gain_auto": False,        # für den Datensatz: fester, manueller Gain
    "gain_db": 20.0,
    "squelch_db": config.SQUELCH_DEFAULT_DB,
    "auto_advance": False,
}


class Settings:
    def __init__(self, path: Path = CONFIG_FILE) -> None:
        self._path = path
        self._data: dict[str, Any] = dict(DEFAULTS)
        self.load()

    def load(self) -> None:
        try:
            stored = json.loads(self._path.read_text(encoding="utf-8"))
            if isinstance(stored, dict):
                self._data.update(stored)
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            pass

    def save(self) -> None:
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._path.write_text(json.dumps(self._data, indent=2, ensure_ascii=False),
                                  encoding="utf-8")
        except OSError:
            pass

    def get(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, DEFAULTS.get(key, default))

    def set(self, key: str, value: Any) -> None:
        self._data[key] = value

    @property
    def legal_accepted(self) -> bool:
        return bool(self._data.get("legal_accepted", False))

    @legal_accepted.setter
    def legal_accepted(self, value: bool) -> None:
        self._data["legal_accepted"] = bool(value)
        self.save()
