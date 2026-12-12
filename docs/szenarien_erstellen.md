# Leitfaden: Funk-Szenarien erstellen

Dieses Dokument ist die Arbeitsgrundlage für eine KI (oder einen Menschen), um
**neue Übungsskripte** für den Funk-Datensatz zu schreiben. Jedes Szenario ist
eine CSV-Datei in `Funk_Datensatz/scenarios/`. Der gesprochene `text` jeder
Zeile ist später das **Trainingslabel** – Fehler im Text sind Fehler im
Datensatz.

* **Teil 1** fasst die Funkregeln aus den Vorgaben zusammen:
  *NÖ Funksprechordnung (Digitalfunk BOS Austria, Stand 11.04.2014)* und
  *Funkordnung aus dem Funklehrgang, Version 1.1, Stand 11/2022*.
* **Teil 2** beschreibt, wie die vorhandenen Szenarien gebaut sind (Format,
  Teilnehmer, Aufbau, Stil). Neue Szenarien sollen sich daran halten.
* Am Ende stehen eine **Checkliste** und ein **Prüfskript**.

---

# Teil 1 – Funkregeln laut Vorgaben

## 1.1 Grundsätze

* Funkgespräche sind **kurz, auf das Wesentliche beschränkt, logisch, klar,
  vollständig**. Sie werden langsam und deutlich gesprochen, **nicht im tiefen Dialekt**.
* Nur einsatzrelevante Inhalte: Lagemeldungen, Aufträge, Anfragen, Absprachen.
  Keine privaten Meldungen.
* Bedienregel: **Denken – Drücken – Schlucken („Piep“) – Sprechen – Loslassen**.
  Im Digitalfunk braucht der Verbindungsaufbau einen Moment.
* Die Gegenstelle wird mit „Sie“ angesprochen. Keine übertriebenen Höflichkeitsformen.
* Die Nachricht beginnt möglichst mit **„Frage“**, **„Meldung“** oder **„Befehl“**.
* Im organisationsübergreifenden Funk werden offene Gespräche (Gruppenruf) geführt.
  Einzelrufe sind nur bei Gefahr in Verzug erlaubt.
* Eine gerufene Stelle meldet sich sofort. Bleibt die Antwort aus (10 s laut
  Funklehrgang, 30 s laut NÖ-Ordnung), verliert sie das Wort und der Ruf wird
  bei Bedarf wiederholt.

## 1.2 Gesprächsarten

**Aufbau-Funkgespräch** (lang, nur für die erste Kontaktaufnahme)

```
Rufstelle:   Kommando Wels von Tank Wels — kommen.
Gegenstelle: Hier Kommando Wels — kommen.
Rufstelle:   Hier Tank Wels — Meldung: Brand im Wohntrakt unter Kontrolle — kommen.
Gegenstelle: Hier Kommando Wels — verstanden — ende.
```

**Eingespieltes Funkgespräch** (Standard der Feuerwehr, vorrangig verwenden):
Die Anrufantwort entfällt und die Nachricht kommt gleich mit dem Anruf.

```
Einsatzleitung von Lotse Nord — Meldung: Tank Hallstatt steht bei der Werkszufahrt in Bereitschaft — kommen.
Hier Einsatzleitung — verstanden — ende.
```

**Reihenruf**: Mehrere Stellen werden namentlich gerufen und melden sich in der
genannten Reihenfolge. Fehlt eine Stelle, wartet die nächste und die fehlende
schließt sich zuletzt an.

```
Pumpe Rohr, Last Rohr und Tank Rohr von Kommando Rohr — kommen.
Hier Pumpe Rohr — kommen.   /  Hier Last Rohr — kommen.  /  Hier Tank Rohr — kommen.
Hier Kommando Rohr — Befehl: … — kommen.
Hier Pumpe Rohr — verstanden — ende.  /  Hier Last Rohr — …  /  Hier Tank Rohr — …
```

Der **eingespielte Reihenruf** ist schneller: Die Stellen werden gerufen, die
Nachricht folgt sofort und jede Stelle bestätigt mit „verstanden — ende“.

