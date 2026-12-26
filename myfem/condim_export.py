# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 17:20 CET: Claude Opus 5.6: Writes the largest moment for ConDim
# 2026-12-22 17:49 CET: Claude Opus 5.6: Writes the extreme internal forces of all concrete sections
# 2026-12-22 19:50 CET: Claude Opus 5.6: Cuts long names off without a note
# 2026-12-23 00:35 CET: Claude Opus 5.6: Uses the bars of circles
# 2026-12-25 05:25 CET: Claude Opus 5.6: Handles beams with a varying cross section
# 2026-12-25 18:19 CET: Claude Opus 5.6: Gives the places of forces and members for single places
# 2026-12-26 12:03 CET: Claude Opus 5.6: Adds construction stages

"""Write the extreme internal forces of all concrete sections for ConDim.

ConDim (https://condim.at) designs reinforced concrete sections. It reads the text
format of chapter 12.1 of its manual with "Importieren von Statik-Ergebnissen": a list
of members ("Bauteil"), each with one cross section and several positions. Names may
be longer than the 32 characters of the manual, up to 256 (tested with ConDim 8.3.6).
"""

import math
import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass, replace
from itertools import pairwise

from myfem.beam_results import CombinationResult
from myfem.section_shapes import bars_text

# ConDim identifies materials by their position in its lists for EN 1992.
CONCRETES = (
    "C12/15",
    "C16/20",
    "C20/25",
    "C25/30",
    "C30/37",
    "C35/45",
    "C40/50",
    "C45/55",
    "C50/60",
)
STEELS = ("BSt 420", "BSt 500", "BSt 550", "BSt 600")
LOAD_FACTOR = 1.4
_EN_1992, _KILONEWTON = 1, 2
_RECTANGLE, _T_BEAM, _CIRCLE = 1, 2, 3
_MAX_ENTRIES = 800  # members times the largest number of positions
_NAME_LENGTH = 220  # leaves space for additions such as the axis
ROUNDING = 0.005  # kN or kNm; the ConDim file has two decimals (0.01 kN, 0.01 kNm).
_TOLERANCE = 1e-9
# A material has no type, so concrete is recognized by its stiffness and weight.
_CONCRETE_E = (15e9, 50e9)  # Pa
_CONCRETE_WEIGHT = (10e3, 30e3)  # N/m³
_GRADE = re.compile(r"(?<![A-Za-z])C[ _-]?(\d\d)(?!\d)", re.IGNORECASE)


@dataclass(frozen=True)
class Forces:
    """Internal forces in kN and kNm at one place, with tension positive."""

    N: float
    Vy: float
    Vz: float
    T: float
    My: float
    Mz: float


@dataclass(frozen=True)
class Position:
    """Forces in the axes of ConDim: a positive moment stretches the lower side."""

    name: str
    moment: float
    axial: float
    shear: float
    torsion: float


@dataclass(frozen=True)
class Member:
    """One cross section in ConDim. ``turned`` is upside down compared to MyFEM."""

    name: str
    section: str
    concrete: str | None
    kind: int
    sizes: tuple[float, float, float, float]
    positions: tuple[Position, ...]
    turned: bool = False
    bar_distance: float | None = None

    @property
    def height(self) -> float:
        return self.sizes[0] if self.kind == _CIRCLE else self.sizes[1] + self.sizes[3]


@dataclass(frozen=True)
class CondimExport:
    """The members, and what the user has to know about them."""

    members: tuple[Member, ...]
    skipped: tuple[str, ...]
    notes: tuple[str, ...]


@dataclass(frozen=True)
class ConcreteDesign:
    """Input for ConDim that a MyFEM model does not contain.

    ``concrete`` is used for materials without a grade in their name. The distances
    reach from the concrete edge to the centre of the reinforcement.
    """

    concrete: str = "C25/30"
    steel: str = "BSt 550"
    distance_top: float = 0.05
    distance_bottom: float = 0.05
    load_factor: float = LOAD_FACTOR
    alpha_cc: float = 1.0


def default_load_factor(model: dict[str, object]) -> float:
    """Return 1.4 if no load combination contains a partial safety factor above 1."""
    factors = [
        abs(factor)
        for key in ("load_combinations", "stages")
        for combination in model.get(key, [])
        for factor in combination["cases"].values()
    ]
    return 1.0 if max(factors, default=0.0) > 1 + _TOLERANCE else LOAD_FACTOR


