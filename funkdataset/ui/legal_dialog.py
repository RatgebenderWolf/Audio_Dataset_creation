"""Modaler Dialog mit dem rechtlichen Pflichthinweis (Anf. 2)."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QLabel,
    QVBoxLayout,
)

from .. import texts


class LegalDialog(QDialog):
    """Zeigt den Hinweistext; „Fortfahren" erst nach Bestätigung aktiv."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(texts.LEGAL_TITLE)
        self.setModal(True)
        self.setMinimumWidth(460)

        layout = QVBoxLayout(self)

        text = QLabel(texts.LEGAL_TEXT)
        text.setWordWrap(True)
        text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(text)

        self._checkbox = QCheckBox(texts.LEGAL_CHECKBOX)
        layout.addWidget(self._checkbox)

        buttons = QDialogButtonBox()
        self._ok = buttons.addButton(
            texts.LEGAL_ACCEPT, QDialogButtonBox.ButtonRole.AcceptRole
        )
        buttons.addButton(texts.LEGAL_QUIT, QDialogButtonBox.ButtonRole.RejectRole)
        self._ok.setEnabled(False)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self._checkbox.toggled.connect(self._ok.setEnabled)
