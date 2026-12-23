"""Render the vector application mark into a Windows icon at build time."""
import os
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PyQt6.QtGui import QGuiApplication, QIcon

app = QGuiApplication([])
root = Path(__file__).resolve().parents[1]
icon = QIcon(str(root / "assets/icons/aircontrol.svg"))
if not icon.pixmap(256, 256).save(str(root / "assets/icons/aircontrol.ico"), "ICO"):
    raise SystemExit("Failed to render the application icon.")
