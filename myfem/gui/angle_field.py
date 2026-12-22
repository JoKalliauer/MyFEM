# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 02:11 CET: Claude Opus 5.6: Enters angles in rad, degrees, gon, or full turns

"""Number field for angles with a choice of units."""

import math
from fractions import Fraction

from PySide6.QtWidgets import QComboBox

from myfem.gui.number_field import FormulaSpinBox

# Key in the settings: (name, size in rad, step of the arrow buttons in rad).
ANGLE_UNITS = {
    "rad": ("rad", 1.0, math.pi / 12),
    "deg": ("°", math.pi / 180, math.pi / 12),
    "gon": ("gon", math.pi / 200, math.pi / 20),
    "tau": ("τ (full turn)", 2 * math.pi, math.pi / 12),
}
_DENOMINATORS = (1, 2, 3, 4, 5, 6, 8, 9, 10, 12, 15, 16, 18, 20, 24, 36)
_DECIMALS = 9


def multiple_of_pi(angle: float, tolerance: float = 6e-10) -> Fraction | None:
    """Return angle / pi if it is a simple fraction, else None."""
    for denominator in _DENOMINATORS:
        numerator = round(angle / math.pi * denominator)
        if abs(angle - numerator * math.pi / denominator) <= tolerance:
            return Fraction(numerator, denominator)
    return None


def snapped(angle: float) -> float:
    """Return a multiple of pi/2 if the angle in rad agrees to two decimals.

    Both neighbours count: 1.57 up to 1.58 become pi/2. Zero stays exact.
    """
    exact = round(angle / (math.pi / 2)) * math.pi / 2
    size, hundreds = abs(angle), abs(exact) * 100
    if math.floor(hundreds) - 1e-9 <= size * 100 <= math.ceil(hundreds) + 1e-9:
        return exact
    return angle


class AngleSpinBox(FormulaSpinBox):
    """Angle field that keeps exact multiples of pi and shows them in rad."""

    _unit = "rad"
    # Shown value and exact angle in rad of the last value set by the program.
    _given: tuple[float, float] | None = None

    def __init__(self, angle: float = 0.0, unit: str = "rad") -> None:
        super().__init__()
        self._unit = unit
        self.setDecimals(_DECIMALS)
        self.setRange(-1e6, 1e6)
        self.setToolTip(
            "In rad, multiples of pi/2 need two decimals only: 1.57 becomes pi/2"
        )
        self.set_radians(angle)

    def set_unit(self, unit: str) -> None:
        """Show the same angle in another unit."""
        angle = self.radians()
        self._unit = unit
        self.set_radians(angle)

    def set_radians(self, angle: float) -> None:
        """Set the angle in rad."""
        self._given = None
        self.setValue(angle / ANGLE_UNITS[self._unit][1])
        self._given = (self.value(), angle)
        self._show_value()

    def radians(self) -> float:
        """Return the angle in rad, exact for simple fractions of pi."""
        value = self.value()
        if self._given is not None and value == self._given[0]:
            return self._given[1]
        size = ANGLE_UNITS[self._unit][1]
        fraction = multiple_of_pi(value * size, max(6e-10 * size, 1e-12))
        if fraction is None:
            return value * size
        return fraction.numerator * math.pi / fraction.denominator

    def stepBy(self, steps: int) -> None:
        """Turn by simple fractions of pi."""
        self.set_radians(self.radians() + steps * ANGLE_UNITS[self._unit][2])

    def valueFromText(self, text: str) -> float:
        """Return the entry; in rad, it snaps to multiples of pi/2."""
        if self._given is not None:
            shown = self.textFromValue(self._given[0])
            if self._formula(text) == shown:
                return self._given[0]
        value = super().valueFromText(text)
        return snapped(value) if self._unit == "rad" else value

    def textFromValue(self, value: float) -> str:
        """Return simple fractions of pi such as ``3*pi/4``, else the number."""
        fraction = multiple_of_pi(value) if self._unit == "rad" else None
        if fraction is None:
            return super().textFromValue(value)
        factor = {1: "", -1: "-"}.get(fraction.numerator, f"{fraction.numerator}*")
        below = "" if fraction.denominator == 1 else f"/{fraction.denominator}"
        return f"{factor}pi{below}"


def angle_unit_box(fields: list[AngleSpinBox], unit: str) -> QComboBox:
    """Return a selection that changes the unit of all given fields."""
    box = QComboBox()
    for key, (name, _, _) in ANGLE_UNITS.items():
        box.addItem(name, key)
    box.setCurrentIndex(box.findData(unit))

    def change() -> None:
        for field in fields:
            field.set_unit(box.currentData())

    box.currentIndexChanged.connect(change)
    return box
