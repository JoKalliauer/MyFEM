# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 17:20 CET: Claude Opus 5.6: Writes the largest moment for ConDim

"""Write the cross section with the largest bending moment for ConDim.

ConDim (https://condim.at) designs reinforced concrete sections. It reads the text
format of chapter 12.1 of its manual with "Importieren von Statik-Ergebnissen".
"""

import re
import unicodedata
from dataclasses import dataclass
from itertools import pairwise

from myfem.beam_results import CombinationResult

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
_EN_1992, _KILONEWTON = 1, 2
_RECTANGLE, _T_BEAM, _CIRCLE = 1, 2, 3
_TEXT_LENGTH = 32
_ROUNDING = 0.005  # kN or kNm; the result file has two decimals.
_TOLERANCE = 1e-9


@dataclass(frozen=True)
class DesignForces:
    """Internal forces in kN and kNm where the bending moment is largest.

    ``moment`` stretches the lower side if positive: local +z for ``My``, local -y
    for ``Mz``. ``axial`` is positive in tension. ``position`` is relative.
    """

    combination: str
    beam: str
    position: float
    axis: str
    moment: float
    axial: float
    shear: float
    torsion: float
    other_moment: float


@dataclass(frozen=True)
class ConcreteDesign:
    """Input for ConDim that a MyFEM model does not contain.

    The distances reach from the concrete edge to the centre of the reinforcement.
    """

    concrete: str = "C25/30"
    steel: str = "BSt 550"
    distance_top: float = 0.05
    distance_bottom: float = 0.05
    load_factor: float = 1.0


def largest_moment(
    results: dict[str, CombinationResult], compression_positive: bool = False
) -> DesignForces:
    """Return the forces at the largest absolute ``My`` or ``Mz`` of all beams.

    The other forces belong to the same position and combination. If the moment is
    equal at several places, the one with the largest shear force is taken.
    """
    candidates = [
        forces
        for combination, result in results.items()
        for beam in result.diagrams
        for axis in ("My", "Mz")
        for forces in _candidates(combination, result, beam, axis)
    ]
    largest = max(
        candidates,
        key=lambda forces: (abs(forces.moment), abs(forces.shear)),
        default=None,
    )
    if largest is None or abs(largest.moment) <= _ROUNDING:
        raise ValueError("The results contain no bending moment.")
    if compression_positive:
        return DesignForces(**{**vars(largest), "axial": 0.0 - largest.axial})
    return largest


def _candidates(
    combination: str, result: CombinationResult, beam: str, axis: str
) -> list[DesignForces]:
    diagrams = result.diagrams[beam]
    shear, sign, other = ("Vz", 1, "Mz") if axis == "My" else ("Vy", -1, "My")

    def forces(index: int, **changes: float) -> DesignForces:
        values = {name: samples[index][1] for name, samples in diagrams.items()}
        return DesignForces(
            **{
                "combination": combination,
                "beam": beam,
                "axis": axis,
                "position": diagrams[axis][index][0] / 10,
                "moment": values[axis],
                "axial": values["N"],
                "shear": sign * values[shear],
                "torsion": values["T"],
                "other_moment": values[other],
            }
            | changes
        )

    moments = [value for _, value in diagrams[axis]]
    found = [forces(index) for index in range(len(moments))]
    # The exact extremes can lie between two samples, where the shear force is zero.
    for extreme, choose in zip(result.extremes[beam][axis], (max, min), strict=True):
        nearest = moments.index(choose(moments))
        if abs(extreme - moments[nearest]) > _ROUNDING:
            position = _zero_near(diagrams[shear], nearest)
            found.append(
                forces(nearest, moment=extreme, shear=0.0, position=position / 10)
            )
    return found


def _zero_near(samples: list[tuple[float, float]], index: int) -> float:
    """Return where the samples next to an index change their sign."""
    for (start, first), (end, last) in pairwise(samples[max(index - 1, 0) : index + 2]):
        if first * last < 0:
            return start + (end - start) * first / (first - last)
    return samples[index][0]


