# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-23

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-23 22:41 CET: Claude Opus 5.6: Creates continuous beams, frames, gable frames, and trusses
# 2026-12-25 03:17 CET: Claude Opus 5.6: Creates trusses whose nodes are all hinged

"""Common plane structures as script commands.

All functions return corner points and members in the drawing plane, with x to the
right and the height upwards. ``add_structure`` turns them into commands.
"""

import itertools
import math
from collections.abc import Sequence
from dataclasses import dataclass, field

from myfem.script import _script_line, compile_commands

Place = tuple[float, float]


@dataclass
class Structure:
    """Nodes (x, height), beams between them, and supports."""

    places: list[Place] = field(default_factory=list)
    beams: list[tuple[int, int]] = field(default_factory=list)
    hinged: set[int] = field(default_factory=set)  # beams with hinges at both ends
    hinged_nodes: set[int] = field(default_factory=set)  # hinge all their beams
    supports: dict[int, str] = field(default_factory=dict)


def _check_lengths(lengths: Sequence[float], name: str) -> None:
    if not lengths or any(not math.isfinite(v) or v <= 0 for v in lengths):
        raise ValueError(f"{name} must be positive")


def continuous_beam(spans: Sequence[float]) -> Structure:
    """Return a beam over all spans, pinned at the left and on rollers elsewhere."""
    _check_lengths(spans, "Spans")
    places = [(x, 0.0) for x in itertools.accumulate(spans, initial=0.0)]
    return Structure(
        places,
        [(index, index + 1) for index in range(len(spans))],
        supports={i: "roller" if i else "pinned" for i in range(len(places))},
    )


def frame(bays: Sequence[float], storeys: Sequence[float], base: str) -> Structure:
    """Return a rigid frame; ``base`` is "fixed" or "pinned"."""
    _check_lengths(bays, "Bay widths")
    _check_lengths(storeys, "Storey heights")
    axes = list(itertools.accumulate(bays, initial=0.0))
    levels = list(itertools.accumulate(storeys, initial=0.0))
    count = len(axes)
    result = Structure([(x, level) for level in levels for x in axes])
    for level in range(1, len(levels)):
        row = level * count
        result.beams += [(row - count + i, row + i) for i in range(count)]
        result.beams += [(row + i, row + i + 1) for i in range(count - 1)]
    result.supports = dict.fromkeys(range(count), base)
    return result


def gable_frame(span: float, eaves: float, ridge: float, base: str) -> Structure:
    """Return two columns and two rafters; heights are measured from the base."""
    _check_lengths((span, eaves), "Span and eaves height")
    if not ridge > eaves:
        raise ValueError("The ridge must be higher than the eaves")
    return Structure(
        [(0.0, 0.0), (0.0, eaves), (span / 2, ridge), (span, eaves), (span, 0.0)],
        [(0, 1), (1, 2), (2, 3), (4, 3)],
        supports={0: base, 4: base},
    )


def truss(
    span: float, height: float, panels: int, all_hinged: bool = False
) -> Structure:
    """Return a truss with parallel chords and diagonals that form triangles.

    The chords run through and only the diagonals are hinged at both ends, unless
    ``all_hinged`` makes every node a hinge.
    """
    _check_lengths((span, height), "Span and height")
    if panels < 2:
        raise ValueError("A truss needs at least two panels")
    width = span / panels
    top = panels + 1
    result = Structure(
        [(index * width, 0.0) for index in range(panels + 1)]
        + [((index + 0.5) * width, height) for index in range(panels)],
        [(i, i + 1) for i in range(panels)]
        + [(top + i, top + i + 1) for i in range(panels - 1)],
        supports={0: "pinned", panels: "roller"},
    )
    first = len(result.beams)
    for i in range(panels):
        result.beams += [(i, top + i), (top + i, i + 1)]
    if all_hinged:
        result.hinged_nodes = set(range(len(result.places)))
    else:
        result.hinged = set(range(first, len(result.beams)))
    return result


def add_structure(
    text: str, structure: Structure, origin: Place = (0.0, 0.0)
) -> tuple[str, list[str], list[str]]:
    """Append a structure and return the script and the names of its parts.

    ``origin`` is x and the height of its first corner. Existing nodes, beams, and
    supports at the same place are used instead of new ones.
    """
    model = compile_commands(text)
    in_xz = model["view_plane"] == "xz"
    height_axis, upward = ("z", -1.0) if in_xz else ("y", 1.0)
    normal_axis = "y" if in_xz else "z"
    rotation = "RY" if in_xz else "RZ"
    existing = [
        ((node["x"], upward * node[height_axis]), node["id"])
        for node in model["nodes"]
        if abs(node[normal_axis]) < 1e-9
    ]
    connected = {
        frozenset((beam["node_start"], beam["node_end"])) for beam in model["beams"]
    }
    supported = {support["node"] for support in model["supports"]}
    node_names = _free_names("N", {node["id"] for node in model["nodes"]})
    beam_names = _free_names("B", {beam["id"] for beam in model["beams"]})
    lines, nodes, beams = [], [], []
    for index, (x, height) in enumerate(structure.places):
        place = (x + origin[0], height + origin[1])
        name = next((n for at, n in existing if math.dist(at, place) < 1e-6), None)
        if name is None:
            name = next(node_names)
            values = (
                f"x={_text(place[0])}",
                f"{height_axis}={_text(upward * place[1])}",
            )
            hinge = ("hinge=true",) if index in structure.hinged_nodes else ()
            lines.append(["node", name, *values, *hinge])
        nodes.append(name)
    for index, (start, end) in enumerate(structure.beams):
        ends = nodes[start], nodes[end]
        if frozenset(ends) in connected:
            continue
        name = next(beam_names)
        beams.append(name)
        hinge = "Ry" if in_xz else "Rz"
        releases = (f"release_start={hinge}", f"release_end={hinge}")
        lines.append(
            ["beam", name, *ends, *(releases if index in structure.hinged else ())]
        )
    for index, kind in structure.supports.items():
        if nodes[index] in supported:
            continue
        lines.append(
            [
                *("support", nodes[index]),
                f"DX={_flag(kind != 'roller')}",
                f"D{height_axis.upper()}=true",
                f"{rotation}={_flag(kind == 'fixed')}",
            ]
        )
    body = "\n".join(_script_line(line, "") for line in lines)
    trimmed = text.rstrip()
    result = f"{trimmed}\n{body}" if trimmed and body else trimmed or body
    compile_commands(result)
    return result, nodes, beams


def _free_names(prefix: str, used: set[str]):
    return (
        name
        for number in itertools.count(1)
        if (name := f"{prefix}{number}") not in used
    )


def _flag(value: bool) -> str:
    return "true" if value else "false"


def _text(value: float) -> str:
    return format(round(value, 9) + 0.0, ".12g")