**Sammelruf / Durchsage**: Der Ruf lautet „**Alle von** …, **Durchsage:** …“.
Mit „ende“ ist keine Antwort nötig. Mit „kommen“ antworten die Stellen in einer
bekannten Reihenfolge, zum Beispiel bei einer Übung mit vorher eingeteilten Funkstellen.

**Übermittlung**: Eine Stelle erreicht die Zielstelle nicht direkt (Funkschatten,
Direktbetrieb). Eine dritte Stelle gibt die Nachricht weiter und meldet am Ende
mit „Rückmeldung: Meldung an … durchgegeben“ zurück.

**Einzelruf (Direktruf)** ist eine abgeschottete Verbindung zwischen zwei
Geräten. Für die Skripte spielt er keine Rolle, weil der Datensatz offenen
Gruppenfunk abbildet.

## 1.3 Wichtige Textbausteine

| Baustein | Bedeutung |
|---|---|
| **HIER** | Bezeichnet die sendende Stelle („Hier Tank Leiben …“) |
| **KOMMEN** | Fordert die Gegenstelle zur Antwort auf |
| **ENDE** | Beendet das Gespräch. Empfohlen: Wer begonnen hat, beendet |
| **VERSTANDEN** | Empfangsbestätigung, meist mit „ende“ kombiniert |
| **WARTEN** | Sofortige Antwort ist nicht möglich. Das Gespräch ist damit beendet und wird später neu eröffnet |
| **WIEDERHOLEN, KOMMEN** | Fordert eine Wiederholung an |
| **ICH WIEDERHOLE** | Kündigt eine Wiederholung an, auch Ziffern nach einer gesprochenen Zahl |
| **ICH BERICHTIGE** | Korrigiert einen Fehler und setzt ab dem letzten richtigen Wort fort |
| **FALSCH VERSTANDEN, ICH WIEDERHOLE** | Die Gegenstelle hat falsch wiederholt, die Nachricht folgt nochmals |
| **FRAGE SCHREIBBEREIT** | Die Gegenstelle soll mitschreiben und antwortet mit „schreibbereit“ |
| **ACHTUNG SPRUCH** | Kündigt einen wörtlich mitzuschreibenden Funkspruch an. Am Schluss wird der Unterzeichner genannt. Die Empfangsstelle wiederholt ihn |
| **FRAGE STANDORT** | Die Gegenstelle soll ihren Standort nennen |
| **FRAGE HÖRBARKEIT** | Antwort „sehr gut“, „brauchbar“ oder „unbrauchbar“, z. B. beim Test der Atemschutz-Sprechgarnitur |
| **ICH BUCHSTABIERE** | Kündigt das Buchstabieren an |
| **ACHTUNG WICHTIGE MELDUNG** | Unterbricht bei Gefahr in Verzug ein laufendes Gespräch in einer Funkpause. Hat Vorrang |
| **MAYDAY – MAYDAY – MAYDAY** | Atemschutznotfall: „Hier Trupp …“, Standort, Lage, Restdruck, Bedarf, „MAYDAY — kommen“. Danach funken die anderen Trupps nur das Allernotwendigste |
| **ATEMSCHUTZNOTFALL BEENDET** | Hebt die MAYDAY-Funkbeschränkung wieder auf |

## 1.4 Buchstabieren und Zahlen

**Österreichische Buchstabiertafel**

| | | | | | |
|---|---|---|---|---|---|
| A Anton | B Berta | C Cäsar | D Dora | E Emil | F Friedrich |
| G Gustav | H Heinrich | I Ida | J Julius | K Konrad | L Ludwig |
| M Martha | N Nordpol | O Otto | P Paula | Q Quelle | R Richard |
| S Siegfried | T Theodor | U Ulrich | V Viktor | W Wilhelm | X Xaver |
| Y Ypsilon | Z Zürich | Ä Ärger | Ö Österreich | Ü Übel | Sch Schule |
| ß scharfes S | | | | | |

