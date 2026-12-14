Funk-Datensatz
==============

scenarios/   Ein Übungsskript pro Datei (CSV, Semikolon, UTF-8).
             Spalten: nr;phase;funkverkehr;funkstelle;rolle;text;hinweis
speakers.csv Teilnehmer, anonymisiert (Teilnehmer-ID 01, 02 …) – keine Klarnamen.
casts.csv    Besetzung: szenario;besetzung;rolle;sprecher
recordings/  Aufnahmen (vom Tool verwaltet – nicht von Hand umbenennen).
export/      Zusammengesetzte Gespräche mit Labels (python -m funkdataset.export).
