# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 04:31 CET: Claude Opus 5.6: Reads plane frames of IQ 100
# 2026-12-25 04:42 CET: Claude Opus 5.6: Imports load combinations, jumps along beams, and all
#   constant sections; moves the reading to iq100_reader

"""Turn plane frames of IQ 100 (.esw) into MyFEM commands.

Everything that MyFEM cannot take over is named in the notes of the import.
"""

import math
from collections.abc import Iterable, Iterator
from itertools import product

from myfem.iq100_reader import (
    BOW,
    OPTIONAL,
    PERMANENT,
    REVERSING,
    ROTATION,
    STRAIN,
    STRAIN_DIFFERENCE,
    Beam,
    CombinedLoad,
    Iq100File,
    LoadKey,
    Node,
    beam_key,
    clean_name,
    line_key,
    node_key,
    point_key,
    read_iq100,
)
from myfem.script import compile_commands

_FREE, _FIXED, _SPRING, _DISPLACED = 0, 1, 2, 3
_NU = 0.3
_ALPHA = 1.2e-5  # IQ 100 stores strains; MyFEM needs a temperature.
_TOLERANCE = 1e-9
# IQ 100 users enter huge areas for rigid beams, which makes the solver singular. Beams
# with this A * L**2 / I are still rigid compared with bending.
_RIGID = 1e8
# Beams of a plane program cannot buckle out of the plane, so they are stiff there.
_OUT_OF_PLANE = 100
_MAX_VARIABLE_LOADS = 4  # Each of them doubles the number of load combinations.
_LOADS, _IMPERFECTIONS = "IQ100", "imperfections"
# Values 5 to 10 of a point load: forces, moment, kink, and jumps across and along
_PARTS = ("Py", "Px", "Me", "phi", "W", "U")


def iq100_commands(data: bytes, source: str) -> tuple[str, list[str]]:
    """Return the commands for an .esw file, and notes on what differs.

    A ``ValueError`` explains why a file cannot be read.
    """
    file = read_iq100(data)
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


def _one_line(text: str) -> str:
    return " ".join(text.split())


def _unique(labels: list[str], numbers: Iterable[int]) -> list[str]:
    """Keep the names of IQ 100; missing and repeated ones become numbers."""
    names: list[str] = []
    for number, label in zip(numbers, labels, strict=True):
        name = label
        if not label or label in names:
            name = str(number)
            while name in names or name in labels:
                name = f"{name}_"
        names.append(name)
    return names


def _set_names(file: Iq100File) -> None:
    nodes = {i: node for i, node in enumerate(file.nodes, 1) if not node.unused}
    for items in (nodes, file.beams):
        labels = [clean_name(item.label) for item in items.values()]
        for item, name in zip(items.values(), _unique(labels, items), strict=True):
            item.name = name


def _constant(polynomial: list[float], length: float) -> bool:
    limit = _TOLERANCE * abs(polynomial[0])
    return all(
        abs(value) * length**power <= limit
        for power, value in enumerate(polynomial[1:], 1)
    )


def _value(value: float) -> str:
    return format(value + 0.0, ".12g")


def _load_keys(file: Iq100File) -> Iterator[LoadKey]:
    """Return the keys of everything in a file that a combination can multiply."""
    for number, node in enumerate(file.nodes, 1):
        if node.unused:
            continue
        for kind, (support, amount) in enumerate(
            zip(node.supports, node.amounts, strict=True), 1
        ):
            if support == _DISPLACED and amount:
                yield node_key(number, kind)
        for kind, value in enumerate(node.loads, 4):
            if value:
                yield node_key(number, kind)
    for number, beam in file.beams.items():
        for load in beam.points:
            for part, value in zip(_PARTS, file.points[load - 1][4:10], strict=True):
                if value:
                    yield point_key(number, load, part)
        for load in beam.across:
            if any(file.across[load - 1][:2]):
                yield line_key(number, load, along=False)
        for load in beam.along:
            if any(file.along[load - 1][:2]):
                yield line_key(number, load, along=True)
        for kind, value in (
            (ROTATION, beam.rotation),
            (BOW, beam.bow),
            (STRAIN, any(beam.strain)),
            (STRAIN_DIFFERENCE, beam.strain_difference),
        ):
            if value:
                yield beam_key(number, kind)


