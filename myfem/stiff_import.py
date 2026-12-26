# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-26

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-26 11:30 CET: Claude Opus 5.6: Reads input files of STIFF

"""Turn input files (.xlsx) of STIFF 2D, TU Munich, into MyFEM commands.

Everything that MyFEM cannot take over is named in the notes of the import.
"""

import math

from myfem.script import compile_commands
from myfem.stiff_format import (
    BEDDED,
    ELEMENT_COLUMNS,
    ELEMENTS,
    FIRST_ELEMENT,
    FIRST_NODE,
    FIRST_ORDER,
    NODE_COLUMNS,
    NODES,
    SECOND_ORDER,
    SETUP,
    SHEAR,
    THEORY,
    THIRD_ORDER,
)
from myfem.xlsx import Sheet, read_xlsx

_KILO = 1000.0
_E, _NU = 2.1e11, 0.3  # STIFF has only products such as EI.
_G = _E / (2 * (1 + _NU))
_SAME_PLACE = 1e-6  # m
# How much stiffer rigid beams and couplings are than the stiffest beam
_RIGID, _COUPLED = 1e4, 1e4
# Beams of a plane program cannot buckle out of the plane, so they are stiff there.
_OUT_OF_PLANE = 100
_MOVES = ("u", "w", "phi")
_DOFS = {"u": "DX", "w": "DZ", "phi": "RY"}
_FORCES = {"Px": "FX", "Pz": "FZ", "My": "MY"}
_COMBINATION = "STIFF"
_NOT_STIFF = "This is no input file of STIFF 2D"
type Item = dict[str, float]


def stiff_commands(data: bytes, source: str) -> tuple[str, list[str]]:
    """Return the commands for a file, and notes on what differs.

    A ``ValueError`` explains why a file cannot be read.
    """
    sheets = read_xlsx(data, (NODES, ELEMENTS, SETUP))
    reader = _Reader(sheets)
    commands = reader.commands()
    notes = list(dict.fromkeys(reader.notes))
    header = [f"# Imported from {' '.join(source.split())} (STIFF)"]
    header += [f"# {note}" for note in notes]
    text = "\n".join([*header, *commands]) + "\n"
    compile_commands(text, source_name=source)
    return text, notes


def _value(value: float) -> str:
    return format(value + 0.0, ".12g")


def _rows(
    sheet: Sheet, columns: dict[str, tuple], first: int, names: int
) -> list[Item]:
    """Return the values of all rows, by the names of ``stiff_format``."""
    for column, *_, name in columns.values():
        found = sheet.get((column, names))
        # Old files call the angle phi, and not all of them have every column.
        if found is not None and name in ("x", "z", "a", "b", "EI", "EA", "GE", "Px"):
            if found != name:
                raise ValueError(f"{_NOT_STIFF}: column {column} is {found!r}")
        elif name in ("x", "z", "a", "b", "EI", "EA", "GE"):
            raise ValueError(f"{_NOT_STIFF}: column {name!r} is missing")
    # Older files have the given displacements one column further left.
    titles = {name: column for (column, row), name in sheet.items() if row == names}
    places = {
        key: titles.get(name, column) if key in ("u0", "w0", "phi0") else column
        for key, (column, *_, name) in columns.items()
    }
    rows = []
    # The numbered rows are the input; other tables may follow below them.
    while isinstance(sheet.get((places["number"], first + len(rows))), float):
        item = {}
        for key, column in places.items():
            value = sheet.get((column, first + len(rows)))
            if isinstance(value, float):
                item[key] = value
            elif key == "ends" and value is not None:
                item[key] = {"1": 1.0, "2a": 2.1, "2b": 2.2, "3": 3.0}.get(
                    str(value).strip(), 0.0
                )
        rows.append(item)
    return rows


