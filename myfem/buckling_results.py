# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-21

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-21 23:59 CET: Claude Opus 5.6: Reads buckling modes from solver output

"""Read critical load factors and buckling shapes from a ``.out`` file."""

import re
from dataclasses import dataclass, field
from pathlib import Path

# Beam ID -> points (relative position, DX, DY, DZ) in global axes.
BucklingShape = dict[str, list[tuple[float, float, float, float]]]

_SECTION = re.compile(r"=== (?P<kind>RESULTS|BUCKLING): (?P<combination>.+) ===")
_MODE = re.compile(
    r"Mode (?P<number>\d+): critical load factor (?P<factor>\S+), mainly (?P<place>.+)"
)
_SHAPE = re.compile(r"  shape (?P<beam>.+?): (?P<points>.+)")
_TORSION = re.compile(
    r"Torsional buckling .*critical load factor (?P<factor>\S+) at beam (?P<beam>.+)"
)
_WARNING = "WARNING: "


@dataclass
class BucklingMode:
    """One buckling mode; the largest displacement of its shape is 1."""

    number: int
    factor: float
    place: str
    shape: BucklingShape = field(default_factory=dict)


@dataclass
class BucklingResult:
    """Buckling modes of one load combination, in ascending order."""

    combination: str
    modes: list[BucklingMode] = field(default_factory=list)
    torsional_factor: float | None = None
    warnings: list[str] = field(default_factory=list)


def read_buckling_results(output_path: Path) -> list[BucklingResult]:
    """Return the buckling results of all combinations; empty if none exist."""
    results: list[BucklingResult] = []
    in_buckling = False
    for line in output_path.read_text(encoding="utf-8").splitlines():
        if match := _SECTION.fullmatch(line):
            in_buckling = match["kind"] == "BUCKLING"
            if in_buckling:
                results.append(BucklingResult(match["combination"]))
        elif not in_buckling:
            continue
        elif match := _MODE.fullmatch(line):
            results[-1].modes.append(
                BucklingMode(
                    int(match["number"]), float(match["factor"]), match["place"]
                )
            )
        elif match := _SHAPE.fullmatch(line):
            points = [
                tuple(float(value) for value in point.split())
                for point in match["points"].split(";")
            ]
            if not results[-1].modes or any(len(point) != 4 for point in points):
                raise ValueError(f"Could not parse buckling shape line: {line}")
            results[-1].modes[-1].shape[match["beam"]] = points
        elif match := _TORSION.fullmatch(line):
            results[-1].torsional_factor = float(match["factor"])
        elif line.startswith(_WARNING):
            results[-1].warnings.append(line.removeprefix(_WARNING))
    return results
