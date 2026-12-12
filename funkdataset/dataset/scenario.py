"""Szenarien (Übungsskripte) – eine CSV-Datei pro Einsatz/Übung.

Spalten (Kopfzeile, Reihenfolge egal; * = Pflicht):

    nr*          Spruchnummer, eindeutig (z. B. 00, 01, …)
    phase        Abschnitt im Skript (z. B. „Phase 1 — Alarmierung“)
    funkverkehr  Gesprächs-ID; leer = automatisch (ein Funkverkehr endet mit „ende“,
                 folgende „Hier …“-Quittungen gehören noch dazu)
    funkstelle*  Rufzeichen, mit dem der Spruch gesendet wird
    rolle        Wer physisch spricht (Funkgerät/Fahrzeug); leer = funkstelle.
                 Beispiel: „Einsatzleitung Marbach“ wird von der Rolle
                 „Kommando Marbach“ gesprochen.
    text*        Wortlaut des Funkspruchs (= Label, Hochdeutsch, Zahlen ausgeschrieben)
    hinweis      Notiz für den Sprecher (wird nicht gesprochen)

Die Szenario-ID ist der Dateiname ohne Endung (nur Buchstaben, Ziffern, _ und -).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from .tables import TableError, read_table

_ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")
_ENDE_RE = re.compile(r"\bende\W*$", re.IGNORECASE)
# Antwortspruch („Hier …“): eröffnet nie einen neuen Funkverkehr, z. B. die
# einzelnen Quittungen nach einem Sammelruf („Hier Pumpe Lehen — verstanden — ende.“)
_ANSWER_RE = re.compile(r"^\W*hier\b", re.IGNORECASE)

ALIASES = {
    "nummer": "nr", "nr.": "nr",
    "funkspruch": "text", "wortlaut": "text",
    "sprecher": "funkstelle", "rufzeichen": "funkstelle",
    "notiz": "hinweis", "bemerkung": "hinweis",
}


@dataclass(frozen=True)
class Line:
    nr: str
    index: int            # Position im Skript (0-basiert)
    phase: str
    funkverkehr: str
    funkstelle: str
    rolle: str
    text: str
    hinweis: str = ""


@dataclass
class Scenario:
    id: str
    path: Path
    lines: list[Line] = field(default_factory=list)

    def roles(self) -> list[str]:
        """Alle Rollen in Reihenfolge ihres ersten Auftretens."""
        return list(dict.fromkeys(line.rolle for line in self.lines))

    def line(self, nr: str) -> Line:
        for line in self.lines:
            if line.nr == nr:
                return line
        raise KeyError(nr)

    def lines_for_roles(self, roles: set[str]) -> list[Line]:
        return [line for line in self.lines if line.rolle in roles]

    def funkverkehre(self) -> dict[str, list[Line]]:
        groups: dict[str, list[Line]] = {}
        for line in self.lines:
            groups.setdefault(line.funkverkehr, []).append(line)
        return groups

    @property
    def word_count(self) -> int:
        return sum(len(re.findall(r"\w+", line.text)) for line in self.lines)


def _derive_funkverkehre(texts: list[str], given: list[str]) -> list[str]:
    """Füllt fehlende Funkverkehr-IDs.

    Ist die Spalte komplett leer, wird automatisch nummeriert: ein neuer
    Funkverkehr beginnt nach jedem Spruch, der mit „ende“ schließt – außer der
    nächste Spruch ist eine Antwort („Hier …“, etwa die weiteren Quittungen
    eines Sammelrufs), dann gehört er noch zum selben Funkverkehr. Sind nur
    einzelne Zellen leer, wird der Wert der vorherigen Zeile übernommen.
    """
    if any(given):
        out, last = [], ""
        for g in given:
            last = g or last
            out.append(last)
        return out
    out, n, new = [], 0, True
    for text in texts:
        if new and not (n and _ANSWER_RE.search(text)):
            n += 1
            new = False
        out.append(f"FV{n:02d}")
        if _ENDE_RE.search(text):
            new = True
    return out


def load_scenario(path: Path) -> Scenario:
    sid = path.stem
    if not _ID_RE.match(sid):
        raise TableError(
            f"{path.name}: Dateiname als Szenario-ID ungeeignet – bitte nur "
            "Buchstaben, Ziffern, _ und - verwenden (keine Umlaute/Leerzeichen)."
        )
    rows = read_table(path, ALIASES)
    if not rows:
        raise TableError(f"{path.name}: keine Funksprüche gefunden.")
    for col in ("nr", "funkstelle", "text"):
        if col not in rows[0]:
            raise TableError(f"{path.name}: Pflichtspalte „{col}“ fehlt.")

    seen: set[str] = set()
    for row in rows:
        where = f"{path.name}, Zeile {row['_line']}"
        nr = row["nr"]
        if not nr:
            raise TableError(f"{where}: Spalte „nr“ ist leer.")
        if not _ID_RE.match(nr):
            raise TableError(f"{where}: Nummer „{nr}“ darf nur Buchstaben/Ziffern enthalten.")
        if nr in seen:
            raise TableError(f"{where}: Nummer „{nr}“ kommt doppelt vor.")
        seen.add(nr)
        if not row["funkstelle"]:
            raise TableError(f"{where}: Spalte „funkstelle“ ist leer.")
        if not row["text"]:
            raise TableError(f"{where}: Spalte „text“ ist leer.")

    fvs = _derive_funkverkehre(
        [r["text"] for r in rows], [r.get("funkverkehr", "") for r in rows]
    )
    lines = [
        Line(
            nr=r["nr"],
            index=i,
            phase=r.get("phase", ""),
            funkverkehr=fvs[i],
            funkstelle=r["funkstelle"],
            rolle=r.get("rolle", "") or r["funkstelle"],
            text=r["text"],
            hinweis=r.get("hinweis", ""),
        )
        for i, r in enumerate(rows)
    ]
    return Scenario(id=sid, path=path, lines=lines)


def load_scenarios(directory: Path) -> tuple[dict[str, Scenario], list[str]]:
    """Alle ``*.csv`` eines Ordners laden. Rückgabe: (Szenarien, Fehlermeldungen)."""
    scenarios: dict[str, Scenario] = {}
    errors: list[str] = []
    for path in sorted(directory.glob("*.csv")):
        try:
            sc = load_scenario(path)
            scenarios[sc.id] = sc
        except TableError as exc:
            errors.append(str(exc))
    return scenarios, errors
