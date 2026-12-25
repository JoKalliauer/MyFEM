# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-23

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-23 22:41 CET: Claude Opus 5.6: Asks for the dimensions of a common structure
# 2026-12-25 03:17 CET: Claude Opus 5.6: Offers trusses with hinged nodes

"""Dialog that adds a common structure to the script."""

from collections.abc import Callable

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QSpinBox,
    QWidget,
)

from myfem.generator import (
    Structure,
    add_structure,
    continuous_beam,
    frame,
    gable_frame,
    truss,
)
from myfem.gui.number_field import FormulaSpinBox
from myfem.script import option_number

_FIELDS = {
    "beam": ("spans",),
    "frame": ("bays", "storeys", "base"),
    "gable": ("span", "eaves", "ridge", "base"),
    "truss": ("span", "height", "panels", "nodes"),
}


def _numbers(text: str, name: str) -> list[float]:
    """Return numbers such as ``6; 4.5`` or ``3*5`` for three equal lengths."""
    values: list[float] = []
    for part in text.split(";"):
        count, star, length = part.partition("*")
        if star and count.strip().isdigit():
            if not 1 <= int(count) <= 100:
                raise ValueError(f"{name}: use 1 to 100 equal lengths")
            values += [option_number(length.strip(), name)] * int(count)
        else:
            values.append(option_number(part.strip(), name))
    if len(values) > 100:
        raise ValueError(f"{name}: use at most 100 lengths")
    return values


class GeneratorDialog(QDialog):
    """Choose a structure; ``accept_result`` receives script, nodes, and beams."""

    def __init__(
        self,
        parent: QWidget,
        script: str,
        accept_result: Callable[[str, list[str], list[str]], None],
    ) -> None:
        super().__init__(parent)
        self._script = script
        self._accept_result = accept_result
        self.setObjectName("generator_dialog")
        self.setWindowTitle("Generate structure")
        self._form = QFormLayout(self)
        self._kind = QComboBox(self)
        self._kind.setObjectName("generator_kind")
        for text, kind in (
            ("Continuous beam", "beam"),
            ("Frame with bays and storeys", "frame"),
            ("Frame with pitched roof", "gable"),
            ("Truss", "truss"),
        ):
            self._kind.addItem(text, kind)
        self._form.addRow("Structure", self._kind)
        self._fields: dict[str, QWidget] = {}
        for key, label, value in (
            ("spans", "Spans (m)", "2*5"),
            ("bays", "Bay widths (m)", "2*6"),
            ("storeys", "Storey heights (m)", "2*3.5"),
            ("span", "Span (m)", 12.0),
            ("eaves", "Eaves height (m)", 4.0),
            ("ridge", "Ridge height above base (m)", 6.0),
            ("height", "Height (m)", 1.5),
            ("panels", "Panels", 6),
            ("nodes", "Nodes", (("Continuous chords", False), ("All hinged", True))),
            ("base", "Column bases", (("Fixed", "fixed"), ("Pinned", "pinned"))),
            ("x", "Left end x (m)", 0.0),
            ("level", "Height of the base (m)", 0.0),
        ):
            self._add_field(key, label, value)
        note = QLabel(
            "Separate lengths by ; and write equal ones as 3*5. Existing nodes at the "
            "same place are used. Material and section: default."
        )
        note.setWordWrap(True)
        self._form.addRow(note)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            self,
        )
        buttons.accepted.connect(self._apply)
        buttons.rejected.connect(self.reject)
        self._form.addRow(buttons)
        self._kind.currentIndexChanged.connect(self._show_fields)
        self._show_fields()

    def _add_field(self, key: str, label: str, value: str | float | tuple) -> None:
        if isinstance(value, tuple):
            field = QComboBox(self)
            for text, data in value:
                field.addItem(text, data)
        elif isinstance(value, str):
            field = QLineEdit(value, self)
        elif isinstance(value, int):
            field = QSpinBox(self)
            field.setRange(2, 100)
            field.setValue(value)
        else:
            field = FormulaSpinBox(self)
            field.setDecimals(6)
            field.setRange(-1e6, 1e6)
            field.setValue(value)
        field.setObjectName(f"generator_{key}")
        self._fields[key] = field
        self._form.addRow(label, field)

    def _show_fields(self) -> None:
        used = (*_FIELDS[self._kind.currentData()], "x", "level")
        for key, field in self._fields.items():
            self._form.setRowVisible(field, key in used)

    def _structure(self) -> Structure:
        fields = self._fields
        kind = self._kind.currentData()
        if kind == "beam":
            return continuous_beam(_numbers(fields["spans"].text(), "Spans"))
        base = fields["base"].currentData()
        if kind == "frame":
            return frame(
                _numbers(fields["bays"].text(), "Bay widths"),
                _numbers(fields["storeys"].text(), "Storey heights"),
                base,
            )
        span = fields["span"].value()
        if kind == "gable":
            return gable_frame(
                span, fields["eaves"].value(), fields["ridge"].value(), base
            )
        return truss(
            span,
            fields["height"].value(),
            fields["panels"].value(),
            fields["nodes"].currentData(),
        )

    def _apply(self) -> None:
        origin = self._fields["x"].value(), self._fields["level"].value()
        try:
            result = add_structure(self._script, self._structure(), origin)
        except (TypeError, ValueError) as error:
            QMessageBox.warning(self, "Generate structure", str(error))
            return
        self._accept_result(*result)
        self.accept()
