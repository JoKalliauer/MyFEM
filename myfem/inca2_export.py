# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 23:58 CET: Claude Opus 5.6: Writes cross sections as DXF files for INCA2
# 2026-12-23 00:35 CET: Claude Opus 5.6: Writes INCA2 files with extreme forces, materials,
#   and the bars of circles instead of DXF files
# 2026-12-25 05:25 CET: Claude Opus 5.6: Handles beams with a varying cross section
# 2026-12-25 18:19 CET: Claude Opus 5.6: Marks concrete, so that INCA2 can design, and takes bars
# 2026-12-25 20:24 CET: Claude Opus 5.6: Calculates crack widths with INCA2 and offers its download
# 2026-12-26 10:09 CET: Claude Opus 5.6: Moves the design by EN 1992 to EN 1995 to extensions, with National Annexes

"""Write cross sections with their extreme internal forces as INCA2 files.

INCA2 (https://www.u-pfeiffer.de/inca2/inca2-09.html) designs any cross section for
biaxial bending. Its binary ``.inc`` files hold the section, the bars, the stress-strain
curves, and load cases. The format was derived from example files and checked in INCA2.
Its axes (y left, z down, seen from the end of the beam) and the signs of N, My, and Mz
are those of MyFEM. All forces refer to the centroid of the concrete, the origin.
"""

import math
import re
import struct
from collections.abc import Callable
from dataclasses import dataclass

from myfem.beam_results import CombinationResult
from myfem.condim_export import (
    ROUNDING,
    ConcreteDesign,
    Forces,
    beam_groups,
    beam_states,
    concrete_grade,
    is_concrete,
    member_name,
    varying_beams,
)
from myfem.section_shapes import Point, bar_points, shape_centroid, shape_outlines

_MAX_POINTS = 99  # per polygon; INCA2 rejects 100
_GAMMA_C, _GAMMA_S = 1.5, 1.15
_STEEL_E = 200e6  # kN/m²
_STEEL_LIMIT = 25.0  # strain in per mille
_LOAD_POINT = 4  # The forces act at given coordinates, here the origin.


@dataclass(frozen=True)
class LoadCase:
    """Forces in kN and kNm at the place of one extreme value."""

    name: str
    N: float
    My: float
    Mz: float


@dataclass(frozen=True)
class Bar:
    """A bar at y and z in m from the centroid of the concrete, with cm²."""

    y: float
    z: float
    area: float
    group: int = 1


@dataclass(frozen=True)
class Inca2Section:
    """One cross section of one material with its extreme forces.

    ``concrete`` is empty for steel and None for concrete without a known grade.
    """

    section: str
    material: str
    beams: str
    shape: dict[str, object]
    concrete: str | None
    e_modulus: float
    f_y: float
    cases: tuple[LoadCase, ...]


def prepare_sections(
    model: dict[str, object], results: dict[str, CombinationResult]
) -> tuple[list[Inca2Section], list[str]]:
    """Return all sections that INCA2 can design, and why others are left out."""
    sections = {item["id"]: item for item in model["sections"]}
    materials = {item["id"]: item for item in model["materials"]}
    compression = model.get("conventions", {}).get("axial") == "compression"
    found, skipped = [], varying_beams(model)
    for (section_id, material_id), beams in beam_groups(model).items():
        section, material = sections[section_id], materials[material_id]
        shape = section.get("shape")
        concrete = is_concrete(material)
        cases = _load_cases(
            [
                state
                for result in results.values()
                for beam in beams
                if beam in result.diagrams
                for state in beam_states(result, beam, compression)
            ]
        )
        reason = ""
        if not concrete and not material.get("f_y"):
            reason = "the material is neither concrete nor has a yield strength f_y"
        elif shape is None:
            reason = "the cross section has no shape with dimensions"
        elif any(len(part) > _MAX_POINTS for part in shape_outlines(shape)):
            reason = f"INCA2 allows at most {_MAX_POINTS} corners per polygon"
        elif not cases:
            reason = "no axial force or bending moment"
        if reason:
            skipped.append(f"{'; '.join(beams)} ({section_id}): {reason}")
            continue
        found.append(
            Inca2Section(
                section_id,
                material_id,
                member_name(beams),
                shape,
                concrete_grade(material_id) if concrete else "",
                material["E"],
                material.get("f_y") or 0.0,
                cases,
            )
        )
    return found, skipped


