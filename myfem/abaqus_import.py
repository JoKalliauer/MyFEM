# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-27

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-27 14:50 CET: Claude Opus 5.6: Turns beams and trusses of Abaqus into commands
# 2026-12-27 15:14 CET: Claude Opus 5.6: Finds loads that vary along elements with three nodes
# 2026-12-27 15:22 CET: Claude Opus 5.6: Reads included files, and keeps nodes in the plane
# 2026-12-27 15:45 CET: Claude Opus 5.6: Turns loads that grow step by step into one load case

"""Turn input files (.inp) of Abaqus with beams and trusses into MyFEM commands.

The files must use SI units. Elements in a row become one beam. What MyFEM cannot
represent is refused, and what differs is named in the notes of the import.
"""

import math
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from itertools import groupby
from pathlib import Path

from myfem.abaqus_export import GRAVITY
from myfem.abaqus_reader import (
    ELEMENTS,
    SPRINGS,
    AbaqusFile,
    Section,
    cross,
    number,
    read_abaqus,
    unit,
)
from myfem.connections import unsupported_connections
from myfem.script import compile_commands
from myfem.transform import Vector, _rotation_vector, local_axes

_SAME = 1e-6
_FORCES = ("FX", "FY", "FZ", "MX", "MY", "MZ")
_DOFS = ("DX", "DY", "DZ", "RX", "RY", "RZ")
# Share of the area that carries shear in elements that are soft in shear
_SHEAR = {
    "GENERAL": 1.0,
    "RECT": 0.85,
    "CIRC": 0.89,
    "PIPE": 0.53,
    "I": 0.44,
    "BOX": 0.44,
}
# Plane elements have no stiffness out of the plane, so the beams get a large one.
_OUT_OF_PLANE = 100
# So many elements whose loads lie on a line stand for a load that varies.
_FEWEST_STEPS = 8
# So many different values in the steps make one load case with factors.
_FEWEST_FACTORS = 3
_VIEWS = {
    "xy": ("2D xy x=right y=up", 2, (1, 2, 6)),
    "xz": ("2D xz x=right z=down", 1, (1, 3, 5)),
}


def abaqus_commands(
    text: str, source: str, folder: Path | None = None
) -> tuple[str, list[str]]:
    """Return the commands for a file, and notes on what differs.

    Included files are read from ``folder``.
    A ``ValueError`` explains what MyFEM cannot represent.
    """
    importer = _Importer(read_abaqus(text, folder))
    commands = importer.commands()
    notes = list(dict.fromkeys(importer.notes))
    if importer.large:
        third = not unsupported_connections(compile_commands("\n".join(commands)))
        commands.append(f"analysis order={3 if third else 2}")
        if not third:
            notes.append(
                "Large deformations (NLGEOM) became second-order theory, because MyFEM "
                "has no third-order theory with springs between nodes or offsets."
            )
    header = [f"# Imported from {' '.join(source.split())} (Abaqus)"]
    header += [f"# {note}" for note in notes]
    result = "\n".join([*header, *commands]) + "\n"
    compile_commands(result, source_name=source)
    return result, notes


def _value(value: float) -> str:
    return format(value + 0.0, ".12g")


def _dot(a: Vector, b: Vector) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


def _shifted(place: Vector, move: Vector) -> Vector:
    return tuple(a + b for a, b in zip(place, move, strict=True))


class _Names:
    """Give out identifiers that differ from each other."""

    def __init__(self) -> None:
        self.used: set[str] = set()

    def new(self, wish: str) -> str:
        """Return the wish or the wish with a number."""
        base = name = re.sub(r"[^\w.-]", "_", wish) or "X"
        # The export writes the name 1 as ID-1, because Abaqus needs a letter.
        if name.startswith("ID-") and name[3:] and name[3:] not in self.used:
            base = name = name[3:]
        count = 1
        while name in self.used:
            count += 1
            name = f"{base}_{count}"
        self.used.add(name)
        return name


@dataclass
class _Properties:
    """Section values about the axes n1 and n2 of Abaqus, and the material."""

    area: float
    inertia: tuple[float, float]
    torsion: float
    shear: tuple[float, float] | None  # areas for forces along n1 and n2
    material: tuple[str, float, float, float, float]  # name, E, G, density, alpha
    shape: str = ""
    # Width along n1, along n2, and centre of rectangles
    rectangles: list[tuple[float, float, float, float]] = field(default_factory=list)


@dataclass
class _Part:
    """One straight element, or half of an element with three nodes."""

    element: str
    kind: str
    nodes: list[str]
    first: bool  # It begins at the first node of the element.
    last: bool
    offsets: list[Vector | None] = field(default_factory=lambda: [None, None])
    releases: list[set[str]] = field(default_factory=lambda: [set(), set()])
    ends: tuple[Vector, Vector] = ((0.0,) * 3, (0.0,) * 3)
    normals: tuple[Vector, Vector] = ((0.0,) * 3, (0.0,) * 3)
    axes: tuple[Vector, Vector, Vector] = ((0.0,) * 3,) * 3
    section: tuple = ()
    bedding: dict[str, float] = field(default_factory=dict)

    @property
    def truss(self) -> bool:
        """Return whether both ends are hinged."""
        return ELEMENTS[self.kind][2]

    @property
    def length(self) -> float:
        """Return the distance between both ends."""
        return math.dist(*self.ends)


