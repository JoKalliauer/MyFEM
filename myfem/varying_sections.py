# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 05:21 CET: Claude Opus 5.6: Interpolates cross sections along beams
# 2026-12-25 21:36 CET: Claude Opus 5.6: Checks normal stresses and deflections

"""Cross sections that vary along a beam, such as haunches and tapered columns.

A beam with ``section_end`` changes from ``section`` to this one. The sections of
``sections_between`` divide it into parts of equal length.
"""

import math
from collections.abc import Sequence
from itertools import pairwise

from myfem.section_shapes import shape_properties

# Where shapes with dimensions change, their exact properties are calculated at this
# number of places between two given sections.
_STEPS = 6
_SAME_PLACE = 1e-6
_REQUIRED = ("A", "I_yy", "I_zz", "I_T")
_OPTIONAL = (
    *("I_w", "W_pl_y", "W_pl_z", "A_web", "A_Vy", "A_Vz"),
    *("W_el_y", "W_el_z"),
)


def section_names(beam: dict[str, object]) -> list[str]:
    """Return the sections of a beam from its start to its end."""
    if "section_end" not in beam:
        return [beam["section"]]
    return [beam["section"], *beam.get("sections_between", []), beam["section_end"]]


def validate_varying_sections(data: dict[str, object]) -> None:
    """Check the sections of all beams with a varying cross section."""
    sections = {item.get("id"): item for item in data.get("sections", [])}
    for beam in data.get("beams", []):
        between = beam.get("sections_between", [])
        kind = f"Beam {beam.get('id')!r}"
        if "section_end" not in beam:
            if between:
                raise ValueError(f"{kind} has sections_between, but no section_end")
            continue
        if not isinstance(between, list):
            raise TypeError(f"{kind} sections_between must be a list")
        names = section_names(beam)
        for name in names:
            if not isinstance(name, str) or name not in sections:
                raise ValueError(f"{kind} has the unknown section {name!r}")
            if sections[name].get("auto_generated"):
                raise ValueError(f"{kind} varies and needs defined cross sections")
        if beam.get("tension_only") or beam.get("compression_only"):
            raise ValueError(
                f"{kind} acts in tension or compression only and cannot have a "
                "varying cross section"
            )
        for key in ("A_Vy", "A_Vz"):
            if len({key in sections[name] for name in names}) > 1:
                raise ValueError(
                    f"{kind}: either all or none of its sections need {key}"
                )


def interpolate(
    first: dict[str, object], last: dict[str, object], share: float
) -> dict[str, float]:
    """Return the properties between two sections.

    Areas and radii of gyration change linearly. This is exact for a rectangle whose
    height or width changes linearly.
    """
    area = first["A"] * (1 - share) + last["A"] * share
    result = {"A": area}
    for key in (*_REQUIRED[1:], *_OPTIONAL):
        if key not in first or key not in last:
            continue
        if key.startswith("A_"):
            result[key] = first[key] * (1 - share) + last[key] * share
            continue
        power = 1 if key.startswith("W") else 2
        ratios = [max(item[key], 0.0) / item["A"] for item in (first, last)]
        low, high = (ratio ** (1 / power) for ratio in ratios)
        result[key] = area * (low * (1 - share) + high * share) ** power
    return result


def _between(first: object, last: object, share: float) -> object:
    """Interpolate all numbers of two shapes; raise ValueError if they differ."""
    if isinstance(first, dict) and isinstance(last, dict) and set(first) == set(last):
        return {key: _between(first[key], last[key], share) for key in first}
    if isinstance(first, (list, tuple)) and isinstance(last, (list, tuple)):
        return [_between(a, b, share) for a, b in zip(first, last, strict=True)]
    if first == last:
        return first
    if isinstance(first, (int, float)) and isinstance(last, (int, float)):
        return first * (1 - share) + last * share
    raise ValueError("The shapes differ")


def _concrete_shape(section: dict[str, object]) -> dict[str, object] | None:
    """Return the shape without bars, if it determines all properties."""
    if "shape" not in section:
        return None
    shape = {key: value for key, value in section["shape"].items() if "bar" not in key}
    known = shape_properties(shape)
    for key in (*_REQUIRED, *_OPTIONAL):
        if key in section and not math.isclose(
            section[key], known.get(key, math.inf), rel_tol=1e-9
        ):
            return None
    return shape


def section_table(given: Sequence[dict[str, object]]) -> list[dict[str, float]]:
    """Return the properties at places of equal distance along a beam."""
    shapes = [_concrete_shape(item) for item in given]
    table = []
    for index, (first, last) in enumerate(pairwise(given)):
        for step in range(_STEPS):
            share = step / _STEPS
            properties = interpolate(first, last, share)
            if step and None not in shapes[index : index + 2]:
                try:
                    shape = _between(shapes[index], shapes[index + 1], share)
                    properties = shape_properties(shape)
                except ValueError:
                    pass  # The number of corners differs, or outlines cross.
            table.append(properties)
    table.append(interpolate(given[-1], given[-1], 1.0))
    return table


def section_at(given: Sequence[dict[str, object]], place: float) -> dict[str, object]:
    """Return the section at a place from 0 to 1 of a beam, with its shape if known."""
    if len(given) == 1:
        return given[0]
    position = min(max(place, 0.0), 1.0) * (len(given) - 1)
    index = min(int(position), len(given) - 2)
    first, last, share = given[index], given[index + 1], position - index
    if share < _SAME_PLACE or share > 1 - _SAME_PLACE:
        return first if share < 0.5 else last
    shapes = _concrete_shape(first), _concrete_shape(last)
    if None not in shapes:
        try:
            shape = _between(*shapes, share)
            return {"shape": shape, **shape_properties(shape)}
        except ValueError:
            pass  # The number of corners differs, or outlines cross.
    return interpolate(first, last, share)


def with_section_tables(data: dict[str, object]) -> dict[str, object]:
    """Return a model whose varying beams have a ``section_table`` for the solver."""
    sections = {item["id"]: item for item in data["sections"]}
    return {
        **data,
        "beams": [
            {
                **beam,
                "section_table": section_table(
                    [sections[name] for name in section_names(beam)]
                ),
            }
            if "section_end" in beam
            else beam
            for beam in data["beams"]
        ],
    }
