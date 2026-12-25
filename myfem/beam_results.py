# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 02:11 CET: Claude Opus 5.6: Reads reactions, diagrams, and deflections per combination
# 2026-12-25 05:38 CET: Claude Opus 5.6: Adds envelopes and trains of moving loads
# 2026-12-25 07:50 CET: Claude Opus 5.6: Prints which loads give the extreme values of envelopes

"""Read the results of each load combination from a MyFEM ``.out`` file."""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

# Position along the beam in tenths of its length, and the value there.
Samples = list[tuple[float, float]]
Diagrams = dict[str, dict[str, Samples]]
# Relative position on the beam and global displacements in mm.
Deflections = dict[str, list[tuple[float, float, float, float]]]
Axes = dict[str, dict[str, tuple[float, float, float]]]
_GOVERNING = re.compile(r"(.+): (\S+ \S+ in beam .+); loads: (\{.*\})")


@dataclass
class GoverningLoads:
    """The loads that give one extreme value, such as ``largest My``.

    ``factors`` has the factor of each load case; ``T@5`` is position 5 of train T.
    """

    label: str
    value: str
    factors: dict[str, float]


@dataclass
class CombinationResult:
    """Results of one load combination in kN, kNm, and mm.

    ``extremes`` holds the exact maximum and minimum of each diagram, which can lie
    between two samples. An envelope has the lower limits in ``lower``. Its values do
    not act at the same time; ``governing`` has the loads of the most important ones.
    """

    reactions: dict[str, tuple[float, float]] = field(default_factory=dict)
    diagrams: Diagrams = field(default_factory=dict)
    extremes: dict[str, dict[str, tuple[float, float]]] = field(default_factory=dict)
    axes: Axes = field(default_factory=dict)
    deflections: Deflections = field(default_factory=dict)
    lower: Diagrams | None = None
    governing: list[GoverningLoads] = field(default_factory=list)


def read_beam_results(
    output_path: Path, plane: str = "xz"
) -> dict[str, CombinationResult]:
    """Return the results by load combination, in the order of the file."""
    if plane not in ("xz", "xy"):
        raise ValueError("Model view_plane must be 'xz' or 'xy'")
    results: dict[str, CombinationResult] = {}
    current: CombinationResult | None = None
    beam, positions, part = "", [], ""
    for line in output_path.read_text(encoding="utf-8").splitlines():
        if line.startswith("=== "):
            title = line.strip("= ")
            current = None
            if title.startswith("RESULTS: "):
                name = title.removeprefix("RESULTS: ")
                current = results.setdefault(name, CombinationResult())
        elif current is None:
            continue
        elif line.startswith("--- "):
            part = line.strip("- ")
        elif part == "Support reactions":
            if ": FX=" in line:
                node, reaction = _reaction(line, plane)
                current.reactions[node] = reaction
        elif part == "Governing loads":
            if match := _GOVERNING.fullmatch(line):
                label, value, factors = match.groups()
                current.governing.append(
                    GoverningLoads(label, value, json.loads(factors))
                )
        elif line.endswith(":") and not line.startswith(" "):
            beam, positions = line[:-1], []
            current.diagrams[beam] = {}
            current.extremes[beam] = {}
        elif beam:
            _read_beam_line(current, beam, positions, line)
    return results


def _reaction(line: str, plane: str) -> tuple[str, tuple[float, float]]:
    node, text = line.strip().split(": ", 1)
    try:
        values = dict(entry.split("=", 1) for entry in text.split(", "))
        across, down = (
            float(values[axis].removesuffix(" kN"))
            for axis in ("FX", "FZ" if plane == "xz" else "FY")
        )
    except KeyError as error:
        raise ValueError(
            f"Support reaction line is missing {error.args[0]}: {line}"
        ) from error
    except ValueError as error:
        raise ValueError(f"Could not parse support reaction line: {line}") from error
    return node, (across, down)


def _read_beam_line(
    result: CombinationResult, beam: str, positions: list[float], line: str
) -> None:
    label, _, text = line.strip().partition(": ")
    name = label.split(" ")[0]
    try:
        if label == "Local axes":
            result.axes[beam] = {
                axis: tuple(float(value) for value in vector.split())
                for axis, vector in (part.split("=") for part in text.split(", "))
            }
        elif label == "Positions":
            positions[:] = [10 * float(value) for value in text.split(",")]
        elif label.endswith(" diagram"):
            values = [float(value) for value in text.rsplit(" ", 1)[0].split(",")]
            places = positions or [float(index) for index in range(len(values))]
            diagrams = result.diagrams
            if label.endswith(" min diagram"):
                diagrams = result.lower = result.lower or {}
            diagrams.setdefault(beam, {})[name] = list(zip(places, values, strict=True))
        elif label.endswith(" max/min") and name in result.diagrams[beam]:
            largest, smallest = text.rsplit(" ", 1)[0].split(" / ")
            result.extremes[beam][name] = (float(largest), float(smallest))
        elif label == "Deflection line":
            result.deflections[beam] = [
                tuple(float(value) for value in point.split())
                for point in text.split("; ")
            ]
    except ValueError as error:
        raise ValueError(f"Could not parse beam result line: {line}") from error


def envelope(results: dict[str, CombinationResult]) -> CombinationResult:
    """Return the largest and smallest internal forces of all combinations.

    Reactions and deflections are left out: their components belong together, so
    limits of single components would never act at the same time.
    """
    combined = CombinationResult(lower={})
    for result in results.values():
        combined.axes |= result.axes
        for beam, diagrams in result.diagrams.items():
            upper = combined.diagrams.setdefault(beam, {})
            lower = combined.lower.setdefault(beam, {})
            limits = combined.extremes.setdefault(beam, {})
            least = diagrams if result.lower is None else result.lower[beam]
            for name in diagrams:
                for target, given, choose in (
                    (upper, diagrams[name], max),
                    (lower, least[name], min),
                ):
                    target[name] = [
                        (place, choose(value, other))
                        for (place, value), (_, other) in zip(
                            target.get(name, given), given, strict=True
                        )
                    ]
                given = result.extremes[beam].get(name)
                if given is not None:
                    largest, smallest = limits.get(name, given)
                    limits[name] = (max(largest, given[0]), min(smallest, given[1]))
    return combined
