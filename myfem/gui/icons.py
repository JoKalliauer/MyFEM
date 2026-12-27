# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 03:35 CET: Claude Opus 5.6: Draws the mouse pointer and the I-section
# 2026-12-25 03:43 CET: Claude Opus 5.6: Draws a hatched block and a colored load
# 2026-12-25 03:55 CET: Claude Opus 5.6: Draws sharp lines at the size of the toolbar
# 2026-12-27 11:20 CET: Claude Opus 5.6: Draws a pocket calculator

"""Toolbar icons that MyFEM draws itself."""

from collections.abc import Callable

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap, QPolygonF

# The toolbar shows icons with 25 pixels. Corners at the centers of these pixels give
# sharp horizontal and vertical lines.
ICON_SIZE = 25
_POINTER = (
    *((6.5, 2.5), (6.5, 19.5), (10.5, 15.5), (13.5, 22.5), (16.5, 21.5)),
    *((13.5, 14.5), (18.5, 14.5)),
)
_I_SECTION = (
    *((3.5, 3.5), (21.5, 3.5), (21.5, 7.5), (14.5, 7.5), (14.5, 17.5), (21.5, 17.5)),
    *((21.5, 21.5), (3.5, 21.5), (3.5, 17.5), (10.5, 17.5), (10.5, 7.5), (3.5, 7.5)),
)
_OUTLINE = "#24364b"


def _polygon(corners: tuple[tuple[float, float], ...]) -> QPolygonF:
    return QPolygonF([QPointF(x, y) for x, y in corners])


def _pen(color: str, width: float) -> QPen:
    round_cap, round_join = Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin
    return QPen(QColor(color), width, Qt.PenStyle.SolidLine, round_cap, round_join)


def _icon(draw: Callable[[QPainter], None]) -> QIcon:
    """Return an icon from a drawing in a square of 25 units."""
    icon = QIcon()
    # Drawn for every usual scale of the screen, so that Qt need not resize it.
    for scale in (1, 1.25, 1.5, 1.75, 2, 2.5, 3, 4):
        size = round(ICON_SIZE * scale)
        image = QPixmap(size, size)
        image.fill(Qt.GlobalColor.transparent)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.scale(size / ICON_SIZE, size / ICON_SIZE)
        painter.setPen(_pen(_OUTLINE, 1))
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


def calculator_icon() -> QIcon:
    """Return a pocket calculator."""

    def draw(painter: QPainter) -> None:
        painter.setBrush(QColor("#dfe5ec"))
        painter.drawRoundedRect(QRectF(4.5, 2.5, 16, 20), 2, 2)
        painter.setBrush(QColor("#a8d5a2"))
        painter.drawRect(QRectF(7.5, 5.5, 10, 4))
        painter.setPen(Qt.PenStyle.NoPen)
        for row in range(3):
            for column in range(3):
                last = column == 2
                painter.setBrush(QColor("#e08a2e" if last else _OUTLINE))
                painter.drawRect(QRectF(7 + 4 * column, 12 + 3 * row, 3, 2))

    return _icon(draw)


def material_icon() -> QIcon:
    """Return a hatched block, as drawings show cut materials."""
    block = QRectF(3.5, 3.5, 18, 18)

    def draw(painter: QPainter) -> None:
        painter.fillRect(block, QColor("#f3d9a4"))
        painter.save()
        painter.setClipRect(block)
        painter.setPen(_pen("#8a5a1c", 1))
        for start in range(-12, 22, 5):
            painter.drawLine(QPointF(start, 24), QPointF(start + 24, 0))
        painter.restore()
        painter.drawRect(block)

    return _icon(draw)
