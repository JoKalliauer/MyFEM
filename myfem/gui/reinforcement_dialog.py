# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 18:14 CET: Claude Opus 5.6: Shows the reinforcement that a design program determined

"""Window with the required reinforcement along the beams."""

from collections.abc import Callable

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPaintEvent, QPalette, QPen
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from myfem.reinforcement import Design, Required

_BARS, _STIRRUPS = QColor("#2f7ed8"), QColor("#d8762f")
_COLUMNS = (
    "Beam",
    "x [m]",
    "Bottom [cm²]",
    "Top [cm²]",
    "Around [cm²]",
    "Stirrups [cm²/m per leg]",
    "Combination",
    "Note",
)


class ReinforcementPlot(QWidget):
    """Draws the areas at the designed places of one beam, joined by dashed lines."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(240)
        self._required: list[Required] = []
        self._length = 1.0

    def show_beam(self, required: list[Required], length: float) -> None:
        """Draw another beam with its length in m."""
        self._required, self._length = required, length
        self.update()

    def paintEvent(self, _: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), self.palette().color(QPalette.ColorRole.Base))
        stirrups = any(item.stirrups is not None for item in self._required)
        height = self.height() / (2 if stirrups else 1)
        bars: list[tuple[int, Callable[[Required], float | None]]] = [
            (1, lambda item: item.top if item.around is None else item.around),
            (-1, lambda item: item.bottom),
        ]
        self._draw(painter, 0, height, "As [cm²]: top above, bottom below", _BARS, bars)
        if stirrups:
            self._draw(
                painter, height, height, "Stirrups [cm²/m per leg]", _STIRRUPS,
                [(1, lambda item: item.stirrups)],
            )  # fmt: skip

    def _draw(self, painter, start, height, title, color, series) -> None:
        text = self.palette().color(QPalette.ColorRole.Text)
        line = painter.fontMetrics().height()
        left, width = 40.0, self.width() - 80.0
        top, bottom = start + 2.5 * line, start + height - 1.5 * line
        painter.setPen(text)
        painter.drawText(QPointF(8, start + 1.1 * line), title)
        values = {
            sign: [(item, value(item)) for item in self._required]
            for sign, value in series
        }
        largest = {
            sign: max((v for _, v in found if v is not None), default=0.0)
            for sign, found in values.items()
        }
        total = sum(largest.values()) or 1.0
        axis = top + (bottom - top) * largest.get(1, 0.0) / total
        scale = (bottom - top) / total
        painter.drawLine(QPointF(left, axis), QPointF(left + width, axis))
        for sign, found in values.items():
            before = None
            for item, value in found:
                if value is None:
                    before = None
                    if sign == 1 and item.note:
                        painter.setPen(text)
                        x = left + width * item.place
                        painter.drawText(QPointF(x - 4, axis - 4), "?")
                    continue
                point = QPointF(left + width * item.place, axis - sign * scale * value)
                if before is not None:
                    painter.setPen(QPen(color, 1.5, Qt.PenStyle.DashLine))
                    painter.drawLine(before, point)
                before = point
                painter.setPen(QPen(color, 2))
                painter.drawLine(QPointF(point.x(), axis), point)
                painter.setBrush(color)
                painter.drawEllipse(point, 3, 3)
                if value:
                    painter.setPen(text)
                    y = point.y() - 5 - line if sign > 0 else point.y() + 5
                    painter.drawText(
                        QRectF(point.x() - 50, y, 100, line),
                        Qt.AlignmentFlag.AlignCenter,
                        f"{value:.2f}",
                    )


class ReinforcementDialog(QDialog):
    """Diagram and table of a design."""

    def __init__(
        self, parent: QWidget | None, design: Design, lengths: dict[str, float]
    ) -> None:
        super().__init__(parent)
        self.setObjectName("reinforcement_dialog")
        self.setWindowTitle(f"Required reinforcement, determined by {design.program}")
        self._design, self._lengths = design, lengths
        layout = QVBoxLayout(self)
        self.beams = QComboBox(self)
        self.beams.setObjectName("reinforcement_beam")
        self.beams.addItems([*dict.fromkeys(item.beam for item in design.required)])
        row = QHBoxLayout()
        row.addWidget(QLabel("Beam:"))
        row.addWidget(self.beams, 1)
        layout.addLayout(row)
        self.plot = ReinforcementPlot(self)
        layout.addWidget(self.plot, 1)
        layout.addWidget(
            QLabel(
                "Only the marked places are designed; the dashed lines just join them."
            )
        )
        self.table = QTableWidget(len(design.required), len(_COLUMNS), self)
        self.table.setObjectName("reinforcement_table")
        self.table.setHorizontalHeaderLabels(_COLUMNS)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().hide()
        for index, item in enumerate(design.required):
            areas = (item.bottom, item.top, item.around, item.stirrups)
            texts = (
                item.beam,
                f"{item.place * lengths[item.beam]:.3f}",
                *("" if area is None else f"{area:.2f}" for area in areas),
                item.combination,
                item.note,
            )
            for column, text in enumerate(texts):
                cell = QTableWidgetItem(text)
                if 1 <= column <= 5:
                    cell.setTextAlignment(
                        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                    )
                self.table.setItem(index, column, cell)
        self.table.resizeColumnsToContents()
        layout.addWidget(self.table, 1)
        notes = [*design.notes]
        if design.skipped:
            notes.append("Not designed: " + "; ".join(design.skipped))
        note = QLabel("\n".join(notes))
        note.setWordWrap(True)
        note.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(note)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.resize(820, 720)
        self.beams.currentTextChanged.connect(self._show_beam)
        self.table.cellClicked.connect(
            lambda index, _: self.beams.setCurrentText(self.table.item(index, 0).text())
        )
        self._show_beam(self.beams.currentText())

    def _show_beam(self, beam: str) -> None:
        required = [item for item in self._design.required if item.beam == beam]
        self.plot.show_beam(required, self._lengths.get(beam, 1.0))