* Ein Wort wird zuerst normal gesprochen, danach folgt „ich buchstabiere: …“.
* Gleiche Buchstaben hintereinander werden mit **„nochmals“** getrennt:
  „Ida, nochmals Ida“.
* Zahlen werden zuerst normal gesprochen, bei Bedarf folgen danach mit
  „ich wiederhole“ die einzelnen Ziffern.
* Die Ziffer 2 wird **„zwo“** gesprochen. Gleiche Ziffern hintereinander trennt man mit „nochmals“.
* Vorwahlen gehen ziffernweise („Null, sieben, drei, zwo“). Tausender werden
  nicht zerlegt („vierzigtausend Liter“, nicht „vier, null, null …“).
* Beispiel: „UN-Nummer sechzehn vierzehn, ich wiederhole: eins, sechs, eins, vier.“

## 1.5 Funkrufnamen (Auszug)

**Feuerwehrfahrzeuge** heißen Funkrufname + Feuerwehrname: **Kommando** (KDOF),
**Tank** (TLF, SLF, RLF, ULF), **Pumpe** (KLF, LF, LFA, LFB), **Rüst** (KRF,
SRF), **Leiter** (DLK), **Schlauch** (SF), **MTF**, **Last**, **Atem** (ASF),
**Öl**, **Tauch**, **GSF**, **Kran**, **WLF**, **ELF**, **A-Boot**, **FRB**,
**Rettungsboot**, **Krad**.

**Funktionen**: Einsatzleiter, Einsatzleitung, Kommandant (Tank …), Atemschutz
(Tank …), Atemschutzsammelplatz, Maschinist, Melder, Lotse (… Kreuzung/Nord), Abschnitt
(Nord / Wasserförderung …), Landeplatz. Gegenüber anderen Organisationen sagt
der Einsatzleiter **„Einsatzleiter Feuerwehr + Ort“**.

**Leitstellen und andere Organisationen in NÖ**

| Wer | Rufname |
|---|---|
| Bezirks- / Abschnittsalarmzentrale | **Florian** + Bezirk (Florian Melk) |
| Landeswarnzentrale NÖ | Florian Niederösterreich |
| Bezirksfeuerwehrkommandant | Konrad + Bezirksnummer |
| Rotes Kreuz | **Äskulap** + Kennung/Ort (Äskulap Melk) |
| Rettungsleitstelle Notruf 144 | **Leo** |
| ASBÖ / Johanniter | ASB … / Akkon … |
| ÖAMTC-Flugrettung | **Christophorus** + Nummer (C2 = Krems) |
| Polizeifahrzeug | **Polizei** + Inspektion + Nummer (Polizei Pöchlarn 1) |
| Polizei-Bezirksleitstelle | Polizei + Bezirk + Berta |
| Wasserrettung | Wasserrettung + Ort + Nummer |
| Rettungshunde | Rettungshunde NÖ, ÖRHB NÖ, ÖHU + Ort |
| Behörde | Einsatzleiter / Einsatzleitung Gemeinde (BH, Magistrat, Land NÖ) + Ort |
| Gemeindefunktionen | Bauhofleiter / Wassermeister + Gemeinde |

**Sprechgruppen**, die im Text vorkommen dürfen: BOS-Bezirk (z. B. BOS ME),
**HS OST** für die Einweisung von Hubschraubern in NÖ, HS-Bezirk (z. B. HS ME1)
bei länger dauernden Einsätzen mit Luftfahrzeugen sowie VERA (Veranstaltungen).

---

# Teil 2 – So sind die vorhandenen Szenarien gebaut

## 2.1 Dateiformat (das Tool prüft es)

* Speicherort `Funk_Datensatz/scenarios/<id>.csv`. Der Dateiname ist die
  Szenario-ID und darf nur **a–z, 0–9, `_` und `-`** enthalten, also keine
  Umlaute und keine Leerzeichen. Schema: `<einsatzart>_<ort>.csv`, z. B.
  `kellerbrand_mayday_leiben`.
