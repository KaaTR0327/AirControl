from PyQt6.QtCore import QPoint, QRect, Qt
from PyQt6.QtGui import QColor, QImage, QPainter, QPen
from PyQt6.QtWidgets import (QColorDialog, QFileDialog, QHBoxLayout, QLabel, QMessageBox,
                             QPushButton, QSpinBox, QVBoxLayout, QWidget)


class Canvas(QWidget):
    def __init__(self):
        super().__init__()
        self.image = QImage(1280, 720, QImage.Format.Format_RGB32)
        self.image.fill(Qt.GlobalColor.white)
        self.undo_stack = []
        self.redo_stack = []
        self.last = self.tool = None
        self.color = QColor("#4F46E5")
        self.width_px = 7
        self.setMinimumSize(280, 160)

    def snapshot(self):
        self.undo_stack.append(self.image.copy())
        del self.undo_stack[:-20]
        self.redo_stack.clear()

    def history(self, undo: bool):
        self.last = None
        source, target = self.undo_stack, self.redo_stack
        if not undo:
            source, target = target, source
        if source:
            target.append(self.image)
            self.image = source.pop()
            self.update()

    def stroke(self, name, point):
        if name not in ("draw", "erase"):
            self.last = self.tool = None
            return
        pos = QPoint(round(point[0] * 1279), round(point[1] * 719))
        if self.last is None or self.tool != name:
            self.snapshot()
            self.last, self.tool = pos, name
        eraser = name == "erase"
        painter = QPainter(self.image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor("white") if eraser else self.color,
                            self.width_px * (4 if eraser else 1),
                            Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        if self.last == pos:
            painter.drawPoint(pos)
        else:
            painter.drawLine(self.last, pos)
        painter.end()
        self.last = pos
        self.update()

    def paintEvent(self, event):
        box = QRect(self.image.rect())
        box.setSize(self.image.size().scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio))
        box.moveCenter(self.rect().center())
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.drawImage(box, self.image)


class Drawing(QWidget):
    def __init__(self, disarm):
        super().__init__()
        self.disarm = disarm
        self.canvas = c = Canvas()
        root = QVBoxLayout(self)
        tools = QHBoxLayout()
        self.color = QPushButton("Color")
        self.color.clicked.connect(self.choose_color)
        tools.addWidget(self.color)
        self.color_chip()
        tools.addWidget(QLabel("Size"))
        size = QSpinBox()
        size.setRange(1, 60)
        size.setValue(c.width_px)
        size.valueChanged.connect(lambda v: setattr(c, "width_px", v))
        tools.addWidget(size)
        for text, slot in [("Undo", lambda: c.history(True)), ("Redo", lambda: c.history(False)),
                           ("Clear", self.clear), ("Save PNG", self.save)]:
            button = QPushButton(text)
            button.clicked.connect(slot)
            tools.addWidget(button)
        root.addLayout(tools)
        root.addWidget(c, 1)

    def color_chip(self):
        color = self.canvas.color
        ink = "#111827" if color.lightness() > 150 else "white"
        self.color.setStyleSheet(f"background: {color.name()}; color: {ink};")

    def choose_color(self):
        self.disarm()
        color = QColorDialog.getColor(self.canvas.color, self)
        if color.isValid():
            self.canvas.color = color
            self.color_chip()

    def consume(self, events):
        action = events[0] if events else None
        self.canvas.stroke(action.name if action else None, action.point if action else None)

    def clear(self):
        self.disarm()
        if QMessageBox.question(self, "Clear canvas", "Clear this drawing?") == QMessageBox.StandardButton.Yes:
            self.canvas.snapshot()
            self.canvas.image.fill(Qt.GlobalColor.white)
            self.canvas.update()

    def save(self):
        self.disarm()
        path, _ = QFileDialog.getSaveFileName(self, "Save drawing", "AirControl.png", "PNG (*.png)")
        if path:
            if not path.lower().endswith(".png"):
                path += ".png"
            if not self.canvas.image.save(path, "PNG"):
                QMessageBox.warning(self, "Save failed", "Choose a writable folder and retry.")
