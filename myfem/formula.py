# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 01:25 CET: Claude Opus 5.6: Evaluates formulas in input fields
# 2026-12-22 02:11 CET: Claude Opus 5.6: Adds tau, π, and τ

"""Evaluate arithmetic formulas such as ``5*2.5^2/8`` without executing code."""

import ast
import math
import operator

_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}
_CONSTANTS = {"pi": math.pi, "π": math.pi, "tau": math.tau, "τ": math.tau}
# Angles are in radians, as everywhere in MyFEM; rad(30) converts degrees.
_FUNCTIONS = {
    "sqrt": math.sqrt,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "asin": math.asin,
    "acos": math.acos,
    "atan": math.atan,
    "rad": math.radians,
    "deg": math.degrees,
    "abs": abs,
}
_MAX_LENGTH = 200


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
