# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 09:38 CET: Claude Opus 5.6: Edits and draws section shapes
# 2026-12-23 00:50 CET: Claude Opus 5.6: Adds the bars of circles

"""Input fields and drawing for the shape of a cross section."""

from PySide6.QtCore import QPointF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPaintEvent, QPen, QPolygonF
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QLabel,
    QPlainTextEdit,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from myfem.gui.number_field import FormulaSpinBox
from myfem.section_shapes import (
    BAR_FIELDS,
    SHAPE_FIELDS,
    bar_points,
    shape_centroid,
    shape_from_options,
    shape_options,
    shape_outlines,
    shape_properties,
)

_LABELS = {
    "": "Values (A, I, ...)",
    "rectangle": "Rectangle",
    "circle": "Circle",
    "rectangles": "Several rectangles",
    "polygon": "Polygon",
}
_SIZES = {
    "b": ("Width b along y (m)", 0.3),
    "h": ("Height h along z (m)", 0.5),
    "d": ("Diameter d (m)", 0.4),
    "bars": ("Reinforcing bars (0: none)", 0),
    "bar_d": ("Bar diameter (m)", 0.02),
    "bar_distance": ("Concrete edge to bar centre (m)", 0.05),
}
_LISTS = {
    "rectangles": (
        "One rectangle per line: b, h, y, z in m; y and z are its centre",
        "1.0, 0.2, 0, 0.1\n0.3, 0.5, 0, 0.45",
    ),
    "points": (
        "One corner per line, in order around the section: y, z in m",
        "0, 0\n0.3, 0\n0.3, 0.5\n0, 0.5",
    ),
}
_VIEW_HINTS = {
    "xz": "Seen along the beam. In the x-z view, z is in the drawing plane, "
    "so the size along z is the visible height.",
    "xy": "Seen along the beam. In the x-y view, y is in the drawing plane, "
    "so the size along y is the visible height.",
}


