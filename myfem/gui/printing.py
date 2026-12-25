# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-23

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-23 22:41 CET: Claude Opus 5.6: Prints the drawing and the script
# 2026-12-25 02:45 CET: Claude Opus 5.6: Restores the places of the axis names

"""Print the drawing with the shown results, followed by the script."""

from datetime import datetime

from PySide6.QtCore import QRect, QRectF, Qt
from PySide6.QtGui import QFont, QFontMetrics, QImage, QPainter, QPen
from PySide6.QtPrintSupport import QPrinter

from myfem.gui.editor_2d import ModelCanvas2D

_NOTICE = (
    "MyFEM comes without warranty. A qualified person must verify all results "
    "independently."
)
_IMAGE_SCALE = 3  # finer than the screen, so that lines and texts stay sharp


def _drawing(canvas: ModelCanvas2D) -> QImage:
    """Return the whole model as an image; the view on the screen stays as it is."""
    size = canvas.viewport().size()
    image = QImage(size * _IMAGE_SCALE, QImage.Format.Format_RGB32)
    image.fill(Qt.GlobalColor.white)
    view = canvas.transform()
    bars = canvas.horizontalScrollBar(), canvas.verticalScrollBar()
    places = [bar.value() for bar in bars]
    # Cosmetic pens keep their width in pixels, so they would become too thin.
    pens = [
        (item, item.pen())
        for item in canvas.scene().items()
        if hasattr(item, "pen") and item.pen().isCosmetic()
    ]
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    try:
        canvas.zoom_to_model()
        for item, pen in pens:
            thick = QPen(pen)
            thick.setWidthF(max(1.0, pen.widthF()) * _IMAGE_SCALE)
            item.setPen(thick)
        canvas.render(painter, QRectF(image.rect()), canvas.viewport().rect())
    finally:
        painter.end()
        for item, pen in pens:
            item.setPen(pen)
        canvas.setTransform(view)
        for bar, place in zip(bars, places, strict=True):
            bar.setValue(place)
        canvas.place_axis_names()
    return image


def _wrapped(line: str, metrics: QFontMetrics, width: int) -> list[str]:
    """Break a line between words, or inside of words that are too long."""
    parts: list[str] = []
    current = ""
    for word in line.split(" "):
        candidate = f"{current} {word}" if current else word
        if metrics.horizontalAdvance(candidate) <= width:
            current = candidate
            continue
        if current:
            parts.append(current)
        current = word if not parts else f"    {word}"
        while metrics.horizontalAdvance(current) > width and len(current) > 8:
            fit = len(current)
            while fit > 8 and metrics.horizontalAdvance(current[:fit]) > width:
                fit -= 1
            parts.append(current[:fit])
            current = f"    {current[fit:]}"
    return [*parts, current]


def print_model(
    printer: QPrinter, canvas: ModelCanvas2D, title: str, results: str, script: str
) -> int:
    """Print all pages and return their number."""
    painter = QPainter(printer)
    if not painter.isActive():
        raise RuntimeError("The printer or file could not be opened")
    page = printer.pageLayout().paintRectPixels(printer.resolution())
    page.moveTo(0, 0)
    small = QFont("sans-serif", 8)
    plain = QFont("monospace", 9)
    plain.setStyleHint(QFont.StyleHint.TypeWriter)
    small_height = QFontMetrics(small, printer).lineSpacing()
    number = 1

    def frame() -> QRect:
        """Write the header and footer of a page and return the free area."""
        painter.setFont(small)
        now = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M")
        top = QRect(0, 0, page.width(), small_height)
        painter.drawText(top, Qt.AlignmentFlag.AlignLeft, f"MyFEM: {title}")
        painter.drawText(top, Qt.AlignmentFlag.AlignRight, now)
        foot = QRect(0, page.height() - small_height, page.width(), small_height)
        painter.drawText(foot, Qt.AlignmentFlag.AlignLeft, _NOTICE)
        painter.drawText(foot, Qt.AlignmentFlag.AlignRight, f"Page {number}")
        return page.adjusted(0, 2 * small_height, 0, -2 * small_height)

    area = frame()
    if results:
        painter.drawText(area, Qt.AlignmentFlag.AlignLeft, results)
        area.adjust(0, 2 * small_height, 0, 0)
    image = _drawing(canvas)
    size = image.size().scaled(area.size(), Qt.AspectRatioMode.KeepAspectRatio)
    painter.drawImage(QRect(area.topLeft(), size), image)
    area.setTop(area.top() + size.height() + 2 * small_height)

    metrics = QFontMetrics(plain, printer)
    step = metrics.lineSpacing()
    y = area.top()
    for line in script.splitlines():
        for part in _wrapped(line, metrics, area.width()):
            if y + step > area.bottom():
                printer.newPage()
                number += 1
                area = frame()
                y = area.top()
            painter.setFont(plain)
            painter.drawText(0, y + metrics.ascent(), part)
            y += step
    painter.end()
    return number