def inca2_file(
    item: Inca2Section,
    design: ConcreteDesign,
    bars: tuple[Bar, ...] = (),
    ratios: tuple[float, float] = (10, 0.5),
    cracked: bool = False,
) -> bytes:
    """Return the INCA2 file with design values of the materials and forces.

    ``bars`` replaces the bars of the shape, measured from its centroid. INCA2 can
    design each of their groups, which are numbered from 1. ``ratios`` are the largest
    and smallest reinforcement ratio of such a design in %. ``cracked`` replaces the
    design values by elastic materials without tension in the concrete, for the stresses
    at a crack under service loads.
    """
    if design.load_factor <= 0:
        raise ValueError("The load factor must be positive.")
    y0, z0 = shape_centroid(item.shape)
    outlines = shape_outlines(item.shape)
    if item.shape["type"] == "circle":
        outlines = [_with_circle_area(outlines[0], item.shape["d"])]
    if not bars and "bar_d" in item.shape:
        area = math.pi * item.shape["bar_d"] ** 2 / 4 * 1e4  # cm²
        bars = tuple(Bar(y, z, area) for y, z in bar_points(item.shape))
    groups = max((bar.group for bar in bars), default=1)
    strength = float(design.steel.split()[-1]) * 1000 / _GAMMA_S
    materials = [_steel(f"{design.steel}, design values", strength, _STEEL_E)]
    if item.concrete == "":
        limits = (-_STEEL_LIMIT, -_STEEL_LIMIT)
        materials.append(_steel(item.material, item.f_y / 1000, item.e_modulus / 1000))
    else:
        grade = item.concrete or design.concrete
        limits, curve = _concrete(grade, design.alpha_cc)
        if cracked:
            _, modulus = mean_strengths(int(re.match(r"C(\d+)", grade)[1]))
            materials = [_elastic(f"{design.steel}, elastic", _STEEL_E)]
            curve = _elastic(f"{grade.rstrip('/')}, cracked", modulus * 1000, True)
        materials.append(curve)

    title = f"MyFEM: {item.section}, {item.beams}".encode("cp1252", "replace")[:65]
    data = [
        struct.pack("<4sIB65s", b"\x99\xac\x8d\x01", 202, len(title), title),
        struct.pack("<i", len(outlines)),
    ]
    points: list[tuple[float, float, float, int]] = []
    for outline in outlines:
        corners = range(len(points), len(points) + len(outline))
        data.append(
            struct.pack(f"<i3dii{len(outline)}i", 1, 0, 0, 0, 1, len(outline), *corners)
        )
        points += [(y - y0, z - z0, 0.0, 0) for y, z in outline]
    points += [(bar.y, bar.z, bar.area, bar.group) for bar in bars]
    data.append(struct.pack("<i", len(points)))
    data += [struct.pack("<3di", *point) for point in points]
    # Group 0 are the corners; the bars of all others have the first material.
    data.append(struct.pack("<i3di", groups + 1, 0, 0, 0, -1))
    data += [struct.pack("<3di", 0, 0, 0, 0)] * groups
    data += [struct.pack("<i", len(materials)), *materials]
    data.append(struct.pack("<i", len(item.cases)))
    for case in item.cases:
        forces = (value * design.load_factor for value in (case.N, case.My, case.Mz))
        data.append(struct.pack("<3di2d", *forces, _LOAD_POINT, 0, 0))
    # Limits of the strains and the reinforcement ratio, then default settings.
    settings = (*limits, _STEEL_LIMIT, *ratios, 0.5, 1, -5, 100)
    if item.concrete == "":
        settings = (*settings[:7], -_STEEL_LIMIT, 100)
    data.append(struct.pack("<9d92x3i64x", *settings, 1, 10, 1))
    return b"".join(data)


def file_names(stem: str, items: list[Inca2Section]) -> list[str]:
    """Return a different file name for each section, valid on all systems."""
    names: list[str] = []
    used: set[str] = set()
    sections = [item.section for item in items]
    for item in items:
        label = item.section
        if sections.count(label) > 1:
            label += f"_{item.material}"
        base = f"{stem}_{re.sub(r'[^\w.+-]+', '_', label)}"
        name, number = base, 2
        while name.casefold() in used:
            name, number = f"{base}_{number}", number + 1
        used.add(name.casefold())
        names.append(f"{name}.inc")
    return names


