# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 07:50 CET: Claude Opus 5.6: Selects the load combinations that matter for second-order theory
# 2026-12-25 21:36 CET: Claude Opus 5.6: Checks normal stresses and deflections
# 2026-12-25 22:00 CET: Claude Opus 5.6: Leaves out natural frequencies
# 2026-12-26 12:03 CET: Claude Opus 5.6: Adds construction stages
# 2026-12-26 16:06 CET: Claude Opus 5.6: Adds third-order theory (large deformations)
# 2026-12-26 19:40 CET: Claude Opus 5.6: Selects the governing load combinations of each beam
# 2026-12-26 20:52 CET: Claude Opus 5.6: Shows results with three decimals
# 2026-12-29 01:12 CET: Claude Opus 5.6: Ignores beams that are switched off

"""Reduce a model to the load combinations that matter for second-order theory.

First-order results show which loads give the extreme internal forces. Only these
combinations are then calculated with second-order theory.
Each beam counts, because a frame that sways to its other side can have smaller extremes
than the whole structure and still govern some of its beams.
"""

import math
import shlex

from myfem.beam_results import CombinationResult, GoverningLoads
from myfem.envelopes import train_positions
from myfem.inactive import active_model
from myfem.script import _script_line, _split_command_comment, compile_commands
from myfem.structural_options import (
    analysis_order,
    buckling_mode_count,
    vibration_mode_count,
)

MAX_RELEVANT = 12
# With second-order theory, each load that can be absent or reversed doubles the number
# of load combinations.
DEFAULT_VARIABLE_LOADS = 4
MAX_VARIABLE_LOADS = 8
# Start of the comment of an import that had to use first-order theory
FIRST_ORDER_ONLY = "NOT IMPORTED: SECOND-ORDER THEORY"
_LISTED = 20  # More names would only fill the message.
_FORCES = ("N", "Vy", "Vz", "T", "My", "Mz")
# These commands need first-order theory or are replaced.
_REPLACED = ("envelope", "stage", "train", "influence", "analysis", "design")

Results = dict[str, CombinationResult]


def relevant_script(text: str, results: Results) -> tuple[str, list[str]]:
    """Return a script for second-order theory, and notes on what was selected.

    ``results`` are the results of the script. With first-order theory, at most
    ``MAX_RELEVANT`` combinations are selected from each envelope, or from the
    combinations if there is no envelope. With second- or third-order theory, those that
    are nowhere extreme are removed.
    """
    model = compile_commands(text)
    combinations = [item["id"] for item in model["load_combinations"]]
    if analysis_order(model) != 1:
        kept = _extreme_combinations({name: results[name] for name in combinations})
        removed = [name for name in combinations if name not in kept]
        summary = (
            f"Kept {len(kept)} of {len(combinations)} load combinations. The others "
            "are nowhere extreme in N, V, T, or M."
        )
        notes = [summary]
        if removed:
            more = ", ..." if len(removed) > _LISTED else ""
            notes.append(
                f"Removed {len(removed)}: {', '.join(removed[:_LISTED])}{more}"
            )
        return _finish(_without(text, (), set(removed)), [], notes)

    if model.get("stages") and not (combinations or model.get("envelopes")):
        raise ValueError(
            "Construction stages are only calculated with first-order theory. Add a "
            "load combination or an envelope, which acts on the complete structure."
        )
    lines, notes = [], []
    removed = set()
    if envelopes := model.get("envelopes", []):
        loads: dict[str, str] = {}
        used = {*combinations}
        for envelope in envelopes:
            name = envelope["id"]
            chosen, left = _distinct(results[name].governing)
            notes += _selection_notes(f"envelope {name}", len(chosen), left)
            for number, (labels, factors) in enumerate(chosen, 1):
                combination = f"{name}_{number}"
                while combination in used:
                    combination += "_"
                used.add(combination)
                lines.append(f"# {combination}: {'; '.join(labels)}")
                lines.append(_combination(model, envelope, combination, factors, loads))
        lines = [*loads.values(), *lines]
    else:
        chosen, left = _distinct(
            _governing_combinations(
                active_model(model), {name: results[name] for name in combinations}
            )
        )
        kept = {name for _, factors in chosen for name in factors}
        if kept:
            removed = {name for name in combinations if name not in kept}
        notes += _selection_notes("the load combinations", len(chosen), left)
    notes.append(
        "First-order results selected these combinations. With second-order theory, "
        "others can be more unfavourable. Imperfections are not added automatically."
    )
    if model.get("stages"):
        notes.append("Construction stages are left out: they need first-order theory.")
    if vibration_mode_count(model):
        notes.append("Natural frequencies are not calculated here.")
    modes = buckling_mode_count(model)
    lines.append("analysis order=2" + (f" buckling={modes}" if modes else ""))
    return _finish(_without(text, _REPLACED, removed), lines, notes)