class _Preview(QWidget):
    """Draws a shape with the local axes through its centroid."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self._shape: dict[str, object] | None = None
        self.setMinimumSize(240, 200)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def show_shape(self, shape: dict[str, object] | None) -> None:
        self._shape = shape
        self.update()

    def paintEvent(self, _event: QPaintEvent) -> None:
        """Draw y to the right and z down, as seen along the beam."""
        if self._shape is None:
            return
        outlines = shape_outlines(self._shape)
        ys, zs = zip(*(point for outline in outlines for point in outline))
        margin = 28
        scale = min(
            (self.width() - 2 * margin) / (max(ys) - min(ys)),
            (self.height() - 2 * margin) / (max(zs) - min(zs)),
        )
        middle = (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2

        def place(y: float, z: float) -> QPointF:
            return QPointF(
                self.width() / 2 + (y - middle[0]) * scale,
                self.height() / 2 + (z - middle[1]) * scale,
            )

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(self.palette().text().color(), 1.5))
        painter.setBrush(QColor(120, 150, 190, 110))
        for outline in outlines:
            painter.drawPolygon(QPolygonF([place(*point) for point in outline]))
        center = place(*shape_centroid(self._shape))
        if bars := bar_points(self._shape):
            radius = self._shape["bar_d"] / 2 * scale
            painter.setBrush(self.palette().text())
            for point in bars:
                painter.drawEllipse(place(*point), radius, radius)
        painter.setPen(QPen(QColor("#c62828"), 1.5))
        for name, along, side in (("y", (1, 0), (0, 1)), ("z", (0, 1), (1, 0))):
            tip = center + 42 * QPointF(*along)
            painter.drawLine(center, tip)
            for sign in (-1, 1):
                painter.drawLine(
                    tip, tip - 7 * QPointF(*along) + 4 * sign * QPointF(*side)
                )
            painter.drawText(tip + QPointF(5, 5) + 8 * QPointF(*along), name)


class SectionShapeEditor(QWidget):
    """Choose a shape and enter its dimensions."""

    changed = Signal()

    def __init__(self, view_plane: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._loading = False
        self.kind_box = QComboBox(self)
        self.kind_box.setObjectName("section_shape")
        for kind, label in _LABELS.items():
            self.kind_box.addItem(label, kind)
        self._form = QFormLayout()
        self._form.addRow("Shape", self.kind_box)
        self._sizes: dict[str, FormulaSpinBox] = {}
        for key, (label, value) in _SIZES.items():
            field = FormulaSpinBox(self)
            field.setObjectName(f"section_{key}")
            field.setDecimals(0 if key == "bars" else 6)
            field.setRange(0, 1000)
            field.setValue(value)
            field.valueChanged.connect(self._update)
            self._sizes[key] = field
            self._form.addRow(label, field)
        self._lists: dict[str, QPlainTextEdit] = {}
        for key, (hint, value) in _LISTS.items():
            field = QPlainTextEdit(value, self)
            field.setObjectName(f"section_{key}")
            field.setFixedHeight(110)
            field.setToolTip(
                f"{hint}.\nUse decimal points; formulas such as 0.3/2 are allowed"
            )
            field.textChanged.connect(self._update)
            self._lists[key] = field
            label = QLabel(hint, self)
            label.setWordWrap(True)
            self._form.addRow(label)
            self._form.addRow(field)
        self._hint = QLabel(_VIEW_HINTS[view_plane], self)
        self._hint.setWordWrap(True)
        self._message = QLabel(self)
        self._message.setObjectName("section_shape_message")
        self._message.setWordWrap(True)
        self._message.setStyleSheet("color: #c62828")
        self._preview = _Preview(self)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(self._form)
        layout.addWidget(self._message)
        layout.addWidget(self._preview, 1)
        layout.addWidget(self._hint)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.kind_box.currentIndexChanged.connect(self._update)
        self._update()

    def options(self) -> dict[str, str]:
        """Return the script options of the entered shape; empty for plain values."""
        kind = self.kind_box.currentData()
        if not kind:
            return {}
        options = {"shape": kind}
        for key in SHAPE_FIELDS[kind]:
            if key in self._sizes:
                options[key] = f"{self._sizes[key].value():.15g}"
            else:
                lines = self._lists[key].toPlainText().splitlines()
                rows = ["".join(line.split()).strip(";") for line in lines]
                options[key] = ";".join(row for row in rows if row)
        if kind == "circle" and self._sizes["bars"].value():
            for key in BAR_FIELDS:
                options[key] = f"{self._sizes[key].value():.15g}"
        return options

    def properties(self) -> dict[str, float]:
        """Return the properties of the entered shape, or raise ValueError."""
        options = self.options()
        return shape_properties(shape_from_options(options["shape"], options))

    def error(self) -> str:
        """Return why the entered shape is impossible, or an empty string."""
        try:
            if self.options():
                self.properties()
        except ValueError as error:
            return str(error)
        return ""

    def set_shape(
        self, shape: dict[str, object] | None, written: dict[str, str] | None = None
    ) -> None:
        """Show a shape, with lists as they are written in the script."""
        self._loading = True
        if shape is None:
            self.kind_box.setCurrentIndex(0)
        else:
            texts = shape_options(shape) | (written or {})
            for key in BAR_FIELDS:
                self._sizes[key].setValue(shape.get(key, _SIZES[key][1]))
            for key in SHAPE_FIELDS[shape["type"]]:
                if key in self._sizes:
                    self._sizes[key].setValue(shape[key])
                else:
                    rows = texts[key].strip("; ").split(";")
                    self._lists[key].setPlainText(
                        "\n".join(
                            ", ".join(part.strip() for part in row.split(","))
                            for row in rows
                        )
                    )
            self.kind_box.setCurrentIndex(self.kind_box.findData(shape["type"]))
        self._loading = False
        self._update()

    def _update(self) -> None:
        if self._loading:
            return
        kind = self.kind_box.currentData()
        fields = SHAPE_FIELDS.get(kind, ())
        if kind == "circle":
            fields += BAR_FIELDS if self._sizes["bars"].value() else ("bars",)
        for key, field in self._sizes.items():
            self._form.setRowVisible(field, key in fields)
        for key, field in self._lists.items():
            row, _ = self._form.getWidgetPosition(field)
            self._form.setRowVisible(row, key in fields)
            self._form.setRowVisible(row - 1, key in fields)
        shape = None
        text = self.error()
        if kind and not text:
            options = self.options()
            shape = shape_from_options(kind, options)
            product = shape_properties(shape).get("I_yz")
            if product:
                text = (
                    f"I_yz = {product:.4g} m⁴: y and z are not the principal axes. "
                    "MyFEM ignores I_yz, so the results only hold if the beam is held "
                    "sideways along its length."
                )
        self._message.setText(text)
        self._message.setVisible(bool(text))
        self._preview.show_shape(shape)
        self._preview.setVisible(bool(kind))
        self._hint.setVisible(bool(kind))
        self.changed.emit()
