# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 04:31 CET: Claude Opus 5.6: Reads plane frames of IQ 100

"""Read plane frames from input files (.esw) of IQ 100.

The layout of the files is described in ``iq100_export``. It was found by comparing
files and by checking small files in IQ 100 6. Everything that MyFEM cannot take over
is named in the notes of the import.
"""

import math
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

from myfem.iq100_export import _BEAM_END, _BEAM_FIELDS, _POINT_FIELDS
from myfem.script import compile_commands

_FREE, _FIXED, _SPRING, _DISPLACED = 0, 1, 2, 3
_SETTINGS = 19
_CONSTANT_SECTION = 7
_NU = 0.3
_ALPHA = 1.2e-5  # IQ 100 stores strains; MyFEM needs a temperature.
_TOLERANCE = 1e-9
# IQ 100 users enter huge areas for rigid beams, which makes the solver singular. Beams
# with this A * L**2 / I are still rigid compared with bending.
_RIGID = 1e8
# Beams of a plane program cannot buckle out of the plane, so they are stiff there.
_OUT_OF_PLANE = 100
_LOADS, _IMPERFECTIONS = "IQ100", "imperfections"


@dataclass
class _Node:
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
class _Beam:
    values: list[float | str]
    points: list[int]
    across: list[int]
    along: list[int]
    rest: list[float]
    name: str = ""


@dataclass
class _File:
    nodes: list[_Node] = field(default_factory=list)
    beams: dict[int, _Beam] = field(default_factory=dict)
    across: list[tuple[float, ...]] = field(default_factory=list)
    along: list[tuple[float, ...]] = field(default_factory=list)
    points: list[tuple[float, ...]] = field(default_factory=list)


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


def iq100_commands(data: bytes, source: str) -> tuple[str, list[str]]:
    """Return the commands for an .esw file, and notes on what differs.

    A ``ValueError`` explains why a file cannot be read.
    """
    file = _read(data)
    if not file.beams:
        raise ValueError("The file contains no beams")
    _set_names(file)
    writer = _Writer(file)
    commands = writer.commands()
    notes = list(dict.fromkeys(writer.notes))
    header = [f"# Imported from {_one_line(source)} (IQ 100)"]
    header += [f"# {note}" for note in notes]
    text = "\n".join([*header, *commands]) + "\n"
    compile_commands(text, source_name=source)
    return text, notes


def _read(data: bytes) -> _File:
    reader = _Reader(data)
    for _ in range(_SETTINGS):
        reader.text()
    file = _File()
    for _ in range(reader.count()):
        x, y = reader.numbers(2)
        label = reader.text()
        unused = reader.number() != 0
        rigid: dict[int, list[bool]] = {}
        for _ in range(reader.count()):
            beam, flag = reader.numbers(2)
            rigid.setdefault(int(beam), []).append(flag != 0)
        kinds = [int(value) for value in reader.numbers(3)]
        file.nodes.append(
            _Node(
                *(x, y, label, unused, rigid, kinds),
                *(reader.numbers(3), reader.numbers(3)),
            )
        )
    for number in range(1, reader.count() + 1):
        beam = _read_beam(reader, number)
        if beam is not None:
            file.beams[number] = beam
    file.across = _read_lines(reader)
    file.along = _read_lines(reader)
    _read_lines(reader)  # Its meaning is unknown, and beams do not refer to it.
    file.points = [tuple(reader.numbers(_POINT_FIELDS)) for _ in range(reader.count())]
    _check_references(file)
    return file


def _read_beam(reader: _Reader, number: int) -> _Beam | None:
    """Read a beam; empty places of deleted beams give None."""
    values: list[float | str] = [*reader.numbers(18), reader.text(), reader.number()]
    kind = values[19]
    if kind not in (0, _CONSTANT_SECTION):
        raise ValueError(
            f"Beam {_clean(values[18]) or number} has a varying or built-up cross "
            "section. MyFEM can only import general cross sections with constant "
            "A and I"
        )
    values += reader.numbers(_BEAM_FIELDS - len(values))
    lists = []
    for _ in range(3):
        lists.append([int(value) for value in reader.numbers(reader.count())])
    beam = _Beam(values, *lists, reader.numbers(_BEAM_END))
    return beam if kind else None