* Kodierung **UTF-8**, Trenner **Semikolon**, Zeilenende **CRLF**. Felder mit `;`
  oder `"` stehen in Anführungszeichen (`""` maskiert ein Anführungszeichen).
* Kopfzeile genau so: `nr;phase;funkverkehr;funkstelle;rolle;text;hinweis`

| Spalte | Konvention in den Szenarien |
|---|---|
| `nr` | Zweistellig ab `00`, lückenlos, eindeutig |
| `phase` | `Phase N — Titel` (Gedankenstrich „—“). Optional zuerst `Vorspann — Lagedurchsage`. Notfallphasen tragen `(Notfall)`, Sprechgruppen in Klammern: `Phase 4 — Hubschraubereinweisung (HS OST)` |
| `funkverkehr` | Meist **leer**, dann erkennt das Tool die Gespräche selbst (siehe 2.4). Alternativ in **jeder** Zeile befüllen (`FV01`, `FV02` …) |
| `funkstelle` | Das Rufzeichen, mit dem gesendet wird. Ziffern sind hier erlaubt (`Polizei Pöchlarn 1`) |
| `rolle` | Wer physisch spricht. Die Besetzung (`casts.csv`) vergibt Rollen an Sprecher. Meist gleich `funkstelle`, siehe 2.3 |
| `text` | Wortlaut = **Label**, siehe 2.5 |
| `hinweis` | Notiz für den Sprecher, wird angezeigt, aber nicht gesprochen |

Für jedes neue Szenario kommen pro Rolle Zeilen nach `Funk_Datensatz/casts.csv`
(`<id>;A;<Rolle>;`). Den Sprecher trägt man später ein.

## 2.2 Schauplatz und Teilnehmer

Alle Szenarien spielen im **Bezirk Melk (NÖ)** entlang der Donau: Leiben, Lehen,
Weitenegg, Weitental, Losau, Mampasberg, Ebersdorf, Klein-Pöchlarn, Pöchlarn,
Emmersdorf, Marbach, Persenbeug, Artstetten. Wiederkehrende Orte sind die
Bundesstraße drei (B3), die Donau (Stromkilometer), das Landesklinikum Melk und
das Universitätsklinikum Sankt Pölten.

**Wiederkehrende Funkstellen**

| Funkstelle | Organisation / Funktion | Häufigkeit |
|---|---|---|
| Florian Melk | Bezirksalarmzentrale (alarmiert, nimmt Lagemeldungen an) | in fast allen |
| Einsatzleitung Leiben / Lehen / Marbach | Einsatzleitung der örtlichen Feuerwehr | in allen |
| Einsatzleiter Feuerwehr Leiben | Einsatzleiter, wenn er mit Polizei oder Rettung spricht | Polizei-/Rettungs-Szenarien |
| Tank / Pumpe / Kommando / Leiter + Ort | Fahrzeuge (Leiben, Lehen, Klein-Pöchlarn, Emmersdorf, Artstetten, Marbach, Persenbeug, Melk) | in allen |
| Atemschutz Tank Leiben, Sicherheitstrupp Pumpe Leiben | Atemschutztrupps | Brandeinsätze |
| Atemschutzsammelplatz Leiben | Überwacht Trupps, Druck und Zeiten | Brandeinsätze |
| Abschnitt Nord / Abschnitt Wasserversorgung | Einsatzabschnitte | große Lagen |
| Lotse Leiben / Weitenegg, Landeplatz Weitenegg / Ebersdorf | Handfunkgeräte mit Funktion | Verkehr, Hubschrauber |
| A-Boot Pöchlarn, Zille Leiben | Wasserdienst | Hochwasser, Wasserrettung |
| Polizei Pöchlarn 1 | Polizei | Verkehr, Suche, Schadstoff |
| Äskulap Melk | Rotes Kreuz | Verletzte |
| Christophorus 2, Libelle Wien | Hubschrauber ÖAMTC / Innenministerium | Unfall, Waldbrand |
| Rettungshunde NÖ, Wasserrettung Melk 1, Schadstoff Amstetten, MTF Leiben | Spezialkräfte | Einzelszenarien |
| Einsatzleiter Gemeinde Leiben | Behörde | Hochwasser |

