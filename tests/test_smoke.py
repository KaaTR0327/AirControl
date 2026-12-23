import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from core.hand_detector import HandDetector
from ui.main_window import MainWindow
from utils.constants import MODEL
import pytest


@pytest.mark.skipif(not MODEL.is_file(), reason="Run scripts/download_model.py first")
def test_video_task_on_empty_image():
    detector = HandDetector()
    try:
        blank = np.zeros((240, 320, 3), dtype=np.uint8)
        assert detector.detect(blank, 1.0, True) == []
        assert detector.detect(blank, 1.0, False) == []
        assert detector.last_ms == 1001
    finally:
        detector.close()


def test_window_opens_without_stream_or_control(tmp_path):
    from unittest.mock import Mock
    from utils.helpers import Preferences
    app = QApplication.instance() or QApplication([])
    window = MainWindow(Preferences(tmp_path), Mock())
    window.resize(1000, 650)
    window.show()
    app.processEvents()
    assert window.worker is None and not window.dashboard.enable.isEnabled()
    window.close()
    app.processEvents()
