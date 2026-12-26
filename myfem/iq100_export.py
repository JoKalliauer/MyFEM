# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-23

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-23 00:34 CET: Claude Opus 5.6: Writes plane frames for IQ 100
# 2026-12-23 22:24 CET: Claude Opus 5.6: Exports local and projected distributed loads
# 2026-12-25 03:17 CET: Claude Opus 5.6: Exports nodes with hinge=true
# 2026-12-25 05:25 CET: Claude Opus 5.6: Handles beams with a varying cross section
# 2026-12-25 05:38 CET: Claude Opus 5.6: Rejects envelopes and trains
# 2026-12-25 21:51 CET: Claude Opus 5.6: Adds springs between nodes and at beam ends, and offset beam ends
# 2026-12-26 11:33 CET: Claude Opus 5.6: Lets other exports use the file names
# 2026-12-26 12:03 CET: Claude Opus 5.6: Rejects construction stages
# 2026-12-26 16:06 CET: Claude Opus 5.6: Adds third-order theory (large deformations)
# 2026-12-26 20:03 CET: Claude Opus 5.6: Refuses jumps and kinks in beams
# 2026-12-26 20:27 CET: Claude Opus 5.6: Exports bedding across beams and against rotation
# 2026-12-26 23:56 CET: Claude Opus 5.6: Calculates like IQ 100 only in the plane if IQ 100 is chosen

"""Write plane frames as input files (.esw) of IQ 100.

IQ 100 (TU Wien) calculates plane frames by first- and second-order theory. Its files
are plain text with one value per line. The layout is not documented; it was found by
comparing files and checked by opening and calculating written files in IQ 100 6.

IQ 100 uses kN and m, with x to the right and y up. Rotations and moments are positive
clockwise, vertical forces downwards. ``q`` acts towards the reference fiber, ``n`` and
``Px`` of beams act towards the beam start.
"""

import math
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from itertools import pairwise

from myfem.beam_results import CombinationResult
from myfem.connections import unsupported_connections
from myfem.distributed_loads import with_global_loads
from myfem.node_hinges import with_node_hinges
from myfem.structural_options import IMPOSED_LOADS, analysis_order

_TOLERANCE = 1e-9
_NAME_LENGTH = 8
_FREE, _FIXED, _SPRING, _DISPLACED = 0, 1, 2, 3
_SHEET = 65  # smallest size of the drawing sheet in m
_INNER_RESULTS = 9  # places between the ends of a beam in the result table
_BEAM_FIELDS = 83  # values of a beam before its lists of loads
_BEAM_END = 16
_POINT_FIELDS = 17
_NO_LOADS = (1, 0, 0, 0, 0)
# Colors, line widths, and fonts of the drawing, and what the results show.
_DISPLAY = (
    *(16711680, 1, 255, 1, 16711680, 1, 32768, 1, 8388863, 1, 0, 1, 16777215, 0, 1, 1),
    *('"11011"', 5, 16711935, 1, 0, 1, 16777215, 0, 1, 2, 10),
    *('"Arial                         "', 9, '"1101111011"', 0, 0, 0, 0, '""'),
)


@dataclass(frozen=True)
class _Plane:
    """The fields of a MyFEM model that act in its plane."""

    up: str
    up_sign: int
    normal: str
    rotation: str
    release: str
    shear_release: str
    inertia: str
    shear_area: str


_PLANES = {
    "xz": _Plane("z", -1, "y", "Y", "Ry", "Dz", "I_yy", "A_Vz"),
    "xy": _Plane("y", 1, "z", "Z", "Rz", "Dy", "I_zz", "A_Vy"),
}


@dataclass
class _BeamLoads:
    """Loads of one beam in the axes of IQ 100, in kN and m."""

    across: dict[tuple[float, float], list[float]] = field(default_factory=dict)
    along: dict[tuple[float, float], list[float]] = field(default_factory=dict)
    points: dict[float, list[float]] = field(default_factory=dict)


