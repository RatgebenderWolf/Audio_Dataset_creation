"""Hauptfenster: Teleprompter + Aufnahmesteuerung.

Bedienung komplett über die Tastatur möglich:

    Leertaste   Aufnahme starten / stoppen
    Enter, →, ↓ nächster Funkspruch
    ←, ↑        vorheriger Funkspruch
    M / F       Mikrofon- / Funkspur des gewählten Takes anhören
    Entf        gewählten Take verwerfen (bzw. wiederherstellen)

Alle Bedienelemente haben ``NoFocus``, damit die Tasten immer beim Fenster
ankommen (eine Combobox mit Fokus würde sonst z. B. die Leertaste schlucken).
"""

from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Callable

from PySide6.QtCore import QObject, Qt, QTimer, Signal, Slot
from PySide6.QtGui import (
    QColor, QDesktopServices, QFont, QIcon, QKeySequence, QPainter, QPixmap, QShortcut,
)
from PySide6.QtCore import QUrl
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFileDialog, QFormLayout, QFrame, QGroupBox,
    QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QMainWindow, QMessageBox,
    QProgressBar, QPushButton, QSizePolicy, QSlider, QSplitter, QVBoxLayout, QWidget,
)

from .. import __version__, channels, config, playback, texts
from ..capture.mic_capture import MicCapture, list_input_devices
from ..capture.sdr_capture import SdrCapture
from ..dataset.people import Cast, check_cast, next_speaker_id
from ..dataset.scenario import Line, Scenario
from ..dataset.store import ERROR, MISSING, OK, WARN, Dataset, Take, line_status
from ..session import RecordingSession, SessionError
from ..settings import Settings
from .speaker_dialog import SpeakerDialog

STATUS_COLORS = {OK: "#2e7d32", WARN: "#b26a00", ERROR: "#c62828", MISSING: "#757575"}
COVERAGE_COLORS = {"partial": "#f2c200", "full": "#2e7d32"}


def _dot_icon(color: str | None, size: int = 12) -> QIcon:
    """Runder Farbpunkt; ``None`` = durchsichtig (hält die Einrückung gleich)."""
    pix = QPixmap(size, size)
    pix.fill(Qt.GlobalColor.transparent)
    if color:
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QColor(color).darker(130))
        p.setBrush(QColor(color))
        p.drawEllipse(1, 1, size - 2, size - 2)
        p.end()
    return QIcon(pix)


def effective_status(take: Take | None, line: Line) -> tuple[str, list[str]]:
    """Status + Meldungen eines Takes inkl. Prüfung „Text seit Aufnahme geändert“."""
    if take is None:
        return MISSING, []
    status = take.qc_status
    msgs = list(take.meta.get("qc", {}).get("messages", []))
    if take.meta.get("text", line.text) != line.text:
        msgs.insert(0, texts.QC_TEXT_CHANGED)
        status = ERROR
    return status, msgs


class _Bridge(QObject):
    """Liefert Ergebnisse aus dem Worker-Thread in den UI-Thread."""

    take_done = Signal(object)
    take_failed = Signal(str)


