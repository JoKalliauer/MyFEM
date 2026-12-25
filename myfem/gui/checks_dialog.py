# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 21:35 CET: Claude Opus 5.6: Shows stresses and deflections with their utilization

"""Table of the design checks, with the limits that they use."""

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from myfem.checks import Check
from myfem.design_options import DEFLECTION_LIMIT

_COLUMNS = (
    *("Check", "Beam", "Combination", "x [m]"),
    *("Value", "Limit", "Utilization", "Note"),
)
_RIGHT = (3, 4, 6)
_UTILIZATION = 6
_EXCEEDED = QColor("#d33c3c")


class ChecksDialog(QDialog):
    """Show all checks; ``calculate`` returns them and a note for changed settings."""

    def __init__(
        self,
        parent: QWidget | None,
        design: dict[str, object],
        combinations: list[str],
        calculate: Callable[[dict[str, object]], tuple[list[Check], str]],
    ) -> None:
        super().__init__(parent)
        self.setObjectName("checks_dialog")
        self.setWindowTitle("Stresses and deflections")
        self._design, self._calculate = design, calculate
        layout = QVBoxLayout(self)
        form = QFormLayout()
        layout.addLayout(form)
        self.deflection = QDoubleSpinBox(self)
        self.deflection.setObjectName("deflection_limit")
        self.deflection.setDecimals(0)
        self.deflection.setRange(1, 10_000)
        self.deflection.setPrefix("L / ")
        self.deflection.setValue(float(design.get("deflection", DEFLECTION_LIMIT)))
        self.deflection.setToolTip("Members with one free end use twice their length.")
        form.addRow("Largest deflection:", self.deflection)
        self.service = QComboBox(self)
        self.service.setObjectName("service_combinations")
        self.service.addItem("Automatic", [])
        chosen = list(design.get("service", []))
        if len(chosen) > 1:
            self.service.addItem(", ".join(chosen), chosen)
        for name in combinations:
            self.service.addItem(name, [name])
        self.service.setCurrentIndex(max(self.service.findData(chosen), 0))
        self.service.setToolTip(
            "Automatic: the characteristic combinations CH, or else all without a "
            "factor above 1."
        )
        form.addRow("Combinations for deflections:", self.service)
        self.table = QTableWidget(0, len(_COLUMNS), self)
        self.table.setObjectName("checks_table")
        self.table.setHorizontalHeaderLabels(_COLUMNS)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table, 1)
        self.note = QLabel(self)
        self.note.setWordWrap(True)
        self.note.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.note)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.resize(1000, 640)
        self.deflection.valueChanged.connect(self._update)
        self.service.currentIndexChanged.connect(self._update)
        self._update()

    def design(self) -> dict[str, object]:
        """Return the settings; values that the script never had stay out of it."""
        result = {k: v for k, v in self._design.items() if k != "service"}
        if "deflection" in result or self.deflection.value() != DEFLECTION_LIMIT:
            result["deflection"] = self.deflection.value()
        if chosen := self.service.currentData():
            result["service"] = chosen
        return result

    def _update(self) -> None:
        checks, note = self._calculate(self.design())
        checks = sorted(checks, key=lambda check: -(check.utilization or 0.0))
        self.table.setRowCount(len(checks))
        for row, check in enumerate(checks):
            ratio = check.utilization
            texts = (
                check.kind,
                check.beams,
                check.combination,
                "" if check.place is None else f"{check.place:.3f}",
                check.value,
                check.limit,
                "" if ratio is None else f"{100 * ratio:.1f} %",
                check.note,
            )
            for column, text in enumerate(texts):
                cell = QTableWidgetItem(text)
                if column in _RIGHT:
                    cell.setTextAlignment(
                        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                    )
                if column == _UTILIZATION and ratio is not None and ratio > 1:
                    cell.setForeground(_EXCEEDED)
                    font = cell.font()
                    font.setBold(True)
                    cell.setFont(font)
                self.table.setItem(row, column, cell)
        self.table.resizeColumnsToContents()
        self.note.setText(note)