def iq100_file(
    model: dict[str, object],
    combination: dict[str, object],
    result: CombinationResult | None = None,
) -> bytes:
    """Return the file for one load combination, with its factors in the loads.

    Second-order theory of IQ 100 needs the axial forces, so it needs ``result``.
    A ``ValueError`` names everything in the model that IQ 100 or this export lacks.
    """
    plane = _PLANES[model["view_plane"]]
    model = with_node_hinges(with_global_loads(model), hold_nodes=False)
    order = analysis_order(model)
    if order == 3:
        raise ValueError("IQ 100 has no third-order theory. Use order=2")
    second_order = order == 2
    if second_order and result is None:
        raise ValueError("Second-order theory in IQ 100 needs the axial forces")
    beams = model["beams"]
    used = {beam[key] for beam in beams for key in ("node_start", "node_end")}
    nodes = {node["id"]: node for node in model["nodes"] if node["id"] in used}
    if not beams:
        raise ValueError("The model has no beams")
    _reject_unsupported(model, plane, nodes)

    places = _places(nodes, plane)
    numbers = {name: number for number, name in enumerate(nodes, 1)}
    factors = combination["cases"]
    node_loads = {name: [0.0, 0.0, 0.0] for name in nodes}
    beam_loads = {beam["id"]: _BeamLoads() for beam in beams}
    _collect_loads(model, plane, factors, places, node_loads, beam_loads)

    ends: dict[str, list[tuple[int, int]]] = {name: [] for name in nodes}
    slots = {}
    for number, beam in enumerate(beams, 1):
        for end in ("start", "end"):
            hinged = plane.release in beam.get(f"releases_{end}", [])
            ends[beam[f"node_{end}"]].append((number, int(not hinged)))
            slots[number, end] = len(ends[beam[f"node_{end}"]])

    values = _settings(places.values())
    values.append(len(nodes))
    supports = {support["node"]: support for support in model["supports"]}
    labels = _labels(nodes)
    for name in nodes:
        kinds, amounts = _support(supports.get(name, {}), plane)
        values += [*places[name], labels[name], 0, len(ends[name])]
        values += [value for pair in ends[name] for value in pair]
        values += [*kinds, *amounts, *node_loads[name]]

    materials = {item["id"]: item for item in model["materials"]}
    sections = {item["id"]: item for item in model["sections"]}
    across, along, points = [], [], []
    labels = _labels(beam["id"] for beam in beams)
    values.append(len(beams))
    for number, beam in enumerate(beams, 1):
        start, end = beam["node_start"], beam["node_end"]
        dx, dy = (b - a for a, b in zip(places[start], places[end], strict=True))
        length = math.hypot(dx, dy)
        material, section = materials[beam["material"]], sections[beam["section"]]
        inertia = section[plane.inertia]
        shear_area = section.get(plane.shear_area)
        flexible = int(shear_area is not None)
        stiffness = material["G"] * shear_area / 1e3 if flexible else 1000
        row = [0] * _BEAM_FIELDS
        row[:5] = (
            _INNER_RESULTS,
            int(second_order),
            flexible,
            1 - flexible,
            1 - flexible,
        )
        row[6], row[8] = material["E"] / 1e3, stiffness
        row[10:12] = numbers[start], numbers[end]
        row[12:14] = slots[number, "start"], slots[number, "end"]
        row[15:20] = length, length, math.atan2(dy, dx), labels[beam["id"]], 7
        row[44] = row[78] = inertia
        row[55] = row[80] = section["A"]
        loads = beam_loads[beam["id"]]
        for total, own in (
            (points, _point_records(loads.points)),
            (across, _line_records(loads.across)),
            (along, _line_records(loads.along)),
        ):
            row += [len(own), *range(len(total) + 1, len(total) + len(own) + 1)]
            total += own
        rest = [0] * _BEAM_END
        rest[2], rest[4], _ = _bedding(beam, nodes[start], nodes[end], plane)
        if second_order:
            rest[8] = _axial_force(model, result, beam["id"])
        values += row + rest

    # The third list belongs to a type of load that MyFEM does not have.
    for records in (across, along, [], points):
        empty = (0,) * _POINT_FIELDS if records is points else _NO_LOADS
        records = records or [empty]
        values.append(len(records))
        values += [value for record in records for value in record]
    values += _DISPLAY
    return "".join(f"{_text(value)}\r\n" for value in values).encode("cp1252")