class _Cases:
    """Sort the loads into cases, so that combinations can have their factors.

    Loads with the same factors in all combinations share a case.
    """

    def __init__(self, file: Iq100File) -> None:
        self.notes: list[str] = []
        self._combinations: dict[str, dict[LoadKey, float]] = {}
        self._labels: dict[LoadKey, str] = {}
        self._names: dict[tuple[tuple[float, ...], bool], str] = {}
        keys = list(_load_keys(file))
        combinations = file.combinations
        if combinations is None or any(
            key not in combination.loads for combination in combinations for key in keys
        ):
            self.notes.append(
                "NOT IMPORTED: THE LOAD COMBINATIONS could not be read. All loads act "
                "with the factor 1."
            )
            combinations = []
        if not combinations:
            self._combinations = {_LOADS: dict.fromkeys(keys, 1.0)}
            return
        labels = [clean_name(item.name) for item in combinations]
        names = _unique(labels, range(1, len(labels) + 1))
        for name, combination in zip(names, combinations, strict=True):
            loads = {key: combination.loads[key] for key in keys}
            self._add(name, loads)
        for key in keys:
            self._labels[key] = clean_name(combinations[0].loads[key].label)

    def _add(self, name: str, loads: dict[LoadKey, CombinedLoad]) -> None:
        """Add a combination, or one for each way in which its loads can act."""
        factors = {key: load.factor for key, load in loads.items()}
        variable = [
            key for key, load in loads.items() if load.kind != PERMANENT and load.factor
        ]
        if not variable:
            self._combinations[name] = factors
            return
        if len(variable) > _MAX_VARIABLE_LOADS:
            self._combinations[name] = factors
            self.notes.append(
                f"NOT IMPORTED: THE EXTREME VALUES of combination {name}. It has "
                f"{len(variable)} loads of the types '{REVERSING}' and '{OPTIONAL}'; "
                "MyFEM lets all of them act with their positive factor."
            )
            return
        choices = [
            (1.0, 0.0 if loads[key].kind == OPTIONAL else -1.0) for key in variable
        ]
        for number, signs in enumerate(product(*choices), 1):
            chosen = {
                key: sign * factors[key]
                for key, sign in zip(variable, signs, strict=True)
            }
            self._combinations[f"{name}.{number}"] = {**factors, **chosen}
        self.notes.append(
            f"Combination {name} has loads of the types '{REVERSING}' or '{OPTIONAL}'. "
            "MyFEM has one combination for each way in which they can act; the "
            "envelope shows the extreme values."
        )

    def factors(self, key: LoadKey) -> tuple[float, ...]:
        """Return the factors of a load in all combinations."""
        return tuple(factors[key] for factors in self._combinations.values())

    def case(self, key: LoadKey, imperfection: bool = False) -> str:
        """Return the name of the case for a load."""
        factors = self.factors(key)
        name = self._names.get((factors, imperfection))
        if name is None:
            if imperfection:
                name = _IMPERFECTIONS
            elif len(self._combinations) == 1 and factors == (1.0,):
                name = _LOADS
            else:
                name = self._labels.get(key, "").strip("-") or "L1"
            base, number = name.rstrip("0123456789") or "L", 2
            while name in self._names.values():
                name, number = f"{base}{number}", number + 1
            self._names[factors, imperfection] = name
        return name

    def commands(self) -> list[str]:
        """Return the combinations with all cases that were used."""
        if not self._names:
            self._names[(1.0,) * len(self._combinations), False] = _LOADS
        lines = []
        for index, name in enumerate(self._combinations):
            factors = " ".join(
                f"{case}={_value(key[0][index])}" for key, case in self._names.items()
            )
            lines.append(f"combination {name} {factors}")
        return lines


