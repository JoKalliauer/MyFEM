# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 18:03 CET: Claude Opus 5.6: Chooses the places of a design and reads its results
# 2026-12-25 20:24 CET: Claude Opus 5.6: Calculates crack widths with INCA2 and offers its download
# 2026-12-26 10:09 CET: Claude Opus 5.6: Moves the design by EN 1992 to EN 1995 to extensions, with National Annexes

"""Places at which a design program determines the reinforcement, and its results.

A design program needs time for each place, so there are only a few: both ends of the
beam, the largest bending moment, and all places whose forces the exports would use.
The extensions EC2, ConDim, and INCA2 use them and write a JSON file for MyFEM.
"""

import json
import math
from collections.abc import Callable, Collection
from dataclasses import asdict, dataclass, field
from pathlib import Path

from myfem.beam_results import CombinationResult
from myfem.condim_export import ROUNDING, Forces, placed_states

_SAME_PLACE = 1e-6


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
class DesignPlace:
    """One place of a beam, from 0 to 1, with its forces in all combinations."""

    beam: str
    place: float
    states: tuple[tuple[str, Forces], ...]


@dataclass(frozen=True)
class Required:
    """Required reinforcement at one place, or a note why there is none.

    ``bottom`` and ``top`` are areas in cm² at the side of local +z and -z, for bending
    about z at the side of -y and +y. ``around`` is an area spread over the whole edge.
    ``stirrups`` is in cm²/m for each of two legs, None if they were not designed.
    ``crack_width`` in mm and ``steel_stress`` in N/mm² belong to service loads and the
    bars in ``bars``, which also says why there is no crack width.
    """

    beam: str
    place: float
    bottom: float | None = None
    top: float | None = None
    around: float | None = None
    stirrups: float | None = None
    combination: str = ""
    note: str = ""
    crack_width: float | None = None
    steel_stress: float | None = None
    bars: str = ""


@dataclass(frozen=True)
class Design:
    """All results of a design program, and what the user has to know."""

    program: str
    required: tuple[Required, ...] = ()
    skipped: tuple[str, ...] = ()
    notes: tuple[str, ...] = field(default=())


def design_places(
    model: dict[str, object],
    results: dict[str, CombinationResult],
    beam: str,
    service: Collection[str] = (),
) -> list[DesignPlace]:
    """Return the places of a beam that need a design, from its start to its end.

    The extremes of the combinations in ``service`` get places of their own.
    """
    compression = model.get("conventions", {}).get("axial") == "compression"
    states = [
        (name, place, state)
        for name, result in results.items()
        if beam in result.diagrams and result.lower is None
        for place, state in placed_states(result, beam, compression)
    ]
    if not states:
        return []

    def moment(state: Forces) -> float:
        return math.hypot(state.My, state.Mz)

    wanted: list[Callable[[Forces], float]] = [
        moment,
        lambda s: s.My,
        lambda s: -s.My,
        lambda s: s.Mz,
        lambda s: -s.Mz,
        lambda s: abs(s.Vy),
        lambda s: abs(s.Vz),
        lambda s: math.hypot(s.Vy, s.Vz),
        lambda s: abs(s.T),
        lambda s: s.N,
        lambda s: -s.N,
    ]
    places = {0.0, 1.0}
    serving = [state for state in states if state[0] in service]
    searched = [(states, value) for value in wanted]
    searched += [(serving, value) for value in wanted[:5] if serving]
    for among, value in searched:
        # Of equal forces, the one with the largest moment counts, as in the exports.
        _, place, state = max(among, key=lambda s: (value(s[2]), moment(s[2])))
        known = any(abs(other - place) < _SAME_PLACE for other in places)
        if value(state) > ROUNDING and not known:
            places.add(place)
    return [
        DesignPlace(
            beam,
            place,
            tuple(
                dict.fromkeys(
                    (name, state)
                    for name, position, state in states
                    if abs(position - place) < _SAME_PLACE
                )
            ),
        )
        for place in sorted(places)
    ]


def governing(beam: str, place: float, single: list[tuple[str, Required]]) -> Required:
    """Join the designs of all combinations at one place; the largest areas count."""
    if note := next((item.note for _, item in single if item.note), ""):
        return Required(beam, place, note=note)

    def largest(name: str) -> float | None:
        values = [getattr(item, name) for _, item in single]
        return max((value for value in values if value is not None), default=None)

    def area(item: Required) -> float:
        return sum(value or 0.0 for value in (item.bottom, item.top, item.around))

    names = [name for name, item in sorted(single, key=lambda s: -area(s[1]))]
    return Required(
        beam,
        place,
        largest("bottom"),
        largest("top"),
        largest("around"),
        largest("stirrups"),
        names[0] if names else "",
    )


def write_design(path: Path, design: Design) -> None:
    """Save the results for MyFEM."""
    text = json.dumps(asdict(design), ensure_ascii=False, indent=2, sort_keys=True)
    path.write_text(text + "\n", encoding="utf-8")


def read_design(path: Path) -> Design:
    """Read the results of an extension."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return Design(
            str(data["program"]),
            tuple(Required(**item) for item in data["required"]),
            tuple(map(str, data["skipped"])),
            tuple(map(str, data["notes"])),
        )
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(f"The design results are invalid: {error}") from error