**Teilnehmer je Szenario (Rollen = Sprecher-Slots)**

| Szenario | Sprüche | Rollen |
|---|---|---|
| lkwbrand_gefahrgut_leiben | 33 | **2**: Florian Melk, Einsatzleiter Leiben (Referenzszenario für alle Programmfunktionen, siehe 2.7) |
| brand_kindergarten_leiben | 24 | 3: Florian Melk, Einsatzleiter Leiben, Atemschutz Tank Leiben |
| sperre_umleitung_b3 | 39 | 4: Einsatzleiter Leiben, Polizei Pöchlarn 1, Lotse Weitenegg, Lotse Leiben |
| stadelbrand_losau | 31 | 4: Florian Melk, Einsatzleiter Leiben, Pumpe Lehen, Tank Klein-Pöchlarn |
| brand_heizkraftwerk_leiben | 37 | 5: + Pumpe Leiben, Atemschutz Tank Leiben, Tank Lehen |
| kellerbrand_mayday_leiben | 31 | 5: + Atemschutz Tank Leiben, Atemschutzsammelplatz Leiben, Sicherheitstrupp Pumpe Leiben |
| wasserrettung_donau_weitenegg | 33 | 5: Einsatzleiter Leiben, Zille Leiben, A-Boot Pöchlarn, Wasserrettung Melk 1, Äskulap Melk |
| hochwasser_ebersdorf_lehen | 41 | 6 (inkl. Einsatzleiter Gemeinde Leiben, Zille Leiben) |
| personensuche_weitental | 39 | 6 (Polizei, MTF, Pumpe, Rettungshunde NÖ, Äskulap) |
| verkehrsunfall_b3_weitenegg | 39 | 6 (Polizei, Äskulap, Christophorus 2) |
| hochwasser_donau | 74 | 7 (Marbach/Persenbeug, A-Boot, Äskulap) |
| schadstoff_weitenegg | 44 | 7 (Lehen, Polizei, Äskulap, Schadstoff Amstetten) |
| waldbrand_mampasberg | 38 | 7 (Abschnitt Nord, Libelle Wien, Landeplatz Ebersdorf) |
| brand_schloss_leiben | 52 | 8 (Leiter Melk, Abschnitt Wasserversorgung, Atemschutzsammelplatz …) |

Größenordnung: **24–74 Sprüche**, meist 30–45. Pro Szenario **3–8 Rollen**,
11–21 Funkverkehre, etwa 500–1000 Wörter.

## 2.3 Rufzeichen und Rolle (`funkstelle` ≠ `rolle`)

Ein Mensch funkt im Lauf des Einsatzes unter **mehreren Rufzeichen**. Das Skript
bildet das ab: `funkstelle` wechselt, `rolle` bleibt gleich, damit dieselbe
Person spricht.

| funkstelle | rolle | Situation |
|---|---|---|
| Tank Leiben | Einsatzleiter Leiben | Einsatzleiter auf der Anfahrt im Fahrzeug |
| Einsatzleitung Leiben | Einsatzleiter Leiben | Nach dem Eintreffen (Standardfall, rund 150 Zeilen) |
| Einsatzleiter Feuerwehr Leiben | Einsatzleiter Leiben | Gegenüber Polizei, Rettung oder Behörde |
| Einsatzleitung Marbach / Persenbeug | Kommando Marbach / Persenbeug | Kommandofahrzeug wird Einsatzleitung |
| Landeplatz Weitenegg, Atemschutzsammelplatz Leiben | Pumpe Leiben | Ein Mann der Pumpe übernimmt eine Funktion |

## 2.4 Aufbau der Funkverkehre

