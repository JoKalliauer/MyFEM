# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 04:42 CET: Claude Opus 5.6: Reads frames and load combinations of IQ 100
# 2026-12-25 05:25 CET: Claude Opus 5.6: Reads polynomials as derivatives
# 2026-12-26 20:03 CET: Claude Opus 5.6: Imports jumps, kinks, and springs inside beams
# 2026-12-28 17:54 CET: Claude Opus 5.6: Names beams without a cross section

"""Read the values of input files (.esw) of IQ 100 without converting them.

The layout of the files was found by comparing files, in the help of IQ 100 6, and by
checking small files there. Many values are polynomials along the beam, stored as their
degree followed by the value and all derivatives at the start of the beam.
"""

import math
import re
from dataclasses import dataclass, field

_SETTINGS = 19
_SECTION_VALUES = 57  # sizes of the section, not needed because A and I follow
_POINT_FIELDS = 17
# The first three values of a point load say which of the others act: those across the
# beam and moments, those along it, and springs. The last value is a mass.
_POINT_PARTS = {0: (4, 6, 7, 8), 1: (5, 9), 2: tuple(range(10, 16))}
_BLOCK_HEADER = 17  # lines of a load combination before its loads
_RECORD = 12  # lines of a load in a load combination
_NODE, _POINT, _ACROSS, _ALONG = 1, 7, 8, 11
ROTATION, BOW, STRAIN, STRAIN_DIFFERENCE = 14, 15, 16, 17
PERMANENT, REVERSING, OPTIONAL = "ständig", "Wechsellast", "eventuell"

# Node or beam, its number, the kind of load, the number of the load, and its part.
LoadKey = tuple[int, int, int, int, str]


def node_key(node: int, kind: int) -> LoadKey:
    """Return the key of a displacement (1 to 3) or a load (4 to 6) of a node."""
    return (_NODE, node, kind, 0, "")


def beam_key(beam: int, kind: int) -> LoadKey:
    """Return the key of an imperfection or a strain of a beam."""
    return (2, beam, kind, 0, "")


def point_key(beam: int, load: int, part: str) -> LoadKey:
    """Return the key of a part of a point load, such as ``Py``."""
    return (2, beam, _POINT, load, part)


def line_key(beam: int, load: int, along: bool) -> LoadKey:
    """Return the key of a line load."""
    return (2, beam, _ALONG if along else _ACROSS, load, "")


@dataclass
class Node:
    x: float
    y: float
    label: str
    unused: bool
    rigid: dict[int, list[bool]]  # beam number: whether its ends here are rigid
    supports: list[int]
    amounts: list[float]
    loads: list[float]
    name: str = ""


@dataclass
class Beam:
    label: str
    second_order: bool
    shear: bool
    vibrates: bool
    modulus: float
    shear_stiffness: float
    ends: tuple[int, int]
    inertia: list[float]
    area: list[float]
    inertia_by_height: list[float]
    points: list[int]
    across: list[int]
    along: list[int]
    bedding: list[float]
    rotational_bedding: list[float]
    axial: list[float]
    strain: list[float]
    strain_difference: float
    rotation: float
    bow: float
    name: str = ""


@dataclass
class CombinedLoad:
    factor: float
    kind: str
    label: str


@dataclass
class Combination:
    name: str
    loads: dict[LoadKey, CombinedLoad]


@dataclass
class Iq100File:
    nodes: list[Node] = field(default_factory=list)
    beams: dict[int, Beam] = field(default_factory=dict)
    # Line loads as (start value, end value, start, end)
    across: list[tuple[float, ...]] = field(default_factory=list)
    along: list[tuple[float, ...]] = field(default_factory=list)
    points: list[tuple[float, ...]] = field(default_factory=list)
    # None if the file has load combinations that could not be read
    combinations: list[Combination] | None = field(default_factory=list)


