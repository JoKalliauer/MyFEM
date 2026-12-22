# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 23:45 CET: Claude Opus 5.6: Writes cross sections as DXF files for INCA2

"""Write cross sections as DXF files for INCA2.

INCA2 (https://www.u-pfeiffer.de/inca2/inca2-09.html) designs any cross section. Its
DXF import (chapter 2.11 of its manual) reads only polylines and makes a polygon of
each. INCA2 shows y to the left and z down, and its N, My, and Mz have the signs of
MyFEM. The origin is the centroid, to which the internal forces of MyFEM refer.
"""

import math
import re

from myfem.section_shapes import Point, shape_centroid, shape_outlines

_MAX_POINTS = 99  # per polygon; INCA2 rejects 100, although its message allows it


def section_files(model: dict[str, object]) -> tuple[dict[str, str], list[str]]:
    """Return the DXF text for each section name, and why others are left out."""
    files: dict[str, str] = {}
    skipped = []
    for section in model["sections"]:
        if "shape" not in section:
            skipped.append(f"{section['id']}: no shape with dimensions")
            continue
        try:
            files[section["id"]] = section_dxf(section["shape"])
        except ValueError as error:
            skipped.append(f"{section['id']}: {error}")
    return files, skipped


def section_dxf(shape: dict[str, object]) -> str:
    """Return a DXF file in metres with one closed polyline for each part.

    Joined rectangles stay separate, so a box needs no hole.
    """
    y0, z0 = shape_centroid(shape)
    outlines = shape_outlines(shape)
    if shape["type"] == "circle":
        outlines = [_with_circle_area(outlines[0], shape["d"])]
    codes: list[tuple[int, object]] = [(0, "SECTION"), (2, "ENTITIES")]
    for outline in outlines:
        if len(outline) > _MAX_POINTS:
            raise ValueError(f"INCA2 allows at most {_MAX_POINTS} points per polygon")
        codes += [(0, "LWPOLYLINE"), (8, "0"), (90, len(outline)), (70, 1)]
        for y, z in outline:
            codes += [(10, _number(y0 - y)), (20, _number(z0 - z))]
    codes += [(0, "ENDSEC"), (0, "EOF")]
    return "".join(f"{code:>3}\r\n{value}\r\n" for code, value in codes)


def file_names(stem: str, sections: list[str]) -> dict[str, str]:
    """Return a different file name for each section, valid on all systems."""
    names: dict[str, str] = {}
    used: set[str] = set()
    for section in sections:
        base = f"{stem}_{re.sub(r'[^\w.+-]+', '_', section)}"
        name, number = base, 2
        while name.casefold() in used:
            name, number = f"{base}_{number}", number + 1
        used.add(name.casefold())
        names[section] = f"{name}.dxf"
    return names


def _with_circle_area(outline: list[Point], diameter: float) -> list[Point]:
    """Enlarge an inscribed polygon slightly, so that it has the area of the circle."""
    count = len(outline)
    area = count / 2 * math.sin(math.tau / count) * (diameter / 2) ** 2
    factor = math.sqrt(math.pi * diameter**2 / 4 / area)
    return [(y * factor, z * factor) for y, z in outline]


def _number(value: float) -> str:
    return f"{round(value, 9) + 0.0:.9f}"  # no "-0.0"
