# AI created the file
# Author: Claude Opus 5.5
# Copyright, License: GPLv3
# Created: 2026-12-06

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-06 12:00 CET: Claude Opus 5.5: Parses solver .out logs into SI values for tests
# 2026-12-26 20:52 CET: Claude Opus 5.6: Shows results with three decimals

"""Read numeric results from a generated MyFEM ``.out`` log for tests.

The log prints forces in kN, moments in kN·m and deflections in mm, rounded to
three decimals. All values returned here are converted back to SI units. Use the
``*_TOLERANCE`` constants (half a printed digit) when comparing them.
"""

import re
from pathlib import Path

FORCE_TOLERANCE = 0.51  # N
MOMENT_TOLERANCE = 0.51  # N·m
LENGTH_TOLERANCE = 5.1e-6  # m; PyNite finds the largest deflection less exactly

_COMBINATION = re.compile(r"^=== RESULTS: (?P<id>\S+) ===$")
_REACTION = re.compile(r"^(?P<node>\S+): (?P<values>FX=.*)$")
_REACTION_VALUE = re.compile(r"(?P<key>[FM][XYZ])=(?P<value>-?\d+\.\d+)")
_BEAM = re.compile(r"^(?P<beam>\S+):$")
_MAX_MIN = re.compile(
    r"^  (?P<key>N|Vy|Vz|T|My|Mz) max/min: (?P<max>-?\d+\.\d+) / (?P<min>-?\d+\.\d+)"
)
_DEFLECTION = re.compile(r"^  dz max: (?P<value>-?\d+\.\d+) mm$")

_SI_FACTOR = 1000.0


def parse_result_log(path: Path) -> dict[str, dict[str, dict[str, dict[str, float]]]]:
    """Return ``{combination: {"reactions": {...}, "beams": {...}}}`` in SI units.

    Reactions are keyed by node and then by ``FX`` ... ``MZ``. Beam results are
    keyed by beam and then by ``My_max``, ``My_min``, ``Vz_max``, ``Vz_min`` and
    ``dz_max`` (when deflections are printed).
    """
    results: dict[str, dict[str, dict[str, dict[str, float]]]] = {}
    current: dict[str, dict[str, dict[str, float]]] | None = None
    beam: dict[str, float] | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if match := _COMBINATION.match(line):
            current = {"reactions": {}, "beams": {}}
            results[match["id"]] = current
            beam = None
            continue
        if current is None:
            continue
        if match := _REACTION.match(line):
            current["reactions"][match["node"]] = {
                value["key"]: float(value["value"]) * 1000.0
                for value in _REACTION_VALUE.finditer(match["values"])
            }
        elif match := _BEAM.match(line):
            beam = current["beams"].setdefault(match["beam"], {})
        elif beam is not None and (match := _MAX_MIN.match(line)):
            factor = _SI_FACTOR
            beam[f"{match['key']}_max"] = float(match["max"]) * factor
            beam[f"{match['key']}_min"] = float(match["min"]) * factor
        elif beam is not None and (match := _DEFLECTION.match(line)):
            beam["dz_max"] = float(match["value"]) / 1000.0
    return results


def read_diagram(path: Path, beam: str, name: str) -> list[float]:
    """Return an internal force in SI units at 11 equally spaced positions.

    At a jump, this is the value on the side of the beam start.
    """
    text = path.read_text(encoding="utf-8").split(f"\n{beam}:\n")[1]
    rows = {}
    for key, pattern in (("x", "Positions"), ("y", f"{name} diagram")):
        match = re.search(rf"  {pattern}: ([-\d.e, ]+)", text)
        assert match is not None
        rows[key] = [float(value) for value in match[1].split(",")]
    assert len(rows["x"]) == len(rows["y"])
    result = []
    for index in range(11):
        nearest = min(rows["x"], key=lambda x: abs(x - index / 10))
        assert abs(nearest - index / 10) < 1e-6
        result.append(1000 * rows["y"][rows["x"].index(nearest)])
    return result