class _Writer:
    """Turn a file into commands, in N and m, with z = -y."""

    def __init__(self, file: Iq100File) -> None:
        self.file = file
        self.cases = _Cases(file)
        self.notes: list[str] = list(self.cases.notes)
        self.second_order = any(beam.second_order for beam in file.beams.values())
        self.loads: list[str] = []
        self.areas: dict[int, float] = {}

    def commands(self) -> list[str]:
        nodes = {i: node for i, node in enumerate(self.file.nodes, 1) if node.name}
        properties, beams = self._beams()
        lines = ["model 2D xz x=right z=down", *properties]
        lines += [
            f"node {node.name} x={_value(node.x)} z={_value(-node.y)}"
            + (" hinge=true" if self._is_hinge(node) else "")
            for node in nodes.values()
        ]
        lines += beams
        lines += [
            line
            for number, node in nodes.items()
            for line in self._support(number, node)
        ]
        for number, node in nodes.items():
            self._node_loads(number, node)
        for number, beam in self.file.beams.items():
            self._beam_loads(number, beam)
        lines += [*self.loads, *self.cases.commands()]
        if self.second_order:
            lines.append("analysis order=2")
            self.notes.append(
                "Second-order theory: MyFEM uses it for all beams, with its own axial "
                "forces instead of N II of the file."
            )
        if any(beam.vibrates for beam in self.file.beams.values()):
            self.notes.append("Not imported: harmonic vibration.")
        self.notes.append(
            "IQ 100 has no weight and no values out of the plane. rho=0 and I_zz = I_T = "
            f"{_OUT_OF_PLANE} * I_yy are placeholders: MyFEM does not check buckling "
            "out of the plane with them."
        )
        return lines

    def _ends(self, node: Node) -> list[bool]:
        return [
            rigid
            for number, ends in node.rigid.items()
            if number in self.file.beams
            for rigid in ends
        ]

    def _all_hinged(self, node: Node) -> bool:
        """Return whether nothing holds the rotation of a node."""
        ends = self._ends(node)
        holds = node.supports[2] in (_FIXED, _DISPLACED)
        holds |= node.supports[2] == _SPRING and node.amounts[2] != 0
        return bool(ends) and not any(ends) and not holds

    def _is_hinge(self, node: Node) -> bool:
        # A single beam at a node that turns freely has no moment there anyway.
        return self._all_hinged(node) and len(self._ends(node)) > 1

    def _nodes(self, beam: Beam) -> tuple[Node, Node]:
        start, end = beam.ends
        return self.file.nodes[start - 1], self.file.nodes[end - 1]

    def _axis(self, beam: Beam) -> tuple[float, float]:
        start, end = self._nodes(beam)
        return end.x - start.x, end.y - start.y

    def _length(self, beam: Beam) -> float:
        length = math.hypot(*self._axis(beam))
        if not length:
            raise ValueError(f"Beam {beam.name} has no length")
        return length

    def _section(self, number: int, beam: Beam, shortest: float) -> tuple[float, ...]:
        """Return area, second moment of area, and shear area of a beam."""
        length = self._length(beam)
        if not _constant(beam.inertia, length) or not _constant(beam.area, length):
            raise ValueError(
                f"Beam {beam.name} has a varying cross section. MyFEM can only import "
                "beams with constant A and I"
            )
        inertia, area = beam.inertia[0], beam.area[0]
        if min(beam.modulus, inertia, area) <= 0:
            raise ValueError(f"Beam {beam.name} needs positive E, I, and A")
        rigid_area = _RIGID * inertia / shortest**2
        if area > rigid_area:
            area = float(f"{rigid_area:.3g}")
            self.notes.append(
                "Very large areas were reduced, because MyFEM cannot calculate with "
                "them. The beams stay practically rigid along their axis."
            )
        self.areas[number] = area
        shear = beam.shear_stiffness if beam.shear else 0.0
        if beam.shear and shear <= 0:
            raise ValueError(f"Beam {beam.name} needs a positive shear stiffness")
        return area, inertia, shear / (beam.modulus / (2 * (1 + _NU)))

    def _beams(self) -> tuple[list[str], list[str]]:
        """Return the commands for materials and sections, and those for beams."""
        materials: dict[tuple[float, bool], str] = {}
        sections: dict[tuple[float, ...], str] = {}
        lines, beam_lines = [], []
        shortest = min(self._length(beam) for beam in self.file.beams.values())
        for number, beam in self.file.beams.items():
            strain = any(beam.strain) or beam.strain_difference != 0
            material = materials.setdefault(
                (beam.modulus, strain and not self.second_order),
                f"M{len(materials) + 1}",
            )
            section = sections.setdefault(
                self._section(number, beam, shortest), f"Q{len(sections) + 1}"
            )
            start, end = nodes = self._nodes(beam)
            line = f"beam {beam.name} {start.name} {end.name}"
            line += f" material={material} section={section}"
            for key, node in zip(("start", "end"), nodes, strict=True):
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
        return lines, beam_lines

    def _bedding(self, beam: Beam) -> str:
        """Return the bedding across the beam, which MyFEM only has along global axes."""
        if any(beam.rotational_bedding):
            self.notes.append(
                f"Not imported: bedding of beam {beam.name} against rotation."
            )
        if not any(beam.bedding):
            return ""
        dx, dy = self._axis(beam)
        length = self._length(beam)
        limit = 1e-6 * length
        if min(abs(dx), abs(dy)) > limit or not _constant(beam.bedding, length):
            self.notes.append(
                f"Not imported: bedding of beam {beam.name}, because it is sloping or "
                "its bedding varies."
            )
            return ""
        direction = "DX" if abs(dx) <= limit else "DZ"
        return f" bedding_{direction}={_value(beam.bedding[0] * 1e3)}"

    def _support(self, number: int, node: Node) -> list[str]:
        restraints, extra = [], []
        # Prescribed displacements are positive to the left, upwards, and clockwise.
        for place, dof in enumerate(("DX", "DZ", "RY")):
            kind, amount = node.supports[place], node.amounts[place]
            if kind not in (_FREE, _FIXED, _SPRING, _DISPLACED):
                raise ValueError(f"Node {node.name} has the unknown support {kind}")
            held = kind in (_FIXED, _DISPLACED)
            restraints.append(f"{dof}={str(held).lower()}")
            if kind == _SPRING and amount:
                extra.append(f"k_{dof}={_value(amount * 1e3)}")
            elif kind == _DISPLACED and amount:
                extra.append(f"u_{dof}={_value(-amount)}")
                if set(self.cases.factors(node_key(number, place + 1))) != {1.0}:
                    self.notes.append(
                        "NOT IMPORTED: THE FACTORS OF PRESCRIBED DISPLACEMENTS. In "
                        "MyFEM they act fully in every combination, here at node "
                        f"{node.name}."
                    )
        if not extra and not any("true" in item for item in restraints):
            return []
        return [" ".join(["support", node.name, *restraints, *extra])]

    def _node_loads(self, number: int, node: Node) -> None:
        horizontal, down, moment = node.loads
        if moment and self._all_hinged(node):
            self.notes.append(
                f"All beams at node {node.name} are hinged, so its moment acts on the "
                "ends of these beams. Check it."
            )
        for kind, direction, value in (
            (4, "FX", horizontal),
            (5, "FZ", down),
            (6, "MY", -moment),
        ):
            if value:
                case = self.cases.case(node_key(number, kind))
                self._add_node_load(node, direction, value, case)

    def _add_node_load(
        self, node: Node, direction: str, value: float, case: str
    ) -> None:
        self.loads.append(
            f"load node {node.name} direction={direction} "
            f"value={_value(value * 1e3)} case={case}"
        )

    def _turned(self, beam: Beam, across: float, along: float) -> tuple[float, float]:
        """Return the parts of a force to the right and downwards."""
        (dx, dy), length = self._axis(beam), self._length(beam)
        cos, sin = dx / length, dy / length
        right = across * sin - along * cos
        down = across * cos + along * sin
        limit = _TOLERANCE * max(abs(right), abs(down))
        return tuple(0.0 if abs(part) <= limit else part for part in (right, down))

    def _place(self, beam: Beam, position: float) -> float:
        length = self._length(beam)
        # Lengths in IQ 100 are only accurate to about 7 digits.
        if not -1e-4 * length <= position <= (1 + 1e-4) * length:
            raise ValueError(f"A load lies outside of beam {beam.name}")
        position = min(max(position, 0.0), length)
        return length if length - position < 1e-5 * length else position

    def _beam_loads(self, number: int, beam: Beam) -> None:
        self._line_loads(number, beam)
        for load in beam.points:
            self._point_load(number, beam, load)
        self._strains(number, beam)
        self._imperfections(number, beam)

    def _line_loads(self, number: int, beam: Beam) -> None:
        """Add up the loads with the same place and case, across and along the beam."""
        groups: dict[tuple[float, float, str], list[list[float]]] = {}
        for part, numbers, loads in (
            (0, beam.across, self.file.across),
            (1, beam.along, self.file.along),
        ):
            for load in numbers:
                first, last, start, end = loads[load - 1]
                if not first and not last:
                    continue
                case = self.cases.case(line_key(number, load, along=part == 1))
                place = (self._place(beam, start), self._place(beam, end), case)
                group = groups.setdefault(place, [[0.0, 0.0], [0.0, 0.0]])
                group[part][0] += first
                group[part][1] += last
        for (start, end, case), (across, along) in groups.items():
            if end <= start:
                continue
            # Loads only across the beam stay local, as they were entered.
            if not any(along):
                self._add_line(beam, "Fz", across, (start, end), case)
                continue
            first = self._turned(beam, across[0], along[0])
            last = self._turned(beam, across[1], along[1])
            for index, direction in enumerate(("FX", "FZ")):
                values = [first[index], last[index]]
                if any(values):
                    self._add_line(beam, direction, values, (start, end), case)

    def _add_line(
        self,
        beam: Beam,
        direction: str,
        values: Iterable[float],
        places: tuple[float, float],
        case: str,
    ) -> None:
        first, last = values
        self.loads.append(
            f"load distributed {beam.name} direction={direction} "
            f"value_start={_value(first * 1e3)} value_end={_value(last * 1e3)} "
            f"position_start={_value(places[0])} position_end={_value(places[1])} "
            f"case={case}"
        )

    def _point_load(self, number: int, beam: Beam, load: int) -> None:
        record = self.file.points[load - 1]
        position = _value(self._place(beam, record[3]))
        parts = dict(zip(_PARTS, record[4:10], strict=True))
        if parts["phi"] or parts["W"] or any(record[10:]):
            self.notes.append(
                "Not imported: jump across the beam, kink, or spring inside beam "
                f"{beam.name}."
            )
        forces: dict[str, list[float]] = {}
        for index, part in enumerate(("Py", "Px")):
            if parts[part]:
                case = self.cases.case(point_key(number, load, part))
                forces.setdefault(case, [0.0, 0.0])[index] = parts[part]
        values = [
            (direction, value, case)
            for case, force in forces.items()
            for direction, value in zip(
                ("FX", "FZ"), self._turned(beam, *force), strict=True
            )
        ]
        if parts["Me"]:
            case = self.cases.case(point_key(number, load, "Me"))
            values.append(("MY", -parts["Me"], case))
        for direction, value, case in values:
            if value:
                self.loads.append(
                    f"load point {beam.name} direction={direction} "
                    f"value={_value(value * 1e3)} position={position} case={case}"
                )
        if parts["U"]:
            self._jump(number, beam, parts["U"], point_key(number, load, "U"))

    def _jump(self, number: int, beam: Beam, jump: float, key: LoadKey) -> None:
        """Replace a jump along the beam by a beam that is too long or too short."""
        if self.second_order:
            self.notes.append(
                f"Not imported: jump along beam {beam.name}. MyFEM only calculates it "
                "with first-order theory."
            )
            return
        force = -beam.modulus * 1e3 * self.areas[number] * jump / self._length(beam)
        self.loads.append(
            f"load prestress {beam.name} value={_value(force)} "
            f"case={self.cases.case(key)}"
        )
        self.notes.append(
            "Jumps along a beam became 'load prestress', which gives the same forces. "
            "Only displacements inside of this beam differ."
        )

    def _strains(self, number: int, beam: Beam) -> None:
        """Add the strain at the axis and the difference between both faces."""
        difference = beam.strain_difference
        if not any(beam.strain) and not difference:
            return
        if self.second_order:
            self.notes.append(
                f"Not imported: temperature of beam {beam.name}. MyFEM only "
                "calculates it with first-order theory."
            )
            return
        length = self._length(beam)
        if not _constant(beam.strain, length):
            raise ValueError(f"The strain of beam {beam.name} varies along the beam")
        if difference and beam.inertia_by_height[0] <= 0:
            raise ValueError(
                f"Beam {beam.name} has a strain difference, but the value I/h is missing"
            )
        for kind, option, value in (
            (STRAIN, "uniform", beam.strain[0]),
            (
                STRAIN_DIFFERENCE,
                "gradient_z",
                difference and difference * beam.inertia_by_height[0] / beam.inertia[0],
            ),
        ):
            if value:
                self.loads.append(
                    f"load temperature {beam.name} {option}={_value(value / _ALPHA)} "
                    f"case={self.cases.case(beam_key(number, kind))}"
                )
        self.notes.append(
            "IQ 100 stores strains. The temperatures belong to alpha=1.2E-5; "
            "change both together."
        )

    def _imperfections(self, number: int, beam: Beam) -> None:
        """Replace initial rotation and bow by loads that are in equilibrium."""
        if not beam.rotation and not beam.bow:
            return
        length = self._length(beam)
        # The mean value, because the force can vary along the beam.
        axial = sum(
            value * length**power / (power + 1)
            for power, value in enumerate(beam.axial)
        )
        if not beam.second_order or not axial:
            self.notes.append(
                f"Not imported: initial rotation or bow of beam {beam.name}. IQ 100 "
                "ignores it too, because N II is 0."
            )
            return
        start, end = self._nodes(beam)
        if beam.rotation:
            case = self.cases.case(beam_key(number, ROTATION), imperfection=True)
            self._across(beam, start, axial * beam.rotation, case)
            self._across(beam, end, -axial * beam.rotation, case)
        if beam.bow:
            case = self.cases.case(beam_key(number, BOW), imperfection=True)
            load = -8 * axial * beam.bow / length**2
            self._across(beam, start, -load * length / 2, case)
            self._across(beam, end, -load * length / 2, case)
            self._add_line(beam, "Fz", (load, load), (0.0, length), case)
        self.notes.append(
            "Initial rotations and bows became loads in the case 'imperfections', "
            "calculated with N II of the beams in the file. They do not follow later "
            "changes."
        )

    def _across(self, beam: Beam, node: Node, force: float, case: str) -> None:
        """Add a force across a beam to a node."""
        for direction, value in zip(
            ("FX", "FZ"), self._turned(beam, force, 0.0), strict=True
        ):
            if value:
                self._add_node_load(node, direction, value, case)
