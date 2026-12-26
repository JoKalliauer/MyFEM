# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 21:33 CET: Claude Opus 5.6: Checks the command design and joins beams to members
# 2026-12-25 21:51 CET: Claude Opus 5.6: Adds springs between nodes and at beam ends, and offset beam ends
# 2026-12-25 22:23 CET: Claude Opus 5.6: Designs steel by EN 1993-1-1 and timber by EN 1995-1-1
# 2026-12-26 10:09 CET: Claude Opus 5.6: Moves the design by EN 1992 to EN 1995 to extensions, with National Annexes

"""Settings of the checks, and the members that they look at.

The checks by the Eurocodes are extensions, see ``myfem/extensions.py``. Their settings
belong to the model, so they are read and validated here.

The JSON field ``design`` holds the settings of the whole model and, in ``members``,
those of single members. A member is a straight chain of beams, such as a girder that is
divided by nodes for its loads.
"""

import math
import shlex
from dataclasses import dataclass

from myfem.connections import ENDS, beam_ends
from myfem.envelopes import beam_chain

DEFLECTION_LIMIT = 300.0
NUMBER_OPTIONS = (
    *("deflection", "gamma_M0", "gamma_M1", "gamma_M"),
    "service_class",
)
# Load durations of timber, from the longest to the shortest
DURATIONS = ("permanent", "long", "medium", "short", "instantaneous")
# National Annexes: none (the recommended values), Germany, and Austria
ANNEXES = {"EN": "none", "DE": "Germany", "AT": "Austria"}
_SLAB = ("slab_b", "slab_h", "slab_f_ck", "studs", "stud_d", "stud_h")
MEMBER_OPTIONS = (
    *("deflection", "L_y", "L_z", "L_LT", "M_cr"),
    *(*_SLAB, "slab_rib", "stud_f_u", "stud_k"),
)
_STRAIGHT = 1 - 1e-6


@dataclass(frozen=True)
class Member:
    """A straight chain of beams from its start to its end.

    ``turned`` tells for each beam whether it runs against the member. ``free`` tells for
    the start and the end whether nothing holds it. ``options`` come from the script.
    """

    beams: tuple[str, ...]
    turned: tuple[bool, ...]
    lengths: tuple[float, ...]
    free: tuple[bool, bool]
    options: dict[str, float]

    @property
    def name(self) -> str:
        """Return the names of the beams, shortened for long chains."""
        if len(self.beams) > 3:
            return f"{self.beams[0]}+...+{self.beams[-1]}"
        return "+".join(self.beams)

    @property
    def length(self) -> float:
        """Return the length in m."""
        return math.fsum(self.lengths)


