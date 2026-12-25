# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-21

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-21 23:59 CET: Claude Opus 5.6: Reads buckling modes from solver output
# 2026-12-22 00:38 CET: Claude Opus 5.6: Reads mechanism motions and influence lines
# 2026-12-22 00:59 CET: Claude Opus 5.6: Reads plastic hinges and collapse loads
# 2026-12-25 21:02 CET: Claude Opus 5.6: Calculates buckling lengths
# 2026-12-25 22:00 CET: Claude Opus 5.6: Calculates natural frequencies

"""Read buckling shapes, mechanism motions, and influence lines from ``.out``."""

import re
from dataclasses import dataclass, field
from pathlib import Path

# Beam ID -> points (relative position, DX, DY, DZ) in global axes.
BucklingShape = dict[str, list[tuple[float, float, float, float]]]

_SECTION = re.compile(
    r"=== (?P<kind>RESULTS|BUCKLING|PLASTIC ANALYSIS): (?P<combination>.+) ==="
)
_MODE = re.compile(
    r"Mode (?P<number>\d+): critical load factor (?P<factor>\S+), mainly (?P<place>.+)"
)
_SHAPE = re.compile(r"  shape (?P<beam>.+?): (?P<points>.+)")
_LENGTH = re.compile(r"  length (?P<beam>.+?): N = (?P<force>\S+) kN; (?P<axes>.+)")
_AXIS = re.compile(
    r"(?P<axis>[yz]): Lcr (?P<sign>[=<]) (?P<length>\S+) m, Ncr [=>] (?P<critical>\S+) kN, "
    r"(?:mode (?P<mode>\d+)|higher mode|no mode found)(?P<twist> with twist)?"
)
_TORSION = re.compile(
    r"Torsional buckling .*critical load factor (?P<factor>\S+) at beam (?P<beam>.+)"
)
_VIBRATION = re.compile(
    r"Vibration (?P<number>\d+): f = (?P<frequency>\S+) Hz, .*modal mass "
    r"X (?P<X>\S+) %, Y (?P<Y>\S+) %, Z (?P<Z>\S+) %, mainly (?P<place>.+)"
)
_WARNING = "WARNING: "
_MOTION = re.compile(r"Motion (?P<number>\d+): mainly (?P<place>.+)")
_INFLUENCE = re.compile(
    r"Influence line \d+: (?P<title>.+), moving load (?P<sign>-?)(?P<direction>F[XYZ])"
    r" = \S+"
)
_LINE = re.compile(r"  line (?P<beam>.+?): (?P<points>.+)")
_EXTREME = re.compile(r"  (?P<key>max|min): (?P<value>\S+) with the load on (?P<at>.+)")


@dataclass
class BucklingMode:
    """One buckling mode; the largest displacement of its shape is 1."""

    number: int
    factor: float
    place: str
    shape: BucklingShape = field(default_factory=dict)


@dataclass
class BucklingLength:
    """Buckling length of a beam for bending about its local axis y or z.

    ``mode`` is None if the mode is not among the printed ones. With ``limit``, no
    calculated mode bends the beam about this axis: ``length`` in m is then an upper
    and ``critical`` in kN a lower limit.
    """

    beam: str
    axis: str
    length: float
    critical: float
    mode: int | None
    twist: bool = False
    limit: bool = False


@dataclass
class BucklingResult:
    """Buckling modes of one load combination, in ascending order."""

    combination: str
    modes: list[BucklingMode] = field(default_factory=list)
    lengths: list[BucklingLength] = field(default_factory=list)
    torsional_factor: float | None = None
    warnings: list[str] = field(default_factory=list)


@dataclass
class Vibration:
    """One free vibration; the largest displacement of its shape is 1.

    ``masses`` are the parts of the whole mass in % that move along x, y, and z.
    """

    number: int
    frequency: float
    masses: tuple[float, float, float]
    place: str
    shape: BucklingShape = field(default_factory=dict)


@dataclass
class VibrationResult:
    """All calculated vibrations in ascending order, and what they are based on."""

    modes: list[Vibration] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


@dataclass
class Motion:
    """One motion of a mechanism; its largest displacement is 1."""

    number: int
    place: str
    shape: BucklingShape = field(default_factory=dict)


@dataclass
class InfluenceLine:
    """Effect of a moving unit load in SI units, by beam and relative position."""

    title: str
    direction: str
    sign: int
    values: dict[str, list[tuple[float, float]]] = field(default_factory=dict)
    maximum: float = 0.0
    minimum: float = 0.0

    def shape(self) -> BucklingShape:
        """Return ordinates in the direction of the load, scaled to at most 1."""
        largest = max(abs(self.maximum), abs(self.minimum)) or 1.0
        axis = "XYZ".index(self.direction[1])
        result: BucklingShape = {}
        for beam_id, points in self.values.items():
            result[beam_id] = []
            for position, value in points:
                ordinates = [0.0, 0.0, 0.0]
                ordinates[axis] = self.sign * value / largest
                result[beam_id].append((position, *ordinates))
        return result


_HINGE = re.compile(r"Hinge \d+: load factor (?P<factor>\S+), (?P<place>.+)")
_COLLAPSE = re.compile(r"Collapse: load factor (?P<factor>\S+), mainly (?P<place>.+)")
_HINGE_PLACE = re.compile(r"(?:N|M[yz]) of beam (?P<beam>.+) at (?P<position>\S+) m")