def held_in_plane(model: dict[str, object]) -> dict[str, object]:
    """Return the model as IQ 100 calculates it: held and stiff out of its plane.

    IQ 100 is plane, so nothing can buckle sideways there. A ``ValueError`` says why
    IQ 100 cannot calculate the model.
    """
    plane = _PLANES[model["view_plane"]]
    used = {beam[key] for beam in model["beams"] for key in ("node_start", "node_end")}
    nodes = {node["id"]: node for node in model["nodes"] if node["id"] in used}
    checked = with_node_hinges(with_global_loads(model), hold_nodes=False)
    _reject_unsupported(checked, plane, nodes)
    normal = f"D{plane.normal.upper()}"
    turns = {f"R{axis}" for axis in "XYZ"} - {f"R{plane.rotation}"}
    free = dict.fromkeys(("DX", "DY", "DZ", "RX", "RY", "RZ"), False)
    supports = {support["node"]: support for support in model["supports"]}
    for name in nodes:
        support = supports.get(name, {"node": name, **free})
        held = {normal, *turns} - support.get("springs", {}).keys()
        supports[name] = {**support, **dict.fromkeys(held, True)}
    other = "I_zz" if plane.inertia == "I_yy" else "I_yy"
    # The same values as in models imported from IQ 100
    sections = [
        {**item, **dict.fromkeys((other, "I_T"), 100 * item[plane.inertia])}
        for item in model["sections"]
    ]
    return {**model, "supports": list(supports.values()), "sections": sections}


def file_names(
    stem: str, combinations: list[dict[str, object]], suffix: str = ".esw"
) -> list[str]:
    """Return a different file name for each load combination."""
    names: list[str] = []
    used: set[str] = set()
    for combination in combinations:
        base = f"{stem}_{re.sub(r'[^\w.+-]+', '_', combination['id'])}"
        name, number = base, 2
        while name.casefold() in used:
            name, number = f"{base}_{number}", number + 1
        used.add(name.casefold())
        names.append(f"{name}{suffix}")
    return names


def _reject_unsupported(
    model: dict[str, object], plane: _Plane, nodes: dict[str, dict[str, object]]
) -> None:
    found = []
    if len({round(node[plane.normal], 9) for node in nodes.values()}) > 1:
        found.append(f"nodes with different {plane.normal} (IQ 100 is plane)")
    for beam in model["beams"]:
        name = f"beam {beam['id']!r}"
        for key in ("tension_only", "compression_only", "section_end"):
            if beam.get(key):
                found.append(f"{key} of {name}")
        ends = (nodes[beam[key]] for key in ("node_start", "node_end"))
        found += [
            f"{key} of {name} (IQ 100 has bedding only across beams and against rotation)"
            for key in _bedding(beam, *ends, plane)[2]
        ]
        released = {*beam.get("releases_start", []), *beam.get("releases_end", [])}
        for release in sorted(released & {"Dx", plane.shear_release}):
            found.append(f"release {release} of {name}")
    for support in model["supports"]:
        if any(support.get("rotation", {}).values()):
            found.append(f"inclined support at node {support['node']!r}")
    in_plane = ("FX", f"F{plane.up.upper()}", f"M{plane.rotation}")
    for load in model["loads"]:
        kind = load["type"]
        if kind in IMPOSED_LOADS:
            found.append(f"{kind.removeprefix('beam_')} of beam {load['beam']!r}")
        elif load["direction"] not in in_plane:
            target = load.get("beam", load.get("node", "all beams"))
            found.append(f"load {load['direction']} on {target!r} (out of plane)")
    found += unsupported_connections(model)
    if model.get("imperfections"):
        found.append("imperfections")
    if model.get("stages"):
        found.append("construction stages")
    if model.get("envelopes") or model.get("trains"):
        found.append("envelopes and trains of moving loads")
    if found:
        raise ValueError(
            "The IQ 100 export does not support:\n" + "\n".join(dict.fromkeys(found))
        )