def _read_lines(reader: _Reader) -> list[tuple[float, ...]]:
    """Read line loads as (start value, end value, start, end)."""
    loads = []
    for _ in range(reader.count()):
        _, sloping, value = reader.numbers(3)
        slope = reader.number() if sloping else 0.0
        start, end = reader.numbers(2)
        loads.append((value, value + slope * (end - start), start, end))
    return loads


def _check_references(file: _File) -> None:
    for number, beam in file.beams.items():
        ends = beam.values[10:12]
        for end in ends:
            if not 1 <= end <= len(file.nodes) or file.nodes[int(end) - 1].unused:
                raise ValueError(f"Beam {number} refers to the missing node {end:g}")
        if ends[0] == ends[1]:
            raise ValueError(f"Beam {number} starts and ends at the same node")
        for own, loads in (
            (beam.points, file.points),
            (beam.across, file.across),
            (beam.along, file.along),
        ):
            if any(not 1 <= load <= len(loads) for load in own):
                raise ValueError(f"Beam {number} refers to a missing load")


def _one_line(text: str) -> str:
    return " ".join(text.split())


def _clean(label: object) -> str:
    """Return a name without characters that have a meaning in commands."""
    return re.sub(r"[^\w.+-]+", "_", str(label).strip('" ')).strip("_")


def _set_names(file: _File) -> None:
    """Keep the names of IQ 100; missing and repeated ones become numbers."""
    nodes = [(i, node) for i, node in enumerate(file.nodes, 1) if not node.unused]
    for items in (nodes, list(file.beams.items())):
        labels = [
            _clean(item.label if isinstance(item, _Node) else item.values[18])
            for _, item in items
        ]
        used = set()
        for (number, item), label in zip(items, labels, strict=True):
            name = label
            if not label or label in used:
                name = str(number)
                while name in used or name in labels:
                    name = f"{name}_"
            used.add(name)
            item.name = name


def _value(value: float) -> str:
    return format(value + 0.0, ".12g")


