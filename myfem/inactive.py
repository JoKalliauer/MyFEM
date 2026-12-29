# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-29

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-29 01:10 CET: Claude Opus 5.6: Leaves out beams and loads that are switched off

"""Leave out beams and loads that are switched off with ``active=false``.

They stay in the script and in the JSON model. Everything that calculates, checks, or
exports a model uses ``active_model``.
"""

_ENDS = ("node_start", "node_end")
_LISTED = 8


def validate_active(record: dict[str, object], kind: str) -> None:
    """Check the optional field ``active`` of a beam or load."""
    if not isinstance(record.get("active", True), bool):
        raise TypeError(f"{kind}: active must be true or false")


def is_active(record: dict[str, object]) -> bool:
    """Return whether a beam or load is not switched off itself."""
    return record.get("active", True) is not False


def nodes_left_out(data: dict[str, object]) -> set[str]:
    """Return the nodes that only beams that are switched off reach."""
    held = {beam[key] for beam in data["beams"] if is_active(beam) for key in _ENDS}
    held |= {spring[key] for spring in data.get("springs", []) for key in _ENDS}
    return {
        beam[key] for beam in data["beams"] if not is_active(beam) for key in _ENDS
    } - held


def acts(load: dict[str, object], beams: set[str], nodes: set[str]) -> bool:
    """Return whether a load is switched on and not on one of these beams or nodes."""
    return (
        is_active(load)
        and load.get("beam") not in beams
        and (load.get("type") != "node" or load.get("node") not in nodes)
    )


def beams_off(data: dict[str, object]) -> set[str]:
    """Return the names of the beams that are switched off."""
    return {beam["id"] for beam in data["beams"] if not is_active(beam)}


def active_model(data: dict[str, object]) -> dict[str, object]:
    """Return the model without everything that is switched off.

    What needs a beam that is switched off is left out with it: its loads, its bow, and
    its nodes with their supports and loads if no other beam or spring reaches them.
    """
    beams, nodes = beams_off(data), nodes_left_out(data)
    if not beams and all(map(is_active, data["loads"])):
        return data
    if len(beams) == len(data["beams"]):
        raise ValueError("All beams are switched off (active=false)")
    result = {
        **data,
        "beams": [_plain(beam) for beam in data["beams"] if is_active(beam)],
        "nodes": [node for node in data["nodes"] if node["id"] not in nodes],
        "supports": [item for item in data["supports"] if item["node"] not in nodes],
        "loads": [_plain(load) for load in data["loads"] if acts(load, beams, nodes)],
    }
    if "imperfections" in data:
        result["imperfections"] = [
            item for item in data["imperfections"] if item.get("beam") not in beams
        ]
    if "influence_lines" in data:
        lines = [
            {**line, "path": [name for name in line["path"] if name not in beams]}
            for line in data["influence_lines"]
            if line.get("beam") not in beams and line.get("node") not in nodes
        ]
        result["influence_lines"] = [line for line in lines if line["path"]]
    for train in data.get("trains", []):
        if off := beams.intersection(train["path"]):
            raise ValueError(
                f"Train {train['id']!r} runs over beams that are switched off: "
                f"{', '.join(sorted(off))}. Switch them on, or change its path"
            )
    if "stages" in data:
        result["stages"] = [_without(stage, beams, nodes) for stage in data["stages"]]
    if "design" in data:
        result["design"] = _active_design(data["design"], beams, result["loads"])
    return result


def inactive_notes(data: dict[str, object]) -> list[str]:
    """Say what is switched off, and what is left out because of that."""
    beams, nodes = beams_off(data), nodes_left_out(data)
    count = sum(not is_active(load) for load in data["loads"])
    if not beams and not count:
        return []
    parts = []
    if beams:
        names = [beam["id"] for beam in data["beams"] if beam["id"] in beams]
        parts.append(f"beam{'s' * (len(names) > 1)} {_listed(names)}")
    if count:
        parts.append(f"{count} load{'s' * (count > 1)}")
    notes = [
        f"Switched off (active=false) and NOT in the results: {' and '.join(parts)}."
    ]
    along = [
        load
        for load in data["loads"]
        if is_active(load) and not acts(load, beams, nodes)
    ]
    held = [item["node"] for item in data["supports"] if item["node"] in nodes]
    left = []
    if along:
        left.append(f"{len(along)} load{'s' * (len(along) > 1)} there")
    if held:
        left.append(f"the support{'s' * (len(held) > 1)} at {_listed(held)}")
    left += [
        f"the {name}"
        for name, items in (
            ("bow imperfections", data.get("imperfections", [])),
            ("influence lines", data.get("influence_lines", [])),
        )
        if any(item.get("beam") in beams or item.get("node") in nodes for item in items)
    ]
    if any(
        beams.intersection(member["path"])
        for member in data.get("design", {}).get("members", [])
    ):
        left.append("the design members")
    if left:
        notes.append(
            f"With the beams that are switched off, MyFEM leaves out {', '.join(left)}."
        )
    return notes


def _plain(record: dict[str, object]) -> dict[str, object]:
    return {key: value for key, value in record.items() if key != "active"}


def _listed(names: list[str]) -> str:
    more = f", and {len(names) - _LISTED} more" if len(names) > _LISTED else ""
    return ", ".join(names[:_LISTED]) + more


def _without(
    stage: dict[str, object], beams: set[str], nodes: set[str]
) -> dict[str, object]:
    """Return a construction stage without some beams and the supports at some nodes."""
    gone = {
        "beams": beams,
        "removed_beams": beams,
        "supports": nodes,
        "removed_supports": nodes,
    }
    return {
        key: [name for name in value if name not in gone[key]] if key in gone else value
        for key, value in stage.items()
    }


def _active_design(
    design: dict[str, object], beams: set[str], loads: list[dict[str, object]]
) -> dict[str, object]:
    """Return the design settings without members and load cases that are left out."""
    result = dict(design)
    if "members" in design:
        result["members"] = [
            member
            for member in design["members"]
            if not beams.intersection(member["path"])
        ]
    if "durations" in design:
        cases = {load["case"] for load in loads}
        result["durations"] = {
            case: value for case, value in design["durations"].items() if case in cases
        }
    return result