def _bedding(
    beam: dict[str, object],
    start: dict[str, object],
    end: dict[str, object],
    plane: _Plane,
) -> tuple[float, float, list[str]]:
    """Return the bedding across a beam and against rotation in kN and m.

    The list names beddings that also act along the beam. Those out of the plane have no
    influence, so they are left out.
    """
    across = {f"D{plane.up}"}
    length = math.hypot(end["x"] - start["x"], end[plane.up] - start[plane.up])
    if abs(end[plane.up] - start[plane.up]) <= _TOLERANCE * length:
        across.add(f"D{plane.up.upper()}")
    elif abs(end["x"] - start["x"]) <= _TOLERANCE * length:
        across.add("DX")
    in_plane = {"Dx", "DX", f"D{plane.up}", f"D{plane.up.upper()}"}
    values = beam.get("bedding", {})
    return (
        sum(value for key, value in values.items() if key in across) / 1e3,
        values.get(plane.release, 0.0) / 1e3,
        [f"bedding_{key}" for key in values if key in in_plane - across],
    )


def _places(
    nodes: dict[str, dict[str, object]], plane: _Plane
) -> dict[str, tuple[float, float]]:
    """Return x and y of the nodes, moved onto the sheet, which starts at 0."""
    places = {
        name: (node["x"], plane.up_sign * node[plane.up])
        for name, node in nodes.items()
    }
    left, bottom = (min(0.0, *axis) for axis in zip(*places.values(), strict=True))
    return {name: (x - left, y - bottom) for name, (x, y) in places.items()}


def _settings(places: Iterable[tuple[float, float]]) -> list[object]:
    """Return the size and grid of the sheet, and the defaults for new beams."""
    sizes = [
        max(_SHEET, math.ceil(max(axis)) + 5) for axis in zip(*places, strict=True)
    ]
    size = max(sizes)
    view = [size, size, 26, 19, 12, 100, 100, 0.8, 0.13]
    return [*view, 0, 0, 0, 1, 1, 0, 1, 0, 1000, 0]


def _labels(names: Iterable[str]) -> dict[str, str]:
    """Return names of 8 characters; if one is too long, its number replaces it."""
    names = list(names)
    labels = {}
    for number, name in enumerate(names, 1):
        fits = len(name) <= _NAME_LENGTH and '"' not in name
        try:
            name.encode("cp1252")
        except UnicodeEncodeError:
            fits = False
        label = name if fits else f"#{number}"
        labels[name] = f'"{label:<{_NAME_LENGTH}}"'
    return labels


def _support(
    support: dict[str, object], plane: _Plane
) -> tuple[list[int], list[float]]:
    """Return kind and value of a support in x, y, and rotation."""
    kinds, amounts = [], []
    # Prescribed displacements are positive to the left, upwards, and clockwise.
    for dof, sign in (
        ("DX", -1),
        (f"D{plane.up.upper()}", plane.up_sign),
        (f"R{plane.rotation}", -1),
    ):
        spring = support.get("springs", {}).get(dof)
        moved = support.get("displacements", {}).get(dof)
        if spring:
            kinds.append(_SPRING)
            amounts.append(spring / 1e3)
        elif moved:
            kinds.append(_DISPLACED)
            amounts.append(sign * moved)
        else:
            kinds.append(_FIXED if support.get(dof) else _FREE)
            amounts.append(0)
    return kinds, amounts


