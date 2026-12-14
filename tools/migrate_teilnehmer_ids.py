#!/usr/bin/env python3
"""Stellt alte Sprecher-IDs (S01, S02 …) auf Teilnehmer-IDs (01, 02 …) um.

Ab Version 0.1.3 heißen die anonymisierten IDs „Teilnehmer-ID“ und haben das
Schema 01, 02 … Dieses Skript zieht einen bestehenden Datensatz nach:

* ``speakers.csv``, ``sprecher_klarnamen.csv``, ``casts.csv``: Spalte ``sprecher``
* ``recordings/<szenario>/S01/`` → ``recordings/<szenario>/01/``
* Dateinamen ``…_S01_…`` → ``…_01_…`` und die Felder ``speaker``/``*file``
  in den Take-JSONs

``export/`` wird nicht angefasst – nach der Umstellung neu exportieren.

Ohne ``--apply`` wird nur angezeigt, was passieren würde (Probelauf).

Aufruf:  .venv/bin/python tools/migrate_teilnehmer_ids.py [--dataset DIR] [--apply]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from funkdataset.dataset.tables import read_table, write_table  # noqa: E402

OLD_ID = re.compile(r"^S(\d+)$")


def new_id(sid: str) -> str:
    m = OLD_ID.match(sid)
    return f"{int(m.group(1)):02d}" if m else sid


def migrate_table(path: Path, column: str, apply: bool) -> int:
    if not path.exists():
        return 0
    rows = read_table(path)
    header = [h for h in rows[0] if h != "_line"] if rows else []
    changed = 0
    for row in rows:
        old = row.get(column, "")
        if new_id(old) != old:
            row[column] = new_id(old)
            changed += 1
    if changed:
        print(f"{path.name}: {changed} Zeile(n) umgestellt")
        if apply:
            write_table(path, header, [[r.get(h, "") for h in header] for r in rows])
    return changed


def plan_recordings(recordings: Path) -> list[tuple[Path, Path, str, str]]:
    """(alter Ordner, neuer Ordner, alte ID, neue ID) je Szenario."""
    plan = []
    if not recordings.is_dir():
        return plan
    for scen in sorted(p for p in recordings.iterdir() if p.is_dir()):
        for spk in sorted(p for p in scen.iterdir() if p.is_dir()):
            nid = new_id(spk.name)
            if nid != spk.name:
                plan.append((spk, scen / nid, spk.name, nid))
    return plan


def migrate_recordings(recordings: Path, apply: bool) -> int:
    plan = plan_recordings(recordings)
    for old_dir, new_dir, _, _ in plan:
        if new_dir.exists():
            sys.exit(f"Abbruch: {new_dir} existiert bereits – bitte von Hand klären.")
    files = 0
    for old_dir, new_dir, old, nid in plan:
        tag_old, tag_new = f"_{old}_", f"_{nid}_"
        for f in sorted(old_dir.rglob("*")):
            if not f.is_file() or tag_old not in f.name:
                continue
            files += 1
            if not apply:
                continue
            if f.suffix == ".json":
                meta = json.loads(f.read_text(encoding="utf-8"))
                if meta.get("speaker") == old:
                    meta["speaker"] = nid
                for block in (meta, meta.get("mic") or {}, meta.get("sdr") or {}):
                    for key, val in block.items():
                        if key.endswith("file") and isinstance(val, str):
                            block[key] = val.replace(tag_old, tag_new)
                tmp = f.with_suffix(".json.tmp")
                tmp.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
                               encoding="utf-8")
                tmp.replace(f)
            f.rename(f.with_name(f.name.replace(tag_old, tag_new)))
        print(f"{old_dir.relative_to(recordings)} → {new_dir.relative_to(recordings)}")
        if apply:
            old_dir.rename(new_dir)
    if files:
        print(f"recordings: {files} Datei(en) umbenannt")
    return files


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dataset", type=Path,
                    default=Path(__file__).resolve().parent.parent / "Funk_Datensatz")
    ap.add_argument("--apply", action="store_true", help="Änderungen wirklich ausführen")
    args = ap.parse_args()
    root = args.dataset
    if not root.is_dir():
        print(f"Datensatz nicht gefunden: {root}", file=sys.stderr)
        return 1
    total = migrate_recordings(root / "recordings", args.apply)
    for name in ("speakers.csv", "sprecher_klarnamen.csv", "casts.csv"):
        total += migrate_table(root / name, "sprecher", args.apply)
    if not total:
        print("Nichts zu tun – keine alten IDs gefunden.")
    elif not args.apply:
        print("\nProbelauf. Mit --apply ausführen.")
    else:
        print("\nFertig. Bitte den Export neu erstellen.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
