from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtSvg import QSvgRenderer
from PyQt6.QtGui import QPainter

from utils.constants import ROOT

ICONS = (
    "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
    "M6 12V5a1.5 1.5 0 0 1 3 0v6-8a1.5 1.5 0 0 1 3 0v8-7a1.5 1.5 0 0 1 3 0v7-5a1.5 1.5 0 0 1 3 0v9a7 7 0 0 1-13 3l-3-6q0-3 4 0Z",
    "M3 7h8m4 0h6M3 17h3m4 0h11M15 7a2 2 0 1 1-4 0 2 2 0 1 1 4 0M10 17a2 2 0 1 1-4 0 2 2 0 1 1 4 0",
    "M12 2v5m0 10v5M2 12h5m10 0h5M20 12a8 8 0 1 1-16 0 8 8 0 1 1 16 0M13 12a1 1 0 1 1-2 0 1 1 0 1 1 2 0",
    "M10 2h4l1 3 3-1 3 4-2 2v4l2 2-3 4-3-1-1 3h-4l-1-3-3 1-3-4 2-2v-4L3 8l3-4 3 1Z M15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0",
    "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 11v6m0-10v.5",
)
LIGHT = {
    "#0B0F19": "#F1F5FB", "#111827": "#FFFFFF", "#1F2937": "#FFFFFF",
    "#F9FAFB": "#152039", "#94A3B8": "#51647C", "#253145": "#E0E6EF",
    "#2C384D": "#DFE5F0", "#293549": "#F5F7FC", "#3A4861": "#CBD4E5",
    "#354361": "#E2E7FF", "#202A3B": "#F1F4F9", "#292F58": "#E5E9FF",
    "#22D3EE": "#006B80", "#22C55E": "#04754C", "#381D2B": "#FFF2F2",
    "#FF9C9C": "#B32232", "#853948": "#F4B3BA", "#B7C4D8": "#455875",
    "#D1D6FF": "#3730A3", "#242950": "#E2E7FF", "#343D71": "#DCE0F5",
    "#414B79": "#DADEFF", "#C7D2FE": "#5557D8",
}


def stylesheet(theme):
    style = (ROOT / "ui/styles.qss").read_text(encoding="utf-8")
    if theme == "Light":
        for color, replacement in LIGHT.items():
            style = style.replace(color, replacement)
    return style


def icon(index, light=False):
    color = "#4F46E5" if light else "#A5B4FC"
    svg = (f'<svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">'
           f'<path d="{ICONS[index]}" stroke="{color}" fill="none" stroke-width="1.8" '
           'stroke-linecap="round" stroke-linejoin="round"/></svg>')
    image = QPixmap(40, 40)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    QSvgRenderer(svg.encode()).render(painter)
    painter.end()
    return QIcon(image)