class _Reader:
    """Read the values of a file from top to bottom."""

    def __init__(self, data: bytes) -> None:
        self._lines = data.decode("cp1252", errors="replace").splitlines()
        self._next = 0

    def text(self) -> str:
        if self._next >= len(self._lines):
            raise ValueError("The file ends too early. It is not a complete .esw file")
        self._next += 1
        return self._lines[self._next - 1].strip()

    def number(self) -> float:
        text = self.text()
        try:
            value = float(text)
        except ValueError:
            value = math.nan
        if not math.isfinite(value):
            raise ValueError(
                f"Line {self._next} must be a number, not {text[:40]!r}. The file is "
                "not an .esw file of IQ 100, or its version is unknown"
            )
        return value

    def numbers(self, count: int) -> list[float]:
        return [self.number() for _ in range(count)]

    def count(self) -> int:
        value = self.number()
        if value < 0 or value != int(value):
            raise ValueError(f"Line {self._next} must be a count, not {value:g}")
        return int(value)

    def polynomial(self) -> list[float]:
        """Return the coefficients; the file has the derivatives at x = 0."""
        derivatives = self.numbers(self.count() + 1)
        return [
            value / math.factorial(power) for power, value in enumerate(derivatives)
        ]

    def rest(self) -> list[str]:
        return [line.strip() for line in self._lines[self._next :]]


def clean_name(label: str) -> str:
    """Return a name without characters that have a meaning in commands."""
    return re.sub(r"[^\w.+-]+", "_", label.strip('" ')).strip("_")


def read_iq100(data: bytes) -> Iq100File:
    """Read a file; a ``ValueError`` explains why this is not possible."""
    reader = _Reader(data)
    for _ in range(_SETTINGS):
        reader.text()
    file = Iq100File()
    for _ in range(reader.count()):
        file.nodes.append(_read_node(reader))
    without_section = []
    for number in range(1, reader.count() + 1):
        beam, has_section = _read_beam(reader)
        if has_section:
            file.beams[number] = beam
        elif any(beam.ends):  # The places of deleted beams have no nodes.
            without_section.append(clean_name(beam.label) or str(number))
    if without_section:
        raise ValueError(
            f"These beams have no cross section: {', '.join(without_section)}. "
            "Enter their cross sections in IQ 100 and save the file again"
        )
    file.across = _read_lines(reader)
    file.along = _read_lines(reader)
    _read_lines(reader)  # Distributed moments; no example with them is known.
    file.points = [_read_point(reader) for _ in range(reader.count())]
    _check_references(file)
    file.combinations = _read_combinations(reader.rest())
    return file


def _read_node(reader: _Reader) -> Node:
    x, y = reader.numbers(2)
    label = reader.text()
    unused = reader.number() != 0
    rigid: dict[int, list[bool]] = {}
    for _ in range(reader.count()):
        beam, flag = reader.numbers(2)
        rigid.setdefault(int(beam), []).append(flag != 0)
    kinds = [int(value) for value in reader.numbers(3)]
    amounts, loads = reader.numbers(3), reader.numbers(3)
    return Node(x, y, label, unused, rigid, kinds, amounts, loads)


def _read_beam(reader: _Reader) -> tuple[Beam, bool]:
    """Return a beam and whether it has a cross section; deleted beams have none."""
    values = reader.numbers(18)
    label = reader.text()
    has_section = reader.number() != 0
    reader.numbers(_SECTION_VALUES)
    inertia, area, inertia_by_height = (reader.polynomial() for _ in range(3))
    points, across, along = (
        [int(value) for value in reader.numbers(reader.count())] for _ in range(3)
    )
    reader.number()
    bedding, rotational_bedding, _, axial, strain = (
        reader.polynomial() for _ in range(5)
    )
    strain_difference, rotation, bow = reader.numbers(3)
    reader.polynomial()  # mass
    beam = Beam(
        label=label,
        second_order=values[1] != 0,
        shear=values[2] != 0,
        vibrates=values[5] != 0,
        modulus=values[6],
        shear_stiffness=values[8],
        ends=(int(values[10]), int(values[11])),
        inertia=inertia,
        area=area,
        inertia_by_height=inertia_by_height,
        points=points,
        across=across,
        along=along,
        bedding=bedding,
        rotational_bedding=rotational_bedding,
        axial=axial,
        strain=strain,
        strain_difference=strain_difference,
        rotation=rotation,
        bow=bow,
    )
    return beam, has_section


