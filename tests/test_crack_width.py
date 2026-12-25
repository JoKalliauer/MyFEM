# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 19:40 CET: Claude Opus 5.6: Checks crack widths against the equations of EN 1992-1-1

"""Crack widths by EN 1992-1-1, 7.3.4."""

import math
import struct

import pytest

from myfem.condim_export import ConcreteDesign
from myfem.crack_width import (
    BarRow,
    CrackInput,
    bar_row,
    edge_area,
    edge_crack,
    mean_strengths,
)
from myfem.inca2_export import Bar, Inca2Section, LoadCase, inca2_file
from myfem.script import compile_commands

_RECTANGLE = {"type": "rectangle", "b": 0.3, "h": 0.5}


def _bending_plane(moment: float, area: float) -> tuple[float, float, float]:
    """Return the strain plane and stress of the cracked rectangle, closed form."""
    b, d = 300, 450
    n = 200_000 / mean_strengths(30)[1]
    k = n * area / b
    x = -k + math.sqrt(k * k + 2 * k * d)
    stress = moment / (area * (d - x / 3))
    slope = stress / 200_000 / (d - x)  # per mm
    return slope * (250 - x) * 1000, slope * 1e6, stress


@pytest.mark.parametrize(
    ("diameter", "count", "spacing", "width"),
    # Calculated by hand for M = 135 kNm, C30/37, and d1 = 50 mm. In the first case:
    # x = 116.7 mm, h_c,ef = 125 mm, s_r,max = 244.3 mm, sigma_s = 326.6 N/mm².
    [(16, 5, 50, 0.3375), (16, 3, 100, 0.7100)],
)
def test_rectangle_in_bending(diameter, count, spacing, width) -> None:
    area = count * math.pi * diameter**2 / 4
    middle, slope, stress = _bending_plane(135e6, area)
    row = BarRow(count, spacing, area / 100, diameter)
    crack = edge_crack(_RECTANGLE, False, 1, (middle, slope), row, 0.05, 30)
    assert crack.stress == pytest.approx(stress)
    assert crack.width == pytest.approx(width, rel=1e-3)
    # The same section upside down, and no crack on its compressed side.
    turned = edge_crack(_RECTANGLE, False, -1, (middle, -slope), row, 0.05, 30)
    assert turned.width == pytest.approx(crack.width)
    assert edge_crack(_RECTANGLE, False, -1, (middle, slope), row, 0.05, 30) is None


def test_pure_tension_uses_k2_of_one() -> None:
    row = BarRow(4, 66.7, 10.0, 16)
    crack = edge_crack(_RECTANGLE, False, 1, (1.0, 0.0), row, 0.05, 30)
    ratio = 1000 / (300 * 125)
    tension, modulus = mean_strengths(30)
    spacing = 3.4 * 42 + 0.8 * 1.0 * 0.425 * 16 / ratio
    strain = (200 - 0.4 * tension / ratio * (1 + 200_000 / modulus * ratio)) / 200_000
    assert crack.width == pytest.approx(spacing * max(strain, 0.6 * 200 / 200_000))


def test_wide_spacing_uses_the_depth_of_the_crack() -> None:
    middle, slope, stress = _bending_plane(30e6, 402)
    row = BarRow(2, 251, 4.02, 16)
    crack = edge_crack(_RECTANGLE, False, 1, (middle, slope), row, 0.05, 30)
    x = 250 - middle / slope * 1000
    # Here the smallest strain, 60 % of that of the bars, governs.
    assert crack.width == pytest.approx(1.3 * (500 - x) * 0.6 * stress / 200_000)


def test_concrete_values_of_table_3_1() -> None:
    assert mean_strengths(30) == pytest.approx((2.9, 33_000), rel=0.01)
    assert mean_strengths(60) == pytest.approx((4.4, 39_000), rel=0.02)


def test_edge_area_of_a_t_beam() -> None:
    text = (
        "model 2D xz x=right z=down\nmaterial C30/37 E=33E9 G=13.75E9 nu=0.2 rho=25000\n"
        "section T shape=rectangles rectangles=1,0.15,0,-0.2;0.3,0.4,0,0.075\n"
        "node A x=0 z=0\nnode B x=1 z=0\nbeam B1 A B\nsupport A DX=true DZ=true RY=true\n"
    )
    shape = compile_commands(text)["sections"][0]["shape"]
    assert edge_area(shape, False, 1, 0.1) == pytest.approx(0.03)
    assert edge_area(shape, False, -1, 0.1) == pytest.approx(0.1)
    assert edge_area(shape, False, -1, 0.2) == pytest.approx(0.15 + 0.3 * 0.05)
    assert edge_area(_RECTANGLE, True, 1, 0.1) == pytest.approx(0.05)


def test_bars_of_one_side() -> None:
    needed = bar_row(CrackInput(("G",)), 9.63, [200.0])
    assert (needed.count, needed.spacing) == (5, 50)
    assert needed.area == pytest.approx(5 * math.pi * 0.64)
    assert needed.fits and not BarRow(8, 28.6, 16, 16).fits
    assert bar_row(CrackInput(("G",)), 0.0, [200.0]) is None
    spaced = bar_row(CrackInput(("G",), 12, spacing=100), 0.0, [900.0])
    assert (spaced.count, spaced.spacing) == (10, 100)
    given = bar_row(CrackInput(("G",), 20, area=15), 1.0, [200.0])
    assert (given.count, given.area) == (5, 15)
    with pytest.raises(ValueError, match="positive"):
        CrackInput(("G",), 0)


def test_inca2_file_with_the_materials_of_a_crack() -> None:
    case = (LoadCase("", 0, 135, 0),)
    item = Inca2Section("R", "C30/37", "B1", _RECTANGLE, "C30/37", 0, 0, case)
    design = ConcreteDesign(load_factor=1.0)
    data = inca2_file(item, design, (Bar(0, 0.2, 10.0),), cracked=True)
    concrete = data.index(b"C30/37, cracked") + 40
    assert data[concrete] == 1
    curves = struct.unpack_from("<16d", data, concrete + 6)
    assert curves[0] / curves[1] * 1000 == pytest.approx(mean_strengths(30)[1] * 1000)
    assert curves[10] == 0  # no tension
    steel = data.index(b"BSt 550, elastic") + 40
    curves = struct.unpack_from("<16d", data, steel + 6)
    assert curves[10] / curves[11] == pytest.approx(200e6 / 1000)
