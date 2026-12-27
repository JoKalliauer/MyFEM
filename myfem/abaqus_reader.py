# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-27

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-27 14:50 CET: Claude Opus 5.6: Reads the keywords of Abaqus input files
# 2026-12-27 15:22 CET: Claude Opus 5.6: Reads included files, and skips steps that write matrices

"""Read an input file (.inp) of Abaqus with beams and trusses into plain records.

Names are kept in upper case, because Abaqus ignores the case. Names inside an
instance start with the name of the instance and a dot, as Abaqus writes them.
"""

import math
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

from myfem.transform import Vector

# These keywords do not change the structure or its loads.
_IGNORED = frozenset(
    (
        *("HEADING", "PREPRINT", "PRINT", "RESTART", "FILE FORMAT", "MONITOR"),
        *("OUTPUT", "NODE OUTPUT", "ELEMENT OUTPUT", "ENERGY OUTPUT", "NODE PRINT"),
        *("EL PRINT", "NODE FILE", "EL FILE", "ENERGY PRINT", "ENERGY FILE"),
        *("SECTION POINTS", "CONTROLS", "SURFACE", "PHYSICAL CONSTANTS"),
        *("END PART", "END ASSEMBLY", "AMPLITUDE", "NODAL THICKNESS"),
        "MATRIX OUTPUT",
    )
)
# Type of element: number of its nodes, whether it is plane, a truss, and soft in shear
ELEMENTS: dict[str, tuple[int, bool, bool, bool]] = {
    "B21": (2, True, False, True),
    "B22": (3, True, False, True),
    "B23": (2, True, False, False),
    "B31": (2, False, False, True),
    "B32": (3, False, False, True),
    "B33": (2, False, False, False),
    "T2D2": (2, True, True, False),
    "T3D2": (2, False, True, False),
}
SPRINGS = {"SPRING1": 1, "SPRING2": 2, "SPRINGA": 2}
_NAMED = {
    "ENCASTRE": (1, 2, 3, 4, 5, 6),
    "PINNED": (1, 2, 3),
    "XSYMM": (1, 5, 6),
    "YSYMM": (2, 4, 6),
    "ZSYMM": (3, 4, 5),
    "XASYMM": (2, 3, 4),
    "YASYMM": (1, 3, 5),
    "ZASYMM": (1, 2, 6),
}
_IDENTITY = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
type Parameters = dict[str, str]
type Rows = list[list[str]]


@dataclass
class Block:
    """One keyword with its parameters and data lines."""

    keyword: str
    parameters: Parameters
    rows: Rows
    line: str  # its number, and the name of an included file


@dataclass
class Element:
    """One beam, truss, or spring element."""

    kind: str
    nodes: list[str]


@dataclass
class Section:
    """The section of some elements, with the numbers of its data lines."""

    parameters: Parameters
    rows: Rows
    kind: str
    turn: tuple[Vector, Vector, Vector]
    shear: Rows | None = None


@dataclass
class Step:
    """The state at the end of a static step, by the labels of the file."""

    name: str
    large: bool
    forces: dict[tuple[str, int], float]
    spread: dict[tuple[str, str], tuple[float, ...]]
    fixed: dict[tuple[str, int], float]


@dataclass
class AbaqusFile:
    """The content of an input file."""

    nodes: dict[str, Vector] = field(default_factory=dict)
    elements: dict[str, Element] = field(default_factory=dict)
    node_sets: dict[str, list[str]] = field(default_factory=dict)
    element_sets: dict[str, list[str]] = field(default_factory=dict)
    sections: dict[str, Section] = field(default_factory=dict)
    materials: dict[str, dict[str, float]] = field(default_factory=dict)
    springs: dict[str, tuple[int, float, str]] = field(default_factory=dict)
    releases: list[tuple[str, int, str]] = field(default_factory=list)
    normals: list[tuple[str, str, Vector]] = field(default_factory=list)
    transforms: dict[str, tuple[Vector, Vector, Vector]] = field(default_factory=dict)
    orientations: dict[str, tuple[Vector, Vector, Vector]] = field(default_factory=dict)
    ties: list[tuple[str, str, str]] = field(default_factory=list)
    foundations: list[tuple[str, str, float]] = field(default_factory=list)
    fixed: dict[tuple[str, int], float] = field(default_factory=dict)
    steps: list[Step] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    names: dict[str, str] = field(default_factory=dict)  # as written in the file


