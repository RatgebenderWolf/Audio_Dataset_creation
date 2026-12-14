# Änderungsprotokoll

Format angelehnt an [Keep a Changelog](https://keepachangelog.com/de/1.1.0/).

## [0.1.3] – 2026-12-14

### Geändert
- **Teilnehmer-ID** statt Pseudonym: Jede Person bekommt eine anonymisierte
  Teilnehmer-ID im Schema `01`, `02`, `03` … (vorher `S01`, `S02` …). Sie steht
  in Dateinamen, Tabellen und Export. Im Tool erscheint sie als
  „Name (Teilnehmer 01)“, im Dialog „+ Sprecher“ wird die neue ID angezeigt.
- Auswahlwerte im Dialog „+ Sprecher“:
  - Geschlecht: `w`, `m`, `d`, `keine Aussage`
  - Altersgruppe: `18-29`, `30-39`, `40-49`, `50-59`, `60+`
  - Dialektregion bleibt ein Freitextfeld.
  Beide Auswahllisten starten ohne Vorauswahl („bitte wählen“).

### Hinzugefügt
- Rollenabdeckung in der Szenario-Auswahl: Ein Farbpunkt zeigt, ob schon jede
  Rolle mindestens einmal besetzt ist (grün), nur ein Teil (gelb) oder noch
  nichts aufgenommen wurde (kein Punkt), dazu „· 3/7 Rollen besetzt“. Grundlage
  ist `casts.csv`; die Anzeige aktualisiert sich beim ersten Aufnehmen einer Rolle.
- `tools/migrate_teilnehmer_ids.py` stellt einen bestehenden Datensatz von
  `S01` … auf `01` … um (`speakers.csv`, `sprecher_klarnamen.csv`, `casts.csv`,
  Ordner und Dateinamen in `recordings/`, Take-JSONs). Ohne `--apply` nur
  Probelauf. Danach neu exportieren. Alte IDs werden weiterhin gelesen.

## [0.1.2] – 2026-12-13

### Hinzugefügt
- 13 Funk-Szenarien in `Funk_Datensatz/scenarios/` (522 Funksprüche) samt
  Besetzungsvorlage `casts.csv`.
- Referenzszenario `lkwbrand_gefahrgut_leiben` mit nur zwei Parteien (Florian
  Melk, Einsatzleiter Leiben), mit zwei Sprechern aufnehmbar. Es deckt alle
  Spalten und die meisten Funkverfahren ab (u. a. Achtung Spruch, buchstabieren
  mit „nochmals“, ich berichtige, warten, falsch verstanden, Hörbarkeit).
- `docs/szenarien_erstellen.md`: Leitfaden für KI und Menschen zum Schreiben neuer
  Szenarien. Teil 1 enthält die Funkregeln (NÖ Funksprechordnung, Funkordnung
  aus dem Funklehrgang), Teil 2 den Aufbau der vorhandenen Szenarien.
- Vertrauliche Zuordnung Pseudonym ↔ Klarname in
  `Funk_Datensatz/sprecher_klarnamen.csv` (per `.gitignore` ausgeschlossen).
- Programmversion im Fenstertitel („Funk-Datensatz Recorder – Version 0.1.2“)
  und über `./run.sh --version`.

### Geändert
- Der Datensatz liegt standardmäßig im Projektordner unter `Funk_Datensatz/`
  (statt `~/Funk_Datensatz/`).
- `.gitignore`: Aufnahmen (`recordings/`), Exporte (`export/`),
  `speakers.csv` und `sprecher_klarnamen.csv` werden nicht versioniert; die
  Funk-Szenarien in `Funk_Datensatz/scenarios/` und `casts.csv` schon.
- Neue Auswahl im Tool: **Szenario → Sprecher → Rolle → Variante**. Die
  Besetzungsauswahl entfällt. Der Teleprompter zeigt die Sprüche der gewählten Rolle.
- Knopf **„+ Sprecher“** legt einen Sprecher direkt im Tool an: Name, Geschlecht,
  Altersgruppe, Dialektregion. Das Pseudonym (S01, S02 …) wird automatisch
  vergeben, der Name nur lokal in `sprecher_klarnamen.csv` gespeichert. In den
  Auswahllisten erscheint „Name (S01)“.
- `casts.csv` wird beim ersten Aufnehmen einer Rolle automatisch befüllt. Gibt
  es die Rolle schon mit einem anderen Sprecher, wird eine neue Besetzung (B, C …)
  angelegt. Die Rollenliste zeigt „✓ deine Rolle“ bzw. „auch: …“.

### Behoben
- Automatische Funkverkehr-Erkennung: Quittungen nach einem Sammelruf
  („Hier Pumpe Lehen — verstanden — ende.“) bilden keinen eigenen
  Funkverkehr mehr, sondern gehören zum Sammelruf.
- Szenarien: Ziffern in Rufnamen im Label ausgeschrieben
  („Polizei Pöchlarn eins“, „Wasserrettung Melk eins“).

## [0.1.1] – 2026-12-07

Vorbereitung der Veröffentlichung, keine Änderungen am Programmcode.

### Hinzugefügt
- Lizenz: Apache License 2.0 (`LICENSE`, Copyright Ralf Hörhager); in
  `pyproject.toml` eingetragen.
- README: Hinweis auf KI-generierten Code (Claude Code von Anthropic).
- README: Übersicht der verwendeten Software von Dritten mit Lizenzen
  (u. a. pyrtlsdr unter GPL-3.0) und Abschnitt „Lizenz“.

## [0.1.0] – 2026-10-19

Erste Version.

### Hinzugefügt
- Aufnahme-Tool mit Teleprompter (PySide6): Auswahl Szenario/Besetzung/Sprecher/
  Variante, Tastaturbedienung, Fortschritt, Take-Verwaltung (wiederholen,
  verwerfen, wiederherstellen), Anhören von Mikrofon- und Funkspur.
- Gleichzeitige Aufnahme USB-Mikrofon + RTL-SDR mit Vor-/Nachlauf;
  Speicherung roh (Mikro, Funk-Audio, Kanal-IQ 25 kHz, SDR-Rohdaten 250 kHz).
- Automatische Qualitätsprüfung inkl. Messung des Versatzes Mikro ↔ Funk.
- Export: Montage zu Gesprächen mit reproduzierbaren Pausen, Labels als
  CSV/JSON/Audacity, optional pro Funkverkehr und pro Spruch.
- Fortschrittsübersicht auf der Kommandozeile (`python -m funkdataset.status`).
- Simulierte Geräte (`--mock`) und Tests inkl. End-to-End.
- Übernommen aus dem PMR446-Recorder: RTL-SDR-Anbindung, NFM-Demodulation,
  Squelch; pyrtlsdr-Patch jetzt als Skript.
