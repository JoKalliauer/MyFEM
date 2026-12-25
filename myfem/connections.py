# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 21:39 CET: Claude Opus 5.6: Validates springs between nodes and at beam ends, and offset beam ends

"""Connections that are not rigid or not at the node.

* ``springs`` of the model couple two nodes.
* ``springs_start`` and ``springs_end`` of a beam hold its end by springs.
* ``offset_start`` and ``offset_end`` of a beam move its end away from the node, to which
  it stays rigidly connected.
"""

import math

_GLOBAL = ("DX", "DY", "DZ", "RX", "RY", "RZ")
_LOCAL = ("Dx", "Dy", "Dz", "Rx", "Ry", "Rz")
COUPLING_KEYS = (*_GLOBAL, "axial")
ENDS = ("start", "end")
_SAME_PLACE = 1e-9


def _is_number(value: object) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def beam_ends(
    positions: dict[object, tuple[float, ...]], beam: dict[str, object]
) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Return the places of both ends of a beam, including their offsets."""
    return tuple(
        tuple(
            float(place) + float(shift)
            for place, shift in zip(
                positions[beam[f"node_{end}"]],
                beam.get(f"offset_{end}", (0.0, 0.0, 0.0)),
                strict=True,
            )
        )
        for end in ENDS
    )


def has_offset(beam: dict[str, object]) -> bool:
    """Return whether an end of the beam lies beside its node."""
    return any(f"offset_{end}" in beam for end in ENDS)


def validate_beam_connections(beam: dict[str, object]) -> None:
    """Check the springs and offsets at the ends of one beam."""
    kind = f"Beam {beam.get('id')!r}"
    for end in ENDS:
        springs = beam.get(f"springs_{end}", {})
        if not isinstance(springs, dict):
            raise TypeError(f"{kind} springs_{end} must be an object")
        for dof, value in springs.items():
            if dof not in _LOCAL:
                raise ValueError(
                    f"{kind} springs_{end} must use local directions from "
                    f"{', '.join(_LOCAL)}"
                )
            if not _is_number(value) or value <= 0:
                raise ValueError(f"{kind} spring {dof} at the {end} must be positive")
            if dof in beam.get(f"releases_{end}", []):
                raise ValueError(
                    f"{kind} has a spring and a release in {dof} at its {end}; use "
                    "only the spring"
                )
        offset = beam.get(f"offset_{end}")
        if offset is not None and (
            not isinstance(offset, list)
            or len(offset) != 3
            or not all(map(_is_number, offset))
        ):
            raise ValueError(f"{kind} offset_{end} must be three numbers x,y,z in m")
    if (beam.get("tension_only") or beam.get("compression_only")) and any(
        beam.get(f"springs_{end}") for end in ENDS
    ):
        raise ValueError(
            f"{kind} acts in tension or compression only and cannot have springs at "
            "its ends"
        )


def validate_connections(data: dict[str, object]) -> list[dict[str, object]]:
    """Return the checked springs between nodes, and check all beam ends."""
    nodes = {
        node["id"]: (node["x"], node["y"], node["z"]) for node in data.get("nodes", [])
    }
    hinged = {node["id"] for node in data.get("nodes", []) if node.get("hinge")}
    for beam in data.get("beams", []):
        validate_beam_connections(beam)
        for end in ENDS:
            if beam[f"node_{end}"] not in hinged:
                continue
            if any(beam.get(f"offset_{end}", ())):
                raise ValueError(
                    f"Beam {beam['id']!r} has an offset at node {beam[f'node_{end}']!r}, "
                    "which is a hinge of all its beams and cannot hold the offset; "
                    "release the beams there instead"
                )
            if any(dof[0] == "R" for dof in beam.get(f"springs_{end}", {})):
                raise ValueError(
                    f"Beam {beam['id']!r} has a rotational spring at node "
                    f"{beam[f'node_{end}']!r}, which is a hinge of all its beams; "
                    "release the other beams there instead"
                )
        if has_offset(beam):
            start, stop = beam_ends(nodes, beam)
            length = math.dist(start, stop)
            if length < _SAME_PLACE:
                raise ValueError(
                    f"Beam {beam['id']!r} has no length between its offsets"
                )
            for node in {beam[f"node_{end}"] for end in ENDS}:
                parts = math.dist(start, nodes[node]), math.dist(nodes[node], stop)
                if min(parts) > 1e-6 and sum(parts) < length * (1 + 1e-9):
                    raise ValueError(
                        f"Node {node!r} lies inside beam {beam['id']!r} because of its "
                        "offsets; use two beams instead"
                    )
    springs = data.get("springs", [])
    if not isinstance(springs, list):
        raise TypeError("Model springs must be a list")
    names = {str(beam["id"]) for beam in data.get("beams", [])}
    for spring in springs:
        if not isinstance(spring, dict) or set(spring) != {
            *("id", "node_start", "node_end", "springs")
        }:
            raise ValueError("A spring needs id, node_start, node_end, and springs")
        name = spring["id"]
        kind = f"Spring {name!r}"
        if not isinstance(name, str) or not name or name in names:
            raise ValueError(f"{kind} needs a name that no beam or other spring has")
        names.add(name)
        ends = [spring[f"node_{end}"] for end in ENDS]
        for node in ends:
            if node not in nodes:
                raise ValueError(f"{kind} uses the unknown node {node!r}")
        if ends[0] == ends[1]:
            raise ValueError(f"{kind} needs two different nodes")
        values = spring["springs"]
        if not isinstance(values, dict) or not values:
            raise ValueError(f"{kind} needs at least one stiffness")
        for key, value in values.items():
            if key not in COUPLING_KEYS:
                raise ValueError(f"{kind} accepts {', '.join(COUPLING_KEYS)}")
            if not _is_number(value) or value <= 0:
                raise ValueError(f"{kind} stiffness {key} must be positive")
        distant = math.dist(*(nodes[n] for n in ends)) >= _SAME_PLACE
        if hinged & set(ends) and any(
            key[0] == "R" or (key[0] == "D" and distant) for key in values
        ):
            raise ValueError(
                f"{kind} exerts moments on a node that is a hinge of all its beams; "
                "use only the axial stiffness, or release the beams there instead"
            )
        if "axial" in values and math.dist(*(nodes[n] for n in ends)) < _SAME_PLACE:
            raise ValueError(f"{kind} joins nodes at one place and has no axis")
    return springs


def unsupported_connections(data: dict[str, object]) -> list[str]:
    """Name the connections that other programs and solvers cannot take over."""
    found = [f"spring {spring.get('id')!r}" for spring in data.get("springs", [])]
    for beam in data.get("beams", []):
        if any(beam.get(f"springs_{end}") for end in ENDS):
            found.append(f"springs at the ends of beam {beam['id']!r}")
        if has_offset(beam):
            found.append(f"offset of beam {beam['id']!r}")
    return found