def number(text: str) -> float:
    """Return a number of Abaqus, which may have the exponent D."""
    value = float(text.upper().replace("D", "E")) if text else 0.0
    if not math.isfinite(value):
        raise ValueError(f"{text!r} is no finite number")
    return value


def unit(vector: Vector) -> Vector:
    """Return a vector of length 1."""
    length = math.hypot(*vector)
    if length < 1e-12:
        raise ValueError("A direction has no length")
    return tuple(value / length for value in vector)


def cross(a: Vector, b: Vector) -> Vector:
    """Return the cross product."""
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _lines(
    text: str, folder: Path | None, source: str = "", depth: int = 0
) -> Iterator[tuple[str, str]]:
    """Yield the place and text of each line, also of included files."""
    for index, raw in enumerate(text.splitlines(), 1):
        line, place = raw.strip(), f"{index}{source}"
        found = re.fullmatch(r"\*include\s*,\s*input\s*=\s*(.+)", line, re.IGNORECASE)
        if not found or folder is None:
            yield place, line
            continue
        name = found[1].strip().strip('"').replace("\\", "/")
        if depth == 5:
            raise ValueError(f"Line {place}, *INCLUDE: too many files in each other")
        try:
            inner = (folder / name).read_text(encoding="utf-8", errors="replace")
        except OSError as error:
            raise ValueError(
                f"Line {place}, *INCLUDE: the file {name} cannot be read. It must be in "
                "the folder of the input file"
            ) from error
        yield from _lines(inner, folder, f" of {name}", depth + 1)


def blocks(text: str, folder: Path | None = None) -> Iterator[Block]:
    """Divide the file into keywords with their data lines."""
    current: Block | None = None
    header, first = "", ""
    for index, line in _lines(text, folder):
        if not line or line.startswith("**"):
            continue
        if line.startswith("*") or header.endswith(","):
            if not header.endswith(","):
                header, first = "", index
            header += line
            if header.endswith(","):
                continue
            if current:
                yield current
            current = _block(header, first)
            header = ""
        elif current is None:
            raise ValueError("This is no input file of Abaqus: it has no keyword *")
        else:
            current.rows.append(
                [part.strip().strip('"') for part in line.rstrip(",").split(",")]
            )
    if current is None:
        raise ValueError("This is no input file of Abaqus: it has no keyword *")
    yield current


def _block(header: str, line: str) -> Block:
    keyword, *options = header[1:].split(",")
    parameters = {}
    for option in options:
        name, _, value = option.partition("=")
        parameters[" ".join(name.upper().split())] = value.strip().strip('"')
    return Block(" ".join(keyword.upper().split()), parameters, [], line)


def read_abaqus(text: str, folder: Path | None = None) -> AbaqusFile:
    """Return the content of an input file, with included files from its folder.

    A ``ValueError`` names the line and what MyFEM cannot represent.
    """
    reader = _Reader()
    for block in blocks(text, folder):
        try:
            reader.take(block)
        except IndexError as error:
            raise ValueError(
                f"Line {block.line}, *{block.keyword}: a value is missing"
            ) from error
        except KeyError as error:
            raise ValueError(
                f"Line {block.line}, *{block.keyword}: {error.args[0]} is missing"
            ) from error
        except ValueError as error:
            raise ValueError(f"Line {block.line}, *{block.keyword}: {error}") from error
    if reader.step or reader.part is not None or reader.placed:
        raise ValueError("The file ends within a step, a part, or an instance")
    return reader.file