* Ein **Funkverkehr** ist ein zusammenhängendes Gespräch vom Anruf bis „ende“.
  Er dient als Einheit für den Export (`--per-funkverkehr`) und für die
  Prüfung, ob ein Sprecher beide Seiten spricht.
* **Automatik bei leerer Spalte**: Ein neuer Funkverkehr beginnt nach jedem
  Spruch, der mit „ende“ schließt. Ausnahme: Beginnt der nächste Spruch mit
  „Hier …“, gehört er noch dazu. So bleiben Quittungen nach Reihen- und
  Sammelrufen beim Ruf. Daraus folgt:
  * Jedes Gespräch **muss** mit einem Spruch auf „— ende.“ schließen.
  * Ein neues Gespräch beginnt **nie** mit „Hier …“, sondern mit
    „EMPFÄNGER von SENDER …“, „Alle von …“, „Achtung wichtige Meldung …“ oder
    „MAYDAY …“.
  * „— warten.“ endet nicht auf „ende“. In der Automatik läuft das Gespräch
    deshalb bis zum nächsten „ende“ weiter. Soll „warten“ ein eigenes Gespräch
    abschließen, muss die Spalte `funkverkehr` befüllt werden.
* **Typische Muster in den Szenarien**
  * Eingespielt, zwei Sprüche: `X von Y — Meldung: … — kommen.` → `Hier X — verstanden[, Kurzwiederholung] — ende.`
  * Aufbau, nur bei Erstkontakt und Alarmierung: Anruf → `Hier … — kommen.` → Nachricht → Bestätigung.
  * Alarmierung durch Florian Melk, eingespielt mit Einsatzdaten:
    „Tank Leiben von Florian Melk — Einsatz B zwo, Kellerbrand …, Leiben, Am Schlossberg acht … — kommen.“
    Antwort: „Hier Tank Leiben — verstanden, … Ausgerückt mit eins zu acht — ende.“
  * Reihenruf: „Lotse Weitenegg und Lotse Leiben von Einsatzleitung Leiben — kommen.“,
    Antworten in der Reihenfolge des Anrufs, Befehl, dann jede Stelle „verstanden … — ende.“
  * Sammelruf/Durchsage, oft als Vorspann: „Alle Funkstellen von Florian Melk —
    Durchsage: … — ende.“ (Einzelspruch) oder mit Quittungen.
  * Spruch: „Frage schreibbereit? — kommen.“ → „schreibbereit — kommen.“ →
    „Achtung Spruch: … — kommen.“ → Wiederholung bzw. „verstanden — ende.“
  * Übermittlung (stadelbrand_losau, Phase „Übermittlung (Funkschatten)“):
    „… Meldung von Pumpe Lehen: …“ → weitergegeben → „Rückmeldung: Meldung an … durchgegeben — ende.“

**Phasenfolge.** Fast immer läuft ein Szenario so ab:

1. (Vorspann – Lagedurchsage)
2. Alarmierung & Ausrücken
3. Eintreffen & Lageerkundung
4. 1–2 Fachphasen (Atemschutz, Wasserversorgung, Suche, Sperre, Hubschrauber …)
5. **eine Notfallphase**: MAYDAY, „Achtung wichtige Meldung“, Winddrehung,
   Sickerstelle, Gasflaschen …
6. Brand aus / unter Kontrolle, Lagemeldung mit Uhrzeit an Florian Melk
7. Einsatzende / Einrücken

**Abdeckung der Verfahren** in den 13 Original-Szenarien, damit neue Szenarien
dieselbe Mischung treffen:

| Häufig (je Szenario mehrfach) | Regelmäßig | Selten |
|---|---|---|
| „Meldung“ (76), „Frage“ (35), „Befehl“ (32), „zwo“ (41), „ich wiederhole“ (17), „Lagemeldung“ (15) | „Frage schreibbereit“ (6), „Achtung wichtige Meldung“ (10), „ich buchstabiere“ (7), „Achtung Spruch“ (5), Durchsage (6) | MAYDAY, „Atemschutznotfall beendet“, „warten“, „wiederholen“, „ich berichtige“, „falsch verstanden“, „Frage Hörbarkeit“, „Frage Standort“, „nochmals“ |

