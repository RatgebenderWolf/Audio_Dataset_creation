# Dateiformate

Alle Tabellen sind CSV, **UTF-8**, bevorzugt mit **Semikolon** (LibreOffice:
„Speichern unter → Text CSV“, Zeichensatz UTF-8, Feldtrenner `;`). Komma und Tab
werden ebenfalls erkannt.

## Datensatz-Ordner

```
Funk_Datensatz/              (im Projektordner)
├── scenarios/<szenario>.csv
├── speakers.csv
├── casts.csv
├── recordings/<szenario>/<sprecher>/<std|dial>/…   (vom Tool verwaltet)
└── export/<szenario>/<besetzung>/<std|dial>/…       (vom Export erzeugt)
```

## Szenario: `scenarios/<szenario>.csv`

Eine Datei pro Übung/Einsatz. Der **Dateiname ist die Szenario-ID** (nur
Buchstaben, Ziffern, `_`, `-`; z. B. `hochwasser_donau.csv`).

| Spalte | Pflicht | Inhalt |
|---|---|---|
| `nr` | ✔ | Spruchnummer, eindeutig (`00`, `01`, …) – bestimmt die Reihenfolge nicht, das tut die Zeilenreihenfolge |
| `phase` | | Abschnitt im Skript |
| `funkverkehr` | | Gesprächs-ID. **Leer = automatisch:** ein Funkverkehr endet mit einem Spruch, der auf „ende“ schließt |
| `funkstelle` | ✔ | Rufzeichen, mit dem gesendet wird |
| `rolle` | | Wer physisch spricht; leer = `funkstelle`. Beispiel: „Einsatzleitung Marbach“ wird von der Rolle „Kommando Marbach“ gesprochen |
| `text` | ✔ | Wortlaut = **Label** (Hochdeutsch, Zahlen ausgeschrieben, wie gesprochen) |
| `hinweis` | | Notiz für den Sprecher, wird angezeigt, aber nicht gesprochen |

> Wird der `text` eines Spruchs nach der Aufnahme geändert, markiert das Tool
> die vorhandenen Takes dieses Spruchs als ✗ („neu aufnehmen“) – jeder Take
> speichert den Text, mit dem er aufgenommen wurde.

## Sprecher: `speakers.csv`

```
sprecher;geschlecht;altersgruppe;dialektregion;notiz
01;m;30-39;Mostviertel;
02;keine Aussage;60+;Waldviertel;
```

| Spalte | Werte |
|---|---|
| `sprecher` | **Teilnehmer-ID** `01`, `02` … (anonymisiert, vom Tool vergeben) |
| `geschlecht` | `w`, `m`, `d`, `keine Aussage` (leer = nicht erfasst) |
| `altersgruppe` | `18-29`, `30-39`, `40-49`, `50-59`, `60+` (leer = nicht erfasst) |
| `dialektregion` | Freitext, z. B. `Mostviertel` |

Nur Teilnehmer-IDs – **keine Klarnamen**. Die Zuordnung Teilnehmer-ID ↔ Person steht
getrennt in `sprecher_klarnamen.csv` (`sprecher;name`); diese Datei ist per
`.gitignore` ausgeschlossen und wird nie gepusht.

## Besetzung: `casts.csv`

```
szenario;besetzung;rolle;sprecher
hochwasser_donau;A;Florian Melk;01
hochwasser_donau;A;Kommando Marbach;02
```

* **Wird vom Tool gepflegt:** Wählt ein Sprecher eine Rolle und nimmt auf, trägt
  das Tool ihn ein, und zwar in die erste Besetzung, in der die Rolle noch frei ist.
  Hat schon jemand anderer die Rolle in `A`, landet der neue Sprecher in `B` usw.
  Von Hand bearbeiten geht weiterhin.
* `besetzung` leer = `A`. Weitere Besetzungen (`B`, …) für spätere Vergleiche.
* Zeilen mit leerem `sprecher` gelten als „noch nicht vergeben“.
* Ein Sprecher kann mehrere Rollen haben; das Tool warnt, wenn er dabei beide
  Seiten desselben Funkverkehrs spricht.

