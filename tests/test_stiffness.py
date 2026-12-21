# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 00:38 CET: Claude Opus 5.6: Checks beam stiffness matrices

"""Beam stiffness matrices against the textbook coefficients."""

import numpy as np
import pytest

from myfem.script import compile_commands
from myfem.stiffness import beam_stiffness, stiffness_labels

E, A, I_YY, LENGTH = 210e9, 0.01, 1e-4, 4.0
COMMANDS = (
    f"material steel E={E} G=80E9 nu=0.3 rho=0\n"
    f"section S A={A} I_yy={I_YY} I_zz=2e-4 I_T=1e-6\n"
    f"node N1 x=0 z=0\nnode N2 x=0 z=-{LENGTH}\nbeam C1 N1 N2"
)
LOCAL, GLOBAL = stiffness_labels("local"), stiffness_labels("global")


def test_local_matrix_has_the_textbook_coefficients() -> None:
    matrix = beam_stiffness(compile_commands(COMMANDS), "C1", "local")
    shear, bending = LOCAL.index("Dz start"), LOCAL.index("Ry start")
    assert matrix == pytest.approx(matrix.T)
    assert matrix[0, 0] == pytest.approx(E * A / LENGTH)
    assert matrix[shear, shear] == pytest.approx(12 * E * I_YY / LENGTH**3)
    assert matrix[bending, bending] == pytest.approx(4 * E * I_YY / LENGTH)
    assert abs(matrix[shear, bending]) == pytest.approx(6 * E * I_YY / LENGTH**2)


def test_hinge_reduces_the_stiffness() -> None:
    model = compile_commands(f"{COMMANDS} release_end=Ry")
    matrix = beam_stiffness(model, "C1", "local")
    shear, bending = LOCAL.index("Dz start"), LOCAL.index("Ry start")
    assert matrix[shear, shear] == pytest.approx(3 * E * I_YY / LENGTH**3)
    assert matrix[bending, bending] == pytest.approx(3 * E * I_YY / LENGTH)
    assert not np.any(matrix[LOCAL.index("Ry end")])


def test_global_matrix_of_a_column_is_axially_stiff_in_z() -> None:
    matrix = beam_stiffness(compile_commands(COMMANDS), "C1", "global")
    vertical, horizontal = GLOBAL.index("DZ start"), GLOBAL.index("DX start")
    assert matrix[vertical, vertical] == pytest.approx(E * A / LENGTH)
    assert matrix[horizontal, horizontal] == pytest.approx(12 * E * I_YY / LENGTH**3)


def test_unknown_beam_is_reported() -> None:
    with pytest.raises(ValueError, match="Unknown beam 'B9'"):
        beam_stiffness(compile_commands(COMMANDS), "B9", "local")
