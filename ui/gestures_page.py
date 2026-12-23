from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QGridLayout, QHBoxLayout, QPushButton,
                             QScrollArea, QVBoxLayout, QWidget)

from core.bindings import DEFAULTS, NAMES, options
from ui.control_window import title
from ui.dashboard import card, label
from utils.constants import MODES


class PoseIcon(QWidget):
    """Finger positions are illustrations for the library, separate from camera data."""
    def __init__(self, pose):
        super().__init__()
        self.pose = pose
        self.setFixedSize(62, 58)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor("#818CF8"), 2.5, cap=Qt.PenCapStyle.RoundCap))
        p.translate(4, 1)
        if self.pose == "thumb_down":
            p.translate(54, 55)
            p.rotate(180)
        thumb = self.pose.startswith("thumb")
        p.drawRoundedRect(15, 27, 28, 23, 7, 7)
        raised = {"point": 1, "two": 2, "fist": 0, "thumb_up": 0, "thumb_down": 0}
        for i in range(4):
            x = 17 + 8 * i
            y = (9, 4, 7, 14)[i] if i < raised.get(self.pose, 4) else 24
            if (i == 0 and self.pose == "pinch") or (i == 1 and self.pose == "middle_pinch"):
                y = 19
            p.drawLine(x, 28, x, y)
        p.setPen(QPen(QColor("#22D3EE"), 3, cap=Qt.PenCapStyle.RoundCap))
        p.drawLine(15, 41, 6, 30)
        if thumb:
            p.drawLine(6, 30, 6, 10)
        if "pinch" in self.pose:
            p.drawLine(6, 30, 17 if self.pose == "pinch" else 25, 19)
        if self.pose in ("right", "left", "palms"):
            for k in ([1, -1] if self.pose == "palms" else [1 if self.pose == "right" else -1]):
                x = 28 + k * 23
                p.drawLine(28, 39, x, 39)
                p.drawLine(x, 39, x - k * 5, 34)
                p.drawLine(x, 39, x - k * 5, 44)


class GesturesPage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        self.mode = QComboBox()
        self.mode.addItems(MODES)
        self.mode.currentTextChanged.connect(self.populate)
        row.addWidget(self.mode)
        row.addStretch()
        reset = QPushButton("Reset this mode")
        reset.clicked.connect(self.reset)
        row.addWidget(reset)
        root.addLayout(row)
        description = label("Hold an open palm for one second to pause or resume in any mode. "
                            "Test runs the selected mode without sending input.")
        description.setWordWrap(True)
        root.addWidget(description)
        self.scroll = QScrollArea(widgetResizable=True)
        root.addWidget(self.scroll)

    def reset(self):
        mode = self.mode.currentText()
        self.window.preferences.bindings[mode] = DEFAULTS[mode].copy()
        self.window.persist("gestures")
        self.populate()

    def populate(self):
        mode = self.mode.currentText()
        body = QWidget()
        grid = QGridLayout(body)
        grid.setContentsMargins(0, 4, 8, 4)
        grid.setSpacing(14)
        grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        for i, (source, target) in enumerate(self.window.preferences.bindings[mode].items()):
            grid.addWidget(self.make_card(mode, source, target), i // 2, i % 2)
        self.scroll.setWidget(body)

    def make_card(self, mode, source, target):
        panel, container = card()
        row = QHBoxLayout()
        caption, icon = NAMES[source]
        row.addWidget(PoseIcon(icon))
        text = label(caption, "value")
        text.setWordWrap(True)
        row.addWidget(text, 1)
        enabled = QCheckBox("On")
        enabled.setChecked(target is not None)
        row.addWidget(enabled)
        container.addLayout(row)
        mapping = QComboBox()
        for choice in options(mode, source):
            mapping.addItem(title(choice), choice)
        mapping.setCurrentIndex(mapping.findData(target or source))
        mapping.setEnabled(enabled.isChecked())
        test = QPushButton("Test")
        test.setEnabled(enabled.isChecked())
        test.clicked.connect(lambda: self.window.start_test(mode, caption, mapping.currentText()))
        line = QHBoxLayout()
        line.addWidget(mapping, 1)
        line.addWidget(test)
        container.addLayout(line)

        def update():
            on = enabled.isChecked()
            test.setEnabled(on)
            mapping.setEnabled(on)
            self.window.preferences.bindings[mode][source] = mapping.currentData() if on else None
            self.window.persist("gestures")
        enabled.toggled.connect(update)
        mapping.currentIndexChanged.connect(update)
        return panel