class _Writer:
    """Turn a file into commands, in N and m, with z = -y."""

    def __init__(self, file: _File) -> None:
        self.file = file
        self.notes: list[str] = []
        self.second_order = any(beam.values[1] for beam in file.beams.values())
        self.loads: list[str] = []
        self.has_imperfections = False

    def commands(self) -> list[str]:
        nodes = [node for node in self.file.nodes if not node.unused]
        beams = self._beams()
        lines = ["model 2D xz x=right z=down", *beams]
        node_lines = [
            f"node {node.name} x={_value(node.x)} z={_value(-node.y)}"
            + (" hinge=true" if self._is_hinge(node) else "")
            for node in nodes
        ]
        first_beam = next(i for i, line in enumerate(lines) if line.startswith("beam"))
        lines[first_beam:first_beam] = node_lines
        lines += [line for node in nodes for line in self._support(node)]
        for node in nodes:
            self._node_loads(node)
        for beam in self.file.beams.values():
            self._beam_loads(beam)
        lines += self.loads
        factors = f"{_LOADS}=1"
        if self.has_imperfections:
            factors += f" {_IMPERFECTIONS}=1"
        lines.append(f"combination {_LOADS} {factors}")
        if self.second_order:
            lines.append("analysis order=2")
            self.notes.append(
                "Second-order theory: MyFEM uses it for all beams, with its own axial "
                "forces instead of N II of the file."
            )
        self.notes.append(
            "All loads act with the factor 1. Load combinations and texts of IQ 100 "
            "are not imported."
        )
        self.notes.append(
            "IQ 100 has no weight and no values out of the plane. rho=0 and I_zz = I_T = "
            f"{_OUT_OF_PLANE} * I_yy are placeholders: MyFEM does not check buckling "
            "out of the plane with them."
        )
        return lines

    def _ends(self, node: _Node) -> list[bool]:
        return [
            rigid
            for number, ends in node.rigid.items()
            if number in self.file.beams
            for rigid in ends
        ]

    def _all_hinged(self, node: _Node) -> bool:
        """Return whether nothing holds the rotation of a node."""
        ends = self._ends(node)
        holds = node.supports[2] == _FIXED or node.supports[2] == _DISPLACED
        holds |= node.supports[2] == _SPRING and node.amounts[2] != 0
        return bool(ends) and not any(ends) and not holds

    def _is_hinge(self, node: _Node) -> bool:
        # A single beam at a node that turns freely has no moment there anyway.
        return self._all_hinged(node) and len(self._ends(node)) > 1

    def _beams(self) -> list[str]:
        materials: dict[tuple[float, bool], str] = {}
        sections: dict[tuple[float, ...], str] = {}
        lines, beam_lines = [], []
        shortest = min(self._length(beam) for beam in self.file.beams.values())
        for number, beam in self.file.beams.items():
            values = beam.values
            modulus, inertia, area = (float(values[i]) for i in (6, 44, 55))
            if min(modulus, inertia, area) <= 0:
                raise ValueError(f"Beam {beam.name} needs positive E, I, and A")
            rigid_area = _RIGID * inertia / shortest**2
            if area > rigid_area:
                area = float(f"{rigid_area:.3g}")
                self.notes.append(
                    "Very large areas were reduced, because MyFEM cannot calculate with "
                    "them. The beams stay practically rigid along their axis."
                )
            strain = not self.second_order and any(beam.rest[10:12])
            material = materials.setdefault((modulus, strain), f"M{len(materials) + 1}")
            shear = float(values[8]) if values[2] else 0.0
            if values[2] and shear <= 0:
                raise ValueError(f"Beam {beam.name} needs a positive shear stiffness")
            shear_area = shear / (modulus / (2 * (1 + _NU)))
            section = sections.setdefault(
                (area, inertia, shear_area), f"Q{len(sections) + 1}"
            )
            line = f"beam {beam.name}"
            for key, index in (("start", 10), ("end", 11)):
                node = self.file.nodes[int(values[index]) - 1]
                line += f" {node.name}"
            line += f" material={material} section={section}"
            for key, index in (("start", 10), ("end", 11)):
                node = self.file.nodes[int(values[index]) - 1]
                rigid = node.rigid.get(number)
                if rigid is None:
                    raise ValueError(
                        f"Node {node.name} does not know its beam {beam.name}"
                    )
                if not rigid[0] and not self._all_hinged(node):
                    line += f" release_{key}=Ry"
            beam_lines.append(line + self._bedding(beam))
        for (modulus, strain), name in materials.items():
            line = (
                f"material {name} E={_value(modulus * 1e3)} "
                f"G={_value(modulus * 1e3 / (2 * (1 + _NU)))} nu={_NU} rho=0"
            )
            lines.append(line + (f" alpha={_ALPHA}" if strain else ""))
        for (area, inertia, shear_area), name in sections.items():
            text = _value(inertia)
            other = _value(_OUT_OF_PLANE * inertia)
            line = (
                f"section {name} A={_value(area)} I_yy={text} I_zz={other} I_T={other}"
            )
            lines.append(line + (f" A_Vz={_value(shear_area)}" if shear_area else ""))
        return lines + beam_lines

    def _axis(self, beam: _Beam) -> tuple[float, float]:
        start, end = (self.file.nodes[int(i) - 1] for i in beam.values[10:12])
        return end.x - start.x, end.y - start.y

    def _length(self, beam: _Beam) -> float:
        length = math.hypot(*self._axis(beam))
        if not length:
            raise ValueError(f"Beam {beam.name} has no length")
        return length

    def _bedding(self, beam: _Beam) -> str:
        """Return the bedding across the beam, which MyFEM only has along global axes."""
        across, rotation = beam.rest[2], beam.rest[4]
        if rotation:
            self.notes.append(
                f"Not imported: bedding of beam {beam.name} against rotation."
            )
        if not across:
            return ""
        dx, dy = self._axis(beam)
        limit = 1e-6 * self._length(beam)
        if min(abs(dx), abs(dy)) > limit:
            self.notes.append(f"Not imported: bedding of the sloping beam {beam.name}.")
            return ""
        return f" bedding_{'DX' if abs(dx) <= limit else 'DZ'}={_value(across * 1e3)}"

    def _support(self, node: _Node) -> list[str]:
        restraints, extra = [], []
        # Prescribed displacements are positive to the left, upwards, and clockwise.
        for dof, kind, amount in zip(
            ("DX", "DZ", "RY"), node.supports, node.amounts, strict=True
        ):
            if kind not in (_FREE, _FIXED, _SPRING, _DISPLACED):
                raise ValueError(f"Node {node.name} has the unknown support {kind}")
            held = kind in (_FIXED, _DISPLACED)
            restraints.append(f"{dof}={str(held).lower()}")
            if kind == _SPRING and amount:
                extra.append(f"k_{dof}={_value(amount * 1e3)}")
            elif kind == _DISPLACED and amount:
                extra.append(f"u_{dof}={_value(-amount)}")
        if not extra and not any("true" in item for item in restraints):
            return []
        return [" ".join(["support", node.name, *restraints, *extra])]

    def _node_loads(self, node: _Node) -> None:
        horizontal, down, moment = node.loads
        if moment and self._all_hinged(node):
            self.notes.append(
                f"All beams at node {node.name} are hinged, so its moment acts on the "
                "ends of these beams. Check it."
            )
        self._add_node_load(node, horizontal, down, _LOADS)
        if moment:
            self.loads.append(
                f"load node {node.name} direction=MY value={_value(-moment * 1e3)} "
                f"case={_LOADS}"
            )

    def _add_node_load(
        self, node: _Node, horizontal: float, down: float, case: str
    ) -> None:
        limit = _TOLERANCE * max(abs(horizontal), abs(down))
        for direction, value in (("FX", horizontal), ("FZ", down)):
            if abs(value) > limit:
                self.loads.append(
                    f"load node {node.name} direction={direction} "
                    f"value={_value(value * 1e3)} case={case}"
                )

    def _beam_loads(self, beam: _Beam) -> None:
        start, end = (self.file.nodes[int(i) - 1] for i in beam.values[10:12])
        (dx, dy), length = self._axis(beam), self._length(beam)
        cos, sin = dx / length, dy / length

        def turned(across: float, along: float) -> tuple[float, float]:
            """Return the parts to the right and downwards."""
            return across * sin - along * cos, across * cos + along * sin

        def place(position: float) -> float:
            # Lengths in IQ 100 are only accurate to about 7 digits.
            if position < -1e-4 * length or position > (1 + 1e-4) * length:
                raise ValueError(f"A load lies outside of beam {beam.name}")
            position = min(max(position, 0.0), length)
            return length if length - position < 1e-5 * length else position

        self._line_loads(beam, turned, place)
        for number in beam.points:
            self._point_load(beam, self.file.points[number - 1], turned, place)
        self._strains(beam)
        self._imperfections(beam, start, end, length, turned)

    def _line_loads(
        self,
        beam: _Beam,
        turned: Callable[[float, float], tuple[float, float]],
        place: Callable[[float], float],
    ) -> None:
        groups: dict[tuple[float, float], list[list[float]]] = {}
        for part, numbers, loads in (
            (0, beam.across, self.file.across),
            (1, beam.along, self.file.along),
        ):
            for number in numbers:
                first, last, start, end = loads[number - 1]
                group = groups.setdefault(
                    (place(start), place(end)), [[0.0, 0.0], [0.0, 0.0]]
                )
                group[part][0] += first
                group[part][1] += last
        for (start, end), (across, along) in groups.items():
            if end <= start:
                continue
            # Loads only across the beam stay local, as they were entered.
            if not any(along):
                self._add_line(beam, "Fz", across, start, end, max(map(abs, across)))
                continue
            first = turned(across[0], along[0])
            last = turned(across[1], along[1])
            largest = max(map(abs, (*first, *last)))
            for index, direction in enumerate(("FX", "FZ")):
                values = [first[index], last[index]]
                self._add_line(beam, direction, values, start, end, largest)

    def _add_line(
        self,
        beam: _Beam,
        direction: str,
        values: Iterable[float],
        start: float,
        end: float,
        largest: float,
        case: str = _LOADS,
    ) -> None:
        first, last = values
        if max(abs(first), abs(last)) <= _TOLERANCE * largest:
            return
        self.loads.append(
            f"load distributed {beam.name} direction={direction} "
            f"value_start={_value(first * 1e3)} value_end={_value(last * 1e3)} "
            f"position_start={_value(start)} position_end={_value(end)} case={case}"
        )

    def _point_load(
        self,
        beam: _Beam,
        load: tuple[float, ...],
        turned: Callable[[float, float], tuple[float, float]],
        place: Callable[[float], float],
    ) -> None:
        position, across, along, moment = load[3:7]
        if any(load[7:]):
            self.notes.append(
                "Not imported: relative displacement, relative rotation, or spring "
                f"inside beam {beam.name}."
            )
        right, down = turned(across, along)
        limit = _TOLERANCE * max(abs(right), abs(down))
        for direction, value, least in (
            ("FX", right, limit),
            ("FZ", down, limit),
            ("MY", -moment, 0.0),
        ):
            if abs(value) > least:
                self.loads.append(
                    f"load point {beam.name} direction={direction} "
                    f"value={_value(value * 1e3)} position={_value(place(position))} "
                    f"case={_LOADS}"
                )

    def _strains(self, beam: _Beam) -> None:
        """Add the strain at the axis and the difference between both faces."""
        strain, difference = beam.rest[10:12]
        if not strain and not difference:
            return
        height = float(beam.values[66])
        if self.second_order:
            self.notes.append(
                f"Not imported: temperature of beam {beam.name}. MyFEM only "
                "calculates it with first-order theory."
            )
            return
        options = []
        if strain:
            options.append(f"uniform={_value(strain / _ALPHA)}")
        if difference and height > 0:
            options.append(f"gradient_z={_value(difference / height / _ALPHA)}")
        elif difference:
            self.notes.append(
                f"Not imported: temperature difference of beam {beam.name}, because "
                "its height is missing."
            )
        if options:
            self.loads.append(
                f"load temperature {beam.name} {' '.join(options)} case={_LOADS}"
            )
            self.notes.append(
                "IQ 100 stores strains. The temperatures belong to alpha=1.2E-5; "
                "change both together."
            )

    def _imperfections(
        self,
        beam: _Beam,
        start: _Node,
        end: _Node,
        length: float,
        turned: Callable[[float, float], tuple[float, float]],
    ) -> None:
        """Replace initial rotation and bow by loads that are in equilibrium."""
        axial, (rotation, bow) = beam.rest[8], beam.rest[12:14]
        if not rotation and not bow:
            return
        if not beam.values[1] or not axial:
            self.notes.append(
                f"Not imported: initial rotation or bow of beam {beam.name}. IQ 100 "
                "ignores it too, because N II is 0."
            )
            return
        load = -8 * axial * bow / length**2
        for node, force in (
            (start, axial * rotation - load * length / 2),
            (end, -axial * rotation - load * length / 2),
        ):
            self._add_node_load(node, *turned(force, 0.0), _IMPERFECTIONS)
        self._add_line(beam, "Fz", (load, load), 0.0, length, abs(load), _IMPERFECTIONS)
        self.has_imperfections = True
        self.notes.append(
            "Initial rotations and bows became loads in the case 'imperfections', "
            "calculated with N II of the file. They do not follow later changes."
        )
