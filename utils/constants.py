from pathlib import Path
import os
import sys

ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
MODEL = ROOT / "models" / "hand_landmarker.task"
LOCAL = Path(os.getenv("LOCALAPPDATA") or Path.home()) / "AirControl"
MODES = ("Desktop", "Presentation", "Media", "Drawing")
RESOLUTIONS = ("640x480", "800x600", "1280x720", "1920x1080")
