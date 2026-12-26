# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-26

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-26 11:49 CET: Claude Opus 5.6: Checks construction stages and divides a model into them
# 2026-12-26 16:06 CET: Claude Opus 5.6: Adds third-order theory (large deformations)
# 2026-12-27 00:19 CET: Claude Opus 5.6: Holds model IQ100 out of its plane with every solver

"""Construction stages: a structure that is built, propped, and loaded step by step.

Each stage only adds the effects of what changes in it, calculated on the structure
that exists then. New beams are free of stress when they are built. What is removed
leaves its forces to the rest of the structure. Both solvers get the same models of
the changes from ``with_stage_models``.
"""

from myfem.node_hinges import with_held_plane, with_node_hinges
from myfem.structural_options import (
    AXIAL_FLAGS,
    analysis_order,
    buckling_mode_count,
    is_planar,
    plastic_analysis,
    require_explicit_sections,
)
from myfem.varying_sections import with_section_tables

_DIRECTIONS = ("FX", "FY", "FZ", "MX", "MY", "MZ")
STAGE_CASE = "stage"  # The only load case of the models of the changes
# Field of a stage, and what it lists
STAGE_LISTS = {
    "beams": "beam",
    "supports": "support",
    "removed_beams": "beam",
    "removed_supports": "support",
}
_ENDS = {"node_start": "releases_start", "node_end": "releases_end"}


def validate_stages(data: dict[str, object]) -> list[dict[str, object]]:
    """Return the checked construction stages of a model."""
    stages = data.get("stages", [])
    if not isinstance(stages, list):
        raise TypeError("Model stages must be a list")
    if not stages:
        return stages
    taken = {
        item.get("id")
        for key in ("load_combinations", "envelopes")
        for item in data.get(key, [])
    }
    for stage in stages:
        _check_fields(stage)
        if stage["id"] in taken:
            raise ValueError(
                f"Stage {stage['id']!r} has the name of another stage, a load "
                "combination, or an envelope"
            )
        taken.add(stage["id"])
    trains = {train["id"] for train in data.get("trains", [])}
    for stage in stages:
        for case in trains.intersection(stage["cases"]):
            raise ValueError(
                f"Stage {stage['id']!r} cannot contain the train {case!r}; use an "
                "envelope"
            )
    _check_linear(data)
    _check_order(data, stages)
    for _ in _existing(data):
        pass  # Rejects stages without beams and supports without a node.
    return stages


def _check_fields(stage: object) -> None:
    if not isinstance(stage, dict) or not {"id", "cases"} <= set(stage) <= {
        "id",
        "cases",
        *STAGE_LISTS,
    }:
        raise ValueError(
            f"Each stage needs id and cases, and optionally {', '.join(STAGE_LISTS)}"
        )
    if not isinstance(stage["id"], str) or not stage["id"]:
        raise ValueError("Each stage needs an id")
    name = f"Stage {stage['id']!r}"
    for key in STAGE_LISTS:
        values = stage.get(key, [])
        if not isinstance(values, list) or not all(
            isinstance(value, str) and value for value in values
        ):
            raise TypeError(f"{name}: {key} must be a list of names")
    if not isinstance(stage["cases"], dict) or any(
        isinstance(factor, bool) or not isinstance(factor, (int, float))
        for factor in stage["cases"].values()
    ):
        raise TypeError(f"{name}: the factors of the load cases must be numbers")


def _check_linear(data: dict[str, object]) -> None:
    beams = data.get("beams", [])
    if analysis_order(data) != 1 or data.get("imperfections"):
        raise ValueError(
            "Construction stages add the results of all steps, which is only correct "
            "with first-order analysis and without imperfections"
        )
    if any(beam.get(flag) for beam in beams for flag in AXIAL_FLAGS):
        raise ValueError(
            "Construction stages need a linear structure, without beams that act in "
            "tension or compression only"
        )
    if not data.get("load_combinations") and (
        buckling_mode_count(data) or plastic_analysis(data)
    ):
        raise ValueError(
            "Buckling and plastic hinge analyses need a load combination; "
            "construction stages are not enough"
        )
    require_explicit_sections(beams, data.get("sections", []), "Construction stages")


