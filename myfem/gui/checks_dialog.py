# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 21:35 CET: Claude Opus 5.6: Shows stresses and deflections with their utilization
# 2026-12-25 22:23 CET: Claude Opus 5.6: Designs steel by EN 1993-1-1 and timber by EN 1995-1-1
# 2026-12-26 10:09 CET: Claude Opus 5.6: Moves the design by EN 1992 to EN 1995 to extensions, with National Annexes

"""Table of checks, with the limits that they use."""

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
    QHBoxLayout,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from myfem.checks import Check
from myfem.design_options import ANNEXES, DEFLECTION_LIMIT, DURATIONS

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
        combinations: list[str] | None,
        calculate: Callable[[dict[str, object]], tuple[list[Check], str]],
        timber_cases: list[str] | None = None,
        annex: bool = False,
        title: str = "Stresses and deflections",
    ) -> None:
        """``combinations`` are None without deflections.

        ``timber_cases`` are the load cases whose duration matters for timber.
        """
        super().__init__(parent)
        self.setObjectName("checks_dialog")
        self.setWindowTitle(title)
        self._design, self._calculate = design, calculate
        self.service_class: QComboBox | None = None
        layout = QVBoxLayout(self)
        form = QFormLayout()
        layout.addLayout(form)
        self.deflection: QDoubleSpinBox | None = None
        if combinations is not None:
            self._add_deflection_fields(form, combinations)
        self.annex: QComboBox | None = None
        if annex:
            self.annex = QComboBox(self)
            self.annex.setObjectName("annex")
            for key, name in ANNEXES.items():
                self.annex.addItem(
                    name if key != "EN" else "None, recommended values", key
                )
            chosen = self.annex.findData(design.get("annex", "EN"))
            self.annex.setCurrentIndex(max(chosen, 0))
            self.annex.currentIndexChanged.connect(self._update)
            form.addRow("National Annex:", self.annex)
        self._durations = dict(design.get("durations", {}))
        if timber_cases is not None:
            self._add_timber_fields(form, timber_cases)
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
        self._update()

    def design(self) -> dict[str, object]:
        """Return the settings; values that the script never had stay out of it."""
        result = dict(self._design)
        if self.deflection is not None:
            result.pop("service", None)
            if "deflection" in result or self.deflection.value() != DEFLECTION_LIMIT:
                result["deflection"] = self.deflection.value()
            if chosen := self.service.currentData():
                result["service"] = chosen
        if self.annex is not None:
            wanted = self.annex.currentData()
            if "annex" in result or wanted != "EN":
                result["annex"] = wanted
        if self.service_class is not None:
            wanted = self.service_class.currentData()
            if "service_class" in result or wanted != 1:
                result["service_class"] = wanted
            result.pop("durations", None)
            if self._durations:
                result["durations"] = dict(self._durations)
        return result

    def _add_deflection_fields(self, form: QFormLayout, names: list[str]) -> None:
        """Add the settings of the deflections."""
        self.deflection = QDoubleSpinBox(self)
        self.deflection.setObjectName("deflection_limit")
        self.deflection.setDecimals(0)
        self.deflection.setRange(1, 10_000)
        self.deflection.setPrefix("L / ")
        self.deflection.setValue(
            float(self._design.get("deflection", DEFLECTION_LIMIT))
        )
        self.deflection.setToolTip("Members with one free end use twice their length.")
        form.addRow("Largest deflection:", self.deflection)
        self.service = QComboBox(self)
        self.service.setObjectName("service_combinations")
        self.service.addItem("Automatic", [])
        chosen = list(self._design.get("service", []))
        if len(chosen) > 1:
            self.service.addItem(", ".join(chosen), chosen)
        for name in names:
            self.service.addItem(name, [name])
        self.service.setCurrentIndex(max(self.service.findData(chosen), 0))
        self.service.setToolTip(
            "Automatic: the characteristic combinations CH, or else all without a "
            "factor above 1."
        )
        form.addRow("Combinations for deflections:", self.service)
        self.deflection.valueChanged.connect(self._update)
        self.service.currentIndexChanged.connect(self._update)

    def _add_timber_fields(self, form: QFormLayout, cases: list[str]) -> None:
        """Add the settings for k_mod: service class, and duration of each load case."""
        self.service_class = QComboBox(self)
        self.service_class.setObjectName("service_class")
        for number, text in (
            (1, "1: heated rooms"),
            (2, "2: under a roof"),
            (3, "3: outdoors"),
        ):
            self.service_class.addItem(text, number)
        self.service_class.setCurrentIndex(
            int(self._design.get("service_class", 1)) - 1
        )
        form.addRow("Timber, service class:", self.service_class)
        case = QComboBox(self)
        case.setObjectName("duration_case")
        case.addItems(cases)
        duration = QComboBox(self)
        duration.setObjectName("duration")
        duration.addItems(DURATIONS)
        duration.setToolTip("The shortest load of a combination decides k_mod.")
        row = QHBoxLayout()
        row.addWidget(case)
        row.addWidget(duration, 1)
        form.addRow("Timber, duration of load case:", row)

        def show_duration() -> None:
            duration.setCurrentText(
                self._durations.get(case.currentText(), DURATIONS[0])
            )

        def set_duration() -> None:
            name = case.currentText()
            if name in self._durations or duration.currentIndex():
                self._durations[name] = duration.currentText()
            self._update()

        case.currentIndexChanged.connect(show_duration)
        show_duration()
        duration.activated.connect(set_duration)
        self.service_class.currentIndexChanged.connect(self._update)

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
