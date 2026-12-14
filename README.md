# Funk-Datensatz Recorder

> [!WARNING]
> **⚠️ Hinweis: KI-generierter Code**
>
> Dieses Projekt wurde mit KI (Claude Code von Anthropic) entwickelt. Der
> Quellcode wurde keinem manuellen Code-Review unterzogen, sondern
> ausschließlich durch automatisierte Tests (pytest) und praktische Erprobung
> geprüft. Nutzung auf eigene Verantwortung.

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
./run.sh --version             # installierte Version anzeigen
```

Die laufende Version steht auch im Fenstertitel.

Der Datensatz liegt standardmäßig im Projektordner unter **`Funk_Datensatz/`** (im Tool änderbar).
Aufnahmen (`recordings/`), Exporte (`export/`) und `speakers.csv` sind per
`.gitignore` vom Repo ausgeschlossen; die Szenarien in `scenarios/` werden mitversioniert.

## Kurzablauf

1. **Szenario** als CSV nach `Funk_Datensatz/scenarios/` legen
   (Format: [docs/dateiformate.md](docs/dateiformate.md), Beispiel: [`examples/`](examples/);
   neue Szenarien schreiben: [docs/szenarien_erstellen.md](docs/szenarien_erstellen.md)).
2. **Sprecher** im Tool mit **„+ Sprecher“** anlegen (Name, Geschlecht, Altersgruppe,
   Dialektregion). Der Name bleibt lokal in `sprecher_klarnamen.csv` (nicht gepusht),
   im Datensatz steht nur die anonymisierte **Teilnehmer-ID** 01, 02 …; im Tool
   erscheint „Name (Teilnehmer 01)“.
3. Im Tool Szenario, Sprecher, **Rolle** und Variante wählen. Der Teleprompter
   zeigt nur die Funksprüche dieser Rolle. Die Besetzung (`casts.csv`) pflegt
   das Tool beim ersten Aufnehmen selbst:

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

## Verwendete Software von Dritten

Das Projekt enthält **keinen** Quellcode Dritter; die folgenden Pakete werden
nur als Abhängigkeiten installiert (`requirements.txt` bzw. `apt`) und gehören
nicht zu diesem Repository. Es gelten die Lizenzen der jeweiligen Projekte.

| Software | Verwendung | Lizenz |
|---|---|---|
| [NumPy](https://numpy.org/) | Signalverarbeitung | BSD-3-Clause |
| [SciPy](https://scipy.org/) | Filter, Resampling, Korrelation | BSD-3-Clause |
| [python-sounddevice](https://github.com/spatialaudio/python-sounddevice) | Mikrofon / Wiedergabe | MIT |
| [python-soundfile](https://github.com/bastibe/python-soundfile) | WAV lesen/schreiben (bündelt libsndfile, LGPL-2.1) | BSD-3-Clause |
| [pyrtlsdr](https://github.com/pyrtlsdr/pyrtlsdr) | Anbindung RTL-SDR | GPL-3.0-or-later |
| [PySide6 / Qt for Python](https://www.qt.io/qt-for-python) | Oberfläche | LGPL-3.0 (alternativ GPL) |
| [pytest](https://pytest.org/) | Tests | MIT |
| [librtlsdr / rtl-sdr](https://osmocom.org/projects/rtl-sdr) (apt) | Treiber RTL-SDR | GPL-2.0-or-later |
| [PortAudio](https://www.portaudio.com/) (apt) | Audio-Schnittstelle | MIT-artig |

`tools/patch_pyrtlsdr.py` verändert lediglich die lokal installierte Kopie von
pyrtlsdr (Kompatibilität mit librtlsdr 2.0); es wird kein pyrtlsdr-Code
weitergegeben.

## Lizenz

Copyright 2026 Ralf Hörhager. Lizenziert unter der
[Apache License 2.0](LICENSE).

Hinweis: pyrtlsdr steht unter der GPL-3.0. Wer das Programm zusammen mit
pyrtlsdr **weitergibt** (z. B. als gebündeltes Paket), muss die Bedingungen der
GPL-3.0 für das Gesamtwerk beachten; Apache-2.0-Code ist mit der GPL-3.0
kompatibel.
