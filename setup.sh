#!/usr/bin/env bash
# Richtet die virtuelle Umgebung ein und wendet den pyrtlsdr-Patch an.
# Systempakete vorher:  sudo apt install rtl-sdr librtlsdr2 librtlsdr-dev libportaudio2 libxcb-cursor0
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv .venv
.venv/bin/pip install --upgrade pip >/dev/null
.venv/bin/pip install -r requirements.txt
.venv/bin/python tools/patch_pyrtlsdr.py
echo "Fertig. Start mit: ./run.sh   (ohne Hardware: ./run.sh --mock)"
