from dataclasses import replace
from unittest.mock import Mock

import numpy as np
from PyQt6.QtCore import QEvent, Qt
from PyQt6.QtGui import QKeyEvent
from PyQt6.QtWidgets import QApplication
import pytest

from core.camera import Camera, Frame
from core.gesture_engine import GestureEngine
from core.gesture_recognizer import recognize
from core.state_manager import State
from ui.main_window import MainWindow
from utils.helpers import Preferences


@pytest.fixture
def window(tmp_path):
    app = QApplication.instance() or QApplication([])
    w = MainWindow(Preferences(tmp_path), Mock())
    w.show()
    app.processEvents()
    yield w
    w.worker = None
    w.close()
    app.processEvents()


def feed(window, hand, poses):
    image = np.zeros((24, 32, 3), np.uint8)
    for i, pose in enumerate(poses):
        window.process_frame(Frame(image, [hand(pose)], i / 10, 10))


def test_escape_and_button_stop_and_disarm(window, hand):
    for shortcut in ("escape", "button"):
        window.manager.activate()
        feed(window, hand, ["pinch"] * 6)
        assert window.engine.state == State.DRAGGING
        window.manager.router.reset_mock()
        if shortcut == "escape":
            key = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Escape, Qt.KeyboardModifier.NoModifier)
            QApplication.sendEvent(window, key)
        else:
            window.emergency.click()
        assert not window.manager.enabled and window.engine.state == State.IDLE
        window.manager.router.release.assert_called_once()
        feed(window, hand, ["point"] * 6)
        window.manager.router.dispatch.assert_not_called()


def test_test_mode_and_navigation(window, hand):
    window.live = True
    window.worker = Mock()
    window.start_test("Desktop", "Index finger", "Move")
    feed(window, hand, ["point"] * 3)
    assert window.manager.testing and not window.manager.enabled
    window.manager.router.dispatch.assert_not_called()
    window.navigate(3)
    assert not window.manager.testing and not window.manager.enabled
    window.manager.activate()
    window.select_mode("Media")
    assert not window.manager.enabled


def test_camera_failure_during_drag(window, hand):
    window.live = True
    window.worker = Mock()
    window.manager.activate()
    feed(window, hand, ["pinch"] * 6)
    window.manager.router.reset_mock()
    window.failure("Camera disconnected")
    window.manager.router.release.assert_called_once()
    window.worker.stop.assert_called_once()
    assert not window.manager.enabled and not window.live
    assert not window.dashboard.enable.isEnabled()


def test_shortcut_registration_failure_blocks_real_input(window):
    window.live = True
    window.worker = Mock()
    window.worker.stopped.is_set.return_value = False
    window.keys = Mock(failures=["Ctrl+Alt+Q"])
    window.toggle_control()
    assert not window.manager.enabled and "in use" in window.notice.text()


def test_capture_disconnect_releases_device(monkeypatch, settings):
    device = Mock()
    device.isOpened.return_value = True
    device.read.return_value = (False, None)
    monkeypatch.setattr("core.camera.cv2.VideoCapture", lambda *args: device)
    worker = Camera(settings)
    failures = []
    worker.failed.connect(failures.append)
    worker.capture()
    assert failures and worker.stopped.is_set()
    device.release.assert_called_once()


def test_hysteresis_and_scale(hand):
    sample = hand("pinch")
    points = list(sample.points)
    points[4] = (points[8][0] - .084, points[8][1])
    near = replace(sample, points=tuple(points))
    assert recognize(near).name != "pinch"
    assert recognize(near, previous="pinch").name == "pinch"
    small = replace(near, points=tuple((x * .4, y * .4) for x, y in near.points))
    assert recognize(small).pinch == pytest.approx(recognize(near).pinch)


def test_tracking_gap_and_dominant_hand(settings, hand):
    settings["dominant"] = "Left"
    engine = GestureEngine(settings)
    assert engine.update([hand("point", "Right")], 0) == []
    assert engine.state == State.HAND_LOST
    for i in range(1, 8):
        engine.update([hand("pinch", "Left")], i / 10)
    assert engine.state == State.DRAGGING
    assert engine.update([hand("pinch", "Left")], 1.3)[0].name == "drop"


def test_settings_save_with_mock_devices(window, monkeypatch):
    monkeypatch.setattr("ui.settings_page.cameras", lambda: ["A", "B"])
    window.navigate(4)
    page = window.settings_page
    page.fields["camera"].setCurrentIndex(1)
    page.fields["theme"].setCurrentText("Light")
    page.save()
    saved = Preferences(window.preferences.folder)
    assert saved.settings["camera"] == 1 and saved.settings["theme"] == "Light"
    assert window.stack.currentIndex() == 0
