# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 03:17 CET: Claude Opus 5.6: Releases all beams at hinged nodes and shares nodal moments
# 2026-12-26 15:48 CET: Claude Opus 5.6: Warns about nodes that lie on a beam
# 2026-12-26 16:31 CET: Claude Opus 5.6: Connects beams only at their ends, like the analytical solver
# 2026-12-27 00:19 CET: Claude Opus 5.6: Holds model IQ100 out of its plane with every solver

"""Nodes that connect all their beams by a hinge.

The model file only marks the node with ``"hinge": true``. This module turns the mark
into beam releases, which is what the solver understands.

No beam holds the rotation of such a node any more. The node itself is therefore
restrained against rotation; as nothing transfers a moment to it, this has no effect on
the beams. For the same reason a moment cannot act on the node: it is applied in equal
parts to the beam ends beside the hinge.
"""

import math

from myfem.structural_options import AXIAL_FLAGS, is_planar

_AXES = ("X", "Y", "Z")


def _hinged_nodes(data: dict[str, object]) -> set[str]:
    return {node["id"] for node in data["nodes"] if node.get("hinge")}


def _free_rotations(data: dict[str, object], planar: bool) -> dict[str, list[str]]:
    """Return the hinged rotations of each node that its support leaves free."""
    normal = "RY" if data["view_plane"] == "xz" else "RZ"
    rotations = [normal] if planar else [f"R{axis}" for axis in _AXES]
    supports = {support["node"]: support for support in data["supports"]}
    result = {}
    for name in _hinged_nodes(data):
        support = supports.get(name, {})
        result[name] = [
            dof
            for dof in rotations
            if not support.get(dof) and dof not in support.get("springs", {})
        ]
    return result


def _shared_moments(data: dict[str, object]) -> list[dict[str, object]]:
    """Return the nodal moments that have to act on the beam ends instead."""
    if not _hinged_nodes(data):
        return []
    free = _free_rotations(data, is_planar(data, str(data["view_plane"])))
    connected = {beam[key] for beam in data["beams"] for key in _ENDS}
    return [
        load
        for load in data["loads"]
        if load["type"] == "node"
        and load["node"] in connected
        and f"R{load['direction'][1]}" in free.get(load["node"], ())
        and load["direction"][0] == "M"
        and load["value"]
    ]


_ENDS = {"node_start": "releases_start", "node_end": "releases_end"}


def with_node_hinges(
    data: dict[str, object], hold_nodes: bool = True
) -> dict[str, object]:
    """Return a model in which beam releases replace the hinges of the nodes.

    In a 2D model, the hinge turns in the drawing plane; in a 3D model, it is a ball
    joint. ``hold_nodes=False`` leaves one beam rigidly connected instead of
    restraining the node, for programs that hold the node by its beams.
    """
    hinged = _hinged_nodes(data)
    if not hinged:
        return data
    in_xz = data["view_plane"] == "xz"
    planar = is_planar(data, str(data["view_plane"]))
    free = _free_rotations(data, planar)
    bending = (("Ry",) if in_xz else ("Rz",)) if planar else ("Ry", "Rz")
    beams = [dict(beam) for beam in data["beams"]]
    ends: dict[str, list[tuple[dict[str, object], str]]] = {}
    for beam in beams:
        for node_key, key in _ENDS.items():
            if beam[node_key] in hinged:
                ends.setdefault(beam[node_key], []).append((beam, key))

    rigid = set()
    if not hold_nodes:
        for name, connections in ends.items():
            for beam, key in connections:
                if free[name] and not set(bending) & set(beam.get(key, [])):
                    rigid.add((beam["id"], key))
                    break
    for connections in ends.values():
        for beam, key in connections:
            if (beam["id"], key) in rigid:
                continue
            released = {*beam.get(key, []), *bending}
            other = next(item for item in _ENDS.values() if item != key)
            # Hinges at both ends would let the beam spin about its axis.
            if not planar and "Rx" not in beam.get(other, []):
                released.add("Rx")
            beam[key] = sorted(released)
    if not planar:
        _check_torque(data, hinged)

    loads = []
    shared = [id(load) for load in _shared_moments(data)]
    for load in data["loads"]:
        if id(load) not in shared:
            loads.append(load)
            continue
        name = load["node"]
        if not planar:
            raise ValueError(
                f"The moment {load['direction']} cannot act on node {name!r}, because "
                "all its beams are hinged. Apply it to the end of a beam with "
                "'load point'"
            )
        takers = [
            (beam, key)
            for beam, key in ends[name]
            if not any(beam.get(flag) for flag in AXIAL_FLAGS)
        ]
        if not takers:
            raise ValueError(
                f"The moment {load['direction']} cannot act on node {name!r}: it is a "
                "hinge of beams that act in tension or compression only"
            )
        loads += [
            {
                "type": "beam_point",
                "beam": beam["id"],
                "direction": load["direction"],
                "value": load["value"] / len(takers),
                "position": 0.0 if key == "releases_start" else beam["length"],
                "case": load["case"],
            }
            for beam, key in takers
        ]
    nodes = [
        {**node, "held_directions": free[node["id"]]}
        if hold_nodes and node["id"] in hinged
        else node
        for node in data["nodes"]
    ]
    return {**data, "nodes": nodes, "beams": beams, "loads": loads}


