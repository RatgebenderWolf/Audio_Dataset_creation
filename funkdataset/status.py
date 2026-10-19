"""Fortschrittsübersicht auf der Kommandozeile.

    python -m funkdataset.status [--dataset DIR]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import config, texts
from .dataset.store import ERROR, MISSING, OK, WARN, Dataset, line_status


def main(argv: list[str] | None = None) -> int:
    from .settings import Settings

    p = argparse.ArgumentParser(description="Aufnahmefortschritt anzeigen.")
    p.add_argument("--dataset", type=Path)
    args = p.parse_args(argv)
    ds = Dataset((args.dataset or Path(Settings().get("dataset_dir"))).expanduser())
    ds.reload()
    for err in ds.errors:
        print(f"⚠ {err}")

    total_words = sum(sc.word_count for sc in ds.scenarios.values())
    print(f"Datensatz: {ds.root}")
    print(f"{len(ds.scenarios)} Szenarien, {total_words} Wörter, {len(ds.speakers)} Sprecher\n")
    for sid, sc in sorted(ds.scenarios.items()):
        casts = ds.casts_for(sid)
        print(f"{sid}  ({len(sc.lines)} Sprüche, {sc.word_count} Wörter)")
        if not casts:
            print("   – keine Besetzung in casts.csv")
        for cast in casts:
            for spk in cast.speakers:
                lines = sc.lines_for_roles(cast.roles_of(spk))
                parts = []
                for variant in config.VARIANTS:
                    takes = ds.list_takes(sid, spk, variant)
                    counts = {OK: 0, WARN: 0, ERROR: 0, MISSING: 0}
                    for line in lines:
                        counts[line_status(takes.get(line.nr, []))] += 1
                    done = counts[OK] + counts[WARN]
                    extra = "".join(
                        f" {counts[s]}{texts.STATUS_ICONS[s]}" for s in (WARN, ERROR) if counts[s]
                    )
                    parts.append(f"{texts.VARIANT_NAMES[variant]} {done}/{len(lines)}{extra}")
                print(f"   [{cast.id}] {spk:<6} " + " | ".join(parts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
