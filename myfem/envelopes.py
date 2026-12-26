# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 05:32 CET: Claude Opus 5.6: Checks envelopes of load cases and trains of moving loads
# 2026-12-26 16:06 CET: Claude Opus 5.6: Adds third-order theory (large deformations)

"""Extreme superposition of load cases, and trains of moving loads.

An envelope has terms such as ``Q1=0..1.5``. At every place, each term takes the
factor, and one of its mutually exclusive cases, that is most unfavourable there.
The positions of a train exclude each other in the same way.
"""

import math
from itertools import pairwise

from myfem.structural_options import (
    AXIAL_FLAGS,
    analysis_order,
    buckling_mode_count,
    plastic_analysis,
    require_explicit_sections,
)

DEFAULT_STEPS = 100
MAX_STEPS = 1000
_DIRECTIONS = ("FX", "FY", "FZ")
_TRAIN_FIELDS = {"id", "path", "axles", "spacing", "steps", "direction"}


def _is_number(value: object) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def _records(data: dict[str, object], name: str) -> list[dict[str, object]]:
    records = data.get(name, [])
    if not isinstance(records, list):
        raise TypeError(f"Model {name} must be a list")
    used = set()
    for record in records:
        if not isinstance(record, dict):
            raise TypeError(f"Each item of model {name} must be an object")
        identifier = record.get("id")
        if not isinstance(identifier, str) or not identifier:
            raise ValueError(f"Each item of model {name} needs an id")
        if identifier in used:
            raise ValueError(f"Duplicate identifier {identifier!r}")
        used.add(identifier)
    return records


def beam_chain(
    beams: dict[str, dict[str, object]], path: list[str]
) -> list[tuple[str, bool]]:
    """Return the beams of a path in order, and whether each is passed backwards.

    The order in ``path`` only matters for the direction: the path starts at the
    end of the chain whose beam is listed first. A single beam is passed forwards.
    """
    if not path:
        raise ValueError("A path needs at least one beam")
    if len(set(path)) != len(path):
        raise ValueError("A path lists a beam more than once")
    at_node: dict[object, list[str]] = {}
    for name in path:
        if name not in beams:
            raise ValueError(f"Unknown beam {name!r} in the path")
        for key in ("node_start", "node_end"):
            at_node.setdefault(beams[name][key], []).append(name)
    if len(path) == 1:
        return [(path[0], False)]
    ends = [node for node, names in at_node.items() if len(names) == 1]
    broken = ValueError(
        f"The beams {', '.join(path)} are not a chain: each has to start where "
        "another one ends"
    )
    if len(ends) != 2 or any(len(names) > 2 for names in at_node.values()):
        raise broken
    node = min(ends, key=lambda end: path.index(at_node[end][0]))
    chain, previous = [], None
    while following := [name for name in at_node[node] if name != previous]:
        previous = following[0]
        backwards = beams[previous]["node_end"] == node
        chain.append((previous, backwards))
        node = beams[previous]["node_start" if backwards else "node_end"]
    if len(chain) != len(path):
        raise broken
    return chain


def validate_trains(data: dict[str, object]) -> list[dict[str, object]]:
    """Return the checked trains of moving loads of a model."""
    trains = _records(data, "trains")
    beams = {beam.get("id"): beam for beam in data.get("beams", [])}
    cases = {load.get("case") for load in data.get("loads", [])}
    for train in trains:
        name = f"Train {train['id']!r}"
        if set(train) != _TRAIN_FIELDS:
            raise ValueError(
                f"{name} needs exactly the fields {', '.join(sorted(_TRAIN_FIELDS))}"
            )
        if train["id"] in cases:
            raise ValueError(f"{name} has the name of a load case")
        axles, spacing, steps = train["axles"], train["spacing"], train["steps"]
        for key, values in (("axles", axles), ("spacing", spacing)):
            if not isinstance(values, list) or not all(map(_is_number, values)):
                raise TypeError(f"{name}: {key} must be numbers")
        if not axles or not any(axles):
            raise ValueError(f"{name} needs at least one axle load other than 0")
        if len(spacing) != len(axles) - 1 or any(value < 0 for value in spacing):
            raise ValueError(
                f"{name} needs one distance between each two axles, not below 0"
            )
        if isinstance(steps, bool) or not isinstance(steps, int):
            raise TypeError(f"{name}: steps must be an integer")
        if not 1 <= steps <= MAX_STEPS:
            raise ValueError(f"{name}: steps must be between 1 and {MAX_STEPS}")
        if train["direction"] not in _DIRECTIONS:
            raise ValueError(f"{name}: the direction must be FX, FY, or FZ")
        if not isinstance(train["path"], list):
            raise TypeError(f"{name}: the path must be a list of beams")
        try:
            beam_chain(beams, train["path"])
        except ValueError as error:
            raise ValueError(f"{name}: {error}") from error
    return trains