def _finish(
    kept: list[str], added: list[str], notes: list[str]
) -> tuple[str, list[str]]:
    while kept and not kept[-1].strip():
        kept.pop()
    script = "\n".join([*(f"# {note}" for note in notes), *kept, *added]) + "\n"
    compile_commands(script)
    return script, notes


def _without(text: str, commands: tuple[str, ...], combinations: set[str]) -> list[str]:
    """Return the script lines without some commands and load combinations."""
    result = []
    for line in text.split("\n"):
        tokens = shlex.split(_split_command_comment(line)[0])
        if tokens and (
            tokens[0] in commands
            or (tokens[0] == "combination" and tokens[1] in combinations)
        ):
            continue
        if not line.startswith(f"# {FIRST_ORDER_ONLY}"):
            result.append(line)
    return result


def _distinct(
    governing: list[GoverningLoads],
) -> tuple[list[tuple[list[str], dict[str, float]]], list[str]]:
    """Return the most important different loads with their labels, and what is left."""
    found: dict[frozenset, tuple[list[str], dict[str, float]]] = {}
    for item in governing:
        key = frozenset(item.factors.items())
        labels, _ = found.setdefault(key, ([], item.factors))
        labels.append(f"{item.label} {item.value}")
    everything = list(found.values())
    left = [label for labels, _ in everything[MAX_RELEVANT:] for label in labels]
    return everything[:MAX_RELEVANT], left


def _selection_notes(source: str, count: int, left: list[str]) -> list[str]:
    notes = [f"Selected {count} combinations from {source}."]
    if left:
        more = f"; and {len(left) - _LISTED} more" if len(left) > _LISTED else ""
        notes.append(
            f"Left out, because the limit is {MAX_RELEVANT}: "
            f"{'; '.join(left[:_LISTED])}{more}"
        )
    return notes


def _combination(
    model: dict[str, object],
    envelope: dict[str, object],
    name: str,
    factors: dict[str, float],
    loads: dict[str, str],
) -> str:
    """Return a combination, and add the loads of train positions to ``loads``."""
    trains = {train["id"]: train for train in model.get("trains", [])}
    cases = {load["case"] for load in model["loads"]}
    tokens = ["combination", name]
    for case, factor in factors.items():
        if case not in cases:
            train, number = case.rsplit("@", 1)
            position = case
            case = f"{train}_{number}"
            while case in cases:
                case += "_"
            if position not in loads:
                loads[position] = "\n".join(
                    _script_line(
                        [
                            *("load", "point", beam),
                            f"direction={trains[train]['direction']}",
                            *(f"value={value}", f"position={place!r}", f"case={case}"),
                        ],
                        "",
                    )
                    for beam, place, value in train_positions(model, trains[train])[
                        int(number)
                    ]
                )
        tokens.append(f"{case}={factor}")
    if not factors:  # Only prescribed displacements act.
        tokens.append(f"{envelope['terms'][0]['cases'][0]}=0")
    return _script_line(tokens, "")