class _Reader:
    """Hold the nodes, elements, and loads of a file."""

    def __init__(self, sheets: dict[str, Sheet]) -> None:
        self.notes: list[str] = []
        if NODES not in sheets or ELEMENTS not in sheets:
            raise ValueError(f"{_NOT_STIFF}: the sheets {NODES} and {ELEMENTS} miss")
        node_rows = _rows(sheets[NODES], NODE_COLUMNS, FIRST_NODE, 2)
        element_rows = _rows(sheets[ELEMENTS], ELEMENT_COLUMNS, FIRST_ELEMENT, 3)
        self.nodes: dict[int, Item] = {}
        for row in node_rows:
            if "x" in row and "z" in row:
                self.nodes[int(row["number"])] = row
        self.elements: dict[int, Item] = {}
        for row in element_rows:
            if row.get("a") and row.get("b"):
                self.elements[int(row["number"])] = row
        if not self.elements:
            raise ValueError("The file contains no elements")
        self.theory = int(float(sheets.get(SETUP, {}).get(THEORY) or FIRST_ORDER))
        self._check_elements()
        self._theories()
        self._drop_unused_nodes()
        self._stiffness()
        # The node of MyFEM for each node of STIFF
        self.names = {number: str(number) for number in self.nodes}
        self.hinged_ends: set[tuple[int, str]] = set()
        for number, element in self.elements.items():
            if element["ends"] in (2.1, 3.0):
                self.hinged_ends.add((number, "a"))
            if element["ends"] in (2.2, 3.0):
                self.hinged_ends.add((number, "b"))
        self.springs: list[str] = []
        self._join_nodes()
        self.hinges = self._hinged_nodes()

    def _check_elements(self) -> None:
        for number, element in self.elements.items():
            for key in ("a", "b"):
                if int(element[key]) not in self.nodes:
                    raise ValueError(f"Element {number} needs a node that is missing")
            if self._length(element) < _SAME_PLACE:
                raise ValueError(f"Element {number} has no length")
            if element.get("ends") not in (1.0, 2.1, 2.2, 3.0):
                raise ValueError(
                    f"Element {number} has an unknown type; GE must be 1, 2a, 2b, or 3"
                )
            if not element.get("EA") or (
                not element.get("EI") and element["ends"] != 3.0
            ):
                raise ValueError(f"Element {number} needs EA and EI")
            if element.get("tendon"):
                self.notes.append(
                    f"NOT IMPORTED: THE TENDON of element {number}. MyFEM has no tendons "
                    "with a sag or an eccentricity."
                )
            if element.get("Mpl"):
                self.notes.append(
                    "Not imported: plastic moments. MyFEM needs W_pl and f_y for "
                    "plastic hinges."
                )

    def _theories(self) -> None:
        """Find the theory of each element, and of the whole model."""
        for element in self.elements.values():
            element["theory"] = int(element.get("theory", 0)) or self.theory
        found = {element["theory"] for element in self.elements.values()}
        self.second_order = bool(found & {SECOND_ORDER, THIRD_ORDER})
        if THIRD_ORDER in found:
            self.notes.append(
                "Third-order theory became second-order theory, which needs small "
                "displacements."
            )
        if self.second_order and found - {SECOND_ORDER, THIRD_ORDER}:
            self.notes.append(
                "MyFEM calculates all beams with second-order theory, STIFF only some "
                "of them."
            )

    def _drop_unused_nodes(self) -> None:
        used = {int(item[key]) for item in self.elements.values() for key in ("a", "b")}
        for number in [number for number in self.nodes if number not in used]:
            if any(self.nodes[number].get(key) for key in _FORCES):
                self.notes.append(f"Not imported: node {number}, which has no element.")
            del self.nodes[number]

    def _axis(self, element: Item) -> tuple[float, float]:
        start, end = (self.nodes[int(element[key])] for key in ("a", "b"))
        return end["x"] - start["x"], end["z"] - start["z"]

    def _length(self, element: Item) -> float:
        return math.hypot(*self._axis(element))

    def _stiffness(self) -> None:
        """Replace the stiffness of rigid elements, which is negative in STIFF."""
        items = list(self.elements.values())
        shortest = min(self._length(item) for item in items)
        bending = max(
            (item["EI"] for item in items if item.get("EI", 0.0) > 0),
            default=max(abs(item.get("EI", 0.0)) for item in items) or 1.0,
        )
        axial = max(
            [item["EA"] for item in items if item["EA"] > 0]
            + [12 * bending / shortest**2]
        )
        self.strongest = max(axial / shortest, 12 * bending / shortest**3)
        self.stiffest_turn = 4 * bending / shortest
        for item in items:
            if item.get("EI", 0.0) < 0 or item["EA"] < 0:
                self.notes.append(
                    f"Rigid elements are {_RIGID:.0f} times as stiff as the stiffest "
                    "other one."
                )
            if item.get("EI", 0.0) < 0:
                item["EI"] = _RIGID * bending
            elif not item.get("EI"):  # A truss member; only its own shape depends on it
                item["EI"] = bending
            if item["EA"] < 0:
                item["EA"] = _RIGID * axial

    def _join_nodes(self) -> None:
        """Turn nodes that share numbers into one node, hinges, or stiff springs."""
        numbers = sorted(self.nodes)
        joined: set[int] = set()
        for index, first in enumerate(numbers):
            if first in joined:
                continue
            for second in numbers[index + 1 :]:
                if second not in joined and self._join(first, second):
                    joined.add(second)

    def _join(self, first: int, second: int) -> bool:
        """Join two nodes; return whether the second one is no node of its own."""
        one, two = self.nodes[first], self.nodes[second]
        free = {
            move
            for move in _MOVES
            if one.get(move, 0.0) == two.get(move, 0.0) and one.get(move)
        }
        near = math.hypot(one["x"] - two["x"], one["z"] - two["z"]) < _SAME_PLACE
        if not near:
            if free:
                raise ValueError(
                    f"Nodes {first} and {second} are at different places but have common "
                    "degrees of freedom, which MyFEM cannot import"
                )
            return False
        if not free:
            return False
        if one.get("angle", 0.0) != two.get("angle", 0.0) or one.get("angle"):
            raise ValueError(
                f"Nodes {first} and {second} have common degrees of freedom and are "
                "turned, which MyFEM cannot import"
            )
        if any(one.get(f"{m}0", 0.0) != two.get(f"{m}0", 0.0) for m in _MOVES):
            self.notes.append(
                f"NOT IMPORTED: THE JUMP (u0, w0, j0) between nodes {first} and {second}."
            )
        same = {m for m in _MOVES if one.get(m, 0.0) == two.get(m, 0.0)}
        ends = [
            (number, key)
            for number, element in self.elements.items()
            for key in ("a", "b")
            if element[key] == second
        ]
        hinge = (
            {"u", "w"} <= same
            and len(ends) == 1
            and two.get("phi")
            and not (two.get("My") or two.get("kphi"))
        )
        if len(same) == 3 or hinge:
            if len(same) < 3:
                self.hinged_ends.update(ends)
            for key in ("Px", "Pz", "My", "ku", "kw", "kphi"):
                if two.get(key):
                    one[key] = one.get(key, 0.0) + two[key]
            for number, key in ends:
                self.elements[number][key] = first
            del self.nodes[second]
            return True
        options = [
            f"k_{_DOFS[move]}="
            + _value(
                _COUPLED
                * _KILO
                * (self.stiffest_turn if move == "phi" else self.strongest)
            )
            for move in _MOVES
            if move in free
        ]
        self.springs.append(
            f"spring C{len(self.springs) + 1} {first} {second} {' '.join(options)}"
        )
        self.notes.append(
            "Common degrees of freedom of two nodes at the same place became very stiff "
            "springs."
        )
        return False

    def _hinged_nodes(self) -> set[int]:
        """Return the nodes at which all ends are hinged."""
        ends: dict[int, list[bool]] = {}
        for number, element in self.elements.items():
            for key in ("a", "b"):
                ends.setdefault(int(element[key]), []).append(
                    (number, key) in self.hinged_ends
                )
        hinged = {number for number, hinges in ends.items() if all(hinges)}
        for number in hinged:
            node = self.nodes[number]
            if node.get("My"):
                self.notes.append(
                    f"Not imported: the moment at node {number}, which has only hinges."
                )
                del node["My"]
        return hinged

    def commands(self) -> list[str]:
        """Return the commands of the whole model."""
        self.cases: dict[str, None] = {}
        nodes = [
            f"node {number} x={_value(node['x'])} z={_value(node['z'])}"
            + (" hinge=true" if number in self.hinges else "")
            for number, node in self.nodes.items()
        ]
        properties, beams = self._beams()
        supports = [line for number in self.nodes for line in self._support(number)]
        loads = [line for number in self.nodes for line in self._node_loads(number)]
        for number, element in self.elements.items():
            loads += self._element_loads(number, element)
        factors = " ".join(f"{case}=1" for case in self.cases) or "loads=1"
        self.notes.append(
            "Units are free in STIFF. MyFEM assumed kN, m, and K. All loads act with the "
            "load factor 1."
        )
        return [
            "model 2D xz x=right z=down",
            *properties,
            *nodes,
            *beams,
            *supports,
            *self.springs,
            *loads,
            f"combination {_COMBINATION} {factors}",
            *self._bows(),
            *(["analysis order=2"] if self.second_order else []),
        ]

    def _beams(self) -> tuple[list[str], list[str]]:
        materials: dict[float, str] = {}
        sections: dict[tuple[float, ...], str] = {}
        beams = []
        for number, element in self.elements.items():
            alpha = element.get("alpha", 0.0)
            if self.second_order or not (element.get("T") or element.get("dT")):
                alpha = 0.0
            material = materials.setdefault(alpha, f"M{len(materials) + 1}")
            shear = 0.0
            if element["theory"] == SHEAR:
                shear = max(element.get("GAs", 0.0), 0.0) * _KILO / _G
            values = (
                element["EA"] * _KILO / _E,
                element["EI"] * _KILO / _E,
                shear,
            )
            section = sections.setdefault(values, f"Q{len(sections) + 1}")
            line = (
                f"beam {number} {int(element['a'])} {int(element['b'])} "
                f"material={material} section={section}"
            )
            for key, end in (("a", "start"), ("b", "end")):
                if (number, key) in self.hinged_ends and (
                    int(element[key]) not in self.hinges
                ):
                    line += f" release_{end}=Ry"
            bedding = element.get("bedding", 0.0)
            if bedding and element["theory"] == BEDDED:
                line += f" bedding_Dz={_value(bedding * _KILO)}"
            beams.append(line)
        lines = [
            f"material {name} E={_value(_E)} G={_value(_G)} nu={_NU} rho=0"
            + (f" alpha={_value(alpha)}" if alpha else "")
            for alpha, name in materials.items()
        ]
        for (area, inertia, shear), name in sections.items():
            other = _value(_OUT_OF_PLANE * inertia)
            lines.append(
                f"section {name} A={_value(area)} I_yy={_value(inertia)} I_zz={other} "
                f"I_T={other}" + (f" A_Vz={_value(shear)}" if shear else "")
            )
        return lines, beams

    def _support(self, number: int) -> list[str]:
        node = self.nodes[number]
        fixed, extra = [], []
        for move, dof in _DOFS.items():
            held = not node.get(move) and not (move == "phi" and number in self.hinges)
            fixed.append(f"{dof}={str(held).lower()}")
            moved, spring = node.get(f"{move}0", 0.0), node.get(f"k{move}", 0.0)
            if held and moved:
                extra.append(f"u_{dof}={_value(moved)}")
            if held or not spring:
                continue
            if move == "phi" and number in self.hinges:
                continue
            extra.append(f"k_{dof}={_value(spring * _KILO)}")
        if all(text.endswith("false") for text in fixed) and not extra:
            return []
        if node.get("angle"):
            extra.append(f"rotate_RY={_value(math.radians(node['angle']))}")
        return [" ".join([f"support {number}", *fixed, *extra])]

    def _case(self, name: str) -> str:
        self.cases[name] = None
        return f"case={name}"

    def _node_loads(self, number: int) -> list[str]:
        node = self.nodes[number]
        right, down = node.get("Px", 0.0), node.get("Pz", 0.0)
        # The forces act along the axes of a turned node.
        angle = math.radians(node.get("angle", 0.0))
        forces = {
            "FX": right * math.cos(angle) + down * math.sin(angle),
            "FZ": down * math.cos(angle) - right * math.sin(angle),
            "MY": node.get("My", 0.0),
        }
        return [
            f"load node {number} direction={direction} value={_value(value * _KILO)} "
            + self._case("loads")
            for direction, value in forces.items()
            # Turning leaves rounding errors.
            if abs(value) > 1e-12 * max(abs(right), abs(down)) or direction == "MY"
            if value
        ]

    def _element_loads(self, number: int, element: Item) -> list[str]:
        lines = []

        def add(direction: str, first: float, last: float, case: str, more="") -> None:
            if first or last:
                lines.append(
                    f"load distributed {number} direction={direction}{more} "
                    f"value_start={_value(first * _KILO)} "
                    f"value_end={_value(last * _KILO)} {self._case(case)}"
                )

        def get(key: str) -> float:
            return element.get(key, 0.0)

        across, down = (part / self._length(element) for part in self._axis(element))
        pairs = {
            key: [get(key) + get(f"{key}{end}") for end in (1, 2)]
            for key in ("qx", "qz", "gx", "gz")
        }
        if self.second_order and any(
            get(f"{key}{end}") for key in pairs for end in (1, 2)
        ):
            self.notes.append(
                f"The linear loads of element {number} are imported, although STIFF "
                "ignores them in second-order theory."
            )
        along = pairs["qx"]
        add("FX", *(g + across * q for g, q in zip(pairs["gx"], along)), "loads")
        add("FZ", *(g + down * q for g, q in zip(pairs["gz"], along)), "loads")
        add("Fz", *pairs["qz"], "loads")
        add("FZ", get("dead"), get("dead"), "dead")
        add("FZ", get("snow"), get("snow"), "snow", " reference=projected")
        add("Fz", get("wind"), get("wind"), "wind")
        if get("alpha") and (get("T") or get("dT")):
            if self.second_order:
                self.notes.append(
                    "Not imported: temperature. STIFF ignores it in second-order theory."
                )
                return lines
            options = f" uniform={_value(get('T'))}" if get("T") else ""
            if get("dT"):
                if get("height") <= 0:
                    raise ValueError(f"Element {number} needs h for its temperature")
                options += f" gradient_z={_value(get('dT') / get('height'))}"
            lines.append(f"load temperature {number}{options} {self._case('loads')}")
        return lines

    def _bows(self) -> list[str]:
        """Return the initial bows; they only act in second-order theory."""
        lines = []
        for number, element in self.elements.items():
            if element["theory"] not in (SECOND_ORDER, THIRD_ORDER):
                continue
            if element.get("sway"):
                self.notes.append(
                    f"NOT IMPORTED: THE INITIAL ROTATION psi0 of element {number}. Use "
                    "'imperfection sway' for the whole structure."
                )
            if not element.get("bow"):
                continue
            across, down = (
                part / self._length(element) for part in self._axis(element)
            )
            # Both parts together are perpendicular to the beam.
            for direction, size in (("DX", -down), ("DZ", across)):
                if abs(size) > 1e-9:
                    lines.append(
                        f"imperfection bow {number} direction={direction} "
                        f"value={_value(size * element['bow'])}"
                    )
        return lines
