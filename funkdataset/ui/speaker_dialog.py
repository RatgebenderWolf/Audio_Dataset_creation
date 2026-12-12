"""Dialog „Neuer Sprecher“: Name (nur lokal) + Metadaten für speakers.csv."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLabel, QLineEdit, QVBoxLayout,
)

from .. import texts

GENDERS = ["", "m", "w", "d"]
AGE_GROUPS = ["", "18-29", "30-39", "40-49", "50-59", "60-69", "70+"]


class SpeakerDialog(QDialog):
    def __init__(self, next_id: str, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(texts.SPEAKER_DIALOG_TITLE)
        lay = QVBoxLayout(self)

        form = QFormLayout()
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText(texts.SPEAKER_NAME_PLACEHOLDER)
        self.gender_box = QComboBox()
        self.gender_box.addItems(GENDERS)
        self.age_box = QComboBox()
        self.age_box.addItems(AGE_GROUPS)
        self.region_edit = QLineEdit()
        self.region_edit.setPlaceholderText(texts.SPEAKER_REGION_PLACEHOLDER)
        form.addRow(texts.SPEAKER_ID_LABEL, QLabel(next_id))
        form.addRow(texts.SPEAKER_NAME_LABEL, self.name_edit)
        form.addRow(texts.SPEAKER_GENDER_LABEL, self.gender_box)
        form.addRow(texts.SPEAKER_AGE_LABEL, self.age_box)
        form.addRow(texts.SPEAKER_REGION_LABEL, self.region_edit)
        lay.addLayout(form)

        note = QLabel(texts.SPEAKER_PRIVACY_NOTE)
        note.setWordWrap(True)
        note.setStyleSheet("color: #666;")
        lay.addWidget(note)

        self._buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self._buttons.accepted.connect(self.accept)
        self._buttons.rejected.connect(self.reject)
        lay.addWidget(self._buttons)

        ok = self._buttons.button(QDialogButtonBox.StandardButton.Ok)
        ok.setEnabled(False)
        self.name_edit.textChanged.connect(lambda t: ok.setEnabled(bool(t.strip())))

    def values(self) -> dict[str, str]:
        return {
            "name": self.name_edit.text().strip(),
            "geschlecht": self.gender_box.currentText(),
            "altersgruppe": self.age_box.currentText(),
            "dialektregion": self.region_edit.text().strip(),
        }
