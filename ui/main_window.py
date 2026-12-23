from PyQt6.QtCore import QSize, QTimer
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (QButtonGroup, QGridLayout, QHBoxLayout, QPushButton,
                             QStackedWidget, QVBoxLayout, QWidget)

from core.gesture_recognizer import recognize
from ui.calibration_page import CalibrationPage
from ui.control_window import ControlWindow, title
from ui.dashboard import card, label
from ui.drawing import Drawing
from ui.gestures_page import GesturesPage
from ui.settings_page import SettingsPage
from ui.theme import icon, stylesheet
from utils.constants import MODES, ROOT
from utils.helpers import Preferences

PAGES = ("Dashboard", "Gesture Library", "Control Modes", "Calibration", "Settings", "About")
DESCRIPTIONS = (
    "Point to move the cursor. Pinch to click and hold to drag. Use two fingers to scroll or two palms to zoom.",
    "Point at the slide, swipe to navigate, give a thumbs up to start or hold a fist to exit.",
    "Close an open palm to play or pause. Swipe to seek, pinch to mute or use your thumb for volume.",
    "Sketch with your index finger, lift with two fingers and erase with a fist. Export your work to PNG.",
)


class MainWindow(ControlWindow):
    def __init__(self, preferences=None, router=None):
        self.preferences = prefs = preferences or Preferences()
        super().__init__(prefs.settings, router)
        self.engine.bindings = prefs.bindings
        self.setWindowIcon(QIcon(str(ROOT / "assets/icons/aircontrol.svg")))
        self.persist_timer = QTimer(self, singleShot=True, interval=350)
        self.persist_timer.timeout.connect(self.persist)
        host = QWidget(objectName="host")
        root = QHBoxLayout(host)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self.sidebar())
        body = QVBoxLayout()
        body.setContentsMargins(22, 22, 22, 22)
        body.setSpacing(18)
        top = QHBoxLayout()
        self.heading = label(PAGES[0], "heading")
        top.addWidget(self.heading)
        top.addStretch()
        self.status.setObjectName("muted")
        top.addWidget(self.status)
        top.addSpacing(12)
        top.addWidget(self.control)
        top.addSpacing(10)
        top.addWidget(self.emergency)
        body.addLayout(top)
        body.addWidget(self.notice)
        self.stack = QStackedWidget()
        body.addWidget(self.stack, 1)
        self.library = GesturesPage(self)
        self.calibration = CalibrationPage(self)
        self.settings_page = SettingsPage(self)
        self.drawing = Drawing(self.disarm)
        self.dashboard.preview_layout.insertWidget(1, self.drawing, 3)
        self.drawing.setVisible(self.settings["mode"] == "Drawing")
        for page in (self.dashboard, self.library, self.modes_page(), self.calibration,
                     self.settings_page, self.about_page()):
            self.stack.addWidget(page)
        root.addLayout(body, 1)
        self.setCentralWidget(host)
        self.apply_theme()
        if prefs.warnings:
            self.warn(" ".join(prefs.warnings))

    def sidebar(self):
        pane = QWidget(objectName="sidebar")
        pane.setFixedWidth(196)
        column = QVBoxLayout(pane)
        column.setContentsMargins(14, 24, 14, 22)
        column.setSpacing(6)
        brand = QHBoxLayout()
        brand.addSpacing(6)
        mark = label("")
        mark.setPixmap(self.windowIcon().pixmap(36, 36))
        brand.addWidget(mark)
        brand.addWidget(label("AirControl", "brand"))
        brand.addStretch()
        column.addLayout(brand)
        column.addSpacing(30)
        self.nav = QButtonGroup(self)
        for i, name in enumerate(PAGES):
            if i == 4:
                column.addSpacing(18)
            button = QPushButton("  " + name, objectName="nav", checkable=True)
            button.setIconSize(QSize(18, 18))
            self.nav.addButton(button, i)
            column.addWidget(button)
        self.nav.button(0).setChecked(True)
        self.nav.idClicked.connect(self.navigate)
        column.addStretch()
        guard = QHBoxLayout()
        shield = label("")
        shield.setPixmap(QIcon(str(ROOT / "assets/images/privacy.svg")).pixmap(18, 18))
        guard.addWidget(shield)
        guard.addWidget(label("On-device only"))
        guard.addStretch()
        column.addLayout(guard)
        return pane

    def modes_page(self):
        page = QWidget()
        grid = QGridLayout(page)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(16)
        for i, mode in enumerate(MODES):
            panel, box = card()
            box.addWidget(label(f"0{i + 1}", "accent"))
            box.addWidget(label(mode, "section"))
            info = label(DESCRIPTIONS[i])
            info.setWordWrap(True)
            box.addWidget(info)
            box.addStretch()
            select = QPushButton("Select " + mode)
            select.clicked.connect(lambda _, m=mode: self.select_mode(m))
            box.addWidget(select)
            grid.addWidget(panel, i // 2, i % 2)
        return page

    @staticmethod
    def about_page():
        panel, box = card()
        for heading, text in [
            ("AirControl 1.0", "Local hand tracking for Windows. Camera frames are processed in "
             "memory. The app never uploads or records them. Percentages indicate handedness confidence."),
            ("Getting started", "Choose your camera in Settings. Try a gesture in the library "
             "before enabling real input. Use Calibration to set your working area."),
            ("Stay in control", "Ctrl+Alt+Q stops input globally. Escape stops input while this "
             "window has focus. Ctrl+Alt+P or a still open palm toggles pause. "
             "Use Stop camera to end video capture."),
            ("Technology", "MediaPipe Hand Landmarker · OpenCV · NumPy · PyQt6 · PyAutoGUI · Pycaw")]:
            box.addWidget(label(heading, "section"))
            line = label(text)
            line.setWordWrap(True)
            box.addWidget(line)
            box.addSpacing(10)
        box.addStretch()
        return panel

    def navigate(self, index):
        if index != self.stack.currentIndex():
            self.disarm()
            self.notice.hide()
        if index == 1:
            self.library.mode.setCurrentText(self.settings["mode"])
            self.library.populate()
        if index == 3:
            self.calibration.restart()
        else:
            self.calibration.view.reset()
        if index == 4:
            self.settings_page.load(self.settings)
        self.heading.setText(PAGES[index])
        self.nav.button(index).setChecked(True)
        self.stack.setCurrentIndex(index)

    def start_test(self, mode, caption, target):
        self.select_mode(mode)
        self.manager.activate(testing=True)
        if not self.worker:
            self.toggle_camera()
        self.warn(f"Test only  ·  {caption} → {target}    |    Watch Recent activity. No input is sent.")
        self.sync()

    def choose_mode(self, mode):
        super().choose_mode(mode)
        self.notice.hide()
        self.drawing.setVisible(mode == "Drawing")
        self.persist()

    def select_mode(self, mode):
        self.dashboard.mode.setCurrentText(mode)
        self.navigate(0)

    def sensitivity(self, value):
        super().sensitivity(value)
        self.persist_timer.start()

    def persist(self, name="settings"):
        try:
            self.preferences.save(name)
        except (OSError, ValueError):
            self.warn("Could not save preferences. Check write access to Local AppData.")

    def apply_theme(self):
        theme = self.settings["theme"]
        self.setStyleSheet(stylesheet(theme))
        for i in range(len(PAGES)):
            self.nav.button(i).setIcon(icon(i, theme == "Light"))

    def apply_settings(self, values):
        self.disarm()
        restart = any(self.settings[k] != values[k] for k in
                      ("camera", "resolution", "mirror", "threshold", "landmarks"))
        if restart and self.worker:
            self.stop_camera()
            self.dashboard.record("Restart camera")
        self.settings.update(values)
        self.notice.hide()
        self.dashboard.speed.setValue(round(values["sensitivity"] * 100))
        self.apply_theme()
        self.persist()

    def process_frame(self, frame):
        if self.stack.currentIndex() == 3:
            hand = self.engine.select(frame.hands)
            pose = recognize(hand, self.settings["pinch"]) if hand else None
            self.calibration.update_frame(frame, pose)
            return
        super().process_frame(frame)
        if (self.manager.testing and self.last_action and frame.hands
                and frame.time - self.action_time < 0.55):
            self.dashboard.gesture.setText(f"{self.dashboard.gesture.text()} → {title(self.last_action)}")

    def sync(self):
        super().sync()
        if hasattr(self, "calibration"):
            self.calibration.refresh()

    def stop_camera(self):
        super().stop_camera()
        self.calibration.view.reset()
        self.calibration.wizard.feed(None, 0)
        self.calibration.refresh()

    def closeEvent(self, event):
        if self.persist_timer.isActive():
            self.persist_timer.stop()
            self.persist()
        super().closeEvent(event)