class _Importer:
    """Hold the parts, supports, and loads of a file."""

    def __init__(self, file: AbaqusFile) -> None:
        self.file = file
        self.notes: list[str] = []
        self.large = any(step.large for step in file.steps)
        self.alias: dict[str, str] = {}
        self.known: dict[int, _Properties] = {}
        self.names = _Names()
        self._add_parts()
        self.ends: dict[str, list[tuple[_Part, int]]] = {}
        self._collect_ends()
        self._releases()
        self._join_nodes()
        self._collect_ends()
        self._geometry()
        self._supports()
        self._ground_springs()
        self._loads()
        self._find_plane()
        self._hinges()
        self._chains()
        self._mention()

    def _mention(self) -> None:
        self.notes.append(
            "MyFEM assumed SI units, because Abaqus files name none: N, m, kg, s, and K."
        )
        moduli = [self._properties_of(part).material[1] for part in self.parts]
        if min(moduli) < 1e8:
            self.notes.append(
                f"CHECK THE UNITS: E = {_value(min(moduli))} N/m² is very small. The file "
                "may use mm and N/mm²; MyFEM does not convert it."
            )
        for step in self.file.skipped:
            self.notes.append(f"NOT IMPORTED: THE STEP {step}.")
        if self.kept & set(self.inside):
            self.notes.append(
                "The file also holds nodes inside straight beams in the plane. In MyFEM, "
                "these beams can give way sideways between their ends."
            )
        if not self.file.steps:
            self.notes.append("The file has no static step, so there are no loads.")
        if any(
            ELEMENTS[part.kind][3]
            or self.file.sections[part.element].kind == "BEAM SECTION"
            for part in self.parts
        ):
            self.notes.append(
                "MyFEM solves the beam equations with the exact values of each section. "
                "Abaqus sums up a few points of the section and needs enough elements, so "
                "small differences are normal."
            )

    # Elements

    def _add_parts(self) -> None:
        self.parts: list[_Part] = []
        for label, element in self.file.elements.items():
            if element.kind in SPRINGS:
                if label not in self.file.springs:
                    raise ValueError(f"Element {label} needs *SPRING")
                continue
            if label not in self.file.sections:
                raise ValueError(f"Element {label} has no section")
            count = len(element.nodes) - 1
            for index in range(count):
                self.parts.append(
                    _Part(
                        label,
                        element.kind,
                        element.nodes[index : index + 2],
                        index == 0,
                        index == count - 1,
                    )
                )
            for node in element.nodes:
                if node not in self.file.nodes:
                    raise ValueError(f"Element {label} needs node {node}")
        if not self.parts:
            raise ValueError("The file contains no beams or trusses")
        self.flat = any(ELEMENTS[part.kind][1] for part in self.parts)

    def _collect_ends(self) -> None:
        self.ends = {}
        for part in self.parts:
            for end, node in enumerate(part.nodes):
                self.ends.setdefault(self._node(node), []).append((part, end))

    def _node(self, name: str) -> str:
        """Return the node that stands for a node after joining."""
        while name in self.alias:
            name = self.alias[name]
        return name

    def _releases(self) -> None:
        """Store the released axes: 1 and 2 for n1 and n2, T for torsion."""
        by_element: dict[str, list[_Part]] = {}
        for part in self.parts:
            by_element.setdefault(part.element, []).append(part)
        for element, end, code in self.file.releases:
            released = (
                {"1", "2", "T"}
                if code == "ALLM"
                else {item.removeprefix("M") for item in code.split("-")}
            )
            if not released <= {"1", "2", "T"}:
                raise ValueError(f"*RELEASE {code} cannot be imported")
            for part in by_element[element]:
                if part.last if end else part.first:
                    part.releases[end] |= released

    def _join_nodes(self) -> None:
        """Join nodes that move together; rigid arms become offsets."""
        kinds: dict[tuple[str, str], set[str]] = {}
        for kind, slave, master in self.file.ties:
            kinds.setdefault((slave, master), set()).add(kind)
        # Nodes with supports, loads, or springs cannot vanish.
        busy = {node for node, _ in self.file.fixed} | set(self.file.transforms)
        for step in self.file.steps:
            busy |= {node for node, _ in step.fixed}
            for label, _ in step.forces:
                busy |= set(self._members(label))
        for label, element in self.file.elements.items():
            if label in self.file.springs:
                busy |= set(element.nodes)
        for (slave, master), found in kinds.items():
            one, two = self._node(slave), self._node(master)
            if one == two:
                continue
            place, target = self.file.nodes[one], self.file.nodes[two]
            apart = math.dist(place, target) > _SAME
            if apart and found != {"BEAM"}:
                raise ValueError(
                    f"Nodes {slave} and {master} are connected but at different places"
                )
            kind = self._kind(found, slave, master)
            if kind == "PIN":
                if one in busy or len(self.ends.get(one, [])) != 1:
                    one, two = two, one
                if one in busy or len(self.ends.get(one, [])) != 1:
                    raise ValueError(
                        f"The hinge between nodes {slave} and {master} joins several "
                        "beams with several others, or has a load or support on both "
                        "sides, which MyFEM cannot import"
                    )
                part, end = self.ends[one][0]
                part.releases[end] |= {"1", "2", "T"}
            elif one in busy:
                if apart:
                    raise ValueError(
                        f"Node {slave} on a rigid arm has a load or support, which MyFEM "
                        "cannot import"
                    )
                one, two = two, one
                if one in busy:
                    raise ValueError(
                        f"Nodes {slave} and {master} are joined, but both have loads or "
                        "supports. Give them to one of the nodes"
                    )
            if apart:
                move = tuple(a - b for a, b in zip(place, target, strict=True))
                for part, end in self.ends.get(one, []):
                    part.offsets[end] = _shifted(part.offsets[end] or (0.0,) * 3, move)
            self.alias[one] = two
            self.ends.setdefault(two, []).extend(self.ends.pop(one, []))

    def _kind(self, found: set[str], slave: str, master: str) -> str:
        if len(found) == 1 and not next(iter(found)).startswith("DOF"):
            return next(iter(found))
        dofs = {int(kind[3:]) for kind in found if kind.startswith("DOF")}
        moves, turns = ({1, 2}, {6}) if self.flat else ({1, 2, 3}, {4, 5, 6})
        if len(dofs) != len(found) or not moves <= dofs:
            raise ValueError(
                f"Only some displacements of nodes {slave} and {master} are equal, which "
                "MyFEM cannot import"
            )
        if turns <= dofs:
            return "TIE"
        if dofs & turns:
            raise ValueError(
                f"Only some rotations of nodes {slave} and {master} are equal, which "
                "MyFEM cannot import"
            )
        return "PIN"

    def _members(self, label: str) -> list[str]:
        nodes = self.file.nodes
        return [label] if label in nodes else self.file.node_sets[label]

    def _geometry(self) -> None:
        """Find the axes of all parts and turn their sections to those of MyFEM."""
        normals: dict[str, list[Vector]] = {}
        for element, _, normal in self.file.normals:
            normals.setdefault(element, []).append(normal)
        foundations: dict[str, list[tuple[str, float]]] = {}
        for element, kind, stiffness in self.file.foundations:
            foundations.setdefault(element, []).append((kind, stiffness))
        for part in self.parts:
            names = [self._node(node) for node in part.nodes]
            ends = [
                _shifted(self.file.nodes[name], offset or (0.0,) * 3)
                for name, offset in zip(names, part.offsets, strict=True)
            ]
            part.nodes, part.ends = names, tuple(ends)
            if part.length < _SAME:
                raise ValueError(f"Element {part.element} has no length")
            part.axes = local_axes(*part.ends)
            part.normals = self._normals(part)
            for normal in normals.get(part.element, []):
                if abs(abs(_dot(normal, part.normals[1])) - 1) > 1e-4:
                    raise ValueError(
                        f"The normal of element {part.element} is not perpendicular to "
                        "the element and to n1, which MyFEM cannot import"
                    )
            part.section = self._section(part)
            for kind, stiffness in foundations.get(part.element, []):
                self._bed(part, kind, stiffness)

    def _normals(self, part: _Part) -> tuple[Vector, Vector]:
        """Return the axes n1 and n2 of an element."""
        section = self.file.sections[part.element]
        x = part.axes[0]
        if part.truss:
            return part.axes[1], part.axes[2]
        given = (
            [number(value) for value in section.rows[1]]
            if (len(section.rows) > 1 and any(section.rows[1]))
            else [0.0, 0.0, -1.0]
        )
        given += [0.0] * (3 - len(given))
        n1 = tuple(
            sum(
                value * axis[i] for value, axis in zip(given, section.turn, strict=True)
            )
            for i in range(3)
        )
        along = _dot(n1, x)
        across = tuple(a - along * b for a, b in zip(n1, x, strict=True))
        if math.hypot(*across) < _SAME:
            raise ValueError(f"The axis n1 of element {part.element} lies along it")
        n1 = unit(across)
        return n1, cross(x, n1)

    def _aligned(self, part: _Part, vector: Vector) -> tuple[str, float] | None:
        """Return the local axis of MyFEM along a vector, and its sign."""
        for name, axis in zip("yz", part.axes[1:], strict=True):
            share = _dot(vector, axis)
            if abs(share) > 1 - 1e-7:
                return name, math.copysign(1.0, share)
        return None

    # Sections

    def _properties_of(self, part: _Part) -> _Properties:
        section = self.file.sections[part.element]
        key = id(section) * 2 + ELEMENTS[part.kind][3]
        if key not in self.known:
            try:
                self.known[key] = self._read_section(section, part)
            except (IndexError, KeyError) as error:
                raise ValueError(
                    f"The section of element {part.element} is incomplete"
                ) from error
        return self.known[key]

    def _material(self, section: Section) -> tuple[str, float, float, float, float]:
        name = section.parameters.get("MATERIAL")
        if section.kind == "BEAM GENERAL SECTION" and name is None:
            values = [number(value) for value in section.rows[2]]
            density = number(section.parameters.get("DENSITY", ""))
            if min(values[:2]) <= 0:
                raise ValueError("A *BEAM GENERAL SECTION needs E and G")
            return "", values[0], values[1], density, (*values, 0.0)[2]
        material = self.file.materials.get((name or "").upper())
        if material is None or not material.get("E"):
            raise ValueError(f"Material {name} needs *ELASTIC")
        shear = material["E"] / (2 * (1 + material["nu"]))
        return (
            self.file.names[name.upper()],
            material["E"],
            shear,
            material.get("density", 0.0),
            material.get("alpha", 0.0),
        )

    def _read_section(self, section: Section, part: _Part) -> _Properties:
        material = self._material(section)
        sizes = [number(value) for value in section.rows[0]] if section.rows else []
        if part.truss != (section.kind == "SOLID SECTION"):
            raise ValueError(f"Element {part.element} has a section of another kind")
        if part.truss:
            area = sizes[0] if sizes and sizes[0] else 1.0
            inertia = area**2 / (4 * math.pi)  # solid circle; only for its own shape
            return _Properties(area, (inertia, inertia), 2 * inertia, None, material)
        default = "GENERAL" if section.kind == "BEAM GENERAL SECTION" else ""
        shape = section.parameters.get("SECTION", default).upper()
        result = _shaped(shape, sizes, material, part.element)
        if ELEMENTS[part.kind][3]:
            given = [number(value) for value in (section.shear or [[]])[0][:2]]
            if section.shear:
                # The file has the stiffness for n2 first.
                areas = [stiffness / material[2] for stiffness in given[::-1]]
                result.shear = areas[0], areas[1]
            else:
                area = _SHEAR[shape] * result.area
                result.shear = area, area
        if ELEMENTS[part.kind][1] and shape == "GENERAL":
            stiff = _OUT_OF_PLANE * result.inertia[0]
            result.inertia = result.inertia[0], result.inertia[1] or stiff
            result.torsion = result.torsion or stiff
        return result

    def _section(self, part: _Part) -> tuple:
        """Return the options of the section command and the material."""
        values = self._properties_of(part)
        placed = self._aligned(part, part.normals[0])
        first, second = values.inertia
        if placed is None:
            same_shear = not values.shear or math.isclose(*values.shear)
            if not math.isclose(first, second, rel_tol=1e-6) or not same_shear:
                raise ValueError(
                    f"The section of element {part.element} is turned about its axis. "
                    "MyFEM needs n1 along its local y or z axis"
                )
            placed = "y", 1.0
        turned = placed[0] == "z"
        options = values.shape
        if values.rectangles:
            other = self._aligned(part, part.normals[1])
            if other is None:
                raise ValueError(
                    f"The section of element {part.element} is turned about its axis. "
                    "MyFEM needs n1 along its local y or z axis"
                )
            options = _rectangles(values.rectangles, turned, placed[1], other[1])
        elif options.startswith("shape=rectangle ") and turned:
            options = re.sub(r" b=(\S+) h=(\S+)", r" b=\2 h=\1", options)
        elif not options:
            across = (second, first) if turned else (first, second)
            options = (
                f"A={_value(values.area)} I_yy={_value(across[0])} "
                f"I_zz={_value(across[1])} I_T={_value(values.torsion)}"
            )
        if values.shear:
            areas = values.shear[::-1] if turned else values.shear
            for name, area in zip(("A_Vy", "A_Vz"), areas, strict=True):
                if area <= values.area * (1 + 1e-9):
                    options += f" {name}={_value(min(area, values.area))}"
        return options, values.material

    def _bed(self, part: _Part, kind: str, stiffness: float) -> None:
        if kind in ("FX", "FY", "FZ"):
            name = f"D{kind[1]}"
        elif kind in ("F1", "F2"):
            axis = self._aligned(part, part.normals[int(kind[1]) - 1])
            if axis is None:
                raise ValueError(f"The foundation of element {part.element} is turned")
            name = f"D{axis[0]}"
        else:
            raise ValueError(f"The foundation {kind} cannot be imported")
        part.bedding[name] = part.bedding.get(name, 0.0) + stiffness

    # Supports and loads

    def _supports(self) -> None:
        """Take the supports of all steps, which must be the same."""
        states = [step.fixed for step in self.file.steps] or [self.file.fixed]
        found = [
            {(self._node(node), dof): value for (node, dof), value in state.items()}
            for state in states
        ]
        for other in found[1:]:
            if other.keys() != found[0].keys():
                raise ValueError(
                    "The supports change between the steps, which MyFEM cannot import"
                )
            if other != found[0]:
                raise ValueError(
                    "The prescribed displacements differ between the steps. In MyFEM, they "
                    "act in every load combination; import the steps one by one"
                )
        self.fixed: dict[str, dict[int, float]] = {}
        for (node, dof), value in found[0].items():
            self.fixed.setdefault(node, {})[dof] = value
        self.turned = {
            self._node(node): axes
            for node, axes in self.file.transforms.items()
            if any(abs(axes[i][i] - 1) > 1e-9 for i in range(3))
        }

    def _ground_springs(self) -> None:
        self.held: dict[str, dict[int, float]] = {}
        self.between: list[tuple[str, tuple[str, str], str, float]] = []
        for label, (dof, stiffness, orientation) in self.file.springs.items():
            element = self.file.elements[label]
            nodes = [self._node(node) for node in element.nodes]
            axes = self.file.orientations.get(orientation) if orientation else None
            if orientation and axes is None:
                raise ValueError(f"*ORIENTATION {orientation} is missing")
            if element.kind == "SPRINGA":
                self.between.append((label, (nodes[0], nodes[1]), "axial", stiffness))
                continue
            if not 1 <= dof <= 6:
                raise ValueError(f"The spring {label} has no mechanical direction")
            if element.kind == "SPRING2":
                move = [
                    b - a
                    for a, b in zip(*(self.file.nodes[n] for n in nodes), strict=True)
                ]
                beside = [part for i, part in enumerate(move) if i != dof - 1]
                if axes or (dof < 4 and math.hypot(*beside) > _SAME):
                    raise ValueError(
                        f"The spring {label} is turned or acts across the line between "
                        "its nodes, which MyFEM cannot import"
                    )
                self.between.append(
                    (label, (nodes[0], nodes[1]), _DOFS[dof - 1], stiffness)
                )
                continue
            wanted = self.turned.get(nodes[0])
            if any(
                abs(a - b) > 1e-6
                for one, two in zip(axes or _GLOBAL, wanted or _GLOBAL, strict=True)
                for a, b in zip(one, two, strict=True)
            ):
                if wanted or nodes[0] in self.fixed:
                    raise ValueError(
                        f"The spring {label} and the support at its node have different "
                        "directions, which MyFEM cannot import"
                    )
                self.turned[nodes[0]] = axes
            if dof not in self.fixed.get(nodes[0], {}):
                held = self.held.setdefault(nodes[0], {})
                held[dof] = held.get(dof, 0.0) + stiffness

    def _loads(self) -> None:
        """Turn all loads into values for each step, along the axes of MyFEM."""
        count = len(self.file.steps)
        self.at_nodes: dict[tuple[str, str], list[float]] = {}
        self.on_parts: dict[tuple[str, str], list[float]] = {}
        self.gravity: dict[str, list[float]] = {}
        elements = {part.element: part for part in self.parts}

        def add(store: dict, key: object, step: int, value: float) -> None:
            store.setdefault(key, [0.0] * count)[step] += value

        for index, step in enumerate(self.file.steps):
            for (label, dof), value in step.forces.items():
                for name in self._members(label):
                    node = self._node(name)
                    if node not in self.ends and value:
                        raise ValueError(f"A load acts on node {name} without a beam")
                    axes = self.file.transforms.get(name, _GLOBAL)
                    shift = 0 if dof < 4 else 3
                    for axis, share in enumerate(axes[dof - 1 - shift]):
                        if abs(share) > 1e-12 and value:
                            key = node, _FORCES[axis + shift]
                            add(self.at_nodes, key, index, share * value)
            for (label, kind), values in step.spread.items():
                chosen = self._loaded(label, elements)
                if kind == "GRAV":
                    self._weigh(index, chosen, elements, values, add)
                    continue
                for element in chosen:
                    if element not in elements:
                        raise ValueError(f"A load acts on the spring {element}")
                    for direction, share in self._along(elements[element], kind):
                        add(
                            self.on_parts,
                            (element, direction),
                            index,
                            share * values[0],
                        )

        for (node, direction), values in self.at_nodes.items():
            # Turned directions leave rounding errors.
            for index in range(count):
                size = max(
                    abs(self.at_nodes.get((node, name), [0.0] * count)[index])
                    for name in _FORCES
                    if name[0] == direction[0]
                )
                if abs(values[index]) < 1e-9 * size:
                    values[index] = 0.0

    def _loaded(self, label: str, elements: dict[str, _Part]) -> list[str]:
        if not label:
            return list(elements)
        if label in self.file.elements:
            return [label]
        return self.file.element_sets[label]

    def _weigh(self, step: int, chosen, elements, values, add) -> None:
        """Add weight, as self-weight if it acts on the whole model."""
        whole = set(chosen) >= set(elements)
        for axis, value in enumerate(values):
            if not value:
                continue
            if whole:
                add(self.gravity, _FORCES[axis], step, value / GRAVITY)
                continue
            for element in chosen:
                if element in elements:
                    found = self._properties_of(elements[element])
                    weight = found.material[3] * found.area * value
                    add(self.on_parts, (element, _FORCES[axis]), step, weight)

    def _along(self, part: _Part, kind: str) -> list[tuple[str, float]]:
        """Return the directions of MyFEM for a load per length."""
        if kind in ("PX", "PY", "PZ"):
            return [(f"F{kind[1]}", 1.0)]
        normal = part.normals[int(kind[1]) - 1]
        axis = self._aligned(part, normal)
        if axis:
            return [(f"F{axis[0]}", axis[1])]
        return [
            (name, share)
            for name, share in zip(_FORCES, normal, strict=False)
            if abs(share) > 1e-12
        ]

    def _find_plane(self) -> None:
        """Choose 2D if the structure and all loads lie in the x-y or x-z plane."""
        self.view = ""
        self.kept: set[str] = set()  # nodes that are held in the plane
        acting = {key[1] for key, values in self.at_nodes.items() if any(values)}
        acting |= {key for key, values in self.gravity.items() if any(values)}
        for (element, direction), values in self.on_parts.items():
            if any(values):
                part = next(p for p in self.parts if p.element == element)
                if direction[1].islower():
                    axis = part.axes["xyz".index(direction[1])]
                    acting |= {
                        name
                        for name, share in zip(_FORCES, axis, strict=False)
                        if abs(share) > 1e-9
                    }
                else:
                    acting.add(direction)
        places = [place for part in self.parts for place in part.ends]
        places += [self.file.nodes[node] for node in self.ends]
        for view, (_, normal, dofs) in _VIEWS.items():
            inside = {_FORCES[dof - 1] for dof in dofs}
            others = set(range(1, 7)) - set(dofs)
            if (
                all(abs(place[normal]) < 1e-9 for place in places)
                and acting <= inside
                and all(self._aligned(p, p.normals[0]) or p.truss for p in self.parts)
                and all(
                    axes[normal][normal] > 1 - 1e-9 for axes in self.turned.values()
                )
                and not any(
                    held.get(dof) for held in self.fixed.values() for dof in others
                )
                and not any(
                    dof in held for held in self.held.values() for dof in others
                )
                and all(
                    kind == "axial" or _DOFS.index(kind) + 1 in dofs
                    for _, _, kind, _ in self.between
                )
            ):
                self.view, self.dofs, self.normal = view, dofs, normal
                break
        if self.flat and self.view != "xy":
            raise ValueError("Plane elements must lie in the plane z = 0")
        if self.view:
            # Supports that only hold the plane are not needed in 2D, unless the
            # beams could give way sideways.
            others = set(range(1, 7)) - set(self.dofs)
            if self.large:
                self.kept = {n for n, held in self.fixed.items() if others <= {*held}}
            self.fixed = {
                node: {dof: value for dof, value in held.items() if dof in self.dofs}
                for node, held in self.fixed.items()
            }
        self.fixed = {
            node: held
            for node, held in self.fixed.items()
            if held and node in self.ends
        }
        if self.view == "xz" and (
            sum(self.gravity.get("FZ", [0.0]))
            + sum(sum(v) for (_, name), v in self.at_nodes.items() if name == "FZ")
            + sum(sum(v) for (_, name), v in self.on_parts.items() if name == "FZ")
            < 0
        ):
            self.notes.append(
                "MyFEM draws z downwards. The loads act towards negative z, so the drawing "
                "is upside down; the results are not affected."
            )

    def _hinges(self) -> None:
        """Turn the released axes to those of MyFEM, and find hinged nodes."""
        bending = {"xy": {"Rz"}, "xz": {"Ry"}}.get(self.view, {"Ry", "Rz"})
        for part in self.parts:
            if part.truss:
                part.releases = [{"Rx", "Ry", "Rz"}, {"Rx", "Ry", "Rz"}]
            else:
                part.releases = [self._released(part, item) for item in part.releases]
            if self.view:
                part.releases = [item & bending for item in part.releases]
            elif "Rx" in part.releases[0] and "Rx" in part.releases[1]:
                part.releases[1].discard("Rx")  # The beam must not spin.
        self.hinged = set()
        for node, ends in self.ends.items():
            all_released = all(bending <= part.releases[end] for part, end in ends)
            # A moment would act on a held node, but not on a free one.
            free = not any(
                any(self.at_nodes.get((node, name), [])) for name in _FORCES[3:]
            )
            arms = any(part.offsets[end] for part, end in ends)
            pure = all(part.truss for part, _ in ends)
            if all_released and free and not arms and (pure or self.view):
                self.hinged.add(node)
                held = self.fixed.get(node, {})
                self.fixed[node] = {dof: held[dof] for dof in held if dof < 4}
                for part, end in ends:
                    part.releases[end].clear()

    def _released(self, part: _Part, axes: set[str]) -> set[str]:
        result = {"Rx"} if "T" in axes else set()
        if {"1", "2"} <= axes:
            return result | {"Ry", "Rz"}
        for item in axes & {"1", "2"}:
            axis = self._aligned(part, part.normals[int(item) - 1])
            if axis is None:
                raise ValueError(
                    f"The hinge of element {part.element} is turned about its axis"
                )
            result.add(f"R{axis[0]}")
        return result

    # Beams of several elements

    def _chains(self) -> None:
        """Join elements in a row to beams."""
        named = {
            self._node(members[0]): name
            for name, members in reversed(self.file.node_sets.items())
            if len(members) == 1
        }
        used = [node for _, nodes, _, _ in self.between for node in nodes]
        self.fixed = {node: held for node, held in self.fixed.items() if held}
        keep = {*named, *self.fixed, *self.held, *self.hinged, *used}
        self.labels = {}
        following = {}
        for node, ends in self.ends.items():
            before = [part for part, end in ends if end == 1]
            after = [part for part, end in ends if end == 0]
            if (
                len(before) == len(after) == 1
                and node not in keep
                and self._continues(before[0], after[0])
            ):
                following[id(before[0])] = after[0]
        inner = {id(part) for part in following.values()}
        self.chains: list[list[_Part]] = []
        for part in self.parts:
            if id(part) not in inner:
                chain = [part]
                while id(chain[-1]) in following:
                    chain.append(following[id(chain[-1])])
                self.chains.append(chain)
        if sum(map(len, self.chains)) != len(self.parts):
            raise ValueError("Some beams form a closed line without a beginning")
        self.inside: dict[str, tuple[int, float]] = {}
        for index, chain in enumerate(self.chains):
            place = 0.0
            for part in chain[:-1]:
                place += part.length
                self.inside[part.nodes[1]] = index, place
        nodes = [node for node in self.file.nodes if node in self.ends or node in used]
        for node in nodes:
            if node not in self.inside:
                wish = self.file.names.get(named.get(node, "")) or self._shown(node)
                self.labels[node] = self.names.new(wish)
        self._name_beams()

    def _continues(self, one: _Part, two: _Part) -> bool:
        return (
            one.section == two.section
            and one.kind == two.kind
            and not one.truss
            and not (one.releases[1] or two.releases[0])
            and not (one.offsets[1] or two.offsets[0])
            and one.bedding == two.bedding
            and math.dist(one.axes[0], two.axes[0]) < _SAME
            and math.dist(one.axes[1], two.axes[1]) < _SAME
        )

    def _shown(self, label: str) -> str:
        """Return a number with the name of its instance as written in the file."""
        instance, dot, last = label.rpartition(".")
        return f"{self.file.names.get(instance, instance)}{dot}{last}"

    def _name_beams(self) -> None:
        self.names = _Names()  # Beams and nodes may have the same names.
        sets = {
            frozenset(members): name
            for name, members in reversed(self.file.element_sets.items())
        }
        self.beams = []
        for chain in self.chains:
            name = sets.get(frozenset(part.element for part in chain))
            wish = self.file.names[name] if name else self._shown(chain[0].element)
            self.beams.append(self.names.new(wish))

    # Commands

    def commands(self) -> list[str]:
        """Return the commands of the whole model."""
        self.cases: dict[tuple[float, ...], str] = {}  # factors of the steps
        self.case_names = _Names()
        names = _Names()
        self.steps = [names.new(step.name) for step in self.file.steps]
        properties, beams = self._beam_lines()
        nodes = []
        for node, name in self.labels.items():
            x, y, z = self.file.nodes[node]
            line = f"node {name} x={_value(x)} y={_value(y)} z={_value(z)}"
            if self.view:
                line = line.replace(f" {'xyz'[self.normal]}=0", "")
            nodes.append(line + (" hinge=true" if node in self.hinged else ""))
        loads = self._load_lines()
        combinations = []
        for index, step in enumerate(self.steps):
            acting = [
                f"{name}={_value(factors[index])}"
                for factors, name in self.cases.items()
                if factors[index]
            ]
            combinations.append(
                f"combination {step} {' '.join(acting or [f'{step}=1'])}"
            )
        return [
            f"model {self._view()}",
            *properties,
            *nodes,
            *beams,
            *self._support_lines(),
            *self._spring_lines(),
            *loads,
            *combinations,
        ]

    def _view(self) -> str:
        if self.view:
            return _VIEWS[self.view][0]
        down = dict.fromkeys(("FY", "FZ"), 0.0)
        for direction in down:
            down[direction] = sum(map(abs, self.gravity.get(direction, []))) or sum(
                sum(map(abs, values))
                for (_, name), values in self.on_parts.items()
                if name == direction
            )
        if down["FZ"] > down["FY"]:
            return "3D xz x=right z=down"
        return "3D xy x=right y=up"

    def _beam_lines(self) -> tuple[list[str], list[str]]:
        materials: dict[tuple, str] = {}
        sections: dict[str, str] = {}
        names = _Names()
        beams = []
        for name, chain in zip(self.beams, self.chains, strict=True):
            options, material = chain[0].section
            if material not in materials:
                materials[material] = names.new(material[0] or f"M{len(materials) + 1}")
            section = sections.setdefault(options, f"Q{len(sections) + 1}")
            ends = chain[0].nodes[0], chain[-1].nodes[1]
            line = (
                f"beam {name} {self.labels[ends[0]]} {self.labels[ends[1]]} "
                f"material={materials[material]} section={section}"
            )
            for key, part, end in (("start", chain[0], 0), ("end", chain[-1], 1)):
                if part.releases[end]:
                    line += f" release_{key}={','.join(sorted(part.releases[end]))}"
                offset = part.offsets[end]
                if offset:
                    line += f" offset_{key}={','.join(map(_value, offset))}"
            for direction, stiffness in chain[0].bedding.items():
                line += f" bedding_{direction}={_value(stiffness)}"
            beams.append(line)
        lines = []
        for (_, elastic, shear, density, alpha), name in materials.items():
            ratio = elastic / (2 * shear) - 1
            lines.append(
                f"material {name} E={_value(elastic)} G={_value(shear)} "
                f"nu={_value(ratio if 0 <= ratio < 0.5 else 0.3)} "
                f"rho={_value(density * GRAVITY)}"
                + (f" alpha={_value(alpha)}" if alpha else "")
            )
        lines += [f"section {name} {options}" for options, name in sections.items()]
        return lines, beams

    def _support_lines(self) -> list[str]:
        lines = []
        for node, name in self.labels.items():
            fixed, springs = self.fixed.get(node, {}), self.held.get(node, {})
            if not fixed and not springs and node not in self.kept:
                continue
            line = f"support {name}"
            for dof, direction in enumerate(_DOFS, 1):
                outside = bool(self.view) and dof not in self.dofs
                held = outside or dof in fixed
                if node in self.hinged and dof > 3 and not outside:
                    held = False
                line += f" {direction}={str(held).lower()}"
            for dof, stiffness in springs.items():
                if dof < 4 or node not in self.hinged:
                    line += f" k_{_DOFS[dof - 1]}={_value(stiffness)}"
            for dof, value in fixed.items():
                if value:
                    line += f" u_{_DOFS[dof - 1]}={_value(value)}"
            if node in self.turned:
                for axis, angle in zip(
                    "XYZ", _rotation_vector(self.turned[node]), strict=True
                ):
                    if abs(angle) > 1e-12:
                        line += f" rotate_R{axis}={_value(angle)}"
            lines.append(line)
        return lines

    def _spring_lines(self) -> list[str]:
        """Return one spring for all directions between the same nodes."""
        found: dict[tuple[str, str], dict[str, float]] = {}
        labels: dict[tuple[str, str], str] = {}
        for label, nodes, kind, stiffness in self.between:
            values = found.setdefault(nodes, {})
            values[kind] = values.get(kind, 0.0) + stiffness
            labels.setdefault(nodes, label)
        return [
            " ".join(
                [
                    f"spring {self.names.new(f'S{labels[nodes]}')}",
                    *(self.labels[node] for node in nodes),
                    *(f"k_{kind}={_value(value)}" for kind, value in values.items()),
                ]
            )
            for nodes, values in found.items()
        ]

    def _acting(self, values: list[float]) -> Iterable[tuple[str, float]]:
        """Yield the load case and the value; equal steps share a load case.

        A load that grows step by step gets one load case with factors.
        """
        different = [value for value in dict.fromkeys(values) if value]
        grows = len(different) >= _FEWEST_FACTORS
        for value in different[:1] if grows else different:
            factors = tuple(
                float(f"{other / value:.10g}") if grows else float(other == value)
                for other in values
            )
            if factors not in self.cases:
                steps = [self.steps[i] for i, factor in enumerate(factors) if factor]
                wish = "_".join(steps)
                self.cases[factors] = self.case_names.new(
                    wish if len(steps) == 1 or len(wish) < 30 else "common"
                )
            yield self.cases[factors], value

    def _load_lines(self) -> list[str]:
        lines = []
        for direction, values in self.gravity.items():
            for case, value in self._acting(values):
                lines.append(
                    f"load self_weight direction={direction} factor={_value(value)} "
                    f"case={case}"
                )
        for (node, direction), values in self.at_nodes.items():
            for case, value in self._acting(values):
                end = f"direction={direction} value={_value(value)}"
                if node in self.inside:
                    index, place = self.inside[node]
                    lines.append(
                        f"load point {self.beams[index]} {end} "
                        f"position={_value(place)} case={case}"
                    )
                else:
                    lines.append(f"load node {self.labels[node]} {end} case={case}")
        for name, chain in zip(self.beams, self.chains, strict=True):
            lines += self._line_loads(name, chain)
        return lines

    def _line_loads(self, name: str, chain: list[_Part]) -> list[str]:
        directions = dict.fromkeys(
            direction
            for part in chain
            for direction in (*_FORCES[:3], "Fy", "Fz")
            if (part.element, direction) in self.on_parts
        )
        length = sum(part.length for part in chain)
        lines = []
        for direction in directions:
            pieces: dict[str, list[tuple[float, float, float]]] = {}
            place = 0.0
            # The two halves of an element with three nodes have the same load.
            for element, parts in groupby(chain, lambda part: part.element):
                end = place + sum(part.length for part in parts)
                values = self.on_parts.get((element, direction), [])
                for case, value in self._acting(values):
                    pieces.setdefault(case, []).append((place, end, value))
                place = end
            for case, items in pieces.items():
                for begin, end, first, last in _joined(items):
                    line = (
                        f"load distributed {name} direction={direction} "
                        f"value_start={_value(first)} value_end={_value(last)}"
                    )
                    if begin > _SAME * length:
                        line += f" position_start={_value(begin)}"
                    if end < length * (1 - _SAME):
                        line += f" position_end={_value(end)}"
                    lines.append(f"{line} case={case}")
        return lines