def _check_order(data: dict[str, object], stages: list[dict[str, object]]) -> None:
    """Check that everything exists, and is built and removed once at most."""
    known = {
        "beam": {beam["id"] for beam in data["beams"]},
        "support": {support["node"] for support in data["supports"]},
    }
    built: dict[tuple[str, str], int] = {}
    removed: dict[tuple[str, str], int] = {}
    for number, stage in enumerate(stages):
        for key, kind in STAGE_LISTS.items():
            target = removed if key.startswith("removed") else built
            for name in stage.get(key, []):
                if name not in known[kind]:
                    raise ValueError(f"Stage {stage['id']!r}: unknown {kind} {name!r}")
                if (kind, name) in target:
                    done = "removed" if target is removed else "built"
                    raise ValueError(
                        f"The {kind} {name!r} is {done} more than once in the stages"
                    )
                target[kind, name] = number
    for (kind, name), number in removed.items():
        if number <= built.get((kind, name), 0):
            raise ValueError(
                f"Stage {stages[number]['id']!r} removes the {kind} {name!r}, which is "
                "not built before"
            )


def _existing(data: dict[str, object]):
    """Yield the beams and supports of each stage, in the order of the model.

    What no stage builds exists from the first stage; a support, once a beam reaches
    its node.
    """
    stages = data["stages"]
    later = {
        kind: {name for stage in stages for name in stage.get(f"{kind}s", [])}
        for kind in ("beam", "support")
    }
    beams = {beam["id"] for beam in data["beams"]} - later["beam"]
    supports = {support["node"] for support in data["supports"]} - later["support"]
    for stage in stages:
        beams = (beams | set(stage.get("beams", []))) - set(
            stage.get("removed_beams", [])
        )
        supports = (supports | set(stage.get("supports", []))) - set(
            stage.get("removed_supports", [])
        )
        if not beams:
            raise ValueError(f"Stage {stage['id']!r} has no beams")
        active = [beam for beam in data["beams"] if beam["id"] in beams]
        nodes = {beam[key] for beam in active for key in _ENDS}
        for name in stage.get("supports", []):
            if name not in nodes:
                raise ValueError(
                    f"Stage {stage['id']!r} builds a support at node {name!r}, but no "
                    "beam reaches it yet"
                )
        for spring in data.get("springs", []):
            ends = [spring[key] in nodes for key in ("node_start", "node_end")]
            if stage.get("removed_beams") and not all(ends):
                raise ValueError(
                    f"Stage {stage['id']!r} removes beams, but the spring "
                    f"{spring['id']!r} needs them"
                )
        yield (
            stage,
            active,
            [
                support
                for support in data["supports"]
                if support["node"] in supports and support["node"] in nodes
            ],
            nodes,
        )


def with_stage_models(data: dict[str, object]) -> dict[str, object]:
    """Return the model with a model of the changes in each construction stage.

    The loads of these models are the changes, already multiplied by their factors.
    Prescribed displacements act in the stage that builds the support.
    """
    # The script module needs this one, so it cannot be imported at the top.
    from myfem.distributed_loads import with_true_lengths

    if not data.get("stages"):
        return data
    data = with_true_lengths(data)
    shared = {
        key: data[key]
        for key in (
            *("units", "dimension", "view_plane", "materials", "sections"),
            *("precision", "conventions"),
        )
        if key in data
    }
    factors: dict[str, float] = {}
    acting: dict[tuple[int, str], float] = {}  # Load and beam to the factor so far
    old_beams: set[str] = set()
    old_supports: set[str] = set()
    result = []
    for stage, beams, supports, nodes in _existing(data):
        factors |= stage["cases"]
        names = {beam["id"] for beam in beams}
        held = {support["node"] for support in supports}
        model = {
            **shared,
            "beams": beams,
            "nodes": [
                {**node, "hinge": True}
                if node["id"] in _loose_nodes(data, beams, supports)
                else node
                for node in data["nodes"]
                if node["id"] in nodes
            ],
            "supports": [
                {key: value for key, value in support.items() if key != "displacements"}
                if support["node"] in old_supports
                else support
                for support in supports
            ],
            "springs": [
                spring
                for spring in data.get("springs", [])
                if spring["node_start"] in nodes and spring["node_end"] in nodes
            ],
            "loads": _changes(data["loads"], factors, acting, names, nodes),
            "load_combinations": [],
        }
        result.append(
            {
                "id": stage["id"],
                "model": with_section_tables(with_held_plane(with_node_hinges(model))),
                "removed_beams": sorted(old_beams - names),
                "removed_supports": sorted(old_supports - held),
            }
        )
        old_beams, old_supports = names, held
    return {**data, "stage_models": result}