def is_concrete(material: dict[str, object]) -> bool:
    """Return whether the stiffness and weight are those of concrete."""
    weight = material.get("rho") or 0.0
    return (
        _CONCRETE_E[0] <= material["E"] <= _CONCRETE_E[1]
        and (weight == 0 or _CONCRETE_WEIGHT[0] <= weight <= _CONCRETE_WEIGHT[1])
        and not material.get("f_y")
    )


def beam_groups(model: dict[str, object]) -> dict[tuple[str, str], list[str]]:
    """Return the beams of each pair of section and material.

    Beams with a varying section are left out, see ``varying_beams``.
    """
    groups: dict[tuple[str, str], list[str]] = {}
    for beam in model["beams"]:
        if "section_end" in beam:
            continue
        key = (beam.get("section"), beam.get("material"))
        groups.setdefault(key, []).append(beam["id"])
    return groups


def varying_beams(model: dict[str, object]) -> list[str]:
    """Return why beams with a varying cross section are not exported."""
    return [
        f"{beam['id']} ({beam['section']} to {beam['section_end']}): the cross section "
        "varies along the beam"
        for beam in model["beams"]
        if "section_end" in beam
    ]


def prepare_export(
    model: dict[str, object], results: dict[str, CombinationResult]
) -> CondimExport:
    """Collect the extreme forces of every concrete section that ConDim supports.

    Beams with the same section and material form one member.
    """
    sections = {item["id"]: item for item in model["sections"]}
    materials = {item["id"]: item for item in model["materials"]}
    compression = model.get("conventions", {}).get("axial") == "compression"

    members: list[Member] = []
    skipped, both_axes, simplified, twisted = varying_beams(model), [], [], []
    for (section_id, material_id), beams in beam_groups(model).items():
        name = member_name(beams)
        section, material = sections.get(section_id), materials.get(material_id)
        reason = _unsupported(section, material)
        found: list[Member] = []
        if not reason:
            states = [
                state
                for result in results.values()
                for beam in beams
                if beam in result.diagrams
                for state in beam_states(result, beam, compression)
            ]
            found = _members(name, section, concrete_grade(material_id), states)
            reason = "" if found else "no internal forces"
        if reason:
            skipped.append(f"{'; '.join(beams)} ({section_id}): {reason}")
            continue
        members += found
        torsion = max(abs(state.T) for state in states)
        if section["shape"]["type"] == "circle" and torsion > ROUNDING:
            twisted.append(f"{name} (max |T| = {torsion:.2f} kNm)")
        if section["shape"]["type"] != "circle" and any(
            abs(state.My) > ROUNDING and abs(state.Mz) > ROUNDING for state in states
        ):
            both_axes.append(name)
        if len(section["shape"].get("rectangles", [])) > 1:
            simplified.append(section_id)
    return CondimExport(
        tuple(_with_unique_names(members)),
        tuple(skipped),
        tuple(_notes(members, both_axes, simplified, twisted)),
    )


def condim_text(export: CondimExport, design: ConcreteDesign) -> str:
    """Return the ConDim import file."""
    if not export.members:
        raise ValueError(
            "\n".join(["No beam can be exported to ConDim.", *export.skipped])
        )
    longest = max(len(member.positions) for member in export.members)
    if len(export.members) * longest >= _MAX_ENTRIES:
        raise ValueError("The model has too many cross sections for one ConDim file.")
    lines = [
        "*** Projekt, Abschnitt (32Zeichen) *******",
        "MyFEM",
        "",
        "*** Norm, Krafteinheit  ******************",
        f"{_EN_1992} {_KILONEWTON}",
    ]
    for member in export.members:
        lines += _member_lines(member, design)
    return "\r\n".join(lines) + "\r\n"


