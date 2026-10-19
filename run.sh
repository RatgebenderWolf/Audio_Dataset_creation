#!/usr/bin/env bash
# Startet den Funk-Datensatz-Recorder in der virtuellen Umgebung.
# Zusätzliche Argumente werden durchgereicht (z. B. --mock, --dataset DIR).
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -x ".venv/bin/python" ]; then
    echo "Fehler: virtuelle Umgebung fehlt – bitte zuerst ./setup.sh ausführen." >&2
    exit 1
fi
exec .venv/bin/python main.py "$@"