def _collect_loads(
    model: dict[str, object],
    plane: _Plane,
    factors: dict[str, float],
    places: dict[str, tuple[float, float]],
    node_loads: dict[str, list[float]],
    beam_loads: dict[str, _BeamLoads],
) -> None:
    """Add up all loads of a combination, turned into the axes of IQ 100."""
    beams = {beam["id"]: beam for beam in model["beams"]}
    weights = {item["id"]: item["rho"] for item in model["materials"]}
    areas = {item["id"]: item["A"] for item in model["sections"]}
    axes, lengths = {}, {}
    for name, beam in beams.items():
        (x1, y1), (x2, y2) = places[beam["node_start"]], places[beam["node_end"]]
        lengths[name] = math.hypot(x2 - x1, y2 - y1)
        axes[name] = (x2 - x1) / lengths[name], (y2 - y1) / lengths[name]

    def shares(beam: str, direction: str) -> tuple[float, float]:
        """Return how much of 1 N acts across and along a beam, in kN."""
        cos, sin = axes[beam]
        if direction == "FX":
            return sin / 1e3, -cos / 1e3
        return -plane.up_sign * cos / 1e3, -plane.up_sign * sin / 1e3

    def add_line(beam, direction, start, end, first, last) -> None:
        loads = beam_loads[beam]
        for share, lines in zip(
            shares(beam, direction), (loads.across, loads.along), strict=True
        ):
            line = lines.setdefault((start, end), [0.0, 0.0])
            line[0] += share * first
            line[1] += share * last

    for load in model["loads"]:
        factor = factors.get(load["case"], 0.0)
        direction = load["direction"]
        if load["type"] == "self_weight":
            for name, beam in beams.items():
                weight = weights[beam["material"]] * areas[beam["section"]]
                weight *= factor * load["factor"]
                add_line(name, direction, 0.0, lengths[name], weight, weight)
        elif load["type"] == "beam_distributed":
            add_line(
                *(load["beam"], direction),
                *(load["position_start"], load["position_end"]),
                *(factor * load["value_start"], factor * load["value_end"]),
            )
        elif load["type"] == "beam_point":
            point = beam_loads[load["beam"]].points
            point = point.setdefault(load["position"], [0.0, 0.0, 0.0])
            value = factor * load["value"]
            if direction[0] == "M":
                point[2] -= value / 1e3
            else:
                across, along = shares(load["beam"], direction)
                point[0] += across * value
                point[1] += along * value
        elif load["node"] in node_loads:
            value = factor * load["value"] / 1e3
            target = node_loads[load["node"]]
            if direction == "FX":
                target[0] += value
            elif direction[0] == "F":
                target[1] -= plane.up_sign * value
            else:
                target[2] -= value


def _line_records(
    lines: dict[tuple[float, float], list[float]],
) -> list[tuple[float, ...]]:
    """Return line loads; a varying one has its slope instead of its end value."""
    records = []
    for (start, end), (first, last) in lines.items():
        limit = _TOLERANCE * max(abs(first), abs(last), 1.0)
        if abs(first) <= limit and abs(last) <= limit:
            continue
        if abs(last - first) <= limit:
            records.append((0, 0, first, start, end))
        else:
            records.append((0, 1, first, (last - first) / (end - start), start, end))
    return records


def _point_records(points: dict[float, list[float]]) -> list[tuple[float, ...]]:
    records = []
    for position, (across, along, moment) in sorted(points.items()):
        bends = int(abs(across) > _TOLERANCE or abs(moment) > _TOLERANCE)
        pulls = int(abs(along) > _TOLERANCE)
        if bends or pulls:
            record = (bends, pulls, 0, position, across, along, moment)
            records.append(record + (0,) * (_POINT_FIELDS - len(record)))
    return records


def _axial_force(
    model: dict[str, object], result: CombinationResult, beam: str
) -> float:
    """Return the mean axial force in kN with tension positive."""
    diagram = result.diagrams[beam]["N"]
    length = diagram[-1][0] - diagram[0][0]
    area = sum((b[0] - a[0]) * (a[1] + b[1]) / 2 for a, b in pairwise(diagram))
    convention = model.get("conventions", {}).get("axial", "tension")
    return (-1 if convention == "compression" else 1) * area / length


def _text(value: object) -> str:
    if isinstance(value, float):
        value = 0.0 if abs(value) < 1e-15 else value
        return format(value, ".12g").upper()
    return str(value)
