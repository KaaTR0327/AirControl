from PyQt6.QtCore import Qt, QTime
from PyQt6.QtWidgets import (QComboBox, QFrame, QHBoxLayout, QLabel, QListWidget,
                             QPushButton, QSlider, QVBoxLayout, QWidget)

from ui.camera_view import CameraView
from utils.constants import MODES


def label(text: str, name="muted") -> QLabel:
    return QLabel(text, objectName=name)


def card() -> tuple[QFrame, QVBoxLayout]:
    frame = QFrame(objectName="card")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(18, 16, 18, 16)
    layout.setSpacing(10)
    return frame, layout


class Dashboard(QWidget):
    def __init__(self, settings):
        super().__init__()
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(18)
        preview, column = card()
        header = QHBoxLayout()
        header.addWidget(label("Live preview", "section"))
        header.addStretch()
        self.fps = label("— FPS")
        header.addWidget(self.fps)
        column.addLayout(header)
        self.view = CameraView()
        self.preview_layout = column
        column.addWidget(self.view, 1)
        row = QHBoxLayout()
        self.start = QPushButton("Start camera", objectName="primary")
        self.enable = QPushButton("Enable control")
        self.pause = QPushButton("Pause")
        for button in (self.start, self.enable, self.pause):
            row.addWidget(button)
        self.enable.setEnabled(False)
        self.pause.setEnabled(False)
        column.addLayout(row)
        root.addWidget(preview, 1)
        side = QVBoxLayout()
        side.setSpacing(14)
        summary, details = card()
        summary.setFixedWidth(256)
        self.mode = QComboBox()
        self.mode.addItems(MODES)
        self.mode.setCurrentText(settings["mode"])
        details.addWidget(label("Control mode", "section"))
        details.addWidget(self.mode)
        details.addWidget(label("Current gesture"))
        self.gesture = label("Waiting for camera", "value")
        self.gesture.setWordWrap(True)
        details.addWidget(self.gesture)
        self.hands = label("No hands detected")
        details.addWidget(self.hands)
        self.speed = QSlider(Qt.Orientation.Horizontal)
        self.speed.setRange(50, 200)
        self.speed.setValue(round(settings["sensitivity"] * 100))
        speed_row = QHBoxLayout()
        speed_row.addWidget(label("Sensitivity"))
        speed_row.addStretch()
        self.amount = label(f"{self.speed.value() / 100:.2f}×", "accent")
        self.speed.valueChanged.connect(lambda n: self.amount.setText(f"{n / 100:.2f}×"))
        speed_row.addWidget(self.amount)
        details.addLayout(speed_row)
        details.addWidget(self.speed)
        side.addWidget(summary)
        activity, column = card()
        activity.setFixedWidth(256)
        column.addWidget(label("Recent activity", "section"))
        self.history = QListWidget()
        self.history.setMinimumHeight(50)
        column.addWidget(self.history)
        side.addWidget(activity, 1)
        root.addLayout(side)
        self.record("Control disabled")

    def record(self, event: str):
        self.history.insertItem(0, QTime.currentTime().toString("HH:mm:ss") + "   " + event)
        if self.history.count() > 50:
            self.history.takeItem(50)

    def update_frame(self, frame):
        self.view.display(frame)
        self.fps.setText(f"{frame.fps:.0f} FPS" if frame.fps else "— FPS")
        self.hands.setText("  ·  ".join(
            f"{hand.side} {hand.confidence:.0%}" if hand.confidence is not None else hand.side
            for hand in frame.hands) or "No hands detected")
