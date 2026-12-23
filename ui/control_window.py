"""Qt ownership of camera lifetime and the input authorization boundary."""
from time import monotonic

from PyQt6.QtCore import QEvent, Qt, QTimer
from PyQt6.QtWidgets import QApplication, QLabel, QMainWindow, QPushButton

from controllers.router import Router
from controllers.volume_controller import AudioUnavailable
from core.camera import Camera
from core.gesture_engine import GestureEngine
from core.gesture_recognizer import recognize
from core.state_manager import StateManager
from ui.dashboard import Dashboard
from utils.hotkeys import Hotkeys
from utils.logger import log


def title(value: str) -> str:
    return value.replace("_", " ").capitalize()


class ControlWindow(QMainWindow):
    def __init__(self, settings, router=None):
        super().__init__()
        self.setWindowTitle("AirControl")
        self.resize(1280, 800)
        self.setMinimumSize(1000, 650)
        self.settings = settings
        self.engine = GestureEngine(settings)
        self.manager = StateManager(self.engine, router or Router())
        self.worker = self.keys = None
        self.live = self.closing = False
        self.last_action = ""
        self.action_time = 0
        self.dashboard = d = Dashboard(settings)
        self.status = QLabel()
        self.control = QLabel()
        self.notice = QLabel(objectName="notice")
        self.notice.setWordWrap(True)
        self.notice.hide()
        self.emergency = QPushButton("Emergency stop   Ctrl+Alt+Q", objectName="danger")
        self.emergency.clicked.connect(self.emergency_stop)
        d.start.clicked.connect(self.toggle_camera)
        d.enable.clicked.connect(self.toggle_control)
        d.pause.clicked.connect(self.toggle_pause)
        d.speed.valueChanged.connect(self.sensitivity)
        d.mode.currentTextChanged.connect(self.choose_mode)
        self.timer = QTimer(self, interval=100)
        self.timer.timeout.connect(self.watchdog)
        self.timer.start()
        QApplication.instance().installEventFilter(self)
        self.sync()

    def register_keys(self):
        self.keys = Hotkeys(QApplication.instance(), self.emergency_stop, self.toggle_pause)
        if self.keys.failures:
            self.warn(", ".join(self.keys.failures) + " unavailable. Close conflicting apps and "
                      "restart AirControl. Escape and the stop button still work.")

    def eventFilter(self, obj, event):
        if (event.type() == QEvent.Type.KeyPress and event.key() == Qt.Key.Key_Escape
                and (self.manager.enabled or self.manager.testing)):
            self.emergency_stop()
            return True
        return super().eventFilter(obj, event)

    def warn(self, message):
        log.warning(message)
        self.notice.setText(message)
        self.notice.show()

    def sync(self):
        d, m = self.dashboard, self.manager
        streaming = self.worker is not None
        self.status.setText("●  Camera live" if self.live else
                            "◌  Connecting" if streaming else "○  Camera off")
        state = "Paused" if self.engine.paused else "Test mode" if m.testing else (
            "Control active" if m.enabled else "Control off")
        self.control.setText(state + "    ·    " + self.settings["mode"])
        self.control.setObjectName("active" if m.enabled and not self.engine.paused else "muted")
        self.control.style().unpolish(self.control)
        self.control.style().polish(self.control)
        d.start.setText("Stop camera" if streaming else "Start camera")
        d.enable.setText("Disable control" if m.enabled else "End test" if m.testing else "Enable control")
        d.enable.setEnabled(self.live)
        d.pause.setEnabled(m.enabled or m.testing)
        d.pause.setText("Resume" if self.engine.paused else "Pause")

    def sensitivity(self, value):
        self.settings["sensitivity"] = value / 100

    def choose_mode(self, mode):
        self.disarm()
        self.settings["mode"] = mode
        self.dashboard.record(mode + " mode")
        self.sync()

    def disarm(self):
        self.manager.stop()
        if hasattr(self, "drawing"):
            self.drawing.consume([])
        self.last_action = ""
        self.sync()

    def emergency_stop(self):
        self.disarm()
        self.dashboard.record("Emergency stop")
        self.warn("Control stopped. Select Enable control to activate again.")

    def toggle_control(self):
        if self.manager.enabled or self.manager.testing:
            self.disarm()
            self.notice.hide()
            self.dashboard.record("Control disabled")
        elif self.live and self.worker and not self.worker.stopped.is_set():
            if self.keys and "Ctrl+Alt+Q" in self.keys.failures:
                self.warn("Ctrl+Alt+Q is in use. Free the shortcut and restart to enable control.")
                return
            self.notice.hide()
            self.manager.activate()
            self.dashboard.record("Control enabled")
            self.sync()

    def toggle_pause(self):
        self.manager.toggle_pause()
        if self.manager.enabled or self.manager.testing:
            self.dashboard.record("Paused" if self.engine.paused else "Resumed")
        self.sync()

    def toggle_camera(self):
        if self.worker:
            self.stop_camera()
            return
        self.notice.hide()
        self.worker = Camera(self.settings)
        self.worker.available.connect(self.receive)
        self.worker.failed.connect(self.failure)
        self.worker.finished.connect(self.finished)
        self.deadline = monotonic() + 15
        self.dashboard.view.reset("Starting camera")
        self.sync()
        self.worker.start()

    def stop_camera(self):
        self.live = False
        self.disarm()
        if self.worker:
            self.worker.stop()
            self.dashboard.start.setEnabled(False)
            self.status.setText("Stopping camera")
        self.dashboard.view.reset()
        self.dashboard.fps.setText("— FPS")
        self.dashboard.hands.setText("No hands detected")
        self.dashboard.gesture.setText("Waiting for camera")

    def receive(self):
        if not self.worker or self.sender() != self.worker:
            return
        frame = self.worker.output.take()
        if frame is None or self.worker.stopped.is_set() or monotonic() - frame.time > 0.35:
            return
        self.deadline = frame.time + 0.65
        if not self.live:
            self.live = True
            self.sync()
        self.dashboard.update_frame(frame)
        try:
            self.process_frame(frame)
        except AudioUnavailable as error:
            self.disarm()
            self.warn(str(error))
        except Exception as error:
            self.disarm()
            self.warn(f"Control stopped ({type(error).__name__}). Move away from screen corners, "
                      "check the audio output and enable control again.")

    def process_frame(self, frame):
        hand = self.engine.select(frame.hands)
        events = self.manager.process(frame.hands, frame.time)
        name = self.engine.raw or (recognize(hand, self.settings["pinch"]).name if hand else "")
        self.dashboard.gesture.setText(title(name) if name else "No active hand")
        if self.settings["palm_size"] and hand:
            size = recognize(hand, self.settings["pinch"]).size
            if size < self.settings["palm_size"] * 0.55:
                self.dashboard.hands.setText("Move closer to the camera")
        if hasattr(self, "drawing"):
            self.drawing.consume(events if self.manager.enabled else [])
        for event in events:
            if self.last_action != event.name or event.name not in ("move", "scroll", "draw", "erase", "lift"):
                prefix = "Test · " if self.manager.testing else ""
                self.dashboard.record(prefix + title(event.name))
            self.last_action = event.name
            self.action_time = frame.time
            if event.name in ("pause", "resume"):
                self.sync()

    def watchdog(self):
        if self.worker and not self.worker.stopped.is_set() and monotonic() > self.deadline:
            self.failure("Camera timeout. Check permissions and reconnect the device.")

    def failure(self, message):
        self.stop_camera()
        self.warn(message)

    def finished(self):
        self.stop_camera()
        self.worker.deleteLater()
        self.worker = None
        self.dashboard.start.setEnabled(True)
        self.sync()
        if self.closing:
            self.close()

    def closeEvent(self, event):
        self.closing = True
        self.stop_camera()
        if self.worker:
            event.ignore()
            self.warn("Waiting for the camera driver to release the device…")
            return
        QApplication.instance().removeEventFilter(self)
        if self.keys:
            self.keys.close()
        event.accept()
