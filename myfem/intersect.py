# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 01:49 CET: Claude Opus 5.6: Connects crossing beams by common nodes
# 2026-12-25 21:51 CET: Claude Opus 5.6: Adds springs between nodes and at beam ends, and offset beam ends

"""Connect beams that cross or touch each other by common nodes."""

import itertools
import math
from collections.abc import Iterable

from myfem.connections import beam_ends, has_offset
from myfem.script import compile_commands, split_beams_at_node
from myfem.structural_options import AXIAL_FLAGS
from myfem.transform import TransformResult, Vector, _next_name

_TOLERANCE = 1e-6  # m
_DECIMALS = 9


def _difference(a: Vector, b: Vector) -> Vector:
    return tuple(x - y for x, y in zip(a, b, strict=True))


def _along(start: Vector, axis: Vector, share: float) -> Vector:
    return tuple(a + share * d for a, d in zip(start, axis, strict=True))


def _share(point: Vector, start: Vector, axis: Vector) -> float:
    """Return the relative position of the beam point closest to ``point``."""
    share = math.sumprod(_difference(point, start), axis) / math.sumprod(axis, axis)
    return min(max(share, 0.0), 1.0)


def _is_parallel(first: Vector, second: Vector) -> bool:
    a, b, c = first
    d, e, f = second
    cross = math.hypot(b * f - c * e, c * d - a * f, a * e - b * d)
    return cross <= 1e-9 * math.hypot(*first) * math.hypot(*second)


def _crossing(first: tuple[Vector, Vector], second: tuple[Vector, Vector]):
    """Return the common point of two beams that are not parallel, or None."""
    (p, end_p), (q, end_q) = first, second
    d, e = _difference(end_p, p), _difference(end_q, q)
    gap = _difference(q, p)
    dd, de, ee = math.sumprod(d, d), math.sumprod(d, e), math.sumprod(e, e)
    share = (math.sumprod(gap, d) * ee - math.sumprod(gap, e) * de) / (
        dd * ee - de * de
    )
    on_first = _along(p, d, min(max(share, 0.0), 1.0))
    on_second = _along(q, e, _share(on_first, q, e))
    on_first = _along(p, d, _share(on_second, p, d))
    if math.dist(on_first, on_second) > _TOLERANCE:
        return None
    # Keep vertical and horizontal beams exactly vertical and horizontal.
    point = []
    for index in range(3):
        fixed = [
            start[index] for start, end in (first, second) if start[index] == end[index]
        ]
        point.append(fixed[0] if fixed else round(on_first[index], _DECIMALS) + 0.0)
    return tuple(point)


def _part_names(beam_id: str, count: int, used: set[str]) -> list[str]:
    """Return unused names such as B1a, B1b, B1c for the parts of beam B1."""

    def suffix(number: int) -> str:
        if not beam_id[-1].isdigit():
            return str(number)
        letters = ""
        number += 1
        while number:
            number, rest = divmod(number - 1, 26)
            letters = chr(ord("a") + rest) + letters
        return letters

    first = 0
    while True:
        names = [f"{beam_id}{suffix(first + index)}" for index in range(count)]
        if used.isdisjoint(names):
            used.update(names)
            return names
        first += count


def intersect_beams(text: str, beams: Iterable[str] = ()) -> TransformResult:
    """Divide beams where they cross or touch, so that they become connected.

    Without ``beams``, all beams take part. A single beam is intersected with all
    others. The result lists the new nodes and all parts of the divided beams.
    """
    model = compile_commands(text)
    nodes = {node["id"]: (node["x"], node["y"], node["z"]) for node in model["nodes"]}
    records = {beam["id"]: beam for beam in model["beams"]}
    chosen = list(dict.fromkeys(beams))
    unknown = [name for name in chosen if name not in records]
    if unknown:
        raise ValueError(f"Unknown beams: {', '.join(unknown)}")
    bowed = {item.get("beam") for item in model.get("imperfections", [])}
    warnings: list[str] = []
    fixed = {
        name
        for name, beam in records.items()
        if name in bowed
        or has_offset(beam)
        or any(beam.get(flag) for flag in AXIAL_FLAGS)
    }
    lines = {name: beam_ends(nodes, beam) for name, beam in records.items()}

    if not chosen:
        chosen = list(records)
    pairs = (
        ((chosen[0], other) for other in records if other != chosen[0])
        if len(chosen) == 1
        else itertools.combinations(chosen, 2)
    )
    places = dict(nodes)
    commands: list[str] = []
    divide: dict[str, set[str]] = {}
    omitted: set[str] = set()

    def is_inside(name: str, point: Vector) -> bool:
        start, end = lines[name]
        axis = _difference(end, start)
        closest = _along(start, axis, _share(point, start, axis))
        return (
            math.dist(closest, point) <= _TOLERANCE
            and min(math.dist(point, start), math.dist(point, end)) > _TOLERANCE
        )

    boxes = {
        name: [
            (min(a, b) - _TOLERANCE, max(a, b) + _TOLERANCE)
            for a, b in zip(start, end, strict=True)
        ]
        for name, (start, end) in lines.items()
    }
    for first, second in pairs:
        if any(
            low > other_high or other_low > high
            for (low, high), (other_low, other_high) in zip(
                boxes[first], boxes[second], strict=True
            )
        ):
            continue
        if _is_parallel(*(_difference(b, a) for a, b in (lines[first], lines[second]))):
            if any(
                is_inside(name, end)
                for name, other in ((first, second), (second, first))
                for end in lines[other]
            ) or set(lines[first]) == set(lines[second]):
                warnings.append(f"Beams {first} and {second} overlap; check the model")
            continue
        point = _crossing(lines[first], lines[second])
        if point is None or not (is_inside(first, point) or is_inside(second, point)):
            continue
        if first in fixed or second in fixed:
            omitted |= {first, second} & fixed
            continue
        node = next(
            (
                name
                for name, place in places.items()
                if math.dist(place, point) <= _TOLERANCE
            ),
            None,
        )
        if node is None:
            node = _next_name("N1", set(places))
            places[node] = point
            plane = "xz" if model["view_plane"] == "xz" else "xy"
            commands.append(
                f"node {node} "
                + " ".join(
                    f"{axis}={value:g}"
                    if value == float(f"{value:g}")
                    else f"{axis}={value!r}"
                    for axis, value in zip("xyz", point, strict=True)
                    if axis in plane or value
                )
            )
        # A node connects all beams through it, also those that were not chosen.
        for name in records:
            if name not in fixed and is_inside(name, places[node]):
                divide.setdefault(name, set()).add(node)
    if omitted:
        warnings.append(
            "These beams were left out, because beams with a bow imperfection, with "
            "offsets, or that act in tension or compression only cannot be divided: "
            + ", ".join(sorted(omitted))
        )

    text = "\n".join([text.rstrip("\n"), *commands]) if commands else text
    used = set(records)
    parts: list[str] = []
    for name, inner in divide.items():
        order = sorted(inner, key=lambda node: math.dist(places[node], lines[name][0]))
        names = _part_names(name, len(order) + 1, used)
        rest = name
        for node, left, right in zip(order, names, names[1:], strict=False):
            text = split_beams_at_node(
                text, f"node {node}", [rest], existing=True, names={rest: (left, right)}
            )
            rest = right
        parts += names
    return TransformResult(
        text, [name for name in places if name not in nodes], parts, warnings
    )