class _Reader:
    """Take over one keyword after the other."""

    def __init__(self) -> None:
        self.file = AbaqusFile()
        self.parts: dict[str, list[Block]] = {}
        self.part: list[Block] | None = None
        self.instance: list[Block] | None = None
        self.placed: Block | None = None
        self.prefix = ""
        self.shift: Vector = (0.0, 0.0, 0.0)
        self.turn = _IDENTITY
        self.material: dict[str, float] = {}
        self.last_section: Section | None = None
        self.step: Step | None = None
        self.general: Step | None = None
        self.changed: set[tuple] = set()

    def take(self, block: Block) -> None:
        """Take over a keyword, or keep it until its part is used."""
        keyword = block.keyword
        if keyword == "PART":
            self.part = self.parts.setdefault(block.parameters["NAME"].upper(), [])
        elif keyword == "END PART":
            self.part = None
        elif self.part is not None:
            self.part.append(block)
        elif keyword == "INSTANCE":
            self.placed, self.instance = block, []
        elif keyword == "END INSTANCE":
            self._place()
        elif self.instance is not None:
            self.instance.append(block)
        elif keyword == "ASSEMBLY":
            pass
        else:
            self._apply(block)

    def _apply(self, block: Block) -> None:
        if block.keyword in _IGNORED:
            return
        method = getattr(self, "_read_" + block.keyword.lower().replace(" ", "_"), None)
        if method is None:
            raise ValueError(
                "MyFEM cannot import this keyword. Only beams, trusses, springs, "
                "supports, and static loads are possible"
            )
        method(block)

    def _place(self) -> None:
        """Read the blocks of a part at the place of its instance."""
        if self.placed is None:
            raise ValueError("there is no *INSTANCE before it")
        name = self.placed.parameters["NAME"].upper()
        part = self.placed.parameters["PART"].upper()
        if part not in self.parts:
            raise ValueError(f"Part {part} is missing")
        rows = [[number(value) for value in row] for row in self.placed.rows]
        if rows:
            self.shift = tuple((*rows[0], 0.0, 0.0)[:3])
        if len(rows) > 1:
            self._turn(rows[1])
        self.prefix = f"{name}."
        self.file.names[name] = self.placed.parameters["NAME"]
        for block in [*self.parts[part], *self.instance]:
            try:
                self._apply(block)
            except ValueError as error:
                raise ValueError(
                    f"Part {part}, line {block.line}, *{block.keyword}: {error}"
                ) from error
        self.prefix, self.shift, self.turn = "", (0.0, 0.0, 0.0), _IDENTITY
        self.instance = self.placed = None

    def _turn(self, row: list[float]) -> None:
        """Set the rotation of an instance about the line between two points."""
        first, second, angle = tuple(row[:3]), tuple(row[3:6]), math.radians(row[6])
        axis = unit(tuple(b - a for a, b in zip(first, second, strict=True)))
        cosine, sine = math.cos(angle), math.sin(angle)
        columns = []
        for base in _IDENTITY:
            along = sum(a * b for a, b in zip(axis, base, strict=True))
            side = cross(axis, base)
            columns.append(
                tuple(
                    cosine * b + sine * s + (1 - cosine) * along * a
                    for b, s, a in zip(base, side, axis, strict=True)
                )
            )
        self.turn = tuple(zip(*columns, strict=True))
        # The rotation follows the translation.
        moved = tuple(a - b for a, b in zip(self.shift, first, strict=True))
        self.shift = tuple(
            a + b for a, b in zip(self._turned(moved), first, strict=True)
        )

    def _turned(self, vector: Vector) -> Vector:
        return tuple(
            sum(a * b for a, b in zip(row, vector, strict=True)) for row in self.turn
        )

    # Nodes and elements

    def _label(self, text: str) -> str:
        return self.prefix + text.upper()

    def _add_to_set(
        self, sets: dict[str, list[str]], name: str | None, members: list[str]
    ) -> None:
        if name:
            label = self._label(name)
            self.file.names.setdefault(label, name)
            known = sets.setdefault(label, [])
            present = set(known)
            known += [item for item in members if item not in present]

    def _read_node(self, block: Block) -> None:
        if block.parameters.get("SYSTEM", "R").upper() != "R":
            raise ValueError("only rectangular coordinates are possible")
        added = []
        for row in block.rows:
            if any(number(value) for value in row[4:]):
                raise ValueError("normals at nodes cannot be imported")
            place = tuple(number(value) for value in (*row[1:4], "", "", "")[:3])
            label = self._label(str(int(row[0])))
            self.file.nodes[label] = tuple(
                a + b for a, b in zip(self._turned(place), self.shift, strict=True)
            )
            added.append(label)
        self._add_to_set(self.file.node_sets, block.parameters.get("NSET"), added)

    def _read_ngen(self, block: Block) -> None:
        if "LINE" in block.parameters:
            raise ValueError("only nodes on straight lines can be generated")
        added = []
        for row in block.rows:
            first, last = int(row[0]), int(row[1])
            step = int(row[2]) if len(row) > 2 and row[2] else 1
            start, end = (
                self.file.nodes[self._label(str(item))] for item in (first, last)
            )
            for item in range(first, last + 1, step):
                share = (item - first) / (last - first)
                label = self._label(str(item))
                self.file.nodes.setdefault(
                    label,
                    tuple(a + share * (b - a) for a, b in zip(start, end, strict=True)),
                )
                added.append(label)
        self._add_to_set(self.file.node_sets, block.parameters.get("NSET"), added)

    def _read_element(self, block: Block) -> None:
        kind = block.parameters.get("TYPE", "").upper()
        base = kind.removesuffix("H")  # hybrid elements for stiff beams
        if base in ELEMENTS:
            kind, size = base, ELEMENTS[base][0]
        elif kind in SPRINGS:
            size = SPRINGS[kind]
        else:
            raise ValueError(
                f"elements of the type {kind or '?'} cannot be imported. Possible are "
                + ", ".join([*ELEMENTS, *SPRINGS])
            )
        added = []
        for row in block.rows:
            label = self._label(str(int(row[0])))
            nodes = [self._label(str(int(value))) for value in row[1:] if value]
            if len(nodes) != size:
                raise ValueError(
                    f"element {row[0]} has {len(nodes)} nodes instead of {size}; "
                    "additional nodes for the direction cannot be imported"
                )
            self.file.elements[label] = Element(kind, nodes)
            added.append(label)
        self._add_to_set(self.file.element_sets, block.parameters.get("ELSET"), added)

    def _read_elgen(self, block: Block) -> None:
        added = []
        for row in block.rows:
            values = [int(value) if value else 0 for value in row]
            master = self.file.elements[self._label(str(values[0]))]
            items = [(values[0], 0)]
            for start in range(1, len(values), 3):
                count, nodes, elements = (*values[start : start + 3], 1, 1)[:3]
                items = [
                    (label + step * (elements or 1), shift + step * (nodes or 1))
                    for step in range(max(count, 1))
                    for label, shift in items
                ]
            for label, shift in items:
                name = self._label(str(label))
                self.file.elements[name] = Element(
                    master.kind,
                    [
                        self._label(str(int(node.rpartition(".")[2]) + shift))
                        for node in master.nodes
                    ],
                )
                added.append(name)
        self._add_to_set(self.file.element_sets, block.parameters.get("ELSET"), added)

    def _set_members(self, block: Block, known: dict, sets: dict) -> list[str]:
        prefix = self.prefix
        if block.parameters.get("INSTANCE"):
            prefix = f"{block.parameters['INSTANCE'].upper()}."
        members = []
        for row in block.rows:
            if "GENERATE" in block.parameters:
                step = int(row[2]) if len(row) > 2 and row[2] else 1
                labels = map(str, range(int(row[0]), int(row[1]) + 1, step))
                # Abaqus also accepts numbers that are not used.
                members += [prefix + x for x in labels if prefix + x in known]
                continue
            for item in filter(None, row):
                members += self.members(prefix + item.upper(), known, sets)
        return members

    @staticmethod
    def members(label: str, known: dict, sets: dict) -> list[str]:
        """Return the members of a set, or the one that the number means."""
        if label in known:
            return [label]
        if label not in sets:
            raise ValueError(f"{label} is not defined")
        return sets[label]

    def _read_nset(self, block: Block) -> None:
        file = self.file
        if "ELSET" in block.parameters:
            chosen = self.members(
                self._label(block.parameters["ELSET"]), file.elements, file.element_sets
            )
            members = [node for item in chosen for node in file.elements[item].nodes]
        else:
            members = self._set_members(block, file.nodes, file.node_sets)
        self._add_to_set(file.node_sets, block.parameters["NSET"], members)

    def _read_elset(self, block: Block) -> None:
        file = self.file
        members = self._set_members(block, file.elements, file.element_sets)
        self._add_to_set(file.element_sets, block.parameters["ELSET"], members)

    def _elements_of(self, text: str) -> list[str]:
        return self.members(
            self._label(text), self.file.elements, self.file.element_sets
        )

    def _nodes_of(self, text: str) -> list[str]:
        return self.members(self._label(text), self.file.nodes, self.file.node_sets)

    # Sections and materials

    def _add_section(self, block: Block) -> None:
        section = Section(
            block.parameters,
            block.rows,
            block.keyword,
            tuple(self._turned(axis) for axis in _IDENTITY),
        )
        self.last_section = section
        for element in self._elements_of(block.parameters["ELSET"]):
            self.file.sections[element] = section

    _read_beam_section = _add_section
    _read_beam_general_section = _add_section
    _read_solid_section = _add_section

    def _read_transverse_shear_stiffness(self, block: Block) -> None:
        if self.last_section is None:
            raise ValueError("there is no section before it")
        self.last_section.shear = block.rows

    _read_transverse_shear = _read_transverse_shear_stiffness

    def _read_material(self, block: Block) -> None:
        name = block.parameters["NAME"]
        self.file.names.setdefault(name.upper(), name)
        self.material = self.file.materials.setdefault(name.upper(), {})

    def _read_elastic(self, block: Block) -> None:
        if block.parameters.get("TYPE", "ISOTROPIC").upper()[:3] != "ISO":
            raise ValueError("only isotropic materials can be imported")
        if len(block.rows) != 1:
            raise ValueError("values that depend on temperature cannot be imported")
        self.material["E"] = number(block.rows[0][0])
        self.material["nu"] = number((*block.rows[0], "")[1])

    def _read_density(self, block: Block) -> None:
        self.material["density"] = number(block.rows[0][0])

    def _read_expansion(self, block: Block) -> None:
        if block.parameters.get("TYPE", "ISO").upper()[:3] != "ISO":
            raise ValueError("only isotropic materials can be imported")
        if len(block.rows) != 1:
            raise ValueError("values that depend on temperature cannot be imported")
        self.material["alpha"] = number(block.rows[0][0])

    # Connections

    def _read_spring(self, block: Block) -> None:
        if "NONLINEAR" in block.parameters:
            raise ValueError("only linear springs can be imported")
        elements = self._elements_of(block.parameters["ELSET"])
        rows = [row for row in block.rows if any(row)]
        if self.file.elements[elements[0]].kind == "SPRINGA":
            directions = [0]
        else:
            directions = [int(value) for value in rows.pop(0) if value]
        if len(rows) != 1 or len(rows[0]) > 1:
            raise ValueError("a spring needs one constant stiffness")
        if len(set(directions)) != 1:
            raise ValueError("a spring must act in one direction")
        orientation = block.parameters.get("ORIENTATION", "").upper()
        for element in elements:
            self.file.springs[element] = (
                directions[0],
                number(rows[0][0]),
                orientation and self.prefix + orientation,
            )

    def _read_release(self, block: Block) -> None:
        for row in block.rows:
            if row[1].upper() not in ("S1", "S2"):
                raise ValueError(f"{row[1]} is no beam end")
            for element in self._elements_of(row[0]):
                self.file.releases.append(
                    (element, int(row[1][1]) - 1, "".join(row[2].upper().split()))
                )

    def _read_normal(self, block: Block) -> None:
        if block.parameters.get("TYPE", "ELEMENT").upper() != "ELEMENT":
            raise ValueError("only normals of elements can be imported")
        for row in block.rows:
            normal = unit(self._turned(tuple(number(value) for value in row[2:5])))
            for element in self._elements_of(row[0]):
                for node in self._nodes_of(row[1]):
                    self.file.normals.append((element, node, normal))

    def _axes(self, rows: Rows) -> tuple[Vector, Vector, Vector]:
        values = [number(value) for value in rows[0]]
        values += [0.0] * (6 - len(values))
        x = unit(self._turned(tuple(values[:3])))
        z = unit(cross(x, self._turned(tuple(values[3:6]))))
        return x, cross(z, x), z

    def _read_transform(self, block: Block) -> None:
        if block.parameters.get("TYPE", "R").upper() != "R":
            raise ValueError("only TYPE=R can be imported")
        axes = self._axes(block.rows)
        for node in self._nodes_of(block.parameters["NSET"]):
            self.file.transforms[node] = axes

    def _read_orientation(self, block: Block) -> None:
        if (
            block.parameters.get("SYSTEM", "RECTANGULAR").upper()[:4] != "RECT"
            or block.parameters.get("DEFINITION", "COORDINATES").upper()[:5] != "COORD"
            or any(number((*row, "")[1]) for row in block.rows[1:])
        ):
            raise ValueError("only a rectangular system without rotation is possible")
        name = self._label(block.parameters["NAME"])
        self.file.orientations[name] = self._axes(block.rows)

    def _read_mpc(self, block: Block) -> None:
        for row in block.rows:
            kind = row[0].upper()
            if kind not in ("TIE", "PIN", "BEAM"):
                raise ValueError(f"the type {kind} cannot be imported")
            self._add_ties(kind, row[1], row[2])

    def _add_ties(self, kind: str, first: str, second: str) -> None:
        one, two = self._nodes_of(first), self._nodes_of(second)
        if len(two) == 1:
            two = two * len(one)
        if len(one) != len(two):
            raise ValueError(f"{first} and {second} have different numbers of nodes")
        for slave, master in zip(one, two, strict=True):
            self.file.ties.append((kind, slave, master))

    def _read_equation(self, block: Block) -> None:
        rows = iter(block.rows)
        for head in rows:
            if int(head[0]) != 2:
                raise ValueError("only equations with two terms can be imported")
            values = [value for value in next(rows, []) if value]
            if len(values) < 6:
                values += [value for value in next(rows, []) if value]
            first, one, a, second, two, b = values
            if int(one) != int(two) or number(a) + number(b):
                raise ValueError("only equal displacements of two nodes are possible")
            self._add_ties(f"DOF{int(one)}", first, second)

    def _read_foundation(self, block: Block) -> None:
        for row in block.rows:
            for element in self._elements_of(row[0]):
                self.file.foundations.append((element, row[1].upper(), number(row[2])))

    # Supports, steps, and loads

    def _read_boundary(self, block: Block) -> None:
        if set(block.parameters) - {"OP", "TYPE", "REGION TYPE"}:
            unknown = ", ".join(set(block.parameters) - {"OP", "TYPE", "REGION TYPE"})
            raise ValueError(f"the parameter {unknown} cannot be imported")
        if block.parameters.get("TYPE", "DISPLACEMENT").upper() != "DISPLACEMENT":
            raise ValueError("only displacements can be prescribed")
        fixed = self.step.fixed if self.step else self.file.fixed
        if self._is_new(block, "boundary"):
            fixed.clear()
        for row in block.rows:
            nodes = self._nodes_of(row[0])
            name = row[1].upper()
            if name in _NAMED:
                dofs, value = _NAMED[name], 0.0
            else:
                first = int(name)
                last = int(row[2]) if len(row) > 2 and row[2] else first
                dofs, value = range(first, last + 1), number((*row, "", "")[3])
            for node in nodes:
                for dof in dofs:
                    if dof > 7:
                        raise ValueError(f"degree of freedom {dof} is not mechanical")
                    if dof < 7:  # 7 is the warping of open sections.
                        fixed[node, dof] = value

    def _read_step(self, block: Block) -> None:
        if self.step:
            raise ValueError(f"step {self.step.name} has no *END STEP")
        name = block.parameters.get("NAME") or f"Step-{len(self.file.steps) + 1}"
        large = (
            block.parameters.get(
                "NLGEOM", "NO" if "NLGEOM" not in block.parameters else "YES"
            ).upper()
            != "NO"
        )
        before = None if "PERTURBATION" in block.parameters else self.general
        fixed = (self.general.fixed if self.general else self.file.fixed).copy()
        if "PERTURBATION" in block.parameters:
            fixed = dict.fromkeys(fixed, 0.0)
        self.step = Step(
            name,
            large or bool(before and before.large),
            before.forces.copy() if before else {},
            before.spread.copy() if before else {},
            fixed,
        )
        self.linear = "PERTURBATION" in block.parameters
        self.static = self.matrices = False
        self.changed = set()

    def _read_static(self, block: Block) -> None:
        if "RIKS" in block.parameters:
            raise ValueError("the Riks method cannot be imported")
        self.static = True

    def _read_matrix_generate(self, _block: Block) -> None:
        self.linear = self.matrices = True  # The step only writes matrices to a file.

    def _other_analysis(self, block: Block) -> None:
        self.linear = True  # Its loads do not stay for the next step.
        self.file.skipped.append(f"{self.step.name} (*{block.keyword})")

    _read_buckle = _other_analysis
    _read_frequency = _other_analysis

    def _read_end_step(self, _block: Block) -> None:
        if self.step is None:
            raise ValueError("there is no *STEP before it")
        if self.static:
            self.file.steps.append(self.step)
        elif not self.matrices and not any(
            item.startswith(f"{self.step.name} (") for item in self.file.skipped
        ):
            raise ValueError(f"step {self.step.name} has no *STATIC")
        if not self.linear:
            self.general = self.step
        self.step = None

    def _is_new(self, block: Block, kind: str) -> bool:
        """Return whether a block removes what earlier steps gave, for the first time."""
        new = block.parameters.get("OP", "MOD").upper() == "NEW"
        if not new or (kind,) in self.changed:
            return False
        self.changed.add((kind,))
        return True

    def _check_load(self, block: Block) -> None:
        if self.step is None:
            raise ValueError("loads must belong to a step")
        unknown = set(block.parameters) - {"OP", "REGION TYPE"}
        if unknown:
            raise ValueError(
                f"the parameter {', '.join(sorted(unknown))} cannot be imported"
            )

    def _read_cload(self, block: Block) -> None:
        self._check_load(block)
        if self._is_new(block, "force"):
            self.step.forces.clear()
        for row in filter(any, block.rows):
            self._nodes_of(row[0])
            key = row[0].upper(), int(row[1])
            if not 1 <= key[1] <= 6:
                raise ValueError(f"degree of freedom {key[1]} is not mechanical")
            # Within a step, the same label adds up; a later step replaces it.
            before = self.step.forces.get(key, 0.0) if key in self.changed else 0.0
            self.step.forces[key] = before + number((*row, "")[2])
            self.changed.add(key)

    def _read_dload(self, block: Block) -> None:
        self._check_load(block)
        if self._is_new(block, "spread"):
            self.step.spread.clear()
        for row in filter(any, block.rows):
            if row[0]:
                self._elements_of(row[0])
            key = row[0].upper(), row[1].upper()
            values = [number(value) for value in row[2:]]
            if key[1] == "GRAV":
                values += [0.0] * (4 - len(values))
                direction = unit(tuple(values[1:4]))
                values = [values[0] * share for share in direction]
            elif key[1] in ("PX", "PY", "PZ", "P1", "P2"):
                values = values[:1] or [0.0]
            else:
                raise ValueError(f"loads of the type {key[1]} cannot be imported")
            before = (0.0,) * 3
            if key in self.changed:
                before = self.step.spread.get(key, before)
            self.step.spread[key] = tuple(
                a + b for a, b in zip(values, before, strict=False)
            )
            self.changed.add(key)
