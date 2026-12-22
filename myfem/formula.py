# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 01:25 CET: Claude Opus 5.6: Evaluates formulas in input fields
# 2026-12-22 02:11 CET: Claude Opus 5.6: Adds tau, π, and τ
# 2026-12-22 02:21 CET: Claude Opus 5.6: Writes angles as multiples of pi
# 2026-12-22 02:26 CET: Claude Opus 5.6: Makes zeros such as sin(pi) exact

"""Evaluate arithmetic formulas such as ``5*2.5^2/8`` without executing code."""

import ast
import math
import operator
from collections.abc import Callable
from fractions import Fraction

_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}
_CONSTANTS = {"pi": math.pi, "π": math.pi, "tau": math.tau, "τ": math.tau}


def _without_noise(function: Callable[[float], float]) -> Callable[[float], float]:
    """Return a function whose zeros are exact, such as ``sin(pi)``."""

    def rounded(angle: float) -> float:
        value = function(angle)
        return 0.0 if abs(value) < 1e-14 else value

    return rounded


# Angles are in radians, as everywhere in MyFEM; rad(30) converts degrees.
_FUNCTIONS = {
    "sqrt": math.sqrt,
    "sin": _without_noise(math.sin),
    "cos": _without_noise(math.cos),
    "tan": _without_noise(math.tan),
    "asin": math.asin,
    "acos": math.acos,
    "atan": math.atan,
    "rad": math.radians,
    "deg": math.degrees,
    "abs": abs,
}
_MAX_LENGTH = 200
_DENOMINATORS = (1, 2, 3, 4, 5, 6, 8, 9, 10, 12, 15, 16, 18, 20, 24, 36)


def evaluate_formula(text: str) -> float:
    """Return the value of a formula, or raise ValueError with the reason.

    Both ``.`` and ``,`` are decimal separators; ``^`` and ``**`` are powers. A
    leading ``=`` is allowed.
    """
    source = text.strip().removeprefix("=").strip()
    if not source:
        raise ValueError("The field is empty")
    if len(source) > _MAX_LENGTH:
        raise ValueError("The formula is too long")
    try:
        tree = ast.parse(source.replace(",", ".").replace("^", "**"), mode="eval")
        value = _evaluate(tree.body)
    except SyntaxError, RecursionError, MemoryError:
        raise ValueError(f"{source!r} is not a complete formula") from None
    except ZeroDivisionError:
        raise ValueError("Division by zero") from None
    except OverflowError:
        raise ValueError("The result is too large") from None
    if not math.isfinite(value):
        raise ValueError("The result is not a finite number")
    return value


def _evaluate(node: ast.expr) -> float:
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return float(node.value)
    if isinstance(node, ast.Name) and node.id in _CONSTANTS:
        return _CONSTANTS[node.id]
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = _evaluate(node.operand)
        return -value if isinstance(node.op, ast.USub) else value
    if isinstance(node, ast.BinOp):
        left, right = _evaluate(node.left), _evaluate(node.right)
        if isinstance(node.op, ast.Pow):
            return math.pow(left, right)
        if type(node.op) in _OPERATORS:
            return _OPERATORS[type(node.op)](left, right)
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id in _FUNCTIONS
        and len(node.args) == 1
        and not node.keywords
    ):
        return float(_FUNCTIONS[node.func.id](_evaluate(node.args[0])))
    raise ValueError(
        "Formulas may contain numbers, + - * / ^, brackets, pi, tau, and "
        + ", ".join(_FUNCTIONS)
    )


def multiple_of_pi(angle: float, tolerance: float = 6e-10) -> Fraction | None:
    """Return angle / pi if it is a simple fraction, else None."""
    for denominator in _DENOMINATORS:
        numerator = round(angle / math.pi * denominator)
        if abs(angle - numerator * math.pi / denominator) <= tolerance:
            return Fraction(numerator, denominator)
    return None


def pi_text(angle: float, tolerance: float = 6e-10) -> str | None:
    """Return simple fractions of pi as a formula such as ``3*pi/4``, else None."""
    fraction = multiple_of_pi(angle, tolerance)
    if fraction is None:
        return None
    factor = {1: "", -1: "-"}.get(fraction.numerator, f"{fraction.numerator}*")
    below = "" if fraction.denominator == 1 else f"/{fraction.denominator}"
    return f"{factor}pi{below}"


def angle_text(angle: float) -> str:
    """Return an angle in rad as written into scripts, such as ``pi/2`` or ``0.4``."""
    return pi_text(angle, 1e-12) or format(angle, ".15g")
