# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 03:35 CET: Claude Opus 5.6: Draws the mouse pointer and the I-section
# 2026-12-25 03:43 CET: Claude Opus 5.6: Draws a hatched block and a colored load

"""Toolbar icons that MyFEM draws itself."""

import math
from collections.abc import Callable

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap, QPolygonF

# Corners in a square of 32 units.
_POINTER = ((8, 3), (8, 25), (13, 20), (17, 29), (21, 27), (17, 18.5), (24, 18.5))
_I_SECTION = (
    *((5, 4), (27, 4), (27, 9), (18.5, 9), (18.5, 23), (27, 23), (27, 28)),
    *((5, 28), (5, 23), (13.5, 23), (13.5, 9), (5, 9)),
)


_ARROW = ((17.5, 3), (22.5, 3), (22.5, 13), (27, 13), (20, 21), (13, 13), (17.5, 13))
_STAR = tuple(
    (
        8 + radius * math.sin(math.pi * index / 5),
        9 - radius * math.cos(math.pi * index / 5),
    )
    for index, radius in enumerate((7, 3) * 5)
)
_OUTLINE = "#24364b"


def _polygon(corners: tuple[tuple[float, float], ...]) -> QPolygonF:
    return QPolygonF([QPointF(x, y) for x, y in corners])


def _pen(color: str, width: float) -> QPen:
    round_cap, round_join = Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin
    return QPen(QColor(color), width, Qt.PenStyle.SolidLine, round_cap, round_join)


def _icon(draw: Callable[[QPainter], None]) -> QIcon:
    """Return an icon from a drawing in a square of 32 units."""
    icon = QIcon()
    for size in (32, 64, 128):
        image = QPixmap(size, size)
        image.fill(Qt.GlobalColor.transparent)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.scale(size / 32, size / 32)
        painter.setPen(_pen(_OUTLINE, 2))
        draw(painter)
        painter.end()
        icon.addPixmap(image)
    return icon


def pointer_icon() -> QIcon:
    """Return a mouse pointer for the select tool."""

    def draw(painter: QPainter) -> None:
        painter.setBrush(QColor("#ffffff"))
        painter.drawPolygon(_polygon(_POINTER))

    return _icon(draw)


def section_icon() -> QIcon:
    """Return an I-section for the cross sections."""

    def draw(painter: QPainter) -> None:
        painter.setBrush(QColor("#8fb0d6"))
        painter.drawPolygon(_polygon(_I_SECTION))

    return _icon(draw)


def material_icon() -> QIcon:
    """Return a hatched block, as drawings show cut materials."""
    block = QRectF(4, 4, 24, 24)

    def draw(painter: QPainter) -> None:
        painter.fillRect(block, QColor("#f3d9a4"))
        painter.save()
        painter.setClipRect(block)
        painter.setPen(_pen("#8a5a1c", 1.8))
        for start in range(-18, 28, 7):
            painter.drawLine(QPointF(start, 30), QPointF(start + 28, 2))
        painter.restore()
        painter.drawRect(block)

    return _icon(draw)


def load_icon() -> QIcon:
    """Return a new load: a star, and a blue arrow on a red node."""

    def draw(painter: QPainter) -> None:
        for fill, outline, corners in (
            ("#1976d2", "#0d4a8a", _ARROW),
            ("#ffd92e", "#a88400", _STAR),
        ):
            painter.setPen(_pen(outline, 1.2))
            painter.setBrush(QColor(fill))
            painter.drawPolygon(_polygon(corners))
        painter.setPen(_pen("#7f1d1d", 1.2))
        painter.setBrush(QColor("#d32f2f"))
        painter.drawEllipse(QPointF(20, 26), 4, 4)

    return _icon(draw)
