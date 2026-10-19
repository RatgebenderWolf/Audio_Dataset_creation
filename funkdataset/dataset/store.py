"""Datensatz-Ordner und Takes.

Aufbau des Datensatz-Ordners::

    <datensatz>/
    ├── scenarios/<szenario>.csv     Übungsskripte (Quelle der Labels)
    ├── speakers.csv                 Sprecher (pseudonymisiert)
    ├── casts.csv                    Besetzungen: Rolle -> Sprecher
    ├── recordings/<szenario>/<sprecher>/<variante>/
    │     <szenario>_<nr>_<sprecher>_<variante>_t<NN>.mic.wav
    │     … .sdr.wav  .iq25k.cf32  .iq250k.cu8  .json
    └── export/                      zusammengesetzte Gespräche + Labels

Es gibt **keine zentrale Indexdatei**: Der Zustand ergibt sich vollständig aus
den Take-Dateien. Jede Wiederholung erzeugt einen neuen Take, nichts wird
überschrieben. Aktiv (für den Export) ist der neueste nicht verworfene Take.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .people import CAST_HEADER, SPEAKER_HEADER, Cast, Speaker, load_casts, load_speakers
from .scenario import Scenario, load_scenarios
from .tables import write_table

SUFFIX_MIC = ".mic.wav"
SUFFIX_SDR = ".sdr.wav"
SUFFIX_IQ25K = ".iq25k.cf32"
SUFFIX_IQ250K = ".iq250k.cu8"
SUFFIX_META = ".json"

_TAKE_RE = re.compile(r"_t(\d+)\.")

# Status einer Zeile/eines Takes (für Anzeige und Fortschritt)
MISSING, OK, WARN, ERROR = "missing", "ok", "warn", "error"

README_TEXT = """Funk-Datensatz
==============

scenarios/   Ein Übungsskript pro Datei (CSV, Semikolon, UTF-8).
             Spalten: nr;phase;funkverkehr;funkstelle;rolle;text;hinweis
speakers.csv Sprecher, pseudonymisiert (S01, S02 …) – keine Klarnamen.
casts.csv    Besetzung: szenario;besetzung;rolle;sprecher
recordings/  Aufnahmen (vom Tool verwaltet – nicht von Hand umbenennen).
export/      Zusammengesetzte Gespräche mit Labels (python -m funkdataset.export).
"""


def atomic_write_json(path: Path, data: dict[str, Any]) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


@dataclass
class Take:
    scenario: str
    nr: str
    speaker: str
    variant: str
    number: int
    directory: Path
    meta: dict[str, Any]

    @property
    def base(self) -> str:
        return take_base(self.scenario, self.nr, self.speaker, self.variant, self.number)

    def path(self, suffix: str) -> Path:
        return self.directory / (self.base + suffix)

    @property
    def meta_path(self) -> Path:
        return self.path(SUFFIX_META)

    @property
    def rejected(self) -> bool:
        return bool(self.meta.get("rejected", False))

    @property
    def qc_status(self) -> str:
        return self.meta.get("qc", {}).get("status", WARN)

    @property
    def label(self) -> str:
        return f"t{self.number:02d}"

    def set_rejected(self, value: bool) -> None:
        self.meta["rejected"] = bool(value)
        atomic_write_json(self.meta_path, self.meta)


def take_base(scenario: str, nr: str, speaker: str, variant: str, number: int) -> str:
    return f"{scenario}_{nr}_{speaker}_{variant}_t{number:02d}"


class Dataset:
    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.scenarios: dict[str, Scenario] = {}
        self.speakers: dict[str, Speaker] = {}
        self.casts: dict[tuple[str, str], Cast] = {}
        self.errors: list[str] = []

    # -- Pfade ---------------------------------------------------------------
    @property
    def scenarios_dir(self) -> Path:
        return self.root / "scenarios"

    @property
    def speakers_path(self) -> Path:
        return self.root / "speakers.csv"

    @property
    def casts_path(self) -> Path:
        return self.root / "casts.csv"

    @property
    def recordings_dir(self) -> Path:
        return self.root / "recordings"

    @property
    def export_dir(self) -> Path:
        return self.root / "export"

    def take_dir(self, scenario: str, speaker: str, variant: str) -> Path:
        return self.recordings_dir / scenario / speaker / variant

    # -- Laden ---------------------------------------------------------------
    def ensure_layout(self) -> None:
        """Legt fehlende Ordner und leere Vorlagen an (bestehende bleiben)."""
        for d in (self.scenarios_dir, self.recordings_dir, self.export_dir):
            d.mkdir(parents=True, exist_ok=True)
        if not self.speakers_path.exists():
            write_table(self.speakers_path, SPEAKER_HEADER, [])
        if not self.casts_path.exists():
            write_table(self.casts_path, CAST_HEADER, [])
        readme = self.root / "README.txt"
        if not readme.exists():
            readme.write_text(README_TEXT, encoding="utf-8")

    def reload(self) -> None:
        from .tables import TableError

        self.errors = []
        self.scenarios, errs = load_scenarios(self.scenarios_dir)
        self.errors += errs
        try:
            self.speakers = load_speakers(self.speakers_path)
        except TableError as exc:
            self.speakers = {}
            self.errors.append(str(exc))
        try:
            self.casts = load_casts(self.casts_path)
        except TableError as exc:
            self.casts = {}
            self.errors.append(str(exc))

    def casts_for(self, scenario: str) -> list[Cast]:
        return [c for (s, _), c in sorted(self.casts.items()) if s == scenario]

    # -- Takes ---------------------------------------------------------------
    def list_takes(self, scenario: str, speaker: str, variant: str) -> dict[str, list[Take]]:
        """Alle Takes eines Sprechers/einer Variante: nr -> Takes (aufsteigend)."""
        directory = self.take_dir(scenario, speaker, variant)
        result: dict[str, list[Take]] = {}
        if not directory.is_dir():
            return result
        prefix = f"{scenario}_"
        for meta_path in directory.glob(f"{prefix}*{SUFFIX_META}"):
            try:
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            nr = str(meta.get("nr", ""))
            number = int(meta.get("take", 0))
            if not nr or not number:
                continue
            result.setdefault(nr, []).append(
                Take(scenario, nr, speaker, variant, number, directory, meta)
            )
        for takes in result.values():
            takes.sort(key=lambda t: t.number)
        return result

    def takes_for_line(self, scenario: str, nr: str, speaker: str, variant: str) -> list[Take]:
        return self.list_takes(scenario, speaker, variant).get(nr, [])

    @staticmethod
    def active_take(takes: list[Take]) -> Take | None:
        for take in reversed(takes):
            if not take.rejected:
                return take
        return None

    def next_take_number(self, scenario: str, nr: str, speaker: str, variant: str) -> int:
        """Nächste freie Nummer – berücksichtigt auch Dateireste ohne JSON."""
        directory = self.take_dir(scenario, speaker, variant)
        prefix = f"{scenario}_{nr}_{speaker}_{variant}_t"
        highest = 0
        if directory.is_dir():
            for p in directory.glob(prefix + "*"):
                m = _TAKE_RE.search(p.name[len(prefix) - 2:])
                if m:
                    highest = max(highest, int(m.group(1)))
        return highest + 1


def line_status(takes: list[Take]) -> str:
    active = Dataset.active_take(takes)
    if active is None:
        return MISSING
    return active.qc_status