def validate_envelopes(data: dict[str, object]) -> list[dict[str, object]]:
    """Return the checked envelopes of a model, and check its trains."""
    trains = {train["id"] for train in validate_trains(data)}
    envelopes = _records(data, "envelopes")
    combinations = data.get("load_combinations", [])
    for combination in combinations:
        for case in trains.intersection(combination.get("cases", {})):
            raise ValueError(
                f"Combination {combination.get('id')!r} cannot contain the train "
                f"{case!r}; use an envelope"
            )
    names = {combination.get("id") for combination in combinations}
    for envelope in envelopes:
        name = f"Envelope {envelope['id']!r}"
        if envelope["id"] in names:
            raise ValueError(f"{name} has the name of a load combination")
        _check_terms(envelope, name)
    if envelopes:
        _check_linear(data)
    return envelopes


def _check_terms(envelope: dict[str, object], name: str) -> None:
    terms = envelope.get("terms")
    if set(envelope) != {"id", "terms"} or not isinstance(terms, list) or not terms:
        raise ValueError(f"{name} needs a list of terms")
    used: set[str] = set()
    for term in terms:
        if not isinstance(term, dict) or set(term) != {"cases", "min", "max"}:
            raise ValueError(f"{name}: each term needs cases, min, and max")
        cases = term["cases"]
        if (
            not isinstance(cases, list)
            or not cases
            or not all(isinstance(case, str) and case for case in cases)
        ):
            raise ValueError(f"{name}: the cases must be a list of names")
        for case in cases:
            if case in used:
                raise ValueError(f"{name} contains the case {case!r} more than once")
            used.add(case)
        if not _is_number(term["min"]) or not _is_number(term["max"]):
            raise TypeError(f"{name}: the factors must be numbers")
        if term["min"] > term["max"]:
            raise ValueError(
                f"{name}: write the smaller factor of {'|'.join(cases)} first"
            )


def _check_linear(data: dict[str, object]) -> None:
    beams = data.get("beams", [])
    if analysis_order(data) != 1 or data.get("imperfections"):
        raise ValueError(
            "An envelope adds the results of load cases, which is only correct with "
            "first-order analysis and without imperfections. Use combinations instead"
        )
    if any(beam.get(flag) for beam in beams for flag in AXIAL_FLAGS):
        raise ValueError(
            "An envelope needs a linear structure, without beams that act in tension "
            "or compression only"
        )
    if not data.get("load_combinations") and (
        buckling_mode_count(data) or plastic_analysis(data)
    ):
        raise ValueError(
            "Buckling and plastic hinge analyses need a load combination; an envelope "
            "is not enough"
        )
    require_explicit_sections(beams, data.get("sections", []), "An envelope")


def envelope_warnings(data: dict[str, object]) -> list[str]:
    """Return which names in envelopes are neither a load case nor a train."""
    known = {load.get("case") for load in data.get("loads", [])}
    trains = {train["id"] for train in data.get("trains", [])}
    warnings, used = [], set()
    for envelope in data.get("envelopes", []):
        cases = {case for term in envelope["terms"] for case in term["cases"]}
        used |= cases
        warnings += [
            f"Envelope {envelope['id']} contains {case}, but there is no such load."
            for case in sorted(cases - known - trains)
        ]
    warnings += [
        f"Train {name} is in no envelope, so it has no effect."
        for name in sorted(trains - used)
    ]
    return warnings


def train_positions(
    data: dict[str, object], train: dict[str, object]
) -> list[list[tuple[str, float, float]]]:
    """Return (beam, position on the beam, load) of the axles for every step.

    The first axle leads. It starts at the beginning of the path, and the last axle
    ends at its end. Axles that are not on the path have no effect.
    """
    beams = {beam["id"]: beam for beam in data["beams"]}
    chain = beam_chain(beams, train["path"])
    starts = [0.0]
    for name, _ in chain:
        starts.append(starts[-1] + beams[name]["length"])
    behind = [0.0]
    for distance in train["spacing"]:
        behind.append(behind[-1] + distance)
    tolerance = 1e-9 * starts[-1]
    result = []
    for step in range(train["steps"] + 1):
        front = (starts[-1] + behind[-1]) * step / train["steps"]
        axles = []
        for load, distance in zip(train["axles"], behind, strict=True):
            place = front - distance
            if not load or not -tolerance <= place <= starts[-1] + tolerance:
                continue
            for (name, backwards), (start, end) in zip(
                chain, pairwise(starts), strict=True
            ):
                if place <= end + tolerance:
                    break
            position = min(max(place - start, 0.0), end - start)
            axles.append(
                (name, end - start - position if backwards else position, load)
            )
        result.append(axles)
    return result


def with_train_positions(data: dict[str, object]) -> dict[str, object]:
    """Return the model with the loads of all positions of its trains."""
    if not data.get("trains"):
        return data
    trains = [
        {**train, "positions": train_positions(data, train)} for train in data["trains"]
    ]
    return {**data, "trains": trains}
