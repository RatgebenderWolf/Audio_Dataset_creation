"""Zentrale deutsche UI- und Meldungstexte."""

from __future__ import annotations

APP_TITLE = "Funk-Datensatz Recorder"

# --- Rechtlicher Hinweis ----------------------------------------------------
LEGAL_TITLE = "Rechtlicher Hinweis"
LEGAL_TEXT = (
    "Diese Software darf ausschließlich zur Aufzeichnung des eigenen "
    "Funkverkehrs verwendet werden. Das Mitschneiden fremder Gespräche ist "
    "in den meisten Ländern (u. a. Österreich/Deutschland: Fernmeldegeheimnis) "
    "nicht erlaubt.\n\n"
    "Für die Aufnahme von Sprechern ist deren Einverständnis einzuholen; "
    "Sprecher werden im Datensatz nur pseudonymisiert (S01, S02 …) geführt."
)
LEGAL_CHECKBOX = "Verstanden – ich zeichne nur eigenen Funkverkehr mit Einverständnis der Sprecher auf."
LEGAL_ACCEPT = "Fortfahren"
LEGAL_QUIT = "Beenden"

# --- Hauptfenster -------------------------------------------------------------
LABEL_SCENARIO = "Szenario:"
LABEL_CAST = "Besetzung:"
LABEL_SPEAKER = "Sprecher:"
LABEL_VARIANT = "Variante:"
VARIANT_NAMES = {"std": "Standarddeutsch", "dial": "Dialekt"}
LABEL_YOU_SPEAK = "Du sprichst als"
LABEL_PREVIOUS = "Davor:"
LABEL_HINT = "Hinweis:"
LABEL_TAKE = "Take:"
LABEL_PROGRESS = "{done} / {total} aufgenommen"
LABEL_MIC = "Mikrofon"
LABEL_SDR = "SDR"
LABEL_DEVICES = "Geräte"
LABEL_MIC_DEVICE = "Mikrofon:"
LABEL_CHANNEL = "Kanal:"
LABEL_GAIN = "Gain:"
LABEL_GAIN_AUTO = "Auto"
LABEL_SQUELCH = "Trägerschwelle:"
LABEL_DATASET = "Datensatz:"
LABEL_NO_LINES = "Für diesen Sprecher sind in dieser Besetzung keine Funksprüche eingetragen."
LABEL_NO_DATA = (
    "Noch keine Szenarien/Sprecher/Besetzungen vorhanden.\n\n"
    "Bitte im Datensatz-Ordner ausfüllen:\n"
    "  scenarios/<szenario>.csv\n  speakers.csv\n  casts.csv\n\n"
    "und danach „Neu laden“ drücken."
)

IND_CARRIER_ON = "Träger"
IND_OVERLOAD = "ÜBERSTEUERT"
IND_CLIP = "CLIP"
IND_RECORDING = "● AUFNAHME {secs:4.1f} s"
IND_FINISHING = "Speichere …"

BTN_RECORD = "● Aufnehmen  [Leertaste]"
BTN_STOP = "■ Stopp  [Leertaste]"
BTN_PREV = "◀ Zurück"
BTN_NEXT = "Weiter ▶  [Enter]"
BTN_PLAY_MIC = "▷ Mikro  [M]"
BTN_PLAY_SDR = "▷ Funk  [F]"
BTN_STOP_PLAY = "■ Wiedergabe stoppen"
BTN_REJECT = "Take verwerfen  [Entf]"
BTN_RESTORE = "Take wiederherstellen"
BTN_RELOAD = "Neu laden"
BTN_OPEN_DATASET = "Ordner …"

STATUS_ICONS = {"missing": "○", "ok": "✔", "warn": "⚠", "error": "✗"}
TAKE_REJECTED = "verworfen"
TAKE_ACTIVE = "aktiv"
TAKE_NONE = "noch keine Aufnahme"
QC_ALL_OK = "Alles in Ordnung."

# --- QC-Meldungen -------------------------------------------------------------
QC_MIC_CLIPPING = "Mikrofon übersteuert – Abstand vergrößern oder Eingangspegel senken."
QC_MIC_QUIET = "Mikrofon sehr leise – näher sprechen oder Eingangspegel erhöhen."
QC_NO_SPEECH = "Im Mikrofon wurde keine Sprache erkannt."
QC_NO_CARRIER = "Kein Funksignal empfangen – Sendetaste gedrückt? Kanal richtig?"
QC_SDR_OVERLOAD = "SDR übersteuert – Gain senken oder Abstand zum Funkgerät vergrößern."
QC_OFFSET_UNSURE = "Versatz Mikro/Funk unsicher bestimmt – bitte anhören."
QC_SPEECH_AT_START = "Sprache beginnt direkt am Aufnahmeanfang – evtl. zu früh gesprochen."
QC_SPEECH_AT_END = "Sprache läuft bis ans Aufnahmeende – evtl. zu früh gestoppt."
QC_PTT_LATE = "Satzanfang im Funk abgeschnitten – Sendetaste zu spät gedrückt."
QC_PTT_EARLY = "Satzende im Funk abgeschnitten – Sendetaste zu früh losgelassen."
QC_TEXT_CHANGED = "Text im Skript wurde nach der Aufnahme geändert – neu aufnehmen."

# --- Fehlermeldungen ------------------------------------------------------------
ERR_TITLE = "Fehler"
WARN_TITLE = "Warnung"
ERR_NO_DEVICE = (
    "Es wurde kein RTL-SDR-Gerät gefunden.\n\n"
    "Bitte das Gerät anschließen und die Anwendung neu starten.\n"
    "(Zum Testen ohne Hardware: ./run.sh --mock)"
)
ERR_DEVICE_OPEN = (
    "Der RTL-SDR konnte nicht geöffnet werden:\n{detail}\n\n"
    "Ist das Gerät bereits von einem anderen Programm belegt?"
)
ERR_DEVICE_LOST = "Verbindung zum RTL-SDR unterbrochen:\n{detail}\n\nBitte Gerät prüfen und die Anwendung neu starten."
ERR_MIC = "Mikrofon-Fehler:\n{detail}"
ERR_MIC_SILENT = "Das Mikrofon liefert keine Daten mehr (abgesteckt?)."
ERR_RECORD = "Die Aufnahme konnte nicht gespeichert werden:\n{detail}"
ERR_PLAYBACK = "Wiedergabe nicht möglich:\n{detail}"
WARN_LOW_DISK = "Wenig freier Speicherplatz ({mb:.0f} MB frei)."
WARN_DATA_ERRORS = "Beim Laden der Tabellen gab es Probleme:\n\n{details}"
WARN_CAST = "Hinweise zur Besetzung: {details}"