def _read_lines(reader: _Reader) -> list[tuple[float, ...]]:
    loads = []
    for _ in range(reader.count()):
        deleted = reader.number() != 0
        values = reader.polynomial()
        start, end = reader.numbers(2)
        if any(values[2:]) and not deleted:
            raise ValueError(
                "The file contains a curved distributed load. MyFEM can only import "
                "constant and linear ones"
            )
        slope = values[1] if len(values) > 1 else 0.0
        loads.append((values[0], values[0] + slope * (end - start), start, end))
    return loads


def _read_point(reader: _Reader) -> tuple[float, ...]:
    """Return a point load: 3 flags, position, forces, moment, jumps, and springs."""
    values = reader.numbers(_POINT_FIELDS)
    for flag, places in _POINT_PARTS.items():
        for place in places:
            values[place] *= values[flag] != 0
    return tuple(values)


def _check_references(file: Iq100File) -> None:
    for number, beam in file.beams.items():
        for end in beam.ends:
            if not 1 <= end <= len(file.nodes) or file.nodes[end - 1].unused:
                raise ValueError(f"Beam {number} refers to the missing node {end}")
        if beam.ends[0] == beam.ends[1]:
            raise ValueError(f"Beam {number} starts and ends at the same node")
        for own, loads in (
            (beam.points, file.points),
            (beam.across, file.across),
            (beam.along, file.along),
        ):
            if any(not 1 <= load <= len(loads) for load in own):
                raise ValueError(f"Beam {number} refers to a missing load")


def _read_combinations(lines: list[str]) -> list[Combination] | None:
    """Return the load combinations; files of old versions have none."""
    try:
        start = lines.index('"Vers2"')
        count = int(lines[start + 1])
    except ValueError, IndexError:
        return []
    if not count:
        return []
    found = []
    index = start + 2
    while index < len(lines):
        combination = _read_combination(lines[index:])
        if combination is None:
            index += 1
            continue
        found.append(combination)
        index += _BLOCK_HEADER + _RECORD * int(lines[index + 2])
    # The first list has no name; it only holds the loads for new combinations.
    named = [combination for combination in found if combination.name]
    return named if len(named) == count else None


def _read_combination(lines: list[str]) -> Combination | None:
    """Read a combination, if one starts with the first line."""
    if len(lines) < _BLOCK_HEADER or not all(
        lines[index].startswith('"') for index in (0, 5, 11, 12, 13)
    ):
        return None
    if not lines[2].isdigit() or lines[2] != lines[4]:
        return None
    size = int(lines[2])
    if len(lines) < _BLOCK_HEADER + _RECORD * size:
        return None
    loads = {}
    for index in range(size):
        start = _BLOCK_HEADER + _RECORD * index
        record = lines[start : start + _RECORD]
        texts = [record[place].strip('" ') for place in (0, 6, 7, 8)]
        try:
            target, number, kind, load = (int(value) for value in record[1:5])
            factor = float(record[9].replace(",", "."))
        except ValueError:
            return None
        if texts[2] not in ("ja", "nein") or not math.isfinite(factor):
            return None
        if texts[3] not in (PERMANENT, REVERSING, OPTIONAL):
            return None
        part = texts[0].partition("=")[0].strip() if kind == _POINT else ""
        if kind not in (_POINT, _ACROSS, _ALONG):
            load = 0
        loads[target, number, kind, load, part] = CombinedLoad(
            factor if texts[2] == "ja" else 0.0, texts[3], texts[1]
        )
    return Combination(lines[0].strip('" '), loads)
