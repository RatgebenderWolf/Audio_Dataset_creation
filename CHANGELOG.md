# Änderungsprotokoll

Format angelehnt an [Keep a Changelog](https://keepachangelog.com/de/1.1.0/).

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