def _member_lines(member: Member, design: ConcreteDesign) -> list[str]:
    concrete = member.concrete or design.concrete
    distances = [design.distance_bottom, design.distance_top]
    if member.bar_distance is not None:
        distances = [member.bar_distance] * 2
    if concrete not in CONCRETES or design.steel not in STEELS:
        raise ValueError("The concrete or steel grade is not in ConDim's list.")
    if min(distances) <= 0 or sum(distances) >= member.height:
        raise ValueError(
            "The edge distances must be positive and together smaller than the "
            f"height of section {member.section}, {member.height:g} m."
        )
    if design.load_factor <= 0:
        raise ValueError("The load factor must be positive.")
    if member.turned:
        distances.reverse()
    if member.kind == _CIRCLE:
        distances = [max(distances)] * 2
    materials = f"{CONCRETES.index(concrete) + 1} {STEELS.index(design.steel) + 1}"
    lines = [
        "*** Bauteil (32Zeichen) ******************",
        member.name,
        "*** Beton, Stahl, R_u, R_o, sym.Bew., FlTW",
        f"{materials} {distances[0]:.3f} {distances[1]:.3f} 0 0",
        "*** Querschnitt-Typ, Abmessungen *********",
        " ".join([str(member.kind), *(f"{size:.3f}" for size in member.sizes)]),
        "*** Knicklaengen: Lky, Lkz ***************",
        "0.000 0.000",
    ]
    for position in member.positions:
        values = (
            position.moment,
            position.axial,
            position.shear,
            position.torsion,
            design.load_factor,
        )
        lines += [
            "*** Position (32 Zeichen)*****************",
            position.name,
            "*** Schnittkraefte: M,N,Q,T, Sicherheit **",
            " ".join(f"{value + 0.0:.2f}" for value in values),  # no "-0.00"
        ]
    return [*lines, "*** Endekriterium Bauteil ****************"]


def _unsupported(
    section: dict[str, object] | None, material: dict[str, object] | None
) -> str:
    """Return why ConDim cannot design the section, or an empty text."""
    if material is None or not is_concrete(material):
        return "the material is not concrete"
    grade = concrete_grade(material["id"])
    if grade is not None and grade not in CONCRETES:
        return f"ConDim has no concrete {grade.rstrip('/')}"
    if section is None or "shape" not in section:
        return "the cross section has no shape with dimensions"
    if section["shape"]["type"] == "polygon":
        return "ConDim does not support polygons"
    return ""


def concrete_grade(material_id: str) -> str | None:
    """Return the grade in a name such as C30/37 or C30, or None without one."""
    match = _GRADE.search(material_id)
    if match is None:
        return None
    start = f"C{match[1]}/"
    return next((name for name in CONCRETES if name.startswith(start)), start)


def beam_states(
    result: CombinationResult, beam: str, compression: bool
) -> list[Forces]:
    """Return the forces at all samples and at extremes between two samples."""
    return [state for _, state in placed_states(result, beam, compression)]


def placed_states(
    result: CombinationResult, beam: str, compression: bool
) -> list[tuple[float, Forces]]:
    """Return ``beam_states`` with their places from 0 to 1.

    An extreme between two samples gets the place of the nearest one.
    """
    diagrams = result.diagrams[beam]
    names = Forces.__dataclass_fields__
    states = [
        Forces(**{name: diagrams[name][index][1] for name in names})
        for index in range(len(diagrams["N"]))
    ]
    last = diagrams["N"][-1][0] or 1.0
    places = [place / last for place, _ in diagrams["N"]]
    for name in names:
        samples = [value for _, value in diagrams[name]]
        limits = zip(result.extremes[beam][name], (max, min), strict=True)
        for extreme, choose in limits:
            nearest = samples.index(choose(samples))
            if abs(extreme - samples[nearest]) > ROUNDING:
                changes = {name: extreme}
                # The shear force is zero where the moment has an inner extreme.
                if name in ("My", "Mz"):
                    changes["Vz" if name == "My" else "Vy"] = 0.0
                states.append(replace(states[nearest], **changes))
                places.append(places[nearest])
    if compression:
        states = [replace(state, N=0.0 - state.N) for state in states]
    return list(zip(places, states, strict=True))


def place_members(
    name: str, section: dict[str, object], concrete: str | None, states: list[Forces]
) -> list[Member]:
    """Return members in which every state is one position, named by its index.

    The states must bend about one axis only, except for circles.
    """
    if section["shape"]["type"] == "circle":
        found = _members(name, section, concrete, states)
        positions = [
            Position(
                str(index),
                math.hypot(state.My, state.Mz),
                state.N,
                math.hypot(state.Vy, state.Vz),
                0.0,
            )
            for index, state in enumerate(states)
        ]
        return [replace(member, positions=tuple(positions)) for member in found]
    turned = any(max(abs(s.Mz), abs(s.Vy)) > ROUNDING for s in states)
    positions = tuple(
        Position(
            str(index),
            *((s.Mz, s.N, -s.Vy) if turned else (s.My, s.N, s.Vz)),
            s.T,
        )
        for index, s in enumerate(states)
    )
    axis = "Mz" if turned else "My"
    return _bending_members(name, section, concrete, axis, False, positions)