def has_held_plane(data: dict[str, object]) -> bool:
    """Return whether all nodes are held out of the plane, as in IQ 100."""
    return "signs" in data.get("conventions", {}) and is_planar(data, "xy")


def with_held_plane(data: dict[str, object]) -> dict[str, object]:
    """Hold all nodes of ``model IQ100`` out of its plane: DZ, RX, and RY.

    IQ 100 calculates plane frames, so the other solvers do the same. If a node,
    support, or load leaves the plane, the model stays as it is.
    """
    if not has_held_plane(data):
        return data
    springs = {s["node"]: s.get("springs", {}) for s in data["supports"]}
    nodes = []
    for node in data["nodes"]:
        held = {*node.get("held_directions", []), "DZ", "RX", "RY"}
        held -= springs.get(node["id"], {}).keys()
        nodes.append({**node, "held_directions": sorted(held)})
    return {**data, "nodes": nodes}


def _check_torque(data: dict[str, object], hinged: set[str]) -> None:
    """Reject moments about the axis of a beam between two ball joints."""
    places = {node["id"]: [node[axis] for axis in "xyz"] for node in data["nodes"]}
    beams = {beam["id"]: beam for beam in data["beams"]}
    for load in data["loads"]:
        if load["type"] != "beam_point" or load["direction"][0] != "M":
            continue
        beam = beams[load["beam"]]
        start, end = beam["node_start"], beam["node_end"]
        if not {start, end} <= hinged or not load["value"]:
            continue
        index = _AXES.index(load["direction"][1])
        along = abs(places[end][index] - places[start][index])
        if along > 1e-9 * math.dist(places[start], places[end]):
            raise ValueError(
                f"The moment {load['direction']} twists beam {beam['id']!r}, which can "
                "spin about its axis between two hinged nodes"
            )


def hinge_warnings(data: dict[str, object]) -> list[str]:
    """Describe where a nodal moment acts on beam ends instead."""
    return [
        f"All beams at node {name} are hinged, so its moment acts in equal parts on the "
        "ends of these beams."
        for name in dict.fromkeys(load["node"] for load in _shared_moments(data))
    ]


def touching_node_warnings(data: dict[str, object]) -> list[str]:
    """Name nodes that lie on a beam without being one of its ends."""
    nodes = {
        node["id"]: tuple(float(node[axis]) for axis in "xyz") for node in data["nodes"]
    }
    result = []
    for beam in data["beams"]:
        ends = beam["node_start"], beam["node_end"]
        start, end = (nodes[name] for name in ends)
        length = math.dist(start, end)
        for name, place in nodes.items():
            if name in ends or min(math.dist(place, start), math.dist(place, end)) == 0:
                continue
            # The way through the node is longer unless it lies on the beam.
            share = sum(
                (p - s) * (e - s) for p, s, e in zip(place, start, end, strict=True)
            ) / max(length**2, 1e-300)
            foot = [s + share * (e - s) for s, e in zip(start, end, strict=True)]
            if 0 < share < 1 and math.dist(place, foot) <= 1e-6 * length:
                result.append(
                    f"Node {name} lies on beam {beam['id']}. They are NOT connected. If "
                    "they shall be connected, divide the beam at the node."
                )
    return result
