# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 21:20 CET: Claude Opus 5.6: Asks for the categories of load cases for EN 1990

"""Dialog that writes load combinations by EN 1990 into the script."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QHeaderView,
    QLabel,
    QPlainTextEdit,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from myfem.en1990 import (
    KINDS,
    OTHER,
    SITUATIONS,
    Action,
    Gammas,
    action,
    combination_lines,
    envelope_lines,
    guess_kind,
    make_combinations,
    make_envelopes,
    write_lines,
    written_actions,
)

_KIND, _PSI, _EXCLUSIVE = 1, 2, 5
_COLUMNS = ("Load case", "Category", "ψ0", "ψ1", "ψ2", "Excludes others")
_USUAL = ("ULS", "CH", "QP")


class CombinationsDialog(QDialog):
    """Ask for the category of each load case and show the resulting commands."""

    def __init__(
        self,
        parent: QWidget | None,
        text: str,
        cases: list[str],
        loads: list[dict[str, object]],
        trains: list[str],
        existing: int,
        linear: bool,
        displaced: bool = False,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("combinations_dialog")
        self.setWindowTitle("Load combinations (EN 1990)")
        self._text, self._trains = text, trains
        self._lines: list[str] = []
        layout = QVBoxLayout(self)
        known = written_actions(text)
        self.actions = [
            known.get(case) or action(case, guess_kind(case, loads)) for case in cases
        ]
        self.actions += [known.get(name) or action(name, OTHER) for name in trains]
        self.table = QTableWidget(len(self.actions), len(_COLUMNS), self)
        self.table.setObjectName("combination_cases")
        self.table.setHorizontalHeaderLabels(_COLUMNS)
        self.table.verticalHeader().hide()
        self._updating = True
        for row, item in enumerate(self.actions):
            self._add_row(row, item)
        self.table.resizeColumnsToContents()
        self.table.horizontalHeader().setSectionResizeMode(
            _KIND, QHeaderView.ResizeMode.Stretch
        )
        layout.addWidget(self.table, 1)
        note = QLabel(
            "Check the proposed categories. Load cases of one category are one action: "
            "any of them can act together, except those that exclude each other, such "
            "as wind directions. The ψ are the recommended values of EN 1990; your "
            "National Annex can have others."
            + (
                " Prescribed displacements of supports act in every combination with "
                "the factor 1."
                if displaced
                else ""
            )
        )
        note.setWordWrap(True)
        layout.addWidget(note)

        form = QFormLayout()
        layout.addLayout(form)
        usual = Gammas()
        self.gammas = {}
        for name, label, value in (
            ("unfavourable", "γG, unfavourable:", usual.unfavourable),
            ("favourable", "γG, favourable:", usual.favourable),
            ("variable", "γQ:", usual.variable),
        ):
            self.gammas[name] = self._number(value)
            self.gammas[name].setObjectName(f"gamma_{name}")
            form.addRow(label, self.gammas[name])
        self.situations = {}
        for name, label in SITUATIONS.items():
            box = QCheckBox(f"{name}: {label}")
            box.setObjectName(f"situation_{name}")
            box.setChecked(name in _USUAL)
            box.toggled.connect(self._update)
            self.situations[name] = box
            form.addRow(box)
        self.output = QComboBox(self)
        self.output.setObjectName("combination_output")
        self.output.addItems(["Combinations", "Envelopes"])
        self.output.setToolTip(
            "Combinations work with every calculation and with the design in ConDim "
            "and INCA2. Envelopes are few commands for many load cases, but only for "
            "a linear calculation."
        )
        if trains:
            self.output.setCurrentIndex(1)
        if trains or not linear:
            self.output.setEnabled(False)
        self.output.currentIndexChanged.connect(self._update)
        form.addRow("Write:", self.output)
        self.replace = QCheckBox(
            f"Replace the {existing} existing combinations and envelopes"
        )
        self.replace.setObjectName("replace_combinations")
        self.replace.setChecked(existing > 0)
        self.replace.setVisible(existing > 0)
        form.addRow(self.replace)

        self.count = QLabel()
        self.count.setObjectName("combination_count")
        self.count.setWordWrap(True)
        layout.addWidget(self.count)
        self.preview = QPlainTextEdit(self)
        self.preview.setObjectName("combination_preview")
        self.preview.setReadOnly(True)
        self.preview.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        layout.addWidget(self.preview, 1)
        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)
        self.resize(720, 760)
        self._updating = False
        self._update()

    def _number(self, value: float) -> QDoubleSpinBox:
        field = QDoubleSpinBox(self)
        field.setRange(0, 10)
        field.setSingleStep(0.05)
        field.setValue(value)
        field.valueChanged.connect(self._update)
        return field

    def _add_row(self, row: int, item: Action) -> None:
        name = QTableWidgetItem(item.case)
        name.setFlags(name.flags() & ~Qt.ItemFlag.ItemIsEditable)
        self.table.setItem(row, 0, name)
        kind = QComboBox()
        for key, (label, _) in KINDS.items():
            kind.addItem(label, key)
        kind.setCurrentIndex(kind.findData(item.kind))
        kind.currentIndexChanged.connect(lambda _, row=row: self._change_kind(row))
        self.table.setCellWidget(row, _KIND, kind)
        for index in range(3):
            field = self._number(item.psi[index])
            field.valueChanged.connect(
                lambda value, row=row, index=index: self._same_psi(row, index, value)
            )
            self.table.setCellWidget(row, _PSI + index, field)
        exclusive = QCheckBox()
        exclusive.setChecked(item.exclusive)
        exclusive.setToolTip(
            "Never acts together with the other marked load cases of its category"
        )
        exclusive.toggled.connect(self._update)
        self.table.setCellWidget(row, _EXCLUSIVE, exclusive)
        self._enable(row)

    def _kind(self, row: int) -> str:
        return self.table.cellWidget(row, _KIND).currentData()

    def _enable(self, row: int) -> None:
        variable = KINDS[self._kind(row)][1] is not None
        for column in range(_PSI, _EXCLUSIVE + 1):
            self.table.cellWidget(row, column).setEnabled(variable)

    def _change_kind(self, row: int) -> None:
        """Take the values of the category, or those of its other load cases."""
        kind = self._kind(row)
        usual = action("", kind)
        psi = usual.psi
        for other in range(self.table.rowCount()):
            if other != row and self._kind(other) == kind != OTHER:
                psi = self._action(other).psi
        self._updating = True
        for index, value in enumerate(psi):
            self.table.cellWidget(row, _PSI + index).setValue(value)
        self.table.cellWidget(row, _EXCLUSIVE).setChecked(usual.exclusive)
        self._enable(row)
        self._updating = False
        self._update()

    def _same_psi(self, row: int, index: int, value: float) -> None:
        if self._updating or self._kind(row) == OTHER:
            return
        for other in range(self.table.rowCount()):
            if self._kind(other) == self._kind(row):
                self.table.cellWidget(other, _PSI + index).setValue(value)

    def _action(self, row: int) -> Action:
        psi = [self.table.cellWidget(row, _PSI + index).value() for index in range(3)]
        return Action(
            self.table.item(row, 0).text(),
            self._kind(row),
            tuple(psi),
            self.table.cellWidget(row, _EXCLUSIVE).isChecked(),
        )

    def _update(self) -> None:
        """Show the commands, or why there are none."""
        if self._updating:
            return
        self.actions = [self._action(row) for row in range(self.table.rowCount())]
        chosen = [name for name, box in self.situations.items() if box.isChecked()]
        gammas = Gammas(**{name: field.value() for name, field in self.gammas.items()})
        self._lines = []
        try:
            if not chosen:
                raise ValueError("Choose at least one design situation.")
            if self.output.currentIndex() == 0:
                found = make_combinations(self.actions, chosen, gammas)
                self._lines = combination_lines(found)
            else:
                self._lines = envelope_lines(
                    make_envelopes(self.actions, chosen, gammas)
                )
            message = f"{self.output.currentText()}: {len(self._lines)}"
        except ValueError as error:
            message = str(error)
        self.count.setText(message)
        self.preview.setPlainText("\n".join(self._lines))
        self.buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(
            bool(self._lines)
        )

    def script(self) -> str:
        """Return the script with the chosen combinations."""
        return write_lines(
            self._text, self._lines, self.actions, self.replace.isChecked()
        )