@dataclass
class PlasticResult:
    """Plastic hinges and collapse of one load combination.

    ``factor`` is None if the structure does not collapse. ``hinges`` lists beam
    and position in m of the hinges at collapse.
    """

    combination: str
    history: list[tuple[float, str]] = field(default_factory=list)
    factor: float | None = None
    place: str = ""
    hinges: list[tuple[str, float]] = field(default_factory=list)
    shape: BucklingShape = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


def read_plastic_results(output_path: Path) -> list[PlasticResult]:
    """Return the plastic results of all combinations; empty if none exist."""
    results: list[PlasticResult] = []
    active = False
    for line in output_path.read_text(encoding="utf-8").splitlines():
        if line.startswith("=== "):
            match = _SECTION.fullmatch(line)
            active = match is not None and match["kind"] == "PLASTIC ANALYSIS"
            if active:
                results.append(PlasticResult(match["combination"]))
        elif not active:
            continue
        elif match := _HINGE.fullmatch(line):
            results[-1].history.append((float(match["factor"]), match["place"]))
        elif match := _COLLAPSE.fullmatch(line):
            results[-1].factor = float(match["factor"])
            results[-1].place = match["place"]
        elif line.startswith("Hinges at collapse: "):
            for text in line.removeprefix("Hinges at collapse: ").split("; "):
                match = _HINGE_PLACE.fullmatch(text)
                if match is None:
                    raise ValueError(f"Could not parse result line: {line}")
                results[-1].hinges.append((match["beam"], float(match["position"])))
        elif match := _SHAPE.fullmatch(line):
            results[-1].shape[match["beam"]] = _points(line, match["points"], 4)
        elif line.startswith(_WARNING):
            results[-1].warnings.append(line.removeprefix(_WARNING))
    return results


def _points(line: str, text: str, size: int) -> list[tuple[float, ...]]:
    points = [tuple(float(value) for value in p.split()) for p in text.split(";")]
    if any(len(point) != size for point in points):
        raise ValueError(f"Could not parse result line: {line}")
    return points


def read_vibrations(output_path: Path) -> VibrationResult | None:
    """Return the natural frequencies; None if they were not calculated."""
    result: VibrationResult | None = None
    for line in output_path.read_text(encoding="utf-8").splitlines():
        if line == "=== VIBRATION ===":
            result = VibrationResult()
        elif result is None:
            continue
        elif line.startswith("=== "):
            break
        elif match := _VIBRATION.fullmatch(line):
            masses = tuple(float(match[axis]) for axis in "XYZ")
            result.modes.append(
                Vibration(
                    int(match["number"]),
                    float(match["frequency"]),
                    masses,
                    match["place"],
                )
            )
        elif match := _SHAPE.fullmatch(line):
            points = _points(line, match["points"], 4)
            result.modes[-1].shape[match["beam"]] = points
        elif line:
            result.notes.append(line)
    return result


def read_motions(output_path: Path) -> list[Motion]:
    """Return the motions of a mechanism; empty if the structure is stable."""
    motions: list[Motion] = []
    for line in output_path.read_text(encoding="utf-8").splitlines():
        if line.startswith("=== RESULTS"):
            break
        if match := _MOTION.fullmatch(line):
            motions.append(Motion(int(match["number"]), match["place"]))
        elif motions and (match := _SHAPE.fullmatch(line)):
            motions[-1].shape[match["beam"]] = _points(line, match["points"], 4)
    return motions


def read_influence_lines(output_path: Path) -> list[InfluenceLine]:
    """Return all influence lines of a result file."""
    lines: list[InfluenceLine] = []
    for line in output_path.read_text(encoding="utf-8").splitlines():
        if match := _INFLUENCE.fullmatch(line):
            sign = -1 if match["sign"] else 1
            lines.append(InfluenceLine(match["title"], match["direction"], sign))
        elif lines and (match := _LINE.fullmatch(line)):
            lines[-1].values[match["beam"]] = _points(line, match["points"], 2)
        elif lines and (match := _EXTREME.fullmatch(line)):
            name = "maximum" if match["key"] == "max" else "minimum"
            setattr(lines[-1], name, float(match["value"]))
    return lines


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
            points = _points(line, match["points"], 4)
            if not results[-1].modes:
                raise ValueError(f"Could not parse buckling shape line: {line}")
            results[-1].modes[-1].shape[match["beam"]] = points
        elif match := _LENGTH.fullmatch(line):
            for text in match["axes"].split("; "):
                if text.endswith(": no buckling"):
                    continue
                axis = _AXIS.fullmatch(text)
                if axis is None:
                    raise ValueError(f"Could not parse buckling length line: {line}")
                results[-1].lengths.append(
                    BucklingLength(
                        match["beam"],
                        axis["axis"],
                        float(axis["length"]),
                        float(axis["critical"]),
                        int(axis["mode"]) if axis["mode"] else None,
                        bool(axis["twist"]),
                        axis["sign"] == "<",
                    )
                )
        elif match := _TORSION.fullmatch(line):
            results[-1].torsional_factor = float(match["factor"])
        elif line.startswith(_WARNING):
            results[-1].warnings.append(line.removeprefix(_WARNING))
    return results
