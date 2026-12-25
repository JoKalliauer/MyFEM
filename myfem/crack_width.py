# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 19:30 CET: Claude Opus 5.6: Calculates crack widths directly by EN 1992-1-1, 7.3.4

"""Crack widths by the direct calculation of EN 1992-1-1:2004, 7.3.4.

All values that a National Annex may change are the recommended ones: k3 = 3.4 and
k4 = 0.425. The load is taken as long-term (kt = 0.4), the bars as ribbed (k1 = 0.8), and
the concrete as cracked with its full mean tensile strength. The strains in the crack
come from another program, such as INCA2.
"""

import math
from dataclasses import dataclass
from itertools import pairwise

from myfem.section_shapes import shape_centroid, shape_outlines

STEEL_E = 200_000.0  # N/mm²
_K1, _K3, _K4, _KT = 0.8, 3.4, 0.425, 0.4
_SMALLEST_GAP = 20.0  # mm between bars, EN 1992-1-1, 8.2


@dataclass(frozen=True)
class CrackInput:
    """The bars and combinations for the crack widths.

    ``spacing`` in mm or ``area`` in cm² describe the bars of each side. If both are 0,
    there are as many whole bars as the design requires.
    """

    combinations: tuple[str, ...]
    diameter: float = 16.0  # mm
    spacing: float = 0.0
    area: float = 0.0

    def __post_init__(self) -> None:
        if self.diameter <= 0 or self.spacing < 0 or self.area < 0:
            raise ValueError(
                "Diameter, spacing, and area of the bars must be positive."
            )


@dataclass(frozen=True)
class BarRow:
    """The bars of one side: their number, spacing in mm, and area in cm²."""

    count: int
    spacing: float
    area: float
    diameter: float

    @property
    def fits(self) -> bool:
        """Return whether the bars have enough space in one row."""
        gap = self.spacing - self.diameter
        return self.count < 2 or gap >= max(_SMALLEST_GAP, self.diameter) - 1e-6

    def __str__(self) -> str:
        text = f"{self.count} Ø{self.diameter:g}, s = {self.spacing:.0f} mm"
        return text if self.fits else f"{text} (too close for one row)"


@dataclass(frozen=True)
class Crack:
    """Crack width in mm and stress of the bars in N/mm² at the crack."""

    width: float
    stress: float


def bar_row(given: CrackInput, required: float, widths: list[float]) -> BarRow | None:
    """Return the bars of one side, or None if it needs none.

    ``required`` is the area in cm² from the design. ``widths`` are the distances in mm
    between the outer bars, one for each separate part of the edge.
    """
    one = math.pi * given.diameter**2 / 400
    if given.spacing:
        count = sum(math.ceil(w / given.spacing - 1e-6) + 1 for w in widths)
        area = count * one
    else:
        wanted = given.area or required
        if not wanted:
            return None
        count = max(math.ceil(wanted / one - 1e-6), 2 * len(widths))
        area = given.area or count * one
    gaps = max(count - len(widths), 1)
    return BarRow(count, sum(widths) / gaps, area, given.diameter)


def mean_strengths(f_ck: float) -> tuple[float, float]:
    """Return the mean tensile strength and modulus of concrete in N/mm², table 3.1."""
    f_cm = f_ck + 8
    tension = 0.3 * f_ck ** (2 / 3) if f_ck <= 50 else 2.12 * math.log(1 + f_cm / 10)
    return tension, 22_000 * (f_cm / 10) ** 0.3


def edge_area(shape: dict[str, object], turned: bool, sign: int, depth: float) -> float:
    """Return the area in m² that is at most ``depth`` from an edge of the section.

    The edge is that of +z, or of +y if ``turned``; ``sign`` = -1 is the opposite one.
    """
    outlines = [
        [(z, sign * y) if turned else (y, sign * z) for y, z in part]
        for part in shape_outlines(shape)
    ]
    limit = max(down for part in outlines for _, down in part) - depth
    total = 0.0
    for part in outlines:
        kept: list[tuple[float, float]] = []
        for a, b in pairwise([*part, part[0]]):
            if a[1] >= limit:
                kept.append(a)
            if (a[1] >= limit) != (b[1] >= limit):
                share = (limit - a[1]) / (b[1] - a[1])
                kept.append((a[0] + share * (b[0] - a[0]), limit))
        if kept:
            pairs = pairwise([*kept, kept[0]])
            total += abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in pairs)) / 2
    return total


def edge_crack(
    shape: dict[str, object],
    turned: bool,
    sign: int,
    plane: tuple[float, float],
    row: BarRow,
    distance: float,
    f_ck: float,
) -> Crack | None:
    """Return the crack at one edge, or None without tension in its bars.

    ``plane`` is the strain in per mille at the centroid and its slope per m towards +z,
    or towards +y if ``turned``. ``distance`` in m is from the edge to the bar centres.
    """
    index = 0 if turned else 1
    centre = shape_centroid(shape)[index]
    ends = [
        sign * (point[index] - centre)
        for part in shape_outlines(shape)
        for point in part
    ]
    height = max(ends) - min(ends)

    def strain(position: float) -> float:
        return plane[0] + plane[1] * sign * position

    edge, other = strain(max(ends)), strain(min(ends))
    stress = strain(max(ends) - distance) / 1000 * STEEL_E
    if stress <= 0 or edge <= 0:
        return None
    compressed = height * -other / (edge - other) if other < 0 else 0.0
    depth = min(2.5 * distance, height / 2)
    if other < 0:
        depth = min(depth, (height - compressed) / 3)
    ratio = row.area / (edge_area(shape, turned, sign, depth) * 1e4)
    k2 = (max(edge, other) + max(min(edge, other), 0.0)) / (2 * max(edge, other))
    tension, modulus = mean_strengths(f_ck)
    cover = distance * 1000 - row.diameter / 2
    if cover <= 0:
        raise ValueError("The edge distance is smaller than the radius of the bars.")
    if row.spacing > 5 * (cover + row.diameter / 2):
        spacing = 1.3 * (height - compressed) * 1000  # (7.14)
    else:
        spacing = _K3 * cover + _K1 * k2 * _K4 * row.diameter / ratio  # (7.11)
    stiffening = _KT * tension / ratio * (1 + STEEL_E / modulus * ratio)
    difference = max(stress - stiffening, 0.6 * stress) / STEEL_E  # (7.9)
    return Crack(spacing * difference, stress)
