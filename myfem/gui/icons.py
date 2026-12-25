# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 03:35 CET: Claude Opus 5.6: Draws the mouse pointer and the I-section

"""Toolbar icons that MyFEM draws itself."""

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap, QPolygonF

# Corners in a square of 32 units.
_POINTER = ((8, 3), (8, 25), (13, 20), (17, 29), (21, 27), (17, 18.5), (24, 18.5))
_I_SECTION = (
    *((5, 4), (27, 4), (27, 9), (18.5, 9), (18.5, 23), (27, 23), (27, 28)),
    *((5, 28), (5, 23), (13.5, 23), (13.5, 9), (5, 9)),
)


def _icon(corners: tuple[tuple[float, float], ...], fill: str) -> QIcon:
    icon = QIcon()
    for size in (32, 64, 128):
        image = QPixmap(size, size)
        image.fill(Qt.GlobalColor.transparent)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.scale(size / 32, size / 32)
        painter.setPen(
            QPen(
                QColor("#24364b"),
                2,
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap,
                Qt.PenJoinStyle.RoundJoin,
            )
        )
        painter.setBrush(QColor(fill))
        painter.drawPolygon(QPolygonF([QPointF(x, y) for x, y in corners]))
        painter.end()
        icon.addPixmap(image)
    return icon


def pointer_icon() -> QIcon:
    """Return a mouse pointer for the select tool."""
    return _icon(_POINTER, "#ffffff")


def section_icon() -> QIcon:
    """Return an I-section for the cross sections."""
    return _icon(_I_SECTION, "#8fb0d6")
