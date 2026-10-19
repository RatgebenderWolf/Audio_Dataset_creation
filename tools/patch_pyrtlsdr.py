#!/usr/bin/env python3
"""Kompatibilitäts-Patch für pyrtlsdr 0.5.0 mit librtlsdr >= 2.0.

librtlsdr 2.0 (osmocom) exportiert einige Symbole nicht mehr, die pyrtlsdr
0.5.0 beim Import bindet (GPIO-Helfer, ``rtlsdr_set_dithering`` …). Ohne Patch
bricht ``import rtlsdr`` mit ``undefined symbol`` ab.

Dieses Skript fügt in ``rtlsdr/librtlsdr.py`` der aktiven Python-Umgebung einen
Shim ein, der für jedes fehlende Symbol einen No-op-Stub installiert. Es ist
idempotent (mehrfaches Ausführen schadet nicht) und wird von ``setup.sh``
automatisch aufgerufen.

Aufruf:  .venv/bin/python tools/patch_pyrtlsdr.py
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

MARKER = "# Compatibility shim (Audio_Dataset_creation)"
ANCHOR = "librtlsdr = load_librtlsdr()\n"

SHIM = f"""
{MARKER}: librtlsdr >= 2.0 no longer exports
# several symbols this binding references. Install no-op stubs (return 0).
for _optional_sym in (
    'rtlsdr_set_dithering',
    'rtlsdr_set_gpio_output', 'rtlsdr_set_gpio_input',
    'rtlsdr_set_gpio_bit', 'rtlsdr_get_gpio_bit',
    'rtlsdr_set_gpio_byte', 'rtlsdr_get_gpio_byte',
    'rtlsdr_set_gpio_status',
    'rtlsdr_set_and_get_tuner_bandwidth',
):
    if not hasattr(librtlsdr, _optional_sym):
        def _rtlsdr_missing_symbol(*args, **kwargs):
            return 0
        setattr(librtlsdr, _optional_sym, _rtlsdr_missing_symbol)
"""


def main() -> int:
    spec = importlib.util.find_spec("rtlsdr")
    if spec is None or not spec.submodule_search_locations:
        print("pyrtlsdr ist nicht installiert – nichts zu patchen.", file=sys.stderr)
        return 1
    target = Path(list(spec.submodule_search_locations)[0]) / "librtlsdr.py"
    source = target.read_text(encoding="utf-8")

    if MARKER in source or "_rtlsdr_missing_symbol" in source:
        print(f"Bereits gepatcht: {target}")
        return 0
    if ANCHOR not in source:
        print(f"Ankerzeile nicht gefunden in {target} – Patch nicht möglich.",
              file=sys.stderr)
        return 1

    target.write_text(source.replace(ANCHOR, ANCHOR + SHIM, 1), encoding="utf-8")
    print(f"Gepatcht: {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
