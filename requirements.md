# Funk-Datensatz – Anforderungen

## 1. Zweck

Werkzeug zur Erstellung eines Datensatzes für eine Masterarbeit: Sprechfunk
(Feuerwehr-Funkübungen) zur **Evaluierung von STT-Modellen** (z. B. Whisper,
weitere möglich). Der Datensatz besteht aus Audiodateien und Labels
(Zeitstempel + gesprochener Text in Hochdeutsch).

## 2. Aufbau des Datensatzes

* **Szenarien:** Übungsskripte (Einsätze), jeweils eine Folge von Funksprüchen,
  gruppiert in Funkverkehre (Gespräche zwischen zwei Stellen). Szenarien werden
  extern erstellt und im definierten CSV-Format geladen.
* **Umfang:** ca. 10.000 Wörter Skripttext (≈ 11 Szenarien wie „Hochwasser Donau“).
* **Sprecher:** 6–10, alle aus Niederösterreich (Most-/Waldviertel),
  pseudonymisiert.
* **Besetzung:** Pro Szenario spricht jede Rolle genau ein Sprecher; ein Sprecher
  kann mehrere Rollen übernehmen. Weitere Besetzungen (z. B. Sprechervergleich)
  müssen später ohne Umbau möglich sein.
* **Varianten:** Jeder Spruch wird zweimal aufgenommen – **Standarddeutsch** und
  **Dialekt**. Label in beiden Fällen: hochdeutscher Skripttext (Zahlen
  ausgeschrieben, wörtlich wie gesprochen; Normalisierung erst bei der
  Evaluierung).
* **Aufnahmewege (gleichzeitig):** USB-Mikrofon und PMR446-Funk über RTL-SDR.

## 3. Aufnahme

* Sprecher arbeiten ihre Sprüche einzeln und nacheinander ab (keine
  Überschneidungen, Funk ist ohnehin halbduplex); zuerst alle Standard-, dann alle
  Dialektaufnahmen.
* Funkgerät, Kanal, Laptop und Mikrofon im selben Raum; Funkgerät und Kanal
  bleiben gleich.
* Teleprompter zeigt den ganzen Funkspruch auf einmal, dazu Rolle/Rufzeichen,
  vorherigen Spruch als Kontext und Hinweise.
* Einfache Bedienung per Tastatur; kein automatisches Abspielen nach der Aufnahme
  (Anhören auf Tastendruck).
* Fehlerhafte Aufnahmen einfach wiederholbar; keine Aufnahme wird überschrieben.
* Automatische Prüfung jeder Aufnahme (Pegel, Funksignal, Sendetaste, Versatz).
* Speicherung in voller Qualität und **roh** (keine AGC): Mikrofon 48 kHz/24 Bit,
  Funk-Audio 48 kHz/24 Bit, Kanal-IQ 25 kHz, SDR-Rohdaten 250 kHz.

## 4. Export

* Zusammensetzen aller Sprüche eines Szenarios zu einem Gesamtgespräch (je
  Variante, je Aufnahmeweg) mit realistischen, reproduzierbaren Pausen.
* Labels mit Start/Ende, Sprecher, Funkstelle, Text; Mikrofon- und Funkspur mit
  identischen Zeitstempeln.
* Formate für verschiedene STT-Modelle: Standard 16 kHz mono, Rate wählbar;
  optional Einzelgespräche und Einzelsprüche mit Manifest.

## 5. Technik

* Linux Mint, Python 3, venv, PySide6; Wiederverwendung des PMR446-Recorders
  (RTL-SDR-Anbindung, NFM-Demodulation).
* Test ohne Hardware (simulierte Geräte), automatisierte Tests.
