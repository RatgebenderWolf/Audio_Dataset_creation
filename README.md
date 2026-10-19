# Funk-Datensatz Recorder

Werkzeug zum **Aufnehmen und Organisieren eines Sprechfunk-Datensatzes** für die
Evaluierung von Speech-to-Text-Modellen (z. B. Whisper).

Jeder Funkspruch eines Übungsskripts wird von einem Sprecher **einzeln**
aufgenommen – einmal in **Standarddeutsch**, einmal im **Dialekt** – und dabei
**gleichzeitig** über zwei Wege aufgezeichnet:

| Spur | Weg | Charakter |
|---|---|---|
| **Mikrofon** | USB-Mikrofon im Raum | saubere Referenz |
| **Funk (SDR)** | PMR446-Funkgerät → RTL-SDR → NFM-Demodulation | echte Funkstrecke |

Danach setzt der Export die Einzelsprüche in Skript-Reihenfolge zu kompletten
**Gesprächen** zusammen und erzeugt Labels (`start`, `end`, Sprecher, Text in
Hochdeutsch) – für Mikrofon- und Funkspur mit identischen Zeitstempeln.

Ausführliche Dokumentation: [`docs/`](docs/) – vor allem der
**[Aufnahme-Leitfaden](docs/aufnahme.md)**.

---

## Installation

Linux (entwickelt auf Linux Mint 22), Python 3.10+.

```bash
sudo apt install rtl-sdr librtlsdr2 librtlsdr-dev libportaudio2 libxcb-cursor0
./setup.sh          # venv + Pakete + pyrtlsdr-Kompatibilitäts-Patch
```

## Start

```bash
./run.sh                      # USB-Mikrofon + RTL-SDR
./run.sh --mock               # ohne Hardware (simulierter Sprecher + Funkstrecke)
./run.sh --mock-sdr           # echtes Mikrofon, simulierter SDR
./run.sh --dataset ~/anderer_Ordner
```

Der Datensatz liegt standardmäßig in **`~/Funk_Datensatz/`** (im Tool änderbar).

## Kurzablauf

1. **Szenario** als CSV nach `~/Funk_Datensatz/scenarios/` legen
   (Format: [docs/dateiformate.md](docs/dateiformate.md), Beispiel: [`examples/`](examples/)).
2. **Sprecher** in `speakers.csv` (pseudonymisiert: S01, S02 …) und
   **Besetzung** in `casts.csv` (welcher Sprecher welche Rolle spricht) eintragen.
3. Im Tool Szenario, Sprecher und Variante wählen – der Teleprompter zeigt nur
   dessen Funksprüche:

   | Taste | Funktion |
   |---|---|
   | **Leertaste** | Aufnahme starten / stoppen |
   | **Enter** / → | nächster Funkspruch |
   | ← | vorheriger Funkspruch |
   | **M** / **F** | Take anhören: Mikrofon / Funk |
   | **Entf** | Take verwerfen (bzw. wiederherstellen) |

   Fehler? Einfach nochmal **Leertaste** – jede Wiederholung wird ein neuer Take,
   nichts wird überschrieben. Nach jeder Aufnahme prüft das Tool automatisch
   Pegel, Funksignal, Sendetaste und Versatz Mikro/Funk.
4. Fortschritt: im Tool oder `.venv/bin/python -m funkdataset.status`
5. **Export**:

   ```bash
   .venv/bin/python -m funkdataset.export                       # alles, 16 kHz
   .venv/bin/python -m funkdataset.export --per-funkverkehr --segments
   ```

## Tests

```bash
.venv/bin/python -m pytest          # inkl. End-to-End mit simulierten Geräten (~20 s)
```

## Projektstruktur

```
main.py, run.sh, setup.sh   Start / Einrichtung
funkdataset/                Anwendungspaket
  capture/                  Mikrofon, SDR, zeitgenaues Schreiben, Mock-Geräte
  dsp/                      NFM-Demodulation, Squelch, Pegel (aus PMR446-Recorder)
  sdr/                      RTL-SDR-Anbindung (aus PMR446-Recorder)
  dataset/                  Szenarien, Sprecher, Besetzungen, Takes
  ui/                       PySide6-Oberfläche (Teleprompter)
  session.py                Aufnahme eines Takes
  qc.py                     Qualitätsprüfung + Synchronisierung Mikro/Funk
  export.py                 Montage der Gespräche + Labels
  status.py                 Fortschritt auf der Kommandozeile
tools/patch_pyrtlsdr.py     Kompatibilitäts-Patch für librtlsdr 2.0
examples/                   Beispiel-Szenario, Sprecher, Besetzung
docs/                       Dokumentation
tests/                      pytest
```

## Rechtliches / Datenschutz

Nur **eigenen** Funkverkehr aufzeichnen. Sprecher geben ihr Einverständnis und
werden im Datensatz ausschließlich pseudonymisiert geführt.
