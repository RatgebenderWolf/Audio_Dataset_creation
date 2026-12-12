"""Start der Aufnahme-Anwendung: Rechtshinweis, Datensatz, Geräte, Fenster."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication, QMessageBox

from . import __version__, channels, texts
from .capture.mic_capture import MicCapture, SoundDeviceInput
from .capture.sdr_capture import SdrCapture
from .dataset.store import Dataset
from .sdr.source import NoDeviceError, SdrError
from .settings import Settings
from .ui.legal_dialog import LegalDialog
from .ui.main_window import MainWindow


def run(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=texts.APP_TITLE)
    parser.add_argument("--mock", action="store_true",
                        help="Mikrofon und SDR simulieren (Test ohne Hardware).")
    parser.add_argument("--mock-sdr", action="store_true", help="Nur den SDR simulieren.")
    parser.add_argument("--mock-mic", action="store_true", help="Nur das Mikrofon simulieren.")
    parser.add_argument("--dataset", type=Path, help="Datensatz-Ordner (sonst zuletzt verwendet).")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)
    mock_sdr = args.mock or args.mock_sdr or os.environ.get("FUNKDATASET_MOCK") == "1"
    mock_mic = args.mock or args.mock_mic or os.environ.get("FUNKDATASET_MOCK") == "1"

    app = QApplication(sys.argv[:1])
    app.setApplicationName(texts.APP_TITLE)
    settings = Settings()

    if not settings.legal_accepted:
        dlg = LegalDialog()
        if dlg.exec() != LegalDialog.DialogCode.Accepted:
            return 0
        settings.legal_accepted = True

    root = args.dataset or Path(settings.get("dataset_dir"))
    dataset = Dataset(root.expanduser())
    try:
        dataset.ensure_layout()
    except OSError as exc:
        QMessageBox.critical(None, texts.ERR_TITLE, f"Datensatz-Ordner nicht nutzbar:\n{exc}")
        return 1
    settings.set("dataset_dir", str(dataset.root))

    world = None
    if mock_sdr or mock_mic:
        from .capture.mock import MockWorld
        world = MockWorld()

    # --- SDR -------------------------------------------------------------------
    if mock_sdr:
        from .capture.mock import MockSdrSource
        source = MockSdrSource(world)
    else:
        from .sdr.rtlsdr_source import RtlSdrSource
        source = RtlSdrSource()
    sdr = SdrCapture(source)
    try:
        sdr.open(
            channels.frequency_hz(int(settings.get("channel", 1))),
            bool(settings.get("gain_auto", False)),
            float(settings.get("gain_db", 20.0)),
            float(settings.get("squelch_db")),
        )
    except NoDeviceError:
        QMessageBox.critical(None, texts.ERR_TITLE, texts.ERR_NO_DEVICE)
        return 1
    except SdrError as exc:
        QMessageBox.critical(None, texts.ERR_TITLE, texts.ERR_DEVICE_OPEN.format(detail=exc))
        return 1

    # --- Mikrofon ----------------------------------------------------------------
    mic: MicCapture | None = None
    mic_error = None
    if mock_mic:
        from .capture.mock import MockMicInput
        mic = MicCapture(MockMicInput(world))
        mic.open()
        factory = None
    else:
        def factory(name: str | None) -> MicCapture:
            capture = MicCapture(SoundDeviceInput(name))
            capture.open()
            return capture
        try:
            mic = factory(settings.get("mic_device") or None)
        except Exception as exc:  # noqa: BLE001 – Gerät in der UI neu wählbar
            mic_error = texts.ERR_MIC.format(detail=exc)

    window = MainWindow(dataset, sdr, mic, factory, settings, mic_error)
    window.show()
    return app.exec()
