# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 01:27 CET: Claude Opus 5.6: Adds a number field that accepts formulas

"""Number field that accepts formulas."""

from PySide6.QtGui import QValidator
from PySide6.QtWidgets import QDialog, QDoubleSpinBox, QPushButton, QWidget

from myfem.formula import evaluate_formula

_HINT = "Formulas are allowed, such as 5*2.5^2/8 or 3*sin(rad(30))"
_INVALID_STYLE = "QDoubleSpinBox { background-color: #ffd6d6; color: #000000; }"


class FormulaSpinBox(QDoubleSpinBox):
    """Spin box that replaces a formula by its value when the entry is finished.

    While an entry is invalid, the field is red and the dialog cannot be confirmed.
    Otherwise Qt would silently return to the previous value.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._error = ""
        self._blocked: list[QPushButton] = []
        self.setToolTip(_HINT)
        self.lineEdit().textChanged.connect(self._check)
        self.editingFinished.connect(self._show_value)

    def setToolTip(self, text: str) -> None:
        """Set the tool tip; it always mentions formulas."""
        super().setToolTip(text if _HINT in text else f"{text}\n{_HINT}")

    def error(self) -> str:
        """Return why the current text is invalid, or an empty string."""
        return self._error

    def _formula(self, text: str) -> str:
        return text.removeprefix(self.prefix()).removesuffix(self.suffix()).strip()

    def _reason(self, text: str) -> str:
        try:
            value = evaluate_formula(self._formula(text))
        except ValueError as error:
            return str(error)
        if not self.minimum() <= value <= self.maximum():
            return f"The value must be from {self.minimum():g} to {self.maximum():g}"
        return ""

    def validate(self, text: str, position: int) -> tuple[QValidator.State, str, int]:
        """Allow any text while typing; accept it if it is a valid formula."""
        state = (
            QValidator.State.Intermediate
            if self._reason(text)
            else QValidator.State.Acceptable
        )
        return state, text, position

    def valueFromText(self, text: str) -> float:
        """Return the value of a number or formula."""
        try:
            return evaluate_formula(self._formula(text))
        except ValueError:
            return self.value()

    def textFromValue(self, value: float) -> str:
        """Return the number without trailing zeros."""
        text, point = super().textFromValue(value), self.locale().decimalPoint()
        return text.rstrip("0").removesuffix(point) if point in text else text

    def _show_value(self) -> None:
        """Replace a finished formula by its value."""
        if not self._error:
            text = f"{self.prefix()}{self.textFromValue(self.value())}{self.suffix()}"
            if self.lineEdit().text() != text:
                self.lineEdit().setText(text)

    def _check(self, text: str) -> None:
        error = self._reason(text)
        if error == self._error:
            return
        self._error = error
        self.setStyleSheet(_INVALID_STYLE if error else "")
        window = self.window()
        if not isinstance(window, QDialog):
            return
        if error and not self._blocked:
            self._blocked = [
                button
                for button in window.findChildren(QPushButton)
                if button.isEnabled()
                and button.text().replace("&", "") not in ("Cancel", "Close")
            ]
        for button in self._blocked:
            others = window.findChildren(FormulaSpinBox)
            button.setEnabled(not any(field.error() for field in others))
        if not error:
            self._blocked = []
