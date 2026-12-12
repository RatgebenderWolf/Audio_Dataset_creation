"""Zentrale Konstanten und Konfiguration.

Alle technischen Parameter sind hier gebündelt, damit sie leicht anpassbar
sind. Benutzerspezifische Werte (gewähltes Mikrofon, Kanal, Gain …) liegen
dagegen in :mod:`funkdataset.settings`.
"""

from __future__ import annotations

from pathlib import Path

# --- SDR / Empfang ---------------------------------------------------------
SAMPLE_RATE = 250_000          # RTL-SDR-Samplerate in Hz
CHANNEL_BANDWIDTH = 12_500     # PMR446-Kanalbandbreite in Hz
DECIMATION = 10                # 250 kHz / 10 = 25 kHz Kanal-IQ
IQ_SAMPLE_RATE = SAMPLE_RATE // DECIMATION
CHANNEL_FILTER_CUTOFF = 7_000  # Tiefpass-Grenzfrequenz vor Dezimation in Hz
CHANNEL_FILTER_TAPS = 151      # FIR-Ordnung des Kanalfilters
READ_SIZE = 32_768             # IQ-Samples pro Leseblock (~0,13 s bei 250 kHz)

DEVIATION_HZ = 2_500           # angenommener NFM-Hub -> Demod-Skalierung
DEEMPHASIS_ENABLED = False     # roh speichern: keine De-Emphasis
DEEMPHASIS_TAU = 750e-6

# Volle Rohdaten (250 kHz, unsigned 8 Bit I/Q wie vom RTL-SDR geliefert,
# ~1,8 GB pro Stunde). Erlaubt später jede andere Demodulation/Filterung.
SAVE_FULL_IQ = True
# Anteil an Vollaussteuerungs-Samples (0 bzw. 255), ab dem „SDR übersteuert“
# gemeldet wird.
SDR_OVERLOAD_FRACTION = 0.001

# --- Audio -----------------------------------------------------------------
AUDIO_RATE = 48_000            # Mikrofon und demoduliertes SDR-Audio
MIC_CHANNELS = 1
MIC_BLOCKSIZE = 1_024
MIC_SUBTYPE = "PCM_24"         # WAV-Format der Mikrofonspur
SDR_AUDIO_SUBTYPE = "PCM_24"   # WAV-Format der demodulierten SDR-Spur

# --- Aufnahme --------------------------------------------------------------
PREROLL_SECONDS = 0.5          # so viel Audio VOR dem Tastendruck wird mitgespeichert
POSTROLL_SECONDS = 0.4         # so lange läuft die Aufnahme nach „Stopp“ weiter
MAX_TAKE_SECONDS = 180         # Sicherheitsgrenze pro Take
LOW_DISK_WARN_MB = 2_000

# --- Squelch / Trägererkennung --------------------------------------------
SQUELCH_MIN_DB = -80.0
SQUELCH_MAX_DB = -5.0
SQUELCH_DEFAULT_DB = -40.0
SQUELCH_HYSTERESIS_DB = 3.0

# --- Pegelanzeigen ---------------------------------------------------------
METER_MIN_DB = -70.0
METER_MAX_DB = 0.0
UI_POLL_INTERVAL_MS = 80

# --- Qualitätsprüfung (QC) -------------------------------------------------
QC_FRAME_SECONDS = 0.010       # Rasterauflösung für VAD/Trägerhüllkurve
QC_MIC_CLIP_LEVEL = 0.999
QC_MIC_CLIP_FRACTION = 0.0005  # mehr geclippte Samples -> Warnung
QC_MIC_MIN_PEAK_DBFS = -30.0   # leiser -> „zu leise“
QC_VAD_ABOVE_FLOOR_DB = 12.0   # Sprache = so viel über dem Grundrauschen
QC_VAD_MIN_DBFS = -55.0        # und mindestens so laut
QC_VAD_HANGOVER_SECONDS = 0.25 # kurze Lücken (Wortpausen) überbrücken
QC_CUT_TOLERANCE_SECONDS = 0.08
QC_MAX_LAG_SECONDS = 1.5       # Suchbereich für den Versatz Mikro <-> SDR

# --- Export / Montage ------------------------------------------------------
EXPORT_RATE = 16_000
EXPORT_MARGIN_BEFORE = 0.20    # Rand vor Sprachbeginn im Segment (s)
EXPORT_MARGIN_AFTER = 0.25     # Rand nach Sprachende im Segment (s)
EXPORT_PAUSE_MIN = 0.5
EXPORT_PAUSE_MAX = 2.0
EXPORT_LEAD_SECONDS = 0.5      # Stille am Anfang/Ende der Montage
EXPORT_FADE_SECONDS = 0.005
EXPORT_SEED = 42

# --- Datensatz -------------------------------------------------------------
# Im Projektordner; Audios/Exporte sind per .gitignore ausgeschlossen,
# die Szenarien (scenarios/*.csv) werden mitversioniert.
PROJECT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DATASET_DIR = PROJECT_DIR / "Funk_Datensatz"
VARIANTS = ("std", "dial")     # Standarddeutsch, Dialekt
