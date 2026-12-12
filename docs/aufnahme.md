# Aufnahme-Leitfaden

## Aufbau im Raum

```
  Sprecher ── spricht ──► Mikrofon (USB) ─────────────┐
     │                                                 ├──► Laptop (Tool)
     └─ drückt Sendetaste ─► PMR446-Funkgerät ~~~~► RTL-SDR ┘
```

* Ein Funkgerät, ein Kanal, ein Raum. Der Sprecher spricht **ins Funkgerät**,
  das Mikrofon steht ca. 30–50 cm vor ihm.
* **Kein zweites Funkgerät mit Lautsprecher** im Raum einschalten – sonst landet
  der Funkton im Mikrofon.
* **Übersteuerung des SDR vermeiden:** Ein PMR-Gerät sendet mit 0,5 W – auf
  1–2 m ist das für einen RTL-SDR extrem stark. Daher:
  * Gain **manuell** und niedrig (Start: 0–10 dB), „Auto“ aus.
  * Antenne am SDR abziehen oder sehr kurze Antenne, ein paar Meter Abstand.
  * Die Anzeige **ÜBERSTEUERT** darf während eines Probespruchs nicht aufleuchten.
* **Trägerschwelle** so einstellen, dass „Träger“ nur bei gedrückter Sendetaste
  grün ist (Standard −40 dBFS).
* Mikrofonpegel: Spitzen beim Sprechen etwa −12 bis −6 dBFS, **CLIP** darf nicht
  aufleuchten.

## Ablauf pro Sprecher

1. Szenario, **Sprecher** (neu: „+ Sprecher“), **Rolle** und **Variante „Standarddeutsch“** wählen.
   Das Tool springt automatisch zum ersten fehlenden Spruch.
2. Pro Funkspruch:
   1. Text lesen (der vorherige Spruch steht als Kontext darüber).
   2. **Leertaste** → Aufnahme läuft (das Tool speichert zusätzlich 0,5 s *vor*
      dem Tastendruck).
   3. **Sendetaste drücken, kurz warten, sprechen, Sendetaste loslassen.**
   4. **Leertaste** → Aufnahme endet (0,4 s Nachlauf), Prüfung läuft.
   5. Ergebnis ansehen: ✔ alles gut → **Enter** (nächster Spruch).
      ⚠/✗ oder versprochen → einfach nochmal **Leertaste** (neuer Take).
3. Wenn alle Sprüche ✔ sind: Variante auf **„Dialekt“** umstellen und dasselbe
   nochmal. Das Label bleibt der hochdeutsche Skripttext.

Optional: Häkchen „Nach fehlerfreier Aufnahme automatisch weiter“ – dann reicht
Leertaste – sprechen – Leertaste.

## Was die automatische Prüfung meldet

| Meldung | Bedeutung / Abhilfe |
|---|---|
| Kein Funksignal empfangen | Sendetaste nicht gedrückt, falscher Kanal, Trägerschwelle zu hoch |
| Satzanfang im Funk abgeschnitten | Sendetaste zu spät gedrückt (typischer Funkfehler) |
| Satzende im Funk abgeschnitten | Sendetaste zu früh losgelassen |
| Mikrofon übersteuert / sehr leise | Abstand oder Eingangspegel anpassen |
| SDR übersteuert | Gain senken, Abstand vergrößern |
| Sprache am Aufnahmeanfang/-ende | zu früh gesprochen bzw. zu früh gestoppt |
| Versatz Mikro/Funk unsicher | anhören (M / F); ggf. neu aufnehmen |
| Text im Skript wurde nach der Aufnahme geändert | Skript-Text weicht vom aufgenommenen ab → neu aufnehmen |

Die Prüfung blockiert nichts – ein Take mit Warnung zählt als aufgenommen, einer
mit Fehler (✗) nicht.

## Takes verwalten

* Jede Aufnahme ist ein eigener Take (`t01`, `t02` …), nichts wird überschrieben.
* **Aktiv** (für den Export) ist immer der **neueste nicht verworfene** Take.
* Ein älterer Take soll gelten? Die neueren mit **Entf** verwerfen.
  Verwerfen ist umkehrbar (gleiche Taste: „wiederherstellen“).
* Sprüche können in beliebiger Reihenfolge und an verschiedenen Tagen
  aufgenommen werden – der Fortschritt ergibt sich aus den Dateien.

## Mehrere Sprecher und Besetzungen

Nimmt ein zweiter Sprecher eine Rolle auf, die schon vergeben ist, legt das Tool
automatisch eine weitere Besetzung (`B`, `C` …) an. Für ein vollständiges Gespräch
im Export braucht eine Besetzung alle Rollen des Szenarios. Takes werden pro
Sprecher gespeichert, eine neue Besetzung überschreibt also nichts, und der
Export erzeugt je Besetzung eigene Gespräche.

## Export

```bash
.venv/bin/python -m funkdataset.export [--scenario ID] [--variant std|dial] \
    [--rate 16000] [--per-funkverkehr] [--segments] [--allow-missing]
```

* Sprache wird pro Take per VAD gefunden; davor 0,2 s, danach 0,25 s Rand.
* Die Funkspur wird mit dem gemessenen Versatz exakt auf die Mikrofonspur
  ausgerichtet und außerhalb des Trägers stummgeschaltet (wie der Squelch eines
  Funkgeräts; abschaltbar mit `--no-sdr-squelch`).
* Zwischen den Sprüchen liegt eine zufällige Pause von 0,5–2 s (reproduzierbar
  über `--seed`). Mikrofon- und Funkspur haben **identische** Pausen und Labels.
* Fehlt ein Spruch, bricht der Export mit einer Liste ab
  (`--allow-missing` überspringt fehlende Sprüche).
