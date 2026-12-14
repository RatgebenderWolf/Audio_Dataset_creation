"""Sprecher (``speakers.csv``) und Besetzungen (``casts.csv``).

speakers.csv – eine Person pro Zeile, anonymisiert über die Teilnehmer-ID
(01, 02 …; keine Klarnamen!):

    sprecher*;geschlecht;altersgruppe;dialektregion;notiz
    01;m;30-39;Mostviertel;

Geschlecht: w, m, d, keine Aussage. Altersgruppe: 18-29, 30-39, 40-49, 50-59,
60+. Dialektregion ist Freitext. Ältere IDs (S01 …) werden weiter gelesen.

casts.csv – welche Person welche Rolle in welchem Szenario spricht:

    szenario*;besetzung;rolle*;sprecher*
    hochwasser_donau;A;Florian Melk;01

Zeilen mit leerem ``sprecher`` gelten als „noch nicht vergeben“.
``besetzung`` (Standard „A“) erlaubt später, dasselbe Szenario mit einer
anderen Besetzung erneut aufzunehmen (z. B. für Sprechervergleiche). Takes
werden pro Sprecher gespeichert – eine weitere Besetzung überschreibt nichts.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from .scenario import Scenario
from .tables import TableError, read_table

_ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")
DEFAULT_CAST = "A"

SPEAKER_HEADER = ["sprecher", "geschlecht", "altersgruppe", "dialektregion", "notiz"]
CAST_HEADER = ["szenario", "besetzung", "rolle", "sprecher"]
NAMES_HEADER = ["sprecher", "name"]

# Auswahlwerte für Geschlecht und Altersgruppe (leer = nicht angegeben)
GENDERS = ["w", "m", "d", "keine Aussage"]
AGE_GROUPS = ["18-29", "30-39", "40-49", "50-59", "60+"]


@dataclass(frozen=True)
class Speaker:
    id: str
    geschlecht: str = ""
    altersgruppe: str = ""
    dialektregion: str = ""
    notiz: str = ""

    def as_dict(self) -> dict[str, str]:
        return {
            "sprecher": self.id, "geschlecht": self.geschlecht,
            "altersgruppe": self.altersgruppe, "dialektregion": self.dialektregion,
        }


@dataclass
class Cast:
    scenario: str
    id: str
    roles: dict[str, str] = field(default_factory=dict)   # rolle -> sprecher

    def roles_of(self, speaker: str) -> set[str]:
        return {r for r, s in self.roles.items() if s == speaker}

    @property
    def speakers(self) -> list[str]:
        return sorted(set(self.roles.values()))


def load_speakers(path: Path) -> dict[str, Speaker]:
    if not path.exists():
        return {}
    speakers: dict[str, Speaker] = {}
    for row in read_table(path, {"id": "sprecher", "speaker": "sprecher"}):
        sid = row.get("sprecher", "")
        where = f"{path.name}, Zeile {row['_line']}"
        if not sid:
            raise TableError(f"{where}: Spalte „sprecher“ ist leer.")
        if not _ID_RE.match(sid):
            raise TableError(f"{where}: Sprecher-ID „{sid}“ darf nur Buchstaben, "
                             "Ziffern, _ und - enthalten.")
        if sid in speakers:
            raise TableError(f"{where}: Sprecher „{sid}“ doppelt.")
        speakers[sid] = Speaker(
            id=sid,
            geschlecht=row.get("geschlecht", ""),
            altersgruppe=row.get("altersgruppe", ""),
            dialektregion=row.get("dialektregion", ""),
            notiz=row.get("notiz", ""),
        )
    return speakers


def load_speaker_names(path: Path) -> dict[str, str]:
    """Vertrauliche Zuordnung Teilnehmer-ID -> Klarname (nur lokal, nie pushen)."""
    if not path.exists():
        return {}
    return {row["sprecher"]: row.get("name", "")
            for row in read_table(path) if row.get("sprecher")}


def next_speaker_id(existing: list[str] | set[str] | dict) -> str:
    """Nächste Teilnehmer-ID nach dem Schema 01, 02 … (höchste Nummer + 1).

    Alte IDs im Schema S01 zählen mit, damit keine Nummer doppelt vergeben wird.
    """
    highest = 0
    for sid in existing:
        m = re.fullmatch(r"S?(\d+)", sid)
        if m:
            highest = max(highest, int(m.group(1)))
    return f"{highest + 1:02d}"


def next_cast_id(existing: list[str]) -> str:
    """Nächste freie Besetzungs-ID: A, B … Z, dann A2, B2 …"""
    n = 0
    while True:
        letter, rnd = chr(ord("A") + n % 26), n // 26
        cid = letter if rnd == 0 else f"{letter}{rnd + 1}"
        if cid not in existing:
            return cid
        n += 1


def load_casts(path: Path) -> dict[tuple[str, str], Cast]:
    """Rückgabe: (szenario, besetzung) -> Cast."""
    if not path.exists():
        return {}
    casts: dict[tuple[str, str], Cast] = {}
    for row in read_table(path, {"scenario": "szenario", "cast": "besetzung",
                                 "speaker": "sprecher", "funkstelle": "rolle"}):
        where = f"{path.name}, Zeile {row['_line']}"
        scenario = row.get("szenario", "")
        cast_id = row.get("besetzung", "") or DEFAULT_CAST
        rolle = row.get("rolle", "")
        speaker = row.get("sprecher", "")
        if not (scenario and rolle):
            raise TableError(f"{where}: szenario und rolle müssen gefüllt sein.")
        if not speaker:
            continue   # Rolle noch nicht vergeben (Vorlagenzeile)
        if not _ID_RE.match(cast_id):
            raise TableError(f"{where}: Besetzung „{cast_id}“ ungültig.")
        cast = casts.setdefault((scenario, cast_id), Cast(scenario, cast_id))
        if rolle in cast.roles and cast.roles[rolle] != speaker:
            raise TableError(f"{where}: Rolle „{rolle}“ ist in Besetzung {cast_id} "
                             "doppelt vergeben.")
        cast.roles[rolle] = speaker
    return casts


def check_cast(scenario: Scenario, cast: Cast, speakers: dict[str, Speaker]) -> list[str]:
    """Hinweise zu einer Besetzung (blockieren nichts)."""
    problems = []
    for rolle in scenario.roles():
        if rolle not in cast.roles:
            problems.append(f"Rolle „{rolle}“ hat keinen Sprecher.")
    for rolle, spk in cast.roles.items():
        if rolle not in scenario.roles():
            problems.append(f"Rolle „{rolle}“ kommt im Szenario nicht vor.")
        if spk not in speakers:
            problems.append(f"Sprecher „{spk}“ fehlt in speakers.csv.")
    for fv, lines in scenario.funkverkehre().items():
        roles = {line.rolle for line in lines}
        by_speaker: dict[str, set[str]] = {}
        for r in roles:
            if r in cast.roles:
                by_speaker.setdefault(cast.roles[r], set()).add(r)
        for spk, rs in by_speaker.items():
            if len(rs) > 1:
                problems.append(
                    f"{fv}: {spk} spricht beide Seiten ({', '.join(sorted(rs))})."
                )
    return problems