Die seltenen Bausteine sollten in neuen Szenarien gezielt eingebaut werden,
damit das Modell genug Beispiele bekommt.

## 2.5 Stil des `text` (= Label)

* **Hochdeutsch, ausgeschrieben, genau so, wie gesprochen wird.** In `text`
  steht **keine einzige Ziffer**. Das gilt auch für Rufzeichen: in der Spalte
  `funkstelle` „Polizei Pöchlarn 1“, im `text` „Polizei Pöchlarn eins“.
* Zahlen: „Am Schlossberg acht“, „dreihundert bar“, „vierhundertfünfzig
  Meter“, „Stromkilometer zwotausendfünfunddreißig“. Uhrzeiten als „vierzehn
  Uhr fünf“ bzw. „neunzehn Uhr zwölf“. Bei der Ziffernwiederholung stehen
  Bindestriche: „Donaustraße vierzehn, ich wiederhole eins-vier“,
  „UN-Nummer eins-zwo-neun-vier“, „Christophorus zwo“, „B zwo“. Im Wort steht
  „zwei“ („zweiter Raum“), als Ziffer „zwo“.
* Formel: `EMPFÄNGER von SENDER — Inhalt — kommen.` bzw.
  `Hier SENDER — Inhalt — ende.` Vor kommen/ende/warten steht ein Gedankenstrich
  mit Leerzeichen („ — “), danach ein Punkt.
* Schlüsselwörter werden normal groß- und kleingeschrieben („Achtung Spruch:“,
  „Meldung:“, „Befehl:“, „Frage:“, „Lagemeldung:“). Ausnahme bisher:
  „MAYDAY, MAYDAY, MAYDAY“.
* Buchstabieren mit Halbgeviertstrich: „ich buchstabiere: Heinrich – Otto – …“,
  Doppelbuchstaben mit „nochmals Ludwig“.
* Länge: Median **15 Wörter** pro Spruch, Ziel höchstens **45 Wörter**, harte Grenze **50**
  (Atemzug und Sendezeit). Lange Inhalte teilt man auf mehrere Gesprächsschritte auf.
* Realistische Fachinhalte: Einsatzstichworte (B zwo, T eins …),
  Gefahrnummern und UN-Nummern, Druck und Zeiten beim Atemschutz, Zubringerleitungen
  in Metern, Spineboard, Crashbergung, Riegelstellung, Pendelverkehr.
* Personennamen kommen nur buchstabiert und fiktiv vor (Hubert, Pichler,
  Wieser, Hofbauer). Keine echten Personen oder Adressen mit Bezug zu realen Ereignissen.

## 2.6 Stil des `hinweis`

* Kurz. Das Verfahrenswort steht in Großbuchstaben, dahinter die Erklärung:
  „ACHTUNG SPRUCH = ein wörtlich mitzuschreibender Funkspruch folgt.“,
  „VERSTANDEN = Empfangsbestätigung. ENDE = Funkgespräch beendet.“
* Notfallzeilen beginnen mit **`NOTFALL`** (oder bestehen nur daraus).
* Regieanweisungen dürfen rein, z. B. „Eingespielter Funkverkehr, Einsatzdaten
  mit dem Anruf.“ oder „Absichtlich falsch verstanden“.
* Ein Hinweis steht nur, wo er hilft. Viele Zeilen haben keinen.

## 2.7 Referenzszenario `lkwbrand_gefahrgut_leiben` (zwei Parteien)

Das kleinste Szenario. Es deckt alle Funktionen des Programms ab und lässt sich
mit **zwei Sprechern** aufnehmen:

* **Zwei Rollen**: Florian Melk und Einsatzleiter Leiben. Der Einsatzleiter funkt
  nacheinander als Tank Leiben, Einsatzleitung Leiben und Einsatzleiter
  Feuerwehr Leiben (`funkstelle` ≠ `rolle`).
