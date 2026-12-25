# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-23

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-23 22:24 CET: Claude Opus 5.6: Converts projected and local distributed loads
# 2026-12-25 21:51 CET: Claude Opus 5.6: Adds springs between nodes and at beam ends, and offset beam ends

"""Snow and wind loads: distributed loads per projected length or in local axes.

A projected load refers to the length of the beam seen in the direction of the load,
such as snow per horizontal meter. A local load acts along a local beam axis, such as
wind perpendicular to a sloping beam.
"""

import math

from myfem.connections import beam_ends
from myfem.transform import Vector, local_axes


def beam_axes(model: dict[str, object]) -> dict[str, tuple[Vector, Vector, Vector]]:
    """Return the local x, y, and z axes of all beams of a valid model."""
    places = {node["id"]: (node["x"], node["y"], node["z"]) for node in model["nodes"]}
    return {beam["id"]: local_axes(*beam_ends(places, beam)) for beam in model["beams"]}


def _true_length_load(load: dict[str, object], along: Vector) -> dict[str, object]:
    """Return a projected load as the same load per true beam length."""
    across = [
        value
        for axis, value in zip("XYZ", along, strict=True)
        if axis != load["direction"][1]
    ]
    factor = math.hypot(*across)
    result = {key: value for key, value in load.items() if key != "reference"}
    for key in ("value_start", "value_end"):
        result[key] = factor * load[key]
    return result


def with_true_lengths(model: dict[str, object]) -> dict[str, object]:
    """Return the model with all distributed loads per true beam length."""
    if not any(load.get("reference") == "projected" for load in model["loads"]):
        return model
    axes = beam_axes(model)
    loads = [
        _true_length_load(load, axes[load["beam"]][0])
        if load.get("reference") == "projected"
        else load
        for load in model["loads"]
    ]
    return {**model, "loads": loads}


def with_global_loads(model: dict[str, object]) -> dict[str, object]:
    """Return the model with distributed loads per true length in global axes."""
    model = with_true_lengths(model)
    if not any(load.get("direction") in ("Fy", "Fz") for load in model["loads"]):
        return model
    axes = beam_axes(model)
    loads = []
    for load in model["loads"]:
        if load.get("direction") not in ("Fy", "Fz"):
            loads.append(load)
            continue
        axis = axes[load["beam"]]["xyz".index(load["direction"][1])]
        loads.extend(
            {
                **load,
                "direction": f"F{name}",
                "value_start": share * load["value_start"],
                "value_end": share * load["value_end"],
            }
            for name, share in zip("XYZ", axis, strict=True)
            if abs(share) > 1e-12
        )
    return {**model, "loads": loads}