def _loose_nodes(
    data: dict[str, object],
    beams: list[dict[str, object]],
    supports: list[dict[str, object]],
) -> set[str]:
    """Return the nodes of a 2D model that only released beam ends reach so far."""
    plane = str(data["view_plane"])
    if not is_planar(data, plane):
        return set()
    axis = "y" if plane == "xz" else "z"
    rigid = {
        beam[node]
        for beam in beams
        for node, key in _ENDS.items()
        if f"R{axis}" not in beam.get(key, [])
    }
    rotation = f"R{axis.upper()}"
    rigid |= {
        support["node"]
        for support in supports
        if support.get(rotation) or rotation in support.get("springs", {})
    }
    rigid |= {
        spring[key]
        for spring in data.get("springs", [])
        for key in ("node_start", "node_end")
    }
    return {beam[node] for beam in beams for node in _ENDS} - rigid


def _changes(
    loads: list[dict[str, object]],
    factors: dict[str, float],
    acting: dict[tuple[int, str], float],
    beams: set[str],
    nodes: set[str],
) -> list[dict[str, object]]:
    """Return the changes of the loads, and update how strongly each one acts."""
    result = []
    for number, load in enumerate(loads):
        factor = float(factors.get(load["case"], 0.0))
        if load["type"] == "self_weight":
            changes: dict[float, list[str]] = {}
            for beam in sorted(beams):
                change = factor - acting.get((number, beam), 0.0)
                acting[number, beam] = factor
                if change:
                    changes.setdefault(change, []).append(beam)
            result += [
                {
                    **load,
                    "factor": load["factor"] * change,
                    "case": STAGE_CASE,
                    "beams": names,
                }
                for change, names in changes.items()
            ]
            continue
        if load["type"] == "node":
            exists = load["node"] in nodes
        else:
            exists = load["beam"] in beams
        if not exists:
            # A removed beam takes its loads along.
            acting.pop((number, ""), None)
            continue
        change = factor - acting.get((number, ""), 0.0)
        acting[number, ""] = factor
        if change:
            fields = [key for key in _SIZES if key in load]
            result.append(
                {
                    **load,
                    **{key: load[key] * change for key in fields},
                    "case": STAGE_CASE,
                }
            )
    return result


# Fields that a load factor multiplies
_SIZES = (
    *("value", "value_start", "value_end"),
    *("uniform", "gradient_y", "gradient_z"),
)


def release_loads(
    nodes: dict[str, dict[str, object]],
    released: list[tuple[str, list[float]]],
    stage: str,
) -> list[dict[str, object]]:
    """Return loads that take away the global forces of removed parts on the nodes.

    Nodes that do not exist any more need none.
    """
    largest = max((abs(value) for _, forces in released for value in forces), default=0)
    totals: dict[str, list[float]] = {}
    for node, forces in released:
        if node in nodes:
            total = totals.setdefault(node, [0.0] * 6)
            totals[node] = [
                one + float(two) for one, two in zip(total, forces, strict=True)
            ]
    result = []
    for node, forces in totals.items():
        for direction, value in zip(_DIRECTIONS, forces, strict=True):
            if abs(value) <= 1e-9 * largest:
                continue
            turn = direction.replace("M", "R")
            if turn in nodes[node].get("held_directions", []):
                raise ValueError(
                    f"Stage {stage}: node {node} is a hinge after the removal, so "
                    f"nothing carries its moment {direction}"
                )
            result.append(
                {
                    "type": "node",
                    "node": node,
                    "direction": direction,
                    "value": -value,
                    "case": STAGE_CASE,
                }
            )
    return result


def stage_warnings(data: dict[str, object]) -> list[str]:
    """Return what in the construction stages has no effect or can mislead."""
    if not data.get("stages"):
        return []
    known = {load["case"] for load in data["loads"]}
    used = {case for stage in data["stages"] for case in stage["cases"]}
    warnings = [
        f"The stages contain {case}, but there is no such load."
        for case in sorted(used - known)
    ]
    warnings += [
        f"The load case {case} acts in no stage."
        for case in sorted(known - used)
        if not _in_combinations(data, case)
    ]
    combined = [
        item["id"]
        for key in ("load_combinations", "envelopes")
        for item in data.get(key, [])
    ]
    if combined:
        warnings.append(
            f"{', '.join(combined)}: load combinations and envelopes ignore the "
            "construction stages. They act on the structure with all its beams and "
            "supports at once."
        )
    return warnings


def _in_combinations(data: dict[str, object], case: str) -> bool:
    return any(case in item["cases"] for item in data["load_combinations"]) or any(
        case in term["cases"]
        for item in data.get("envelopes", [])
        for term in item["terms"]
    )
