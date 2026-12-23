from PyQt6.QtCore import QPoint, QRect, Qt
from PyQt6.QtGui import QColor, QFont, QImage, QPainter, QPen
from PyQt6.QtWidgets import QSizePolicy, QWidget

from core.camera import Frame


class CameraView(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(220, 165)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.frame = None
        self.message = "Camera is off"
        self.target = None
        self.cursor_point = None

    def reset(self, message="Camera is off"):
        self.frame = None
        self.message = message
        self.update()

    def display(self, frame: Frame):
        self.frame = frame
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#080D17"))
        p.drawRoundedRect(self.rect(), 12, 12)
        if self.frame is None:
            center = self.rect().center()
            p.setPen(QPen(QColor("#1B263B"), 2))
            for x in range(center.x() % 24, self.width(), 24):
                for y in range(center.y() % 24, self.height(), 24):
                    p.drawPoint(x, y)
            p.translate(center)
            p.setPen(QPen(QColor("#8692FF"), 3))
            p.drawRoundedRect(-23, -50, 34, 26, 6, 6)
            p.drawPolyline(*[QPoint(x, y) for x, y in
                            [(11, -43), (24, -50), (24, -24), (11, -31)]])
            p.setPen(QColor("#F9FAFB"))
            p.setFont(QFont("Segoe UI", 13, QFont.Weight.DemiBold))
            p.drawText(QRect(-180, 0, 360, 30), Qt.AlignmentFlag.AlignCenter, self.message)
            p.setPen(QColor("#94A3B8"))
            p.setFont(QFont("Segoe UI", 10))
            p.drawText(QRect(-190, 32, 380, 24), Qt.AlignmentFlag.AlignCenter,
                       "Video stays on this device")
            return
        rgb = self.frame.rgb
        h, w = rgb.shape[:2]
        image = QImage(rgb.data, w, h, rgb.strides[0], QImage.Format.Format_RGB888)
        box = QRect(image.rect())
        box.setSize(image.size().scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio))
        box.moveCenter(self.rect().center())
        p.drawImage(box, image)
        for point, color in ((self.target, "#22D3EE"), (self.cursor_point, "#818CF8")):
            if point is not None:
                x, y = point
                p.setPen(QPen(QColor(color), 4))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawEllipse(box.left() + round(x * box.width()) - 13,
                              box.top() + round(y * box.height()) - 13, 26, 26)