def validate_design(data: dict[str, object]) -> dict[str, object]:
    """Return the checked settings of the design checks; empty if there are none."""
    design = data.get("design", {})
    if not isinstance(design, dict):
        raise TypeError("Model design must be an object")
    known = {*NUMBER_OPTIONS, "annex", "service", "durations", "members"}
    if unknown := set(design) - known:
        raise ValueError(f"Unknown design setting {min(unknown)!r}")
    _check_numbers(design, NUMBER_OPTIONS)
    names = {item["id"] for item in data.get("load_combinations", [])}
    service = design.get("service", [])
    if not isinstance(service, list):
        raise TypeError("The design setting service must list load combinations")
    for name in service:
        if name not in names:
            raise ValueError(f"Unknown load combination {name!r} in design service=")
    if design.get("service_class", 1) not in (1, 2, 3):
        raise ValueError("The design setting service_class must be 1, 2, or 3")
    if design.get("annex", "EN") not in ANNEXES:
        raise ValueError(
            f"The design setting annex must be one of {', '.join(ANNEXES)}"
        )
    durations = design.get("durations", {})
    if not isinstance(durations, dict):
        raise TypeError("The design setting durations must be an object")
    cases = {str(load.get("case")) for load in data.get("loads", [])}
    for case, duration in durations.items():
        if duration not in DURATIONS:
            raise ValueError(
                f"The load duration of case {case!r} must be {', '.join(DURATIONS[:-1])}, "
                f"or {DURATIONS[-1]}"
            )
        if case not in cases:
            raise ValueError(f"Unknown load case {case!r} in design durations=")
    members = design.get("members", [])
    if not isinstance(members, list):
        raise TypeError("Model design members must be a list")
    beams = {str(beam["id"]): beam for beam in data.get("beams", [])}
    used: set[str] = set()
    for member in members:
        if not isinstance(member, dict) or not isinstance(member.get("path"), list):
            raise TypeError("Each design member needs a path of beams")
        if unknown := set(member) - {"path", *MEMBER_OPTIONS}:
            raise ValueError(f"Unknown setting {min(unknown)!r} of a design member")
        _check_numbers(member, MEMBER_OPTIONS)
        if any(key.startswith(("slab", "stud")) for key in member) and (
            missing := [key for key in _SLAB if key not in member]
        ):
            raise ValueError(
                f"A design member with a slab also needs {', '.join(missing)}"
            )
        path = member["path"]
        beam_chain(beams, path)
        if repeated := used.intersection(path):
            raise ValueError(
                f"Beam {min(repeated)!r} is in more than one design member"
            )
        used.update(path)
        axes = _directions(data, path)
        if any(abs(_dot(axes[0], axis)) < _STRAIGHT for axis in axes[1:]):
            raise ValueError(
                f"The design member {','.join(path)} is not straight; give each straight "
                "part a member of its own"
            )
    return design


def with_design_options(text: str, design: dict[str, object]) -> str:
    """Return the script with another ``design options`` command."""
    kept = [
        line
        for line in text.split("\n")
        if line.split("#")[0].split()[:2] != ["design", "options"]
    ]
    tokens = [shlex.quote(token) for token in option_tokens(design)]
    if tokens:
        kept = [
            *"\n".join(kept).rstrip().split("\n"),
            " ".join(["design options", *tokens]),
        ]
    return "\n".join(kept)


def option_tokens(design: dict[str, object]) -> list[str]:
    """Return the settings of the whole model as options of ``design options``."""
    tokens = [f"{key}={design[key]:.12g}" for key in NUMBER_OPTIONS if key in design]
    if "annex" in design:
        tokens.append(f"annex={design['annex']}")
    if design.get("service"):
        tokens.append(f"service={','.join(design['service'])}")
    if durations := design.get("durations"):
        pairs = (f"{case}:{duration}" for case, duration in durations.items())
        tokens.append(f"durations={','.join(pairs)}")
    return tokens


def parse_durations(text: str) -> dict[str, str]:
    """Return the load durations of ``G:permanent,S:short``."""
    result = {}
    for part in text.split(","):
        case, separator, duration = part.rpartition(":")
        if not separator or not case:
            raise ValueError("durations= needs CASE:DURATION, such as S:short")
        if case in result:
            raise ValueError(f"Load case {case!r} is in durations= more than once")
        result[case] = duration
    return result


def _check_numbers(record: dict[str, object], keys: tuple[str, ...]) -> None:
    for key in keys:
        value = record.get(key, 1.0)
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or value <= 0
        ):
            raise ValueError(f"The design setting {key} must be a positive number")


def _dot(first: tuple[float, ...], second: tuple[float, ...]) -> float:
    return math.fsum(a * b for a, b in zip(first, second, strict=True))


def _directions(data: dict[str, object], path: list[str]) -> list[tuple[float, ...]]:
    nodes = {node["id"]: (node["x"], node["y"], node["z"]) for node in data["nodes"]}
    beams = {beam["id"]: beam for beam in data["beams"]}
    result = []
    for name in path:
        start, end = beam_ends(nodes, beams[name])
        vector = [b - a for a, b in zip(start, end, strict=True)]
        length = math.hypot(*vector)
        result.append(tuple(value / length for value in vector))
    return result


