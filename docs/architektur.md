# Architektur

## Leitprinzipien

* **Dateien sind die Wahrheit.** Kein zentraler Index: Fortschritt, aktive Takes
  und Status ergeben sich aus den Take-Dateien. Abstürze oder parallele
  Bearbeitung der CSVs können keinen Index inkonsistent machen.
* **Nie überschreiben.** Jede Aufnahme ist ein neuer Take; „verwerfen“ ist nur ein
  Flag in der JSON-Datei.
* **Roh speichern, später verarbeiten.** Takes enthalten unbearbeitete Daten
  (inkl. SDR-Rohdaten); Schneiden, Ausrichten, Squelch und Resampling passieren
  erst im Export – reproduzierbar und jederzeit mit anderen Parametern
  wiederholbar.
* **Qt-freier Kern.** Aufnahme (`capture/`, `session.py`), QC und Export sind
  ohne Oberfläche testbar; die UI ist eine dünne Schicht darüber.
* **Mock-Geräte** (`capture/mock.py`) simulieren Sprecher, Mikrofon und
  Funkstrecke (inkl. Latenz) – die komplette Kette ist ohne Hardware testbar.

## Übernommen aus dem PMR446-Recorder

| Modul | Änderung |
|---|---|
| `sdr/source.py`, `sdr/rtlsdr_source.py` | unverändert |
| `dsp/demod.py` | Ausgaberate 48 kHz (wie Mikrofon), Hilfsfunktionen für `.cu8` |
| `dsp/squelch.py`, `dsp/meter.py` | unverändert (Squelch = Trägererkennung) |
| `channels.py`, `ui/legal_dialog.py` | unverändert |
| Capture-Thread mit Befehls-Queue | → `capture/sdr_capture.py` |
| AGC | entfernt – Daten werden roh gespeichert |
| pyrtlsdr-Patch | jetzt automatisch: `tools/patch_pyrtlsdr.py` |

## Datenfluss einer Aufnahme

```
USB-Mikro ─► PortAudio-Callback ─► Queue ─► mic-Thread ─┬─► Pegelanzeige
                                                        └─► StreamRecorder ─► .mic.wav

RTL-SDR ─► sdr-Thread: read_samples ─► NfmDemodulator ─┬─► Pegel/Träger/Übersteuerung
                                                       └─► StreamRecorder ─► .sdr.wav
                                                                          ├─► .iq25k.cf32
                                                                          └─► .iq250k.cu8
```

Beide Quellen laufen dauerhaft. Jeder Block wird mit `time.monotonic()`
gestempelt und an einen `StreamRecorder` gegeben, der

* die letzten ~0,8 s als **Vorlauf** vorhält,
* beim Start ab *Tastendruck − 0,5 s* samplegenau schreibt,
* beim Stopp bis *Tastendruck + 0,4 s* schreibt und die Dateien schließt.

Danach (`session.py`, im Worker-Thread) läuft die QC und die JSON-Datei wird
geschrieben.

## Synchronisierung Mikro ↔ Funk

Die Zeitstempel sorgen für eine grobe Gleichzeitigkeit (±einige ms). Die
eigentliche Funklatenz (Funkgerät, USB-Puffer des SDR) wird pro Take gemessen
(`qc.estimate_offset`):

1. Funkspur außerhalb des Trägers ausblenden (dort liefert der FM-Demodulator
   nur Rauschen).
2. Beide Spuren auf 8 kHz, Bandpass 300–3000 Hz.
3. **Grob:** Kreuzkorrelation der Hüllkurven (400 Hz) im Bereich ±1,5 s.
4. **Fein:** Kreuzkorrelation der Wellenform im Bereich ±10 ms um den Grobwert,
   Betrag (Polarität der Funkstrecke egal). Auflösung 0,125 ms.

Ergebnis `sdr_offset_s` + Güte `offset_confidence` landen in der Take-JSON.

## Threading

| Kontext | Aufgabe |
|---|---|
| UI-Thread (Qt) | Bedienung; pollt Pegel alle 80 ms |
| `sdr`-Thread | IQ lesen, demodulieren, `StreamRecorder.feed` |
| PortAudio-Callback | nur kopieren → Queue |
| `mic`-Thread | Pegel, `StreamRecorder.feed` |
| `finish-take`-Thread | Nachlauf abwarten, QC, JSON → Qt-Signal an UI |

Gerätezugriffe auf den SDR passieren ausschließlich im `sdr`-Thread
(Einstellungen über eine Queue).