def _governing_combinations(
    model: dict[str, object], results: Results
) -> list[GoverningLoads]:
    """Return which combination gives each extreme value, like the envelopes do."""
    sections: dict[str, list[str]] = {}
    for beam in model["beams"]:
        name = "-".join(filter(None, (beam.get("section"), beam.get("section_end"))))
        sections.setdefault(name, []).append(beam["id"])
    everything = [beam["id"] for beam in model["beams"]]
    axial = model.get("conventions", {}).get("axial")
    tension = 1 if axial == "compression" else 0
    found = []

    def add(label: str, unit: str, values: dict[str, float], sign: int = 1) -> None:
        name = max(values, key=lambda name: sign * values[name])
        if abs(values[name]) >= 0.001:
            size = values[name] if " of section " not in label else abs(values[name])
            value = f"{size:.3f} {unit}"
            found.append(GoverningLoads(label, value, {name: 1.0}))

    def extreme(name: str, beams: list[str], side: int) -> dict[str, float]:
        choose = min if side else max
        return {
            combination: choose(result.extremes[beam][name][side] for beam in beams)
            for combination, result in results.items()
        }

    def resultant(names: tuple[str, str], beams: list[str]) -> dict[str, float]:
        return {
            combination: max(
                math.hypot(first, second)
                for beam in beams
                for (_, first), (_, second) in zip(
                    *(result.diagrams[beam][name] for name in names), strict=True
                )
            )
            for combination, result in results.items()
        }

    for name in _FORCES:
        unit = "kN" if name in ("N", "Vy", "Vz") else "kNm"
        add(f"largest {name}", unit, extreme(name, everything, 0))
        add(f"smallest {name}", unit, extreme(name, everything, 1), -1)
    for section, beams in sections.items():
        add(
            f"largest resultant moment of section {section}",
            "kNm",
            resultant(("My", "Mz"), beams),
        )
    for text, side in (("compression", 1 - tension), ("tension", tension)):
        sign = -1 if side else 1
        for section, beams in sections.items():
            values = extreme("N", beams, side)
            if max(sign * value for value in values.values()) > 0:
                add(f"largest {text} of section {section}", "kN", values, sign)
    for section, beams in sections.items():
        add(
            f"largest resultant shear force of section {section}",
            "kN",
            resultant(("Vy", "Vz"), beams),
        )
    for section, beams in sections.items():
        largest, smallest = (extreme("T", beams, side) for side in (0, 1))
        torsion = {name: max(largest[name], -smallest[name]) for name in results}
        add(f"largest torsion of section {section}", "kNm", torsion)
    # A beam can need other loads than the whole structure, such as sway to its side.
    count, shares = len(found), []
    for name in _FORCES:
        unit = "kN" if name in ("N", "Vy", "Vz") else "kNm"
        for text, side in (("largest", 0), ("smallest", 1)):
            values = {beam: extreme(name, [beam], side) for beam in everything}
            size = max(abs(v) for row in values.values() for v in row.values())
            for beam, row in values.items():
                before = len(found)
                sign = -1 if side else 1
                add(f"{text} {name} of beam {beam}", unit, row, sign)
                if len(found) > before:
                    shares.append(abs(max(sign * v for v in row.values())) / size)
    order = sorted(range(len(shares)), key=lambda index: -shares[index])
    return found[:count] + [found[count + index] for index in order]


def _extreme_combinations(results: Results) -> set[str]:
    """Return few combinations that have the extreme values of all together."""
    names = list(results)
    first = results[names[0]]
    needed = set()
    for beam, diagrams in first.diagrams.items():
        for force, samples in diagrams.items():
            rows = [
                [results[name].diagrams[beam][force][index][1] for name in names]
                for index in range(len(samples))
            ]
            pairs = [results[name].extremes[beam][force] for name in names]
            for values, choices in (
                *((row, (max, min)) for row in rows),
                ([pair[0] for pair in pairs], (max,)),
                ([pair[1] for pair in pairs], (min,)),
            ):
                for choose in choices:
                    limit = choose(values)
                    needed.add(
                        frozenset(
                            name
                            for name, value in zip(names, values, strict=True)
                            if value == limit
                        )
                    )
    kept: set[str] = set() if needed else set(names)
    for group in sorted(needed, key=lambda group: (len(group), sorted(group))):
        if not group & kept:
            kept.add(next(name for name in names if name in group))
    return kept
