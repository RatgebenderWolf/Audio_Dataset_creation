#!/usr/bin/env python3
"""Einstiegspunkt des Funk-Datensatz-Recorders.

Start (in der venv):   python main.py
Testmodus ohne Geräte: python main.py --mock
"""

import sys

from funkdataset.app import run

if __name__ == "__main__":
    sys.exit(run())