def _members(
    name: str, section: dict[str, object], concrete: str | None, states: list[Forces]
) -> list[Member]:
    shape = section["shape"]
    if shape["type"] == "circle":
        # ConDim has no torsion for circles and stops with an error if it is given.
        positions = _positions(
            [replace(state, T=0.0) for state in states],
            lambda state: math.hypot(state.My, state.Mz),
            lambda state: math.hypot(state.Vy, state.Vz),
            ("max sqrt(My^2+Mz^2)", None, "max sqrt(Vy^2+Vz^2)"),
            True,
        )
        sizes = (shape["d"], 0.0, 0.0, 0.0)
        if bars := bars_text(shape):
            name = f"{name}, {bars}"
        member = Member(
            name,
            section["id"],
            concrete,
            _CIRCLE,
            sizes,
            positions,
            bar_distance=shape.get("bar_distance"),
        )
        return [member] if positions else []

    about_z = any(max(abs(s.Mz), abs(s.Vy)) > ROUNDING for s in states)
    about_y = any(max(abs(s.My), abs(s.Vz)) > ROUNDING for s in states)
    both = about_y and about_z
    members = []
    if about_y or not about_z:
        positions = _positions(
            states,
            lambda state: state.My,
            lambda state: state.Vz,
            ("max My", "min My", "max |Vz|"),
            True,
        )
        members += _bending_members(name, section, concrete, "My", both, positions)
    if about_z:
        # The lower side is local -y, so the shear force changes its sign.
        positions = _positions(
            states,
            lambda state: state.Mz,
            lambda state: -state.Vy,
            ("max Mz", "min Mz", "max |Vy|"),
            not about_y,
        )
        members += _bending_members(name, section, concrete, "Mz", both, positions)
    return members


def _positions(
    states: list[Forces],
    moment: Callable[[Forces], float],
    shear: Callable[[Forces], float],
    names: tuple[str, str | None, str],
    with_axial: bool,
) -> tuple[Position, ...]:
    """Return the places with the extreme forces, without those that are zero.

    If a force is equal at several places, the one with the largest moment is taken,
    and for the moment itself the one with the largest shear force.
    """
    wanted = [(names[0], moment, shear)]
    if names[1]:
        wanted.append((names[1], lambda state: -moment(state), shear))
    wanted.append((names[2], lambda state: abs(shear(state)), moment))
    if with_axial:
        wanted += [
            ("max N", lambda state: state.N, moment),
            ("min N", lambda state: -state.N, moment),
            ("max |T|", lambda state: abs(state.T), moment),
        ]
    positions = []
    for name, value, second in wanted:
        state = max(states, key=lambda s: (value(s), abs(second(s))), default=None)
        if state is not None and abs(value(state)) > ROUNDING:
            positions.append(
                Position(name, moment(state), state.N, shear(state), state.T)
            )
    return tuple(positions)


def _bending_members(
    name: str,
    section: dict[str, object],
    concrete: str | None,
    axis: str,
    name_axis: bool,
    positions: tuple[Position, ...],
) -> list[Member]:
    """Return one member, or one for each compression side of a reduced section."""
    strips = _strips(section["shape"], axis)
    kind, sizes = _condim_sizes(strips)
    turned_kind, turned_sizes = _condim_sizes(strips[::-1])
    if len(strips) <= 2 or kind == turned_kind == _RECTANGLE:
        name = f"{name} {axis}" if name_axis else name
        member = Member(name, section["id"], concrete, kind, sizes, positions)
        return [member] if positions else []
    upright = tuple(item for item in positions if item.moment >= 0)
    turned = tuple(
        replace(item, moment=-item.moment, shear=-item.shear)
        for item in positions
        if item.moment < 0
    )
    members = [
        Member(f"{name} {axis}>0", section["id"], concrete, kind, sizes, upright),
        Member(
            f"{name} {axis}<0 turned",
            section["id"],
            concrete,
            turned_kind,
            turned_sizes,
            turned,
            True,
        ),
    ]
    return [member for member in members if member.positions]