_GLOBAL = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))


def _joined(
    items: list[tuple[float, float, float]],
) -> list[tuple[float, float, float, float]]:
    """Join loads of elements in a row that are constant or vary linearly."""
    result = []
    while items:
        begin, end, value = items[0]
        count = 1
        while (
            count < len(items)
            and abs(items[count][0] - items[count - 1][1]) < _SAME
            and math.isclose(items[count][2], value, rel_tol=1e-9)
        ):
            count += 1
        slope = 0.0
        if count == 1 and len(items) >= _FEWEST_STEPS:
            middle = [(a + b) / 2 for a, b, _ in items]
            rise = (items[1][2] - value) / (middle[1] - middle[0])
            size = max(abs(item[2]) for item in items)
            steps = 1
            while (
                steps < len(items)
                and abs(items[steps][0] - items[steps - 1][1]) < _SAME
                and abs(value + rise * (middle[steps] - middle[0]) - items[steps][2])
                < 1e-6 * size
            ):
                steps += 1
            if steps >= _FEWEST_STEPS:
                count, slope = steps, rise
        end = items[count - 1][1]
        start = value - slope * (items[0][1] - begin) / 2
        last = start + slope * (end - begin)
        if slope:  # Remove the rounding of the slope.
            start, last = (float(f"{value:.9g}") for value in (start, last))
        result.append((begin, end, start, last))
        items = items[count:]
    return result