def condim_text(
    model: dict[str, object], forces: DesignForces, design: ConcreteDesign
) -> str:
    """Return the ConDim import file for one cross section."""
    beam = next(item for item in model["beams"] if item["id"] == forces.beam)
    section = next(
        (item for item in model["sections"] if item["id"] == beam["section"]), None
    )
    if section is None or "shape" not in section:
        raise ValueError(
            f"Beam {forces.beam} has the largest moment, but its cross section "
            f"{beam['section']} has no shape. ConDim needs the dimensions: define the "
            "section with shape=rectangle, circle, or rectangles."
        )
    kind, sizes = _condim_section(section, forces.axis)
    height = sizes[0] if kind == _CIRCLE else sizes[1] + sizes[3]
    _check_design(design, height)
    values = (
        forces.moment,
        forces.axial,
        forces.shear,
        forces.torsion,
        design.load_factor,
    )
    place = f"x={forces.position * beam['length']:.3f}m {forces.combination}"
    lines = [
        "*** Projekt, Abschnitt (32Zeichen) *******",
        "MyFEM",
        f"max |{forces.axis}|",
        "*** Norm, Krafteinheit  ******************",
        f"{_EN_1992} {_KILONEWTON}",
        "*** Bauteil (32Zeichen) ******************",
        _ascii(f"{forces.beam} {section['id']}"),
        "*** Beton, Stahl, R_u, R_o, sym.Bew., FlTW",
        (
            f"{CONCRETES.index(design.concrete) + 1} {STEELS.index(design.steel) + 1} "
            f"{design.distance_bottom:.3f} {design.distance_top:.3f} 0 0"
        ),
        "*** Querschnitt-Typ, Abmessungen *********",
        " ".join([str(kind), *(f"{size:.3f}" for size in sizes)]),
        "*** Knicklaengen: Lky, Lkz ***************",
        "0.000 0.000",
        "*** Position (32 Zeichen)*****************",
        _ascii(place),
        "*** Schnittkraefte: M,N,Q,T, Sicherheit **",
        " ".join(f"{value + 0.0:.2f}" for value in values),  # no "-0.00"
        "*** Endekriterium Bauteil ****************",
    ]
    return "\r\n".join(lines) + "\r\n"


def design_notes(forces: DesignForces) -> list[str]:
    """Return what the exported forces leave out."""
    notes = [
        (
            "Only the section with the largest moment is exported. Shear, torsion, and "
            "axial force can be larger elsewhere. Buckling lengths are 0."
        )
    ]
    if abs(forces.other_moment) > max(_ROUNDING, 0.01 * abs(forces.moment)):
        other = "Mz" if forces.axis == "My" else "My"
        notes.append(
            f"{other} = {forces.other_moment:.2f} kNm acts at the same place and is "
            "not exported, because this format has one bending direction."
        )
    return notes


def _condim_section(section: dict[str, object], axis: str) -> tuple[int, list[float]]:
    """Return the type and the four dimensions of a section in ConDim."""
    shape = section["shape"]
    if shape["type"] == "circle":
        return _CIRCLE, [shape["d"], 0.0, 0.0, 0.0]
    if shape["type"] == "rectangle":
        parts = [{"b": shape["b"], "h": shape["h"], "y": 0.0, "z": 0.0}]
    else:
        parts = shape.get("rectangles", [])
    # Width, height, sideways position, and depth, with the lower side below.
    boxes = [
        (part["b"], part["h"], part["y"], part["z"])
        if axis == "My"
        else (part["h"], part["b"], part["z"], -part["y"])
        for part in parts
    ]
    if len(boxes) == 1:
        return _RECTANGLE, [boxes[0][0], boxes[0][1], 0.0, 0.0]
    if len(boxes) == 2:
        upper, lower = sorted(boxes, key=lambda box: box[3])
        stacked = abs(lower[3] - upper[3] - (upper[1] + lower[1]) / 2) < _TOLERANCE
        if stacked and abs(upper[2] - lower[2]) < _TOLERANCE:
            return _T_BEAM, [lower[0], lower[1], upper[0], upper[1]]
    raise ValueError(
        f"Section {section['id']} cannot be exported for {axis}. Possible are a "
        "rectangle, a circle, and a symmetric T-beam of two rectangles."
    )


def _check_design(design: ConcreteDesign, height: float) -> None:
    if design.concrete not in CONCRETES or design.steel not in STEELS:
        raise ValueError("The concrete or steel grade is not in ConDim's list.")
    distances = (design.distance_top, design.distance_bottom)
    if min(distances) <= 0 or sum(distances) >= height:
        raise ValueError(
            "The edge distances must be positive and together smaller than the "
            f"section height of {height:g} m."
        )
    if design.load_factor <= 0:
        raise ValueError("The load factor must be positive.")


def _ascii(text: str) -> str:
    """Return a name that ConDim accepts: at most 32 ASCII characters."""
    for letter, plain in zip("äöüÄÖÜß", ("ae", "oe", "ue", "Ae", "Oe", "Ue", "ss")):
        text = text.replace(letter, plain)
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", plain).strip()[:_TEXT_LENGTH]
