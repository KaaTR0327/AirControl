from PyQt6.QtWidgets import QHBoxLayout, QPushButton, QWidget

from core.calibration import Calibration, CORNERS, STEPS
from ui.camera_view import CameraView
from ui.dashboard import card, label


class CalibrationPage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.view = CameraView()
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.view, 1)
        info, box = card()
        info.setFixedWidth(270)
        self.progress = label("", "accent")
        self.heading = label("", "section")
        self.detail = label("")
        self.feedback = label("", "value")
        for widget in (self.progress, self.heading, self.detail, self.feedback):
            widget.setWordWrap(True)
            box.addWidget(widget)
        box.addStretch()
        self.camera = QPushButton("Start camera")
        self.camera.clicked.connect(window.toggle_camera)
        self.next = QPushButton("Continue", objectName="primary")
        self.next.clicked.connect(self.advance)
        restart = QPushButton("Start over")
        restart.clicked.connect(self.restart)
        for button in (self.camera, self.next, restart):
            box.addWidget(button)
        row.addWidget(info)
        self.restart()

    def restart(self):
        self.wizard = Calibration(self.window.settings)
        self.refresh()

    def advance(self):
        w = self.wizard
        if w.step == 9:
            self.window.apply_settings(w.settings)
            self.window.navigate(0)
            self.window.dashboard.record("Calibration saved")
        else:
            w.advance()
            self.refresh()

    def refresh(self):
        w = self.wizard
        self.progress.setText(f"STEP {w.step + 1} OF {len(STEPS)}")
        heading, detail = STEPS[w.step]
        self.heading.setText(heading)
        self.detail.setText(detail)
        self.feedback.setText(w.message)
        self.next.setText("Save calibration" if w.step == 9 else "Continue")
        self.next.setEnabled(w.ready)
        self.view.target = CORNERS[w.step - 4] if 4 <= w.step < 8 else None
        self.view.cursor_point = w.pointer if w.step == 8 else None
        self.camera.setText("Stop camera" if self.window.worker else "Start camera")
        self.view.update()

    def update_frame(self, frame, pose):
        self.view.display(frame)
        self.wizard.feed(pose, frame.time)
        self.refresh()