def _shaped(
    shape: str, sizes: list[float], material: tuple, element: str
) -> _Properties:
    """Return the values of a section of the library of Abaqus."""
    if shape == "GENERAL":
        area, first, mixed, second, torsion = (*sizes, 0.0, 0.0, 0.0, 0.0)[:5]
        if abs(mixed) > 1e-9 * max(first, second):
            raise ValueError(
                f"The section of element {element} has I12, but MyFEM needs principal axes"
            )
        return _Properties(area, (first, second), torsion, None, material)
    if shape == "RECT":
        b, h = sizes[:2]
        return _Properties(
            b * h,
            (b * h**3 / 12, h * b**3 / 12),
            0.0,
            None,
            material,
            f"shape=rectangle b={_value(b)} h={_value(h)}",
        )
    if shape == "CIRC":
        radius = sizes[0]
        inertia = math.pi * radius**4 / 4
        return _Properties(
            math.pi * radius**2,
            (inertia, inertia),
            2 * inertia,
            None,
            material,
            f"shape=circle d={_value(2 * radius)}",
        )
    if shape == "PIPE":
        outer, inner = sizes[0], sizes[0] - sizes[1]
        inertia = math.pi * (outer**4 - inner**4) / 4
        area = math.pi * (outer**2 - inner**2)
        return _Properties(area, (inertia, inertia), 2 * inertia, None, material)
    if shape == "I":
        base, height, bottom, top, lower, upper, web = sizes[:7]
        rectangles = [
            (bottom, lower, 0.0, lower / 2 - base),
            (web, height - lower - upper, 0.0, (height + lower - upper) / 2 - base),
            (top, upper, 0.0, height - upper / 2 - base),
        ]
        rectangles = [item for item in rectangles if item[0] and item[1]]
    elif shape == "BOX":
        width, height, *walls = sizes[:6]
        if not math.isclose(walls[0], walls[2]) or not math.isclose(walls[1], walls[3]):
            raise ValueError(
                f"The box of element {element} has different walls on opposite sides, "
                "which MyFEM cannot import"
            )
        side, flange = walls[0], walls[1]
        rectangles = [
            (width, flange, 0.0, (flange - height) / 2),
            (width, flange, 0.0, (height - flange) / 2),
            (side, height - 2 * flange, (side - width) / 2, 0.0),
            (side, height - 2 * flange, (width - side) / 2, 0.0),
        ]
    else:
        raise ValueError(
            f"The section {shape or '?'} of element {element} cannot be imported. "
            f"Possible are {', '.join(_SHEAR)}"
        )
    area = sum(b * h for b, h, _, _ in rectangles)
    centre = sum(b * h * z for b, h, _, z in rectangles) / area
    if abs(centre) > 1e-6 * height:
        raise ValueError(
            f"The nodes of element {element} are not at the centroid of its section, "
            "which MyFEM cannot import"
        )
    # Only the comparison of both directions needs these values.
    return _Properties(area, (1.0, 2.0), 0.0, None, material, "", rectangles)


def _rectangles(
    items: list[tuple[float, float, float, float]],
    turned: bool,
    first: float,
    second: float,
) -> str:
    """Return the shape option along the local axes y and z of MyFEM."""
    parts = []
    for b, h, along, across in items:
        values = (b, h, first * along, second * across)
        if turned:
            values = (h, b, second * across, first * along)
        parts.append(",".join(map(_value, values)))
    return f"shape=rectangles rectangles={';'.join(parts)}"
