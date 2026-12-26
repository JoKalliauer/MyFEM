# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 21:34 CET: Claude Opus 5.6: Checks normal stresses and deflections
# 2026-12-26 10:09 CET: Claude Opus 5.6: Moves the design by EN 1992 to EN 1995 to extensions, with National Annexes
# 2026-12-26 12:03 CET: Claude Opus 5.6: Adds construction stages
# 2026-12-26 20:52 CET: Claude Opus 5.6: Shows results with three decimals

"""Checks of the results: normal stresses of beams and deflections of members.

Stresses are in N/mm², deflections in mm. Tension is positive. The checks use the
internal forces at the sampled places of the ``.out`` file and at their extremes.
"""

import json
import math
from collections.abc import Collection
from dataclasses import asdict, dataclass
from itertools import product
from pathlib import Path

from myfem.beam_results import CombinationResult
from myfem.condim_export import Forces, placed_states
from myfem.design_options import DEFLECTION_LIMIT, Member, design_members
from myfem.section_shapes import shape_centroid, shape_outlines
from myfem.varying_sections import section_at, section_names

_FORCES = tuple(Forces.__dataclass_fields__)
_ZERO = 1e-9


@dataclass(frozen=True)
class Check:
    """The governing result of one check of a beam or member.

    ``place`` is in m from the start. ``utilization`` is None without a limit;
    ``note`` says what the check assumes or why it is missing.
    """

    kind: str
    beams: str
    combination: str = ""
    place: float | None = None
    value: str = ""
    limit: str = ""
    utilization: float | None = None
    note: str = ""


def write_checks(path: Path, checks: list[Check], notes: list[str]) -> None:
    """Save the checks of an extension for MyFEM, and what the user has to know."""
    data = {"checks": [asdict(check) for check in checks], "notes": notes}
    text = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True)
    path.write_text(text + "\n", encoding="utf-8")


