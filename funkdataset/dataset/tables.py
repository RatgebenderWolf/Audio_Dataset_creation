"""Einlesen der CSV-Tabellen (aus LibreOffice/Excel exportiert).

Akzeptiert Semikolon, Komma oder Tab als Trennzeichen, UTF-8 mit oder ohne
BOM. Spaltennamen werden normalisiert (Kleinschreibung, ohne Leerzeichen),
damit kleine Abweichungen in der Kopfzeile nicht stören.
"""

from __future__ import annotations

import csv
import io
from pathlib import Path


class TableError(Exception):
    """Fehler in einer Eingabetabelle (Meldung enthält Datei und Zeile)."""


def normalize_header(name: str) -> str:
    return "".join(name.strip().lower().split()).replace("-", "_")


def read_table(path: Path, aliases: dict[str, str] | None = None) -> list[dict[str, str]]:
    """Liest eine Tabelle; jede Zeile als Dict (normalisierte Spaltennamen).

    Leere Zeilen werden übersprungen. Jede Zeile bekommt zusätzlich den
    Schlüssel ``_line`` mit der Zeilennummer in der Datei (für Fehlermeldungen).
    """
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        raise TableError(f"{path.name}: Datei ist nicht UTF-8-kodiert "
                         "(beim Speichern „UTF-8“ wählen).") from exc
    if not text.strip():
        return []

    first = text.splitlines()[0]
    delimiter = max((";", ",", "\t"), key=first.count)
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    rows = list(reader)
    header = [normalize_header(h) for h in rows[0]]
    if aliases:
        header = [aliases.get(h, h) for h in header]

    result = []
    for lineno, row in enumerate(rows[1:], start=2):
        if not any(cell.strip() for cell in row):
            continue
        entry = {h: (row[i].strip() if i < len(row) else "") for i, h in enumerate(header) if h}
        entry["_line"] = str(lineno)
        result.append(entry)
    return result


def write_table(path: Path, header: list[str], rows: list[list[str]]) -> None:
    """Schreibt eine Semikolon-CSV (LibreOffice-freundlich)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(header)
        writer.writerows(rows)