def design_members(data: dict[str, object]) -> list[Member]:
    """Return all members: those of the script, and all other beams joined to chains.

    Beams are joined if they continue straight at a node without a support, a spring, an
    offset, or another beam. A hinge between them does not end the member.
    """
    beams = {str(beam["id"]): beam for beam in data["beams"]}
    given = data.get("design", {}).get("members", [])
    fixed = {name for member in given for name in member["path"]}
    at_node: dict[str, list[str]] = {}
    for name, beam in beams.items():
        for key in ("node_start", "node_end"):
            at_node.setdefault(str(beam[key]), []).append(name)
    axes = dict(zip(beams, _directions(data, list(beams)), strict=True))
    supports = {str(item["node"]): item for item in data["supports"]}
    planar = _normal_axis(data)
    sprung = {
        str(spring[key])
        for spring in data.get("springs", [])
        for key in ("node_start", "node_end")
    }

    def is_beside(name: str, node: str) -> bool:
        return any(
            str(beams[name][f"node_{end}"]) == node and f"offset_{end}" in beams[name]
            for end in ENDS
        )

    def next_beam(name: str, node: str) -> str | None:
        others = [other for other in at_node[node] if other != name]
        if len(others) != 1 or others[0] in fixed or node in supports:
            return None
        if node in sprung or is_beside(name, node) or is_beside(others[0], node):
            return None
        straight = abs(_dot(axes[name], axes[others[0]])) > _STRAIGHT
        return others[0] if straight else None

    def far_node(name: str, node: str) -> str:
        beam = beams[name]
        return str(beam["node_end" if beam["node_start"] == node else "node_start"])

    chains: list[tuple[list[str], dict[str, float]]] = [
        (
            list(member["path"]),
            {key: float(value) for key, value in member.items() if key != "path"},
        )
        for member in given
    ]
    seen = set(fixed)
    for name in beams:
        if name in seen:
            continue
        # Walk to the first beam of the chain, then along it.
        first, node = name, str(beams[name]["node_start"])
        visited = {name}
        while (other := next_beam(first, node)) and other not in visited:
            visited.add(other)
            first, node = other, far_node(other, node)
        path, node = [first], far_node(first, node)
        while (other := next_beam(path[-1], node)) and other not in path:
            path.append(other)
            node = far_node(other, node)
        seen.update(path)
        chains.append((path, {}))

    order = {name: index for index, name in enumerate(beams)}
    members = []
    for path, options in sorted(chains, key=lambda chain: order[chain[0][0]]):
        chain = beam_chain(beams, path)
        path, turned = zip(*chain, strict=True)
        ends = [
            str(beams[path[0]]["node_end" if turned[0] else "node_start"]),
            str(beams[path[-1]]["node_start" if turned[-1] else "node_end"]),
        ]
        free = tuple(
            len(at_node[node]) == 1
            and node not in sprung
            and not _held_across(supports.get(node), axes[path[0]], planar)
            for node in ends
        )
        lengths = tuple(float(beams[name]["length"]) for name in path)
        members.append(Member(path, turned, lengths, free, options))
    return members


def _normal_axis(data: dict[str, object]) -> str:
    return "DY" if data.get("view_plane", "xz") == "xz" else "DZ"


def _held_across(
    support: dict[str, object] | None, axis: tuple[float, ...], normal: str
) -> bool:
    """Return whether a support in the drawing plane holds a node across the beam."""
    if support is None:
        return False
    springs = support.get("springs", {})
    held = [
        index
        for index, dof in enumerate(("DX", "DY", "DZ"))
        if dof != normal and (support.get(dof, True) or dof in springs)
    ]
    if support.get("rotation"):
        return bool(held)
    # The support holds the node if one of its directions is not along the beam.
    return any(abs(axis[index]) < _STRAIGHT for index in held)
