from copy import deepcopy

from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QFormLayout, QHBoxLayout,
                             QPushButton, QScrollArea, QSpinBox, QVBoxLayout, QWidget)

from core.camera import cameras
from ui.dashboard import card, label
from utils.helpers import BASE, CHOICES, LIMITS, validate_settings

GROUPS = [
    ("Camera & recognition", [("camera", "Camera"), ("resolution", "Resolution"),
        ("dominant", "Dominant hand"), ("threshold", "Detection confidence"),
        ("pinch", "Pinch distance / palm"), ("mirror", "Mirror preview"),
        ("landmarks", "Show landmarks")]),
    ("Pointer & timing", [("sensitivity", "Sensitivity"), ("smoothing", "Smoothing"),
        ("dead_zone", "Dead zone"), ("acceleration", "Acceleration"),
        ("scroll_speed", "Scroll speed"), ("cooldown", "Click cooldown (s)"),
        ("debounce", "Confirmation (s)"), ("double_window", "Double pinch window (s)"),
        ("drag_hold", "Drag hold (s)")]),
    ("Interaction region", [("left", "Left"), ("top", "Top"), ("right", "Right"),
                             ("bottom", "Bottom")]),
    ("Appearance", [("theme", "Theme")])
]
AXES = ("left", "top", "right", "bottom")


class SettingsPage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea(widgetResizable=True)
        inner = QWidget()
        layout = QVBoxLayout(inner)
        layout.setContentsMargins(0, 0, 8, 0)
        self.fields = {}
        for heading, items in GROUPS:
            panel, box = card()
            box.addWidget(label(heading, "section"))
            form = QFormLayout()
            form.setVerticalSpacing(10)
            for key, text in items:
                field = self.field(key)
                self.fields[key] = field
                field.setMinimumWidth(210)
                form.addRow(text, field)
            if heading.startswith("Camera"):
                refresh = QPushButton("Refresh device list")
                refresh.clicked.connect(lambda: self.devices(self.fields["camera"].currentData() or 0))
                form.addRow("", refresh)
            box.addLayout(form)
            layout.addWidget(panel)
        scroll.setWidget(inner)
        root.addWidget(scroll)
        row = QHBoxLayout()
        default = QPushButton("Restore defaults")
        default.clicked.connect(lambda: self.load(deepcopy(BASE)))
        save = QPushButton("Save settings", objectName="primary")
        save.clicked.connect(self.save)
        row.addWidget(default)
        row.addStretch()
        row.addWidget(save)
        root.addLayout(row)

    @staticmethod
    def field(key):
        if key == "camera" or key in CHOICES:
            f = QComboBox()
            f.addItems(CHOICES.get(key, ()))
            return f
        if key in ("mirror", "landmarks"):
            return QCheckBox()
        if key == "scroll_speed":
            f = QSpinBox()
        else:
            f = QDoubleSpinBox()
            f.setDecimals(3)
            f.setSingleStep(.001 if key == "dead_zone" else .01)
        f.setRange(*LIMITS.get(key, (0, 1)))
        return f

    def devices(self, selected: int):
        combo = self.fields["camera"]
        combo.clear()
        try:
            names = cameras()
        except (ImportError, RuntimeError, OSError):
            names = []
        for i in range(min(64, max(4, len(names), selected + 1))):
            name = names[i] if i < len(names) else "Camera index"
            combo.addItem(f"{i}  ·  {name}", i)
        combo.setCurrentIndex(selected)

    def load(self, settings):
        self.devices(settings["camera"])
        self.pending_palm = settings["palm_size"]
        for key, f in self.fields.items():
            if key == "camera":
                continue
            if key in CHOICES:
                f.setCurrentText(settings[key])
            elif isinstance(f, QCheckBox):
                f.setChecked(settings[key])
            else:
                f.setValue(settings["region"][AXES.index(key)] if key in AXES else settings[key])

    def save(self):
        data = self.window.settings.copy()
        data["palm_size"] = self.pending_palm
        data["region"] = [self.fields[key].value() for key in AXES]
        for key, f in self.fields.items():
            if key in AXES:
                continue
            if key == "camera":
                data[key] = f.currentData()
            elif key in CHOICES:
                data[key] = f.currentText()
            elif isinstance(f, QCheckBox):
                data[key] = f.isChecked()
            else:
                data[key] = f.value()
        try:
            self.window.apply_settings(validate_settings(data))
        except ValueError as error:
            self.window.warn(str(error))
            return
        self.window.navigate(0)