def _load_cases(states: list[Forces]) -> tuple[LoadCase, ...]:
    """Return the places with extreme forces, each with the other forces there.

    Of several places with the same extreme force, the one with the largest moment
    counts. Equal forces are only written once.
    """

    def moment(state: Forces) -> float:
        return math.hypot(state.My, state.Mz)

    wanted: list[tuple[str, Callable[[Forces], float]]] = [
        ("max My", lambda state: state.My),
        ("min My", lambda state: -state.My),
        ("max Mz", lambda state: state.Mz),
        ("min Mz", lambda state: -state.Mz),
        ("max sqrt(My²+Mz²)", moment),
        ("max N", lambda state: state.N),
        ("min N", lambda state: -state.N),
    ]
    names: dict[tuple[float, float, float], list[str]] = {}
    for name, value in wanted:
        state = max(states, key=lambda s: (value(s), moment(s)), default=None)
        if state is not None and value(state) > ROUNDING:
            forces = tuple(round(v, 2) + 0.0 for v in (state.N, state.My, state.Mz))
            names.setdefault(forces, []).append(name)
    return tuple(LoadCase(", ".join(name), *key) for key, name in names.items())


def mean_strengths(f_ck: float) -> tuple[float, float]:
    """Return the mean tensile strength and modulus of concrete in N/mm², table 3.1."""
    f_cm = f_ck + 8
    tension = 0.3 * f_ck ** (2 / 3) if f_ck <= 50 else 2.12 * math.log(1 + f_cm / 10)
    return tension, 22_000 * (f_cm / 10) ** 0.3


def _concrete(grade: str, alpha_cc: float) -> tuple[tuple[float, float], bytes]:
    """Return the limit strains and the parabola-rectangle curve of EN 1992-1-1."""
    match = re.match(r"C(\d+)", grade)
    if match is None or not 0 < alpha_cc <= 1:
        raise ValueError("The concrete grade or alpha_cc is invalid.")
    f_ck = int(match[1])
    if not 12 <= f_ck <= 90:
        raise ValueError(f"EN 1992-1-1 has no concrete {grade}.")
    yielding, ultimate, exponent = 2.0, 3.5, 2.0
    if f_ck > 50:
        share = (90 - f_ck) / 100
        yielding += 0.085 * (f_ck - 50) ** 0.53
        ultimate = 2.6 + 35 * share**4
        exponent = 1.4 + 23.4 * share**4
    stress = alpha_cc * f_ck * 1000 / _GAMMA_C
    curve = [-stress, -yielding, exponent, -stress, -yielding - 5, -stress]
    tension = [0.0, 0.0, exponent, 0.0, 5.0, 0.0]
    name = f"{grade.rstrip('/')}, design values"
    return (-ultimate, -yielding), _material(name, curve, tension, concrete=True)


def _steel(name: str, strength: float, stiffness: float) -> bytes:
    """Return an ideally elastic-plastic curve; strength and stiffness in kN/m²."""
    strain = strength / stiffness * 1000
    curve = [strength, strain, 1.0, strength, max(strain + 5, _STEEL_LIMIT), strength]
    turned = [value if index == 2 else -value for index, value in enumerate(curve)]
    return _material(name, turned, curve)


def _elastic(name: str, stiffness: float, concrete: bool = False) -> bytes:
    """Return a straight line, for concrete without tension; stiffness in kN/m²."""
    strain = _STEEL_LIMIT
    stress = stiffness * strain / 1000
    curve = [stress, strain, 1.0, stress, strain + 5, stress]
    turned = [value if index == 2 else -value for index, value in enumerate(curve)]
    tension = [0.0, 0.0, 1.0, 0.0, 5.0, 0.0] if concrete else curve
    return _material(name, turned, tension, concrete)


def _material(
    name: str, compression: list[float], tension: list[float], concrete: bool = False
) -> bytes:
    """Return a material; INCA2 only designs sections with one marked as concrete."""
    text = name.encode("cp1252", "replace")[:40]
    values = [*compression, 0, 0, 0, 0, *tension, 0, 0, 0, 1, 2.5, 1, *[0.0] * 8]
    return struct.pack("<B40s6B30d", len(text), text, concrete, 0, 2, 0, 0, 0, *values)


def _with_circle_area(outline: list[Point], diameter: float) -> list[Point]:
    """Enlarge an inscribed polygon slightly, so that it has the area of the circle."""
    count = len(outline)
    area = count / 2 * math.sin(math.tau / count) * (diameter / 2) ** 2
    factor = math.sqrt(math.pi * diameter**2 / 4 / area)
    return [(y * factor, z * factor) for y, z in outline]