* **Alle Spalten** sind genutzt, `funkverkehr` ist **explizit befüllt** (FV01–FV09).
  So schließt „warten“ ein eigenes Gespräch ab.
* Sammelruf als Einzelspruch, Aufbau-Gespräch, eingespieltes Gespräch,
  Frage schreibbereit + Achtung Spruch + Wiederholung, Gefahrnummer und UN-Nummer
  mit „ich wiederhole“, „ich berichtige“, Buchstabieren mit „nochmals“,
  Frage, Frage Standort, warten, wiederholen, falsch verstanden, Achtung wichtige
  Meldung (Notfallphase), Frage Hörbarkeit, Lagemeldung mit Uhrzeit, Einrücken.
* Nicht enthalten, weil dafür mehr als zwei Parteien nötig sind: Reihenruf mit
  Quittungen, Übermittlung, MAYDAY. Beispiele dafür stehen in
  `brand_schloss_leiben`, `stadelbrand_losau` und `kellerbrand_mayday_leiben`.

## 2.8 Besetzung beim Schreiben mitdenken

* Das Tool warnt, wenn ein Sprecher **beide Seiten eines Funkverkehrs** spricht.
* Sind nur wenige Sprecher verfügbar, die Zahl der Rollen klein halten.
  Teilnehmer, die nie miteinander funken (z. B. zwei Trupps, die nur mit der
  Einsatzleitung reden), kann dieselbe Person sprechen.
* Reihen- und Sammelrufe mit Quittungen erzeugen Gespräche mit 3 und mehr
  Rollen. Sie sind realistisch, machen die Besetzung mit zwei Sprechern aber unmöglich.

---

# Checkliste für ein neues Szenario

1. Dateiname `<einsatzart>_<ort>.csv` (nur a–z, 0–9, `_`), UTF-8, `;`, CRLF,
   Kopfzeile wie in 2.1.
2. `nr` ab `00`, lückenlos. Phasen nach dem Schema in 2.4, genau eine Notfallphase.
3. Jede Zeile hat `funkstelle`, `rolle` und `text`. Die Rollen sind bewusst gewählt (2.3, 2.8).
4. Jedes Gespräch endet auf „— ende.“. Kein neues Gespräch beginnt mit „Hier“.
   Alternativ ist `funkverkehr` in jeder Zeile befüllt.
5. Im `text` gibt es keine Ziffern, die Ziffer 2 heißt „zwo“, Buchstabieren und
   Wiederholen folgen 1.4/2.5, kein Spruch hat mehr als 50 Wörter (Ziel 45).
6. Mindestens einige der seltenen Bausteine aus 2.4 sind enthalten.
7. Die Rollen sind in `casts.csv` als `<id>;A;<Rolle>;` eingetragen.
8. Das Prüfskript läuft fehlerfrei.

**Prüfskript** (im Projektordner ausführen):

```bash
python3 - <<'EOF'
import re
from funkdataset import config
from funkdataset.dataset.store import Dataset
ds = Dataset(config.DEFAULT_DATASET_DIR); ds.reload()
print("Ladefehler:", ds.errors or "keine")
for sid, sc in sorted(ds.scenarios.items()):
    probleme = []
    for l in sc.lines:
        if re.search(r"\d", l.text): probleme.append(f"{l.nr}: Ziffer im Text")
        if len(l.text.split()) > 50: probleme.append(f"{l.nr}: {len(l.text.split())} Wörter")
    if not re.search(r"\bende\W*$", sc.lines[-1].text, re.I): probleme.append("letzter Spruch endet nicht auf ende")
    print(f"{sid}: {len(sc.lines)} Sprüche, {len(sc.funkverkehre())} Funkverkehre, "
          f"{len(sc.roles())} Rollen", *probleme, sep="\n   " if probleme else "")
EOF
```

Ändert man den `text` eines Spruchs nach der Aufnahme, markiert das Tool die
vorhandenen Takes als „neu aufnehmen“. Texte sollten deshalb vor dem Aufnehmen
fertig sein.