## Take-Dateien

`recordings/<szenario>/<sprecher>/<variante>/<szenario>_<nr>_<sprecher>_<variante>_t<NN>.*`

| Endung | Inhalt |
|---|---|
| `.mic.wav` | Mikrofon, 48 kHz, 24 Bit, mono, roh |
| `.sdr.wav` | demoduliertes Funk-Audio, 48 kHz, 24 Bit, **roh** (keine AGC, keine De-Emphasis, kein Squelch) |
| `.iq25k.cf32` | Kanal-IQ, 25 kHz, `complex64` (interleaved float32 I/Q), nach 7-kHz-Kanalfilter |
| `.iq250k.cu8` | volle SDR-Rohdaten, 250 kHz, interleaved `uint8` I/Q (RTL-SDR-Originalformat) |
| `.json` | Metadaten + Prüfergebnis |

Alle Spuren eines Takes decken denselben Zeitraum ab (gleicher Start inkl.
0,5 s Vorlauf). Einlesen in Python:

```python
import numpy as np, soundfile as sf
mic, sr = sf.read("…mic.wav")
iq25 = np.fromfile("…iq25k.cf32", dtype=np.complex64)
raw = np.fromfile("…iq250k.cu8", dtype=np.uint8).astype(np.float32) / 127.5 - 1
iq250 = raw[0::2] + 1j * raw[1::2]
```

Speicherbedarf ≈ 3,5 GB pro Stunde Aufnahme (davon 1,8 GB volle Rohdaten;
abschaltbar über `SAVE_FULL_IQ` in `funkdataset/config.py`).

### Take-Metadaten (`.json`, gekürzt)

```json
{
  "scenario": "hochwasser_donau", "nr": "13", "speaker": "02", "variant": "std",
  "take": 2, "rolle": "Kommando Marbach", "funkstelle": "Einsatzleitung Marbach",
  "text": "Hier Einsatzleitung Marbach — Lagemeldung: …",
  "recorded_at": "2026-10-20T14:03:11", "rejected": false,
  "mic": {"device": "…", "rate": 48000, "duration_s": 12.4, "peak_dbfs": -7.9},
  "sdr": {"channel": 1, "frequency_hz": 446006250, "gain_mode": "manual", "gain_db": 7.7,
          "squelch_db": -40.0, "level_dbfs_avg": -12.3, "…": "…"},
  "qc": {
    "status": "ok", "messages": [],
    "speech_start_s": 0.82, "speech_end_s": 11.93,
    "carrier_start_s": 0.41, "carrier_end_s": 12.37,
    "sdr_offset_s": 0.06321, "offset_confidence": 0.87,
    "mic_peak_dbfs": -7.9, "mic_clip_fraction": 0.0, "sdr_overload_fraction": 0.0
  }
}
```

`sdr_offset_s`: Ein Ereignis bei Zeit τ in der Mikrofondatei liegt in der
SDR-Datei bei τ + `sdr_offset_s` (Funklatenz + Puffer).

## Export

`export/<szenario>/<besetzung>/<variante>/`

| Datei | Inhalt |
|---|---|
| `<szenario>_<besetzung>_<variante>_mic.wav` | Gespräch, Mikrofonspur (Standard 16 kHz, 16 Bit) |
| `…_sdr.wav` | Gespräch, Funkspur – zeitgleich zur Mikrofonspur |
| `labels.csv` | `start;end;nr;funkverkehr;phase;funkstelle;rolle;speaker;dialektregion;text;take` |
| `labels.json` | dieselben Labels + Sprecher-Metadaten, Parameter, Warnungen |
| `labels_audacity.txt` | Audacity: *Datei → Importieren → Textmarken* |
| `funkverkehre/FVxx/…` | mit `--per-funkverkehr`: jedes Gespräch einzeln |
| `segments/…` + `manifest.jsonl` | mit `--segments`: jeder Spruch einzeln (NeMo/HF-artiges Manifest) |