def read_checks(path: Path) -> tuple[list[Check], list[str]]:
    """Read the checks and notes of an extension."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        checks = [Check(**item) for item in data["checks"]]
        return checks, list(map(str, data["notes"]))
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(f"The results of the checks are invalid: {error}") from error


def service_combinations(model: dict[str, object]) -> tuple[str, ...]:
    """Return the combinations for deflections.

    Without ``service=`` in the script, these are the characteristic ones (``CH``), or
    else all without a factor above 1, or else all.
    """
    if chosen := model.get("design", {}).get("service"):
        return tuple(chosen)
    combinations = model["load_combinations"]
    names = [str(item["id"]) for item in combinations]
    rare = [name for name in names if name.startswith("CH") and name[2:].isdigit()]
    if "CH" in names or rare:
        return tuple(name for name in names if name == "CH" or name in rare)
    low = [
        str(item["id"])
        for item in combinations
        if max(map(abs, item["cases"].values()), default=0.0) <= 1 + _ZERO
    ]
    return tuple(low or names)


def result_states(
    result: CombinationResult, beam: str, compression: bool
) -> list[tuple[float, Forces]]:
    """Return places from 0 to 1 and forces, also of an envelope.

    The limits of an envelope do not act at the same time. All their combinations are
    returned, which is on the safe side.
    """
    if result.lower is None:
        return placed_states(result, beam, compression)
    upper, lower = result.diagrams[beam], result.lower[beam]
    last = upper["N"][-1][0] or 1.0
    values = {}
    for name in _FORCES:
        high, low = ([v for _, v in part[name]] for part in (upper, lower))
        # The exact extremes can lie between two places.
        most, least = result.extremes[beam].get(name, (max(high), min(low)))
        high[high.index(max(high))] = max(most, max(high))
        low[low.index(min(low))] = min(least, min(low))
        values[name] = list(zip(high, low, strict=True))
    states = []
    for index, (position, _) in enumerate(upper["N"]):
        limits = [sorted(set(values[name][index])) for name in _FORCES]
        for forces in product(*limits):
            state = Forces(*forces)
            if compression:
                state = Forces(0.0 - state.N, *forces[1:])
            states.append((position / last, state))
    return states


def edge_stresses(section: dict[str, object], state: Forces) -> tuple[float, float]:
    """Return the largest and smallest normal stress at the edge in N/mm².

    A positive My stretches the +z side, a positive Mz the -y side. The section needs a
    shape or, for each bending moment, W_el_y or W_el_z; else a ValueError is raised.
    """
    axial = state.N * 1e3 / section["A"] / 1e6
    moment_y, moment_z = state.My * 1e3 / 1e6, state.Mz * 1e3 / 1e6
    shape = section.get("shape")
    if shape is None:
        bending = 0.0
        for moment, key in ((moment_y, "W_el_y"), (moment_z, "W_el_z")):
            if abs(moment) > _ZERO:
                if key not in section:
                    raise ValueError(f"needs a shape or {key}")
                bending += abs(moment) / section[key]
        return axial + bending, axial - bending
    if shape["type"] == "circle":
        inertia = min(section["I_yy"], section["I_zz"])
        bending = math.hypot(moment_y, moment_z) * shape["d"] / 2 / inertia
        return axial + bending, axial - bending
    centre_y, centre_z = shape_centroid(shape)
    stresses = [
        axial
        + moment_y * (z - centre_z) / section["I_yy"]
        - moment_z * (y - centre_y) / section["I_zz"]
        for outline in shape_outlines(shape)
        for y, z in outline
    ]
    return max(stresses), min(stresses)


def stress_checks(
    model: dict[str, object], results: dict[str, CombinationResult]
) -> list[Check]:
    """Return the largest normal stress of every beam, compared with f_y if it is given."""
    sections = {item["id"]: item for item in model["sections"]}
    materials = {item["id"]: item for item in model["materials"]}
    compression = model.get("conventions", {}).get("axial") == "compression"
    checks = []
    for beam in model["beams"]:
        name = str(beam["id"])
        given = [sections[key] for key in section_names(beam)]
        if any(section.get("auto_generated") for section in given):
            checks.append(Check("Stress", name, note="needs a defined cross section"))
            continue
        found = []
        try:
            for combination, result in results.items():
                if name not in result.diagrams:
                    continue
                for place, state in result_states(result, name, compression):
                    for stress in edge_stresses(section_at(given, place), state):
                        found.append((abs(stress), stress, combination, place))
        except ValueError as error:
            text = f"section {beam['section']} {error}"
            checks.append(Check("Stress", name, note=text))
            continue
        if not found:
            continue
        largest, stress, combination, place = max(found, key=lambda item: item[0])
        strength = materials[beam["material"]].get("f_y")
        checks.append(
            Check(
                "Stress",
                name,
                combination,
                place * float(beam["length"]),
                f"{stress:.1f} N/mm²",
                f"f_y = {strength / 1e6:g} N/mm²" if strength else "",
                largest / (strength / 1e6) if strength else None,
                "" if strength else "the material has no f_y",
            )
        )
    return checks


def _line(
    result: CombinationResult, member: Member
) -> list[tuple[float, tuple[float, float, float]]] | None:
    """Return places in m along a member and the displacements across it in mm."""
    points, start = [], 0.0
    for name, turned, length in zip(
        member.beams, member.turned, member.lengths, strict=True
    ):
        if name not in result.deflections or name not in result.axes:
            return None
        axis = result.axes[name]["x"]
        size = math.hypot(*axis)
        axis = [value / size for value in axis]
        samples = result.deflections[name]
        for place, *moved in reversed(samples) if turned else samples:
            along = math.fsum(a * b for a, b in zip(axis, moved, strict=True))
            across = tuple(b - along * a for a, b in zip(axis, moved, strict=True))
            position = (1 - place if turned else place) * length
            points.append((start + position, across))
        start += length
    return points


def member_deflection(
    result: CombinationResult, member: Member
) -> tuple[float, float] | None:
    """Return the largest deflection in mm and its place in m.

    It is measured from the straight line between the displaced ends. With one free end,
    it is measured from the place of the other end, and with two from the original axis.
    """
    points = _line(result, member)
    if points is None:
        return None
    zero = (0.0, 0.0, 0.0)
    first, last = points[0][1], points[-1][1]
    if member.free == (True, True):
        first = last = zero
    elif member.free[0]:
        first = last
    elif member.free[1]:
        last = first
    best = 0.0, 0.0
    for place, moved in points:
        share = place / member.length
        size = math.dist(
            moved,
            [a * (1 - share) + b * share for a, b in zip(first, last, strict=True)],
        )
        if size > best[0]:
            best = size, place
    return best


def deflection_checks(
    model: dict[str, object],
    results: dict[str, CombinationResult],
    combinations: Collection[str],
) -> list[Check]:
    """Return the largest deflection of every member, compared with length / limit.

    The limit of a member with one free end is based on twice its length.
    """
    usual = float(model.get("design", {}).get("deflection", DEFLECTION_LIMIT))
    checks = []
    for member in design_members(model):
        found = []
        for name in combinations:
            deflection = name in results and member_deflection(results[name], member)
            if deflection:
                found.append((*deflection, name))
        if not found:
            text = "no deflections in the results of these combinations"
            checks.append(Check("Deflection", member.name, note=text))
            continue
        size, place, name = max(found)
        ratio = member.options.get("deflection", usual)
        cantilever = member.free in ((True, False), (False, True))
        length = 2 * member.length if cantilever else member.length
        allowed = 1000 * length / ratio
        text = "2L" if cantilever else "L"
        checks.append(
            Check(
                "Deflection",
                member.name,
                name,
                place,
                f"{size:.3f} mm",
                f"{text}/{ratio:g} = {allowed:.3f} mm",
                size / allowed,
                f"L = {member.length:.4g} m"
                + (", free end" if any(member.free) else ""),
            )
        )
    return checks


def is_unfactored(model: dict[str, object]) -> bool:
    """Return whether no load combination has a partial safety factor above 1."""
    factors = [
        abs(factor)
        for key in ("load_combinations", "stages")
        for item in model.get(key, [])
        for factor in item["cases"].values()
    ] + [
        abs(term[key])
        for item in model.get("envelopes", [])
        for term in item["terms"]
        for key in ("min", "max")
    ]
    return max(factors, default=0.0) <= 1 + _ZERO