def _strips(shape: dict[str, object], axis: str) -> list[tuple[float, float]]:
    """Return width and height of the horizontal strips from top to bottom.

    The width is the sum of all parts in a strip. Sideways offsets are neglected.
    """
    if shape["type"] == "rectangle":
        parts = [{"b": shape["b"], "h": shape["h"], "y": 0.0, "z": 0.0}]
    else:
        parts = shape["rectangles"]
    # Width, top, and bottom of each part. For Mz, the lower side is local -y.
    boxes = [
        (part["b"], part["z"] - part["h"] / 2, part["z"] + part["h"] / 2)
        if axis == "My"
        else (part["h"], -part["y"] - part["b"] / 2, -part["y"] + part["b"] / 2)
        for part in parts
    ]
    strips: list[tuple[float, float]] = []
    for top, bottom in pairwise(sorted({edge for box in boxes for edge in box[1:]})):
        if bottom - top < _TOLERANCE:
            continue
        middle = (top + bottom) / 2
        width = math.fsum(box[0] for box in boxes if box[1] < middle < box[2])
        if strips and abs(strips[-1][0] - width) < _TOLERANCE:
            strips[-1] = (width, strips[-1][1] + bottom - top)
        else:
            strips.append((width, bottom - top))
    return strips


def _condim_sizes(
    strips: list[tuple[float, float]],
) -> tuple[int, tuple[float, float, float, float]]:
    """Return a section with the upper side in compression.

    Two strips are kept. Of more strips, the flange is the uppermost one and the web
    has the smallest width, so I-sections and boxes become T-beams.
    """
    flange, thickness = strips[0]
    height = math.fsum(strip[1] for strip in strips)
    web = strips[1][0] if len(strips) == 2 else min(strip[0] for strip in strips)
    if abs(web - flange) < _TOLERANCE:
        return _RECTANGLE, (web, height, 0.0, 0.0)
    return _T_BEAM, (web, height - thickness, flange, thickness)


def _with_unique_names(members: list[Member]) -> list[Member]:
    """Number names that became equal without their special characters."""
    used: set[str] = set()
    unique = []
    for member in members:
        name, number = member.name, 2
        while name.casefold() in used:
            name, number = f"{member.name} ({number})", number + 1
        used.add(name.casefold())
        unique.append(replace(member, name=name))
    return unique


def _notes(
    members: list[Member],
    both_axes: list[str],
    simplified: list[str],
    twisted: list[str],
) -> list[str]:
    notes = []
    if both_axes:
        notes.append(
            f"BIAXIAL BENDING IS NOT COVERED. My and Mz act together in "
            f"{', '.join(both_axes)}, but ConDim designs each axis alone. Check the "
            "combined effect separately."
        )
    if simplified:
        notes.append(
            f"Sideways offsets are neglected in {', '.join(dict.fromkeys(simplified))}, "
            "so an L becomes a T. Sections with more than two different widths become a "
            "T-beam or rectangle with the compression flange and the narrowest web."
        )
    if twisted:
        notes.append(
            f"TORSION IS NOT EXPORTED for {', '.join(twisted)}: ConDim cannot design "
            "circular sections for torsion."
        )
    if any(member.bar_distance is not None for member in members):
        notes.append(
            "ConDim cannot read bars. MyFEM exports their edge distance and writes their "
            "area into the name of the Bauteil: compare it with the required area."
        )
    if any(member.turned for member in members):
        notes.append(
            '"turned" members are upside down: their lower side in MyFEM is the '
            "compression flange on top, and M and V have the opposite sign."
        )
    return notes


def member_name(beams: list[str]) -> str:
    """Join all beam names, or as many as ConDim can handle."""
    name = ";".join(_ascii(beam) for beam in beams)
    if len(name) <= _NAME_LENGTH:
        return name
    # Cut between two names, because a part of a name could be another beam.
    return name[: _NAME_LENGTH + 1].rpartition(";")[0] or name[:_NAME_LENGTH]


def _ascii(text: str) -> str:
    """Return a name without umlauts, which ConDim does not accept."""
    for letter, plain in zip("äöüÄÖÜß", ("ae", "oe", "ue", "Ae", "Oe", "Ue", "ss")):
        text = text.replace(letter, plain)
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", plain).strip()