class MainWindow(QMainWindow):
    def __init__(
        self,
        dataset: Dataset,
        sdr: SdrCapture,
        mic: MicCapture | None,
        mic_factory: Callable[[str | None], MicCapture] | None,
        settings: Settings,
        mic_error: str | None = None,
    ) -> None:
        super().__init__()
        self._ds = dataset
        self._sdr = sdr
        self._mic = mic
        self._mic_factory = mic_factory
        self._mic_opened_at = time.monotonic()
        self._mic_error = mic_error
        self._settings = settings
        self._session = RecordingSession(dataset, mic, sdr, int(settings.get("channel", 1)))  # type: ignore[arg-type]
        self._bridge = _Bridge()
        self._bridge.take_done.connect(self._on_take_done)
        self._bridge.take_failed.connect(self._on_take_failed)

        self._lines: list[Line] = []
        self._takes: dict[str, list[Take]] = {}
        self._current = -1
        self._finishing = False
        self._sdr_error_shown = False
        self._disk_warned = False
        self._loading = False
        self._finish_thread: threading.Thread | None = None
        self._valid_gains = sdr.valid_gains_db() or [0.0]

        self.setWindowTitle(texts.APP_TITLE_VERSION.format(title=texts.APP_TITLE, version=__version__))
        self.resize(1400, 820)
        self._build_ui()
        self._build_shortcuts()
        self._load_device_settings()
        self._reload_dataset(initial=True)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._poll)
        self._timer.start(config.UI_POLL_INTERVAL_MS)

    # =====================================================================
    # Aufbau
    # =====================================================================
    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)

        # --- Auswahlzeile ---------------------------------------------------
        top = QHBoxLayout()
        self._scenario_box = QComboBox()
        self._scenario_box.setToolTip(texts.TIP_SCENARIO_COVERAGE)
        self._speaker_box = QComboBox()
        self._new_speaker_btn = QPushButton(texts.BTN_NEW_SPEAKER)
        self._new_speaker_btn.clicked.connect(self._new_speaker)
        self._role_box = QComboBox()
        self._variant_box = QComboBox()
        for key in config.VARIANTS:
            self._variant_box.addItem(texts.VARIANT_NAMES[key], key)
        for label, box, stretch in (
            (texts.LABEL_SCENARIO, self._scenario_box, 3),
            (texts.LABEL_SPEAKER, self._speaker_box, 2),
            (None, self._new_speaker_btn, 0),
            (texts.LABEL_ROLE, self._role_box, 3),
            (texts.LABEL_VARIANT, self._variant_box, 1),
        ):
            if label:
                top.addWidget(QLabel(label))
            if isinstance(box, QComboBox):
                box.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
            top.addWidget(box, stretch)
        self._scenario_box.currentIndexChanged.connect(self._on_scenario_changed)
        self._speaker_box.currentIndexChanged.connect(self._on_speaker_changed)
        self._role_box.currentIndexChanged.connect(self._on_selection_changed)
        self._variant_box.currentIndexChanged.connect(self._on_selection_changed)

        self._progress = QProgressBar()
        self._progress.setMinimumWidth(220)
        top.addWidget(self._progress, 2)
        self._reload_btn = QPushButton(texts.BTN_RELOAD)
        self._reload_btn.clicked.connect(lambda: self._reload_dataset())
        top.addWidget(self._reload_btn)
        root.addLayout(top)

        self._cast_warning = QLabel()
        self._cast_warning.setWordWrap(True)
        self._cast_warning.setStyleSheet("color: #b26a00;")
        self._cast_warning.hide()
        root.addWidget(self._cast_warning)

        # --- Hauptbereich -------------------------------------------------------
        splitter = QSplitter(Qt.Orientation.Horizontal)
        root.addWidget(splitter, 1)

        self._line_list = QListWidget()
        self._line_list.setMinimumWidth(300)
        self._line_list.currentRowChanged.connect(self._on_row_changed)
        splitter.addWidget(self._line_list)

        splitter.addWidget(self._build_prompter())
        splitter.addWidget(self._build_devices())
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 6)
        splitter.setStretchFactor(2, 2)

        for w in self.findChildren(QWidget):
            if isinstance(w, (QComboBox, QPushButton, QSlider, QCheckBox, QListWidget)):
                w.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def _build_prompter(self) -> QWidget:
        box = QWidget()
        lay = QVBoxLayout(box)

        self._meta_label = QLabel()
        self._meta_label.setStyleSheet("color: #666;")
        lay.addWidget(self._meta_label)

        self._prev_label = QLabel()
        self._prev_label.setWordWrap(True)
        self._prev_label.setStyleSheet("color: #888; font-size: 13pt;")
        lay.addWidget(self._prev_label)

        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        lay.addWidget(line)

        self._role_label = QLabel()
        self._role_label.setStyleSheet("font-size: 16pt;")
        lay.addWidget(self._role_label)

        self._text_label = QLabel()
        self._text_label.setWordWrap(True)
        self._text_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        font = QFont()
        font.setPointSize(28)
        self._text_label.setFont(font)
        self._text_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._text_label.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        lay.addWidget(self._text_label, 1)

        self._hint_label = QLabel()
        self._hint_label.setWordWrap(True)
        self._hint_label.setStyleSheet("color: #666; font-style: italic;")
        lay.addWidget(self._hint_label)

        # Take-Zeile
        take_row = QHBoxLayout()
        take_row.addWidget(QLabel(texts.LABEL_TAKE))
        self._take_box = QComboBox()
        self._take_box.setMinimumWidth(260)
        self._take_box.currentIndexChanged.connect(self._on_take_selected)
        take_row.addWidget(self._take_box)
        take_row.addStretch(1)
        lay.addLayout(take_row)

        self._qc_label = QLabel()
        self._qc_label.setWordWrap(True)
        self._qc_label.setMinimumHeight(48)
        self._qc_label.setAlignment(Qt.AlignmentFlag.AlignTop)
        lay.addWidget(self._qc_label)

        # Aufnahme-Zeile
        rec_row = QHBoxLayout()
        self._prev_btn = QPushButton(texts.BTN_PREV)
        self._prev_btn.clicked.connect(lambda: self._step(-1))
        self._record_btn = QPushButton(texts.BTN_RECORD)
        self._record_btn.setMinimumHeight(64)
        self._record_btn.setStyleSheet("font-size: 18pt; font-weight: bold;")
        self._record_btn.clicked.connect(self._toggle_record)
        self._next_btn = QPushButton(texts.BTN_NEXT)
        self._next_btn.clicked.connect(lambda: self._step(1))
        rec_row.addWidget(self._prev_btn)
        rec_row.addWidget(self._record_btn, 1)
        rec_row.addWidget(self._next_btn)
        lay.addLayout(rec_row)

        self._rec_indicator = QLabel()
        self._rec_indicator.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._rec_indicator.setStyleSheet("font-size: 14pt; color: #c62828; font-weight: bold;")
        lay.addWidget(self._rec_indicator)

        # Wiedergabe / Verwerfen
        play_row = QHBoxLayout()
        self._play_mic_btn = QPushButton(texts.BTN_PLAY_MIC)
        self._play_mic_btn.clicked.connect(lambda: self._play("mic"))
        self._play_sdr_btn = QPushButton(texts.BTN_PLAY_SDR)
        self._play_sdr_btn.clicked.connect(lambda: self._play("sdr"))
        self._reject_btn = QPushButton(texts.BTN_REJECT)
        self._reject_btn.clicked.connect(self._toggle_reject)
        self._auto_advance = QCheckBox("Nach fehlerfreier Aufnahme automatisch weiter")
        self._auto_advance.setChecked(bool(self._settings.get("auto_advance", False)))
        play_row.addWidget(self._play_mic_btn)
        play_row.addWidget(self._play_sdr_btn)
        play_row.addWidget(self._reject_btn)
        play_row.addStretch(1)
        play_row.addWidget(self._auto_advance)
        lay.addLayout(play_row)
        return box

    def _build_devices(self) -> QWidget:
        box = QWidget()
        lay = QVBoxLayout(box)

        # Pegel
        meters = QGroupBox("Pegel")
        mform = QFormLayout(meters)
        self._mic_meter = self._make_meter()
        self._mic_clip = QLabel()
        row = QHBoxLayout()
        row.addWidget(self._mic_meter, 1)
        row.addWidget(self._mic_clip)
        mform.addRow(texts.LABEL_MIC, row)
        self._sdr_meter = self._make_meter()
        row = QHBoxLayout()
        row.addWidget(self._sdr_meter, 1)
        mform.addRow(texts.LABEL_SDR, row)
        ind = QHBoxLayout()
        self._carrier_label = QLabel(texts.IND_CARRIER_ON)
        self._overload_label = QLabel(texts.IND_OVERLOAD)
        ind.addWidget(self._carrier_label)
        ind.addWidget(self._overload_label)
        ind.addStretch(1)
        mform.addRow("", ind)
        self._device_error = QLabel()
        self._device_error.setWordWrap(True)
        self._device_error.setStyleSheet("color: #c62828; font-weight: bold;")
        mform.addRow(self._device_error)
        lay.addWidget(meters)

        # Geräte
        dev = QGroupBox(texts.LABEL_DEVICES)
        form = QFormLayout(dev)
        self._mic_box = QComboBox()
        self._mic_box.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self._mic_box.setMinimumContentsLength(18)
        form.addRow(texts.LABEL_MIC_DEVICE, self._mic_box)

        sdr_info = QLabel(self._sdr.device_info)
        sdr_info.setWordWrap(True)
        form.addRow("SDR:", sdr_info)

        self._channel_box = QComboBox()
        for ch in channels.CHANNELS:
            self._channel_box.addItem(f"Kanal {ch}  ({channels.frequency_mhz(ch):.5f} MHz)", ch)
        form.addRow(texts.LABEL_CHANNEL, self._channel_box)

        gain_row = QHBoxLayout()
        self._gain_slider = QSlider(Qt.Orientation.Horizontal)
        self._gain_slider.setRange(0, len(self._valid_gains) - 1)
        self._gain_value = QLabel()
        self._gain_value.setMinimumWidth(56)
        self._gain_auto = QCheckBox(texts.LABEL_GAIN_AUTO)
        gain_row.addWidget(self._gain_slider, 1)
        gain_row.addWidget(self._gain_value)
        gain_row.addWidget(self._gain_auto)
        form.addRow(texts.LABEL_GAIN, gain_row)

        sq_row = QHBoxLayout()
        self._squelch_slider = QSlider(Qt.Orientation.Horizontal)
        self._squelch_slider.setRange(int(config.SQUELCH_MIN_DB), int(config.SQUELCH_MAX_DB))
        self._squelch_value = QLabel()
        self._squelch_value.setMinimumWidth(56)
        sq_row.addWidget(self._squelch_slider, 1)
        sq_row.addWidget(self._squelch_value)
        form.addRow(texts.LABEL_SQUELCH, sq_row)
        lay.addWidget(dev)

        # Datensatz
        dsbox = QGroupBox("Datensatz")
        dlay = QVBoxLayout(dsbox)
        self._dataset_label = QLabel()
        self._dataset_label.setWordWrap(True)
        dlay.addWidget(self._dataset_label)
        brow = QHBoxLayout()
        open_btn = QPushButton("Im Dateimanager öffnen")
        open_btn.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._ds.root)))
        )
        choose_btn = QPushButton(texts.BTN_OPEN_DATASET)
        choose_btn.clicked.connect(self._choose_dataset)
        brow.addWidget(open_btn)
        brow.addWidget(choose_btn)
        dlay.addLayout(brow)
        lay.addWidget(dsbox)
        lay.addStretch(1)
        return box

    @staticmethod
    def _make_meter() -> QProgressBar:
        bar = QProgressBar()
        bar.setRange(int(config.METER_MIN_DB), int(config.METER_MAX_DB))
        bar.setTextVisible(True)
        return bar

    def _build_shortcuts(self) -> None:
        def sc(keys, slot):
            for key in keys:
                s = QShortcut(QKeySequence(key), self)
                s.setContext(Qt.ShortcutContext.WindowShortcut)
                s.activated.connect(slot)

        sc([Qt.Key.Key_Space], self._toggle_record)
        sc([Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Right, Qt.Key.Key_Down],
           lambda: self._step(1))
        sc([Qt.Key.Key_Left, Qt.Key.Key_Up], lambda: self._step(-1))
        sc([Qt.Key.Key_M], lambda: self._play("mic"))
        sc([Qt.Key.Key_F], lambda: self._play("sdr"))
        sc([Qt.Key.Key_Delete], self._toggle_reject)

    # =====================================================================
    # Geräte-Einstellungen
    # =====================================================================
    def _load_device_settings(self) -> None:
        s = self._settings
        # Mikrofon
        self._mic_box.blockSignals(True)
        if self._mic_factory is None:
            self._mic_box.addItem(self._mic.device_name if self._mic else "–", "")
            self._mic_box.setEnabled(False)
        else:
            self._mic_box.addItem("Systemstandard", "")
            try:
                for dev in list_input_devices():
                    self._mic_box.addItem(dev.name, dev.name)
            except Exception:  # noqa: BLE001
                pass
            idx = self._mic_box.findData(s.get("mic_device", ""))
            self._mic_box.setCurrentIndex(max(0, idx))
        self._mic_box.blockSignals(False)
        self._mic_box.currentIndexChanged.connect(self._on_mic_changed)

        # SDR
        idx = self._channel_box.findData(int(s.get("channel", 1)))
        self._channel_box.setCurrentIndex(max(0, idx))
        self._channel_box.currentIndexChanged.connect(self._on_channel_changed)

        gain_db = float(s.get("gain_db", 20.0))
        nearest = min(range(len(self._valid_gains)),
                      key=lambda i: abs(self._valid_gains[i] - gain_db))
        self._gain_slider.setValue(nearest)
        self._gain_value.setText(f"{self._valid_gains[nearest]:.1f} dB")
        self._gain_auto.setChecked(bool(s.get("gain_auto", False)))
        self._gain_slider.setEnabled(not self._gain_auto.isChecked())
        self._gain_slider.valueChanged.connect(self._on_gain_changed)
        self._gain_auto.toggled.connect(self._on_gain_changed)

        sq = int(round(float(s.get("squelch_db", config.SQUELCH_DEFAULT_DB))))
        self._squelch_slider.setValue(sq)
        self._squelch_value.setText(f"{sq} dB")
        self._squelch_slider.valueChanged.connect(self._on_squelch_changed)

    @Slot()
    def _on_mic_changed(self) -> None:
        if self._session.recording or self._finishing or self._mic_factory is None:
            return
        name = self._mic_box.currentData() or None
        if self._mic is not None:
            self._mic.close()
        self._mic = None
        try:
            self._mic = self._mic_factory(name)
            self._mic_error = None
        except Exception as exc:  # noqa: BLE001
            self._mic_error = texts.ERR_MIC.format(detail=exc)
        self._session.mic = self._mic  # type: ignore[assignment]
        self._mic_opened_at = time.monotonic()
        self._settings.set("mic_device", name or "")
        self._update_controls()

    @Slot()
    def _on_channel_changed(self) -> None:
        ch = int(self._channel_box.currentData())
        self._sdr.set_frequency(channels.frequency_hz(ch))
        self._session.channel = ch
        self._settings.set("channel", ch)

    @Slot()
    def _on_gain_changed(self) -> None:
        auto = self._gain_auto.isChecked()
        self._gain_slider.setEnabled(not auto)
        gain = self._valid_gains[self._gain_slider.value()]
        self._gain_value.setText("auto" if auto else f"{gain:.1f} dB")
        self._sdr.set_gain(auto, gain)
        self._settings.set("gain_auto", auto)
        self._settings.set("gain_db", gain)

    @Slot(int)
    def _on_squelch_changed(self, value: int) -> None:
        self._sdr.set_squelch(float(value))
        self._squelch_value.setText(f"{value} dB")
        self._settings.set("squelch_db", float(value))

    # =====================================================================
    # Datensatz / Auswahl
    # =====================================================================
    def _choose_dataset(self) -> None:
        if self._session.recording or self._finishing:
            return
        path = QFileDialog.getExistingDirectory(self, "Datensatz-Ordner wählen", str(self._ds.root))
        if not path:
            return
        self._ds = Dataset(Path(path))
        self._ds.ensure_layout()
        self._session.dataset = self._ds
        self._settings.set("dataset_dir", path)
        self._reload_dataset()

    def _reload_dataset(self, initial: bool = False) -> None:
        if self._session.recording or self._finishing:
            return
        self._ds.reload()
        self._dataset_label.setText(str(self._ds.root))
        if self._ds.errors:
            QMessageBox.warning(self, texts.WARN_TITLE, texts.WARN_DATA_ERRORS.format(
                details="\n".join(self._ds.errors)))

        self._loading = True
        want = self._scenario_box.currentData() or self._settings.get("scenario", "")
        self._scenario_box.clear()
        for sid in sorted(self._ds.scenarios):
            self._scenario_box.addItem("", sid)
        self._refresh_scenario_labels()
        idx = self._scenario_box.findData(want)
        self._scenario_box.setCurrentIndex(max(0, idx) if self._scenario_box.count() else -1)
        self._variant_box.setCurrentIndex(
            max(0, self._variant_box.findData(self._settings.get("variant", "std"))))
        self._loading = False
        self._fill_speakers(initial)

    def _refresh_scenario_labels(self) -> None:
        """Szenariotext + Farbpunkt: wie viele Rollen sind schon besetzt?"""
        for i in range(self._scenario_box.count()):
            sid = self._scenario_box.itemData(i)
            sc = self._ds.scenarios.get(sid)
            if sc is None:
                continue
            taken, total = self._ds.role_coverage(sid)
            text = texts.LABEL_SCENARIO_ITEM.format(sid=sid, lines=len(sc.lines),
                                                    words=sc.word_count)
            color = None
            if taken:
                text += texts.LABEL_SCENARIO_COVERAGE.format(taken=taken, total=total)
                color = COVERAGE_COLORS["full" if taken >= total else "partial"]
            self._scenario_box.setItemText(i, text)
            self._scenario_box.setItemIcon(i, _dot_icon(color))

    def _scenario(self) -> Scenario | None:
        return self._ds.scenarios.get(self._scenario_box.currentData() or "")

    def _speaker(self) -> str:
        return self._speaker_box.currentData() or ""

    def _role(self) -> str:
        return self._role_box.currentData() or ""

    def _cast(self) -> Cast | None:
        """Besetzung für Szenario + Rolle + Sprecher (automatisch gewählt).

        Existiert sie noch nicht, wird sie nur im Speicher angelegt; in
        casts.csv landet die Zuordnung erst beim ersten Aufnehmen.
        """
        sc, role, speaker = self._scenario(), self._role(), self._speaker()
        if sc is None or not role or not speaker:
            return None
        cid = self._ds.cast_for_role(sc.id, role, speaker)
        existing = self._ds.casts.get((sc.id, cid))
        cast = Cast(sc.id, cid, dict(existing.roles) if existing else {})
        cast.roles[role] = speaker
        return cast

    def _fill_speakers(self, initial: bool = False) -> None:
        self._loading = True
        want = self._speaker_box.currentData() or self._settings.get("speaker", "")
        self._speaker_box.clear()
        for spk, info in sorted(self._ds.speakers.items()):
            region = f" – {info.dialektregion}" if info.dialektregion else ""
            self._speaker_box.addItem(f"{self._ds.speaker_label(spk)}{region}", spk)
        idx = self._speaker_box.findData(want)
        if self._speaker_box.count():
            self._speaker_box.setCurrentIndex(max(0, idx))
        self._loading = False
        self._fill_roles(initial)

    def _fill_roles(self, initial: bool = False) -> None:
        self._loading = True
        sc, speaker = self._scenario(), self._speaker()
        want = self._role_box.currentData() or self._settings.get("role", "")
        self._role_box.clear()
        if sc is not None:
            for role in sc.roles():
                self._role_box.addItem(self._role_text(sc, role, speaker), role)
        idx = self._role_box.findData(want)
        if self._role_box.count():
            self._role_box.setCurrentIndex(max(0, idx))
        self._loading = False
        self._on_selection_changed(jump_to_missing=True)

    def _role_text(self, sc: Scenario, role: str, speaker: str) -> str:
        """„Florian Melk  (12 Sprüche)  ✓ deine Rolle  · auch: Anna (S02)“"""
        holders = {c.roles[role] for c in self._ds.casts_for(sc.id) if role in c.roles}
        text = texts.LABEL_ROLE_ITEM.format(role=role, n=len(sc.lines_for_roles({role})))
        if speaker in holders:
            text += texts.LABEL_ROLE_MINE
        others = sorted(h for h in holders if h != speaker)
        if others:
            text += texts.LABEL_ROLE_OTHERS.format(
                who=", ".join(self._ds.speaker_label(o) for o in others))
        return text

    def _refresh_role_labels(self) -> None:
        """Rollentexte („✓ deine Rolle“) aktualisieren, Auswahl bleibt."""
        sc, speaker = self._scenario(), self._speaker()
        if sc is None:
            return
        for i in range(self._role_box.count()):
            role = self._role_box.itemData(i)
            self._role_box.setItemText(i, self._role_text(sc, role, speaker))

    def _update_cast_warning(self) -> None:
        sc, cast, speaker = self._scenario(), self._cast(), self._speaker()
        problems = []
        if sc and cast:
            problems = [p for p in check_cast(sc, cast, self._ds.speakers)
                        if speaker in p and "beide Seiten" in p]
        self._cast_warning.setText(texts.WARN_CAST.format(details="  ·  ".join(problems)))
        self._cast_warning.setVisible(bool(problems))

    def _new_speaker(self) -> None:
        if self._session.recording or self._finishing:
            return
        dlg = SpeakerDialog(next_speaker_id(self._ds.speakers), self)
        if dlg.exec() != SpeakerDialog.DialogCode.Accepted:
            return
        try:
            sid = self._ds.add_speaker(**dlg.values())
        except (OSError, ValueError) as exc:
            QMessageBox.critical(self, texts.ERR_TITLE, texts.ERR_SPEAKER.format(detail=exc))
            return
        self._settings.set("speaker", sid)
        self._speaker_box.blockSignals(True)
        self._speaker_box.clear()
        self._speaker_box.blockSignals(False)
        self._fill_speakers()

    @Slot()
    def _on_scenario_changed(self) -> None:
        if not self._loading:
            self._fill_roles()

    @Slot()
    def _on_speaker_changed(self) -> None:
        if not self._loading:
            self._fill_roles()

    @Slot()
    def _on_selection_changed(self, *_args, jump_to_missing: bool = True) -> None:
        if self._loading:
            return
        if self._session.recording or self._finishing:
            return
        sc, speaker, role = self._scenario(), self._speaker(), self._role()
        variant = self._variant_box.currentData() or "std"
        self._settings.set("scenario", sc.id if sc else "")
        self._settings.set("speaker", speaker)
        self._settings.set("role", role)
        self._settings.set("variant", variant)
        self._update_cast_warning()

        self._lines = sc.lines_for_roles({role}) if (sc and speaker and role) else []
        self._refresh_takes()
        self._line_list.blockSignals(True)
        self._line_list.clear()
        for line in self._lines:
            self._line_list.addItem(QListWidgetItem())
        self._line_list.blockSignals(False)
        self._update_list_items()

        target = 0
        if jump_to_missing:
            for i, line in enumerate(self._lines):
                if self._status_of(line)[0] in (MISSING, ERROR):
                    target = i
                    break
        self._select(target if self._lines else -1)

    # =====================================================================
    # Zeilen / Takes
    # =====================================================================
    def _key(self) -> tuple[str, str, str] | None:
        sc = self._scenario()
        speaker = self._speaker_box.currentData()
        if sc is None or not speaker:
            return None
        return sc.id, speaker, self._variant_box.currentData() or "std"

    def _refresh_takes(self) -> None:
        key = self._key()
        self._takes = self._ds.list_takes(*key) if key else {}

    def _status_of(self, line: Line) -> tuple[str, list[str]]:
        takes = self._takes.get(line.nr, [])
        return effective_status(Dataset.active_take(takes), line)

    def _update_list_items(self) -> None:
        counts = {OK: 0, WARN: 0, ERROR: 0, MISSING: 0}
        for i, line in enumerate(self._lines):
            status, _ = self._status_of(line)
            counts[status] += 1
            item = self._line_list.item(i)
            short = line.text if len(line.text) <= 46 else line.text[:45] + "…"
            item.setText(f"{texts.STATUS_ICONS[status]}  {line.nr}  {line.funkstelle}\n      {short}")
            item.setForeground(Qt.GlobalColor.black if status != MISSING else Qt.GlobalColor.darkGray)
        total = len(self._lines)
        done = counts[OK] + counts[WARN]
        self._progress.setRange(0, max(1, total))
        self._progress.setValue(done)
        extra = []
        if counts[WARN]:
            extra.append(f"{counts[WARN]} ⚠")
        if counts[ERROR]:
            extra.append(f"{counts[ERROR]} ✗")
        fmt = texts.LABEL_PROGRESS.format(done=done, total=total)
        self._progress.setFormat(fmt + (f"  ({', '.join(extra)})" if extra else ""))

    def _select(self, row: int) -> None:
        self._current = row
        self._line_list.blockSignals(True)
        self._line_list.setCurrentRow(row)
        self._line_list.blockSignals(False)
        self._show_line()

    @Slot(int)
    def _on_row_changed(self, row: int) -> None:
        if self._session.recording or self._finishing:
            self._line_list.blockSignals(True)
            self._line_list.setCurrentRow(self._current)
            self._line_list.blockSignals(False)
            return
        self._current = row
        self._show_line()

    def _step(self, delta: int) -> None:
        if self._session.recording or self._finishing or not self._lines:
            return
        row = min(max(0, self._current + delta), len(self._lines) - 1)
        if row != self._current:
            self._select(row)

    def _current_line(self) -> Line | None:
        if 0 <= self._current < len(self._lines):
            return self._lines[self._current]
        return None

    def _show_line(self) -> None:
        line = self._current_line()
        sc = self._scenario()
        if line is None or sc is None:
            no_data = not self._ds.scenarios or not self._ds.speakers
            self._meta_label.setText("")
            self._prev_label.setText("")
            self._role_label.setText("")
            self._hint_label.setText("")
            self._text_label.setText(texts.LABEL_NO_DATA if no_data else texts.LABEL_NO_LINES)
            self._fill_take_box(None)
            self._update_controls()
            return

        pos = f"{self._current + 1}/{len(self._lines)}"
        parts = [f"Nr. {line.nr}", line.phase, line.funkverkehr, pos]
        self._meta_label.setText("  ·  ".join(p for p in parts if p))
        if line.index > 0:
            prev = sc.lines[line.index - 1]
            self._prev_label.setText(f"{texts.LABEL_PREVIOUS} [{prev.funkstelle}] „{prev.text}“")
        else:
            self._prev_label.setText("")
        self._role_label.setText(f"{texts.LABEL_YOU_SPEAK} <b>{line.funkstelle}</b>"
                                 f" — {texts.VARIANT_NAMES[self._variant_box.currentData()]}")
        self._text_label.setText(line.text)
        self._hint_label.setText(f"{texts.LABEL_HINT} {line.hinweis}" if line.hinweis else "")
        self._fill_take_box(line)
        self._update_controls()

    def _fill_take_box(self, line: Line | None) -> None:
        self._take_box.blockSignals(True)
        self._take_box.clear()
        takes = self._takes.get(line.nr, []) if line else []
        active = Dataset.active_take(takes)
        for take in reversed(takes):
            status, _ = effective_status(take, line)  # type: ignore[arg-type]
            when = take.meta.get("recorded_at", "")[11:19]
            dur = take.meta.get("mic", {}).get("duration_s", 0)
            tags = []
            if take is active:
                tags.append(texts.TAKE_ACTIVE)
            if take.rejected:
                tags.append(texts.TAKE_REJECTED)
            self._take_box.addItem(
                f"{take.label}  {texts.STATUS_ICONS[status]}  {when}  {dur:.1f} s"
                + (f"  ({', '.join(tags)})" if tags else ""),
                take.number,
            )
        if not takes:
            self._take_box.addItem(texts.TAKE_NONE, None)
        elif active is not None:
            self._take_box.setCurrentIndex(self._take_box.findData(active.number))
        self._take_box.blockSignals(False)
        self._on_take_selected()

    def _selected_take(self) -> Take | None:
        line = self._current_line()
        number = self._take_box.currentData()
        if line is None or number is None:
            return None
        for take in self._takes.get(line.nr, []):
            if take.number == number:
                return take
        return None

    @Slot()
    def _on_take_selected(self) -> None:
        take, line = self._selected_take(), self._current_line()
        if take is None or line is None:
            self._qc_label.setText("")
        else:
            status, msgs = effective_status(take, line)
            color = STATUS_COLORS[status]
            body = "<br>".join(f"• {m}" for m in msgs) if msgs else texts.QC_ALL_OK
            q = take.meta.get("qc", {})
            off = q.get("sdr_offset_s")
            info = (f"<span style='color:#888'>Mikro-Spitze {q.get('mic_peak_dbfs', '–')} dBFS"
                    + (f" · Versatz Funk {off * 1000:.0f} ms" if off is not None else "")
                    + "</span>")
            self._qc_label.setText(f"<span style='color:{color}'>{body}</span><br>{info}")
        self._reject_btn.setText(texts.BTN_RESTORE if take and take.rejected else texts.BTN_REJECT)
        self._update_controls()

    def _toggle_reject(self) -> None:
        if self._session.recording or self._finishing:
            return
        take = self._selected_take()
        if take is None:
            return
        take.set_rejected(not take.rejected)
        self._refresh_takes()
        self._update_list_items()
        number = take.number
        self._fill_take_box(self._current_line())
        self._take_box.setCurrentIndex(max(0, self._take_box.findData(number)))

    # =====================================================================
    # Aufnahme
    # =====================================================================
    def _can_record(self) -> bool:
        return (self._current_line() is not None and self._mic is not None
                and self._sdr.status().error is None)

    def _toggle_record(self) -> None:
        if self._finishing:
            return
        if self._session.recording:
            self._stop_record()
            return
        if not self._can_record():
            return
        playback.stop()
        sc, cast, line = self._scenario(), self._cast(), self._current_line()
        if cast is None:
            return
        speaker, role = self._speaker(), self._role()
        stored = self._ds.casts.get((sc.id, cast.id))
        if stored is None or stored.roles.get(role) != speaker:
            try:   # erste Aufnahme dieser Rolle: Zuordnung in casts.csv festhalten
                self._ds.assign_role(sc.id, cast.id, role, speaker)
            except (OSError, ValueError) as exc:
                QMessageBox.critical(self, texts.ERR_TITLE, texts.ERR_ASSIGN.format(detail=exc))
                return
            self._refresh_role_labels()
            self._refresh_scenario_labels()
        try:
            self._session.start(sc.id, line, speaker,
                                self._variant_box.currentData(), cast.id)
        except (SessionError, OSError) as exc:
            QMessageBox.critical(self, texts.ERR_TITLE, texts.ERR_RECORD.format(detail=exc))
            return
        self._update_controls()

    def _stop_record(self) -> None:
        self._finishing = True
        self._update_controls()

        def work():
            try:
                self._bridge.take_done.emit(self._session.stop())
            except Exception as exc:  # noqa: BLE001
                self._bridge.take_failed.emit(str(exc))

        self._finish_thread = threading.Thread(target=work, name="finish-take", daemon=True)
        self._finish_thread.start()

    @Slot(object)
    def _on_take_done(self, take: Take) -> None:
        self._finishing = False
        self._refresh_takes()
        self._update_list_items()
        self._fill_take_box(self._current_line())
        if not self._disk_warned and self._session.free_disk_mb() < config.LOW_DISK_WARN_MB:
            self._disk_warned = True
            QMessageBox.warning(self, texts.WARN_TITLE,
                                texts.WARN_LOW_DISK.format(mb=self._session.free_disk_mb()))
        line = self._current_line()
        if (self._auto_advance.isChecked() and line is not None
                and effective_status(take, line)[0] == OK):
            self._step(1)
        self._update_controls()

    @Slot(str)
    def _on_take_failed(self, message: str) -> None:
        self._finishing = False
        self._refresh_takes()
        self._update_list_items()
        self._show_line()
        QMessageBox.critical(self, texts.ERR_TITLE, texts.ERR_RECORD.format(detail=message))

    # =====================================================================
    # Wiedergabe
    # =====================================================================
    def _play(self, source: str) -> None:
        if self._session.recording or self._finishing:
            return
        if playback.is_playing():
            playback.stop()
            return
        take = self._selected_take()
        if take is None:
            return
        try:
            data, rate = playback.load_for_listening(take, source)
            playback.play(data, rate)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, texts.ERR_TITLE, texts.ERR_PLAYBACK.format(detail=exc))

    # =====================================================================
    # Zustand / Anzeige
    # =====================================================================
    def _update_controls(self) -> None:
        rec, fin = self._session.recording, self._finishing
        busy = rec or fin
        has_take = self._selected_take() is not None
        self._record_btn.setText(texts.BTN_STOP if rec else texts.BTN_RECORD)
        self._record_btn.setEnabled(not fin and (rec or self._can_record()))
        self._record_btn.setStyleSheet(
            "font-size: 18pt; font-weight: bold;"
            + (" background: #c62828; color: white;" if rec else "")
        )
        for w in (self._prev_btn, self._next_btn, self._scenario_box, self._role_box,
                  self._speaker_box, self._new_speaker_btn, self._variant_box, self._reload_btn, self._line_list,
                  self._take_box, self._mic_box, self._channel_box):
            w.setEnabled(not busy)
        for w in (self._play_mic_btn, self._play_sdr_btn, self._reject_btn):
            w.setEnabled(not busy and has_take)
        if fin:
            self._rec_indicator.setText(texts.IND_FINISHING)
        elif not rec:
            self._rec_indicator.setText("")

    @Slot()
    def _poll(self) -> None:
        # Pegel Mikrofon
        errors = []
        if self._mic is not None:
            ms = self._mic.status()
            self._set_meter(self._mic_meter, ms.peak_db)
            self._mic_clip.setText(texts.IND_CLIP if ms.clipping else "")
            self._mic_clip.setStyleSheet("color: white; background: #c62828; font-weight: bold;"
                                         if ms.clipping else "")
            if time.monotonic() - max(ms.last_block_t, self._mic_opened_at) > 1.5:
                errors.append(texts.ERR_MIC_SILENT)
        else:
            self._set_meter(self._mic_meter, -120.0)
            if self._mic_error:
                errors.append(self._mic_error)

        # Pegel SDR
        st = self._sdr.status()
        self._set_meter(self._sdr_meter, st.level_db)
        self._carrier_label.setStyleSheet(
            "color: white; background: #2e7d32; padding: 2px 6px; font-weight: bold;"
            if st.carrier else "color: #aaa; padding: 2px 6px;")
        self._overload_label.setStyleSheet(
            "color: white; background: #c62828; padding: 2px 6px; font-weight: bold;"
            if st.overload else "color: #aaa; padding: 2px 6px;")
        if st.error:
            errors.append(texts.ERR_DEVICE_LOST.format(detail=st.error))
            if not self._sdr_error_shown:
                self._sdr_error_shown = True
                if self._session.recording:
                    self._stop_record()
                QMessageBox.critical(self, texts.ERR_TITLE,
                                     texts.ERR_DEVICE_LOST.format(detail=st.error))
                self._update_controls()
        self._device_error.setText("\n".join(errors))

        # Aufnahme
        if self._session.recording:
            secs = self._session.elapsed()
            self._rec_indicator.setText(texts.IND_RECORDING.format(secs=max(0.0, secs)))
            if secs > config.MAX_TAKE_SECONDS:
                self._stop_record()

    @staticmethod
    def _set_meter(bar: QProgressBar, db: float) -> None:
        value = int(max(config.METER_MIN_DB, min(config.METER_MAX_DB, db)))
        bar.setValue(value)
        bar.setFormat(f"{db:.0f} dBFS" if db > -119 else "–")

    # =====================================================================
    # Beenden
    # =====================================================================
    def closeEvent(self, event) -> None:  # noqa: N802 (Qt-API)
        self._timer.stop()
        playback.stop()
        if self._finish_thread is not None:
            self._finish_thread.join(timeout=10.0)
        if self._session.recording:
            try:
                self._session.stop()
            except Exception:  # noqa: BLE001
                pass
        self._settings.set("auto_advance", self._auto_advance.isChecked())
        self._settings.save()
        if self._mic is not None:
            self._mic.close()
        self._sdr.close()
        super().closeEvent(event)
