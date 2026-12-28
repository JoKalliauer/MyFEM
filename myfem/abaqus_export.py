# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-27

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-27 14:50 CET: Claude Opus 5.6: Writes input files (.inp) for Abaqus
# 2026-12-27 15:14 CET: Claude Opus 5.6: Writes plane elements for 2D models, and quadratic ones for shear
# 2026-12-28 23:47 CET: Claude Opus 5.6: Refuses rigid beams

"""Write a model as an input file (.inp) for Abaqus/Standard, in SI units.

Every load combination becomes a step. Spatial models keep the coordinates of MyFEM; the
first axis n1 of a beam in Abaqus is then the local y axis of MyFEM, and n2 is local z.
Plane elements of Abaqus always lie in x-y, so an x-z model is turned: y = -z of MyFEM.
"""

import math
import re
from collections.abc import Iterable
from itertools import pairwise

from myfem.distributed_loads import with_global_loads
from myfem.node_hinges import with_held_plane, with_node_hinges
from myfem.structural_options import analysis_order, is_planar
from myfem.transform import Vector, local_axes, support_axes
from myfem.varying_sections import section_at, section_names

GRAVITY = 9.81  # m/s², because Abaqus needs a mass density
_DOFS = ("DX", "DY", "DZ", "RX", "RY", "RZ")
_FORCES = ("FX", "FY", "FZ", "MX", "MY", "MZ")
_RELEASES = {"Ry": "M1", "Rz": "M2", "Rx": "T"}
_FOUNDATIONS = {"DX": "FX", "DY": "FY", "DZ": "FZ", "Dy": "F1", "Dz": "F2"}
_TOLERANCE = 1e-9
# Elements per beam. Loads or sections that vary are constant in each element of
# Abaqus, so these beams need more.
_ELEMENTS, _FINE = 10, 40
# Names in the x-y plane for those in the x-z plane, after a turn about x
_TURNED = {
    "DY": "DZ",
    "DZ": "DY",
    "RY": "RZ",
    "RZ": "RY",
    "FY": "FZ",
    "FZ": "FY",
    "MY": "MZ",
    "MZ": "MY",
    "Dy": "Dz",
    "Dz": "Dy",
    "Ry": "Rz",
    "Rz": "Ry",
}
_OUTSIDE = {"DZ", "RX", "RY", "Dz", "Rx", "Ry"}  # of the x-y plane
# A beam that is rigid in shear in one of two directions
_RIGID_IN_SHEAR = 1e4


def abaqus_text(model: dict[str, object], flat: bool = False) -> tuple[str, list[str]]:
    """Return the input file for all load combinations, and notes for the user.

    ``flat`` asks for plane elements, which need a model that stays in its plane.
    A ``ValueError`` names what this export cannot represent.
    """
    planar = flat and is_planar(model, str(model["view_plane"]))
    writer = _Writer(model, planar)
    if flat and not planar:
        writer.notes.append(
            "The model leaves its plane, so the file has spatial elements."
        )
    elif planar and model["view_plane"] == "xz":
        writer.notes.append(
            "Plane elements of Abaqus lie in x-y: its y is -z of MyFEM, and its moments "
            "about z are those about y."
        )
    return writer.text(), writer.notes


def _in_xy(model: dict) -> dict:
    """Return a plane model in x-y, without anything that acts out of the plane."""
    turn = _TURNED if model["view_plane"] == "xz" else {}

    def named(values: dict) -> dict:
        items = ((turn.get(key, key), value) for key, value in values.items())
        return {key: value for key, value in items if key not in _OUTSIDE}

    def listed(names: list[str]) -> list[str]:
        return [
            turn.get(name, name)
            for name in names
            if turn.get(name, name) not in _OUTSIDE
        ]

    def moved(place: list[float]) -> list[float]:
        x, y, z = map(float, place)
        return [x, -z, y] if turn else [x, y, z]

    nodes = []
    for node in model["nodes"]:
        place = moved([node[axis] for axis in "xyz"])
        nodes.append(
            {
                **node,
                **dict(zip("xyz", place, strict=True)),
                "held_directions": listed(node.get("held_directions", [])),
            }
        )
    beams = []
    for beam in model["beams"]:
        beam = {**beam, "bedding": named(beam.get("bedding", {}))}
        for end in ("start", "end"):
            beam[f"releases_{end}"] = listed(beam.get(f"releases_{end}", []))
            if beam.get(f"offset_{end}"):
                beam[f"offset_{end}"] = moved(beam[f"offset_{end}"])
        beams.append(beam)
    supports = []
    for support in model["supports"]:
        support = named(support)
        for key in ("displacements", "rotation", "springs"):
            support[key] = named(support.get(key, {}))
        if turn and "DY" in support["displacements"]:
            support["displacements"]["DY"] *= -1
        supports.append(support)
    loads = []
    for load in model["loads"]:
        direction = turn.get(load["direction"], load["direction"])
        load = {**load, "direction": direction}
        if turn and direction == "FY":
            for key in ("value", "value_start", "value_end", "factor"):
                if key in load:
                    load[key] = -load[key]
        loads.append(load)
    springs = [
        {**spring, "springs": named(spring["springs"])}
        for spring in model.get("springs", [])
    ]
    return {
        **model,
        "nodes": nodes,
        "beams": beams,
        "supports": supports,
        "loads": loads,
        "springs": springs,
    }


def _refuse(condition: object, text: str) -> None:
    if condition:
        raise ValueError(text)


def _value(value: float) -> str:
    """Return a number that Abaqus reads as floating-point."""
    text = format(value + 0.0, ".12g")
    return text if any(sign in text for sign in ".e") else f"{text}."


def _row(*values: object) -> str:
    return ", ".join(
        _value(value) if isinstance(value, float) else str(value) for value in values
    )


def _labels(names: Iterable[str]) -> dict[str, str]:
    """Return a different label for each name; Abaqus ignores upper and lower case."""
    result: dict[str, str] = {}
    used: set[str] = set()
    for name in names:
        label = re.sub(r"[^A-Za-z0-9_-]", "_", name)
        if not label[:1].isalpha():
            label = f"ID-{label}"
        label = base = label[:60]
        number = 1
        while label.upper() in used:
            number += 1
            label = f"{base}-{number}"
        used.add(label.upper())
        result[name] = label
    return result


class _Writer:
    """Divide the beams into elements and collect the lines of the file."""

    def __init__(self, model: dict, flat: bool) -> None:
        self.notes: list[str] = []
        self._reject_unsupported(model)
        self.order = analysis_order(model)
        self.model = with_global_loads(with_node_hinges(with_held_plane(model)))
        self.flat = flat
        # Section values for bending about n1 and n2, and for shear along n2 and n1
        self.inertias, self.areas = ("I_yy", "I_zz"), ("A_Vz", "A_Vy")
        if flat:
            if model["view_plane"] == "xy":
                self.inertias, self.areas = ("I_zz", "I_yy"), ("A_Vy", "A_Vz")
            self.areas = self.areas[:1]
            self.model = _in_xy(self.model)
        self.materials = {item["id"]: item for item in self.model["materials"]}
        self.sections = {item["id"]: item for item in self.model["sections"]}
        self.nodes: list[Vector] = []
        self.numbers: dict[str, int] = {}
        for node in self.model["nodes"]:
            self.numbers[node["id"]] = self._add_node(
                (float(node["x"]), float(node["y"]), float(node["z"]))
            )
        self.node_labels = _labels(self.numbers)
        beams = [beam["id"] for beam in self.model["beams"]]
        springs = [spring["id"] for spring in self.model.get("springs", [])]
        self.labels = _labels([*beams, *springs])
        self.count = 0  # of elements
        # Parts of each beam: element number, begin, and end in m from its start
        self.parts: dict[str, list[tuple[int, float, float]]] = {}
        self.joints: dict[str, list[tuple[float, int]]] = {}
        self.axes: dict[str, tuple[Vector, Vector, Vector]] = {}
        self.elements: list[str] = []
        self.properties: list[str] = []
        self.normals: list[str] = []
        self.releases: list[str] = []
        self.arms: list[str] = []
        self.foundations: list[str] = []
        self.supports = {item["node"]: item for item in self.model["supports"]}
        for beam in self.model["beams"]:
            self._beam(beam)
        self.boundaries: list[str] = []
        self.moved: list[str] = []
        self.transforms: list[str] = []
        self._supports()
        self._springs()
        self._mention()

    def _reject_unsupported(self, model: dict) -> None:
        _refuse(not model["beams"], "The model has no beams.")
        _refuse(
            not model["load_combinations"],
            "The model has no load combination. Envelopes are not exported.",
        )
        _refuse(model.get("imperfections"), "Imperfections are not exported.")
        _refuse(model.get("stages"), "Construction stages are not exported.")
        _refuse(
            model.get("analysis", {}).get("plastic"), "Plastic hinges are not exported."
        )
        kinds = {
            "beam_temperature": "Temperature is not exported.",
            "beam_prestress": "Prestress is not exported.",
            "beam_jump": "Jumps and kinks in beams are not exported.",
        }
        for load in model["loads"]:
            _refuse(load["type"] in kinds, kinds.get(load["type"], ""))
        for beam in model["beams"]:
            for key in (
                "tension_only",
                "compression_only",
                "springs_start",
                "springs_end",
                "rigid",
            ):
                _refuse(beam.get(key), f"Beam {beam['id']}: {key} is not exported.")

    def _mention(self) -> None:
        if self.model.get("envelopes"):
            self.notes.append("Envelopes are not exported, only load combinations.")
        analysis = self.model.get("analysis", {})
        if analysis.get("buckling") or analysis.get("vibration"):
            self.notes.append(
                "Buckling loads and natural frequencies are not requested in the file."
            )
        if self.order == 2:
            self.notes.append(
                "Abaqus calculates with large deformations (NLGEOM), which is third-order "
                "theory. The results differ from second-order theory if rotations are "
                "large."
            )
        if len(self.nodes) > 1000:
            self.notes.append(
                f"The file has {len(self.nodes)} nodes. The Learning Edition of Abaqus "
                "calculates only 1000."
            )

    def _add_node(self, place: Vector) -> int:
        self.nodes.append(place)
        return len(self.nodes)

    # Beams

    def _beam(self, beam: dict) -> None:
        name = beam["id"]
        ends = [
            self._end(self.numbers[beam[f"node_{end}"]], beam.get(f"offset_{end}"))
            for end in ("start", "end")
        ]
        start, stop = (self.nodes[number - 1] for number in ends)
        length = math.dist(start, stop)
        axes = local_axes(start, stop)
        if self.flat:  # Abaqus fixes n1; the second axis stays in the plane.
            axes = axes[0], (0.0, 0.0, -1.0), (-axes[0][1], axes[0][0], 0.0)
        self.axes[name] = axes
        own = [load for load in self.model["loads"] if load.get("beam") == name]
        given = [self.sections[item] for item in section_names(beam)]
        soft = any(map(self._shear, given))
        varying = "section_end" in beam or any(
            load["type"] == "beam_distributed"
            and load["value_start"] != load["value_end"]
            for load in own
        )
        places = _places(own, length, _FINE if varying else _ELEMENTS)

        def add(place: float) -> int:
            share = place / length
            return self._add_node(
                tuple(a + share * (b - a) for a, b in zip(start, stop, strict=True))
            )

        chain = [ends[0], *map(add, places[1:-1]), ends[1]]
        self.joints[name] = list(zip(places, chain, strict=True))
        first = self.count + 1
        kind = f"B{2 if self.flat else 3}{2 if soft else 3}"
        self.elements.append(f"*ELEMENT, TYPE={kind}, ELSET={self.labels[name]}")
        self.parts[name] = []
        for (begin, end), nodes in zip(pairwise(places), pairwise(chain), strict=True):
            self.count += 1
            if soft:  # These elements have a node in the middle.
                nodes = nodes[0], add((begin + end) / 2), nodes[1]
            self.elements.append(_row(self.count, *nodes))
            self.parts[name].append((self.count, begin, end))
        self._properties(beam, given, length)
        # Without them, Abaqus rounds the corner between beams that differ by less
        # than 20 degrees.
        normal = self.axes[name][2]
        self.normals += [_row(first, chain[0], *normal)]
        self.normals += [_row(self.count, chain[-1], *normal)]
        self._release(beam, first)
        for direction, stiffness in beam.get("bedding", {}).items():
            _refuse(
                direction not in _FOUNDATIONS,
                f"Beam {name}: bedding_{direction} is not exported.",
            )
            kind = _FOUNDATIONS[direction]
            if self.flat and direction == "Dy":
                kind = "F2"
            self.foundations.append(_row(self.labels[name], kind, float(stiffness)))

    def _end(self, node: int, offset: list[float] | None) -> int:
        """Return the node at a beam end; an offset gets one on a rigid arm."""
        if not offset or not any(offset):
            return node
        place = tuple(
            a + float(b) for a, b in zip(self.nodes[node - 1], offset, strict=True)
        )
        number = self._add_node(place)
        self.arms.append(f"BEAM, {number}, {node}")
        return number

    def _shear(self, section: dict) -> bool:
        return any(section.get(key) for key in self.areas)

    def _properties(self, beam: dict, given: list[dict], length: float) -> None:
        name = beam["id"]
        material = self.materials[beam["material"]]
        if len(given) == 1:
            self._section(self.labels[name], given[0], material, self.axes[name][1])
            return
        for number, begin, end in self.parts[name]:
            label = f"{self.labels[name]}-S{number}"
            self.properties += [f"*ELSET, ELSET={label}", str(number)]
            section = section_at(given, (begin + end) / 2 / length)
            self._section(label, section, material, self.axes[name][1])

    def _section(self, label: str, section: dict, material: dict, y: Vector) -> None:
        density = _value(material["rho"] / GRAVITY)
        self.properties += [
            f"*BEAM GENERAL SECTION, ELSET={label}, SECTION=GENERAL, DENSITY={density}",
            _row(
                *(float(section[key]) for key in ("A", self.inertias[0])),
                0.0,
                *(float(section[key]) for key in (self.inertias[1], "I_T")),
            ),
            _row(*y),
            _row(
                float(material["E"]),
                float(material["G"]),
                *([float(material["alpha"])] if material.get("alpha") else []),
            ),
        ]
        if self._shear(section):
            across = [
                material["G"] * (section.get(key) or _RIGID_IN_SHEAR * section["A"])
                for key in self.areas
            ]
            if self.flat:
                across *= 2  # Abaqus reads the second value, but does not need it.
            # The last value switches off a correction for coarse meshes.
            self.properties += ["*TRANSVERSE SHEAR STIFFNESS", _row(*across, 0.0)]

    def _release(self, beam: dict, first: int) -> None:
        for key, element, end in (
            ("releases_start", first, "S1"),
            ("releases_end", self.count, "S2"),
        ):
            released = beam.get(key, [])
            _refuse(
                set(released) - set(_RELEASES),
                f"Beam {beam['id']}: only rotations can be released.",
            )
            codes = [code for dof, code in _RELEASES.items() if dof in released]
            if self.flat:
                codes = ["M1"] if codes else []
            if codes:
                code = "ALLM" if len(codes) == 3 else "-".join(codes)
                self.releases.append(_row(element, end, code))

    # Supports and springs

    def _supports(self) -> None:
        held = {
            node["id"]: node.get("held_directions", []) for node in self.model["nodes"]
        }
        for name, number in self.numbers.items():
            label = self.node_labels[name]
            support = self.supports.get(name, {})
            axes = support_axes(support)
            turned = any(support.get("rotation", {}).values())
            fixed = {dof for dof in _DOFS if support.get(dof)}
            extra = set(held[name]) - fixed
            springs = support.get("springs", {})
            if turned:
                _refuse(
                    any(not _keeps(axes, dof) for dof in extra)
                    and not {"RX", "RY", "RZ"} <= extra | fixed,
                    f"Support {name}: an inclined support at a hinged node is not "
                    "exported.",
                )
                self.transforms += [
                    f"*TRANSFORM, NSET={label}, TYPE=R",
                    _row(*axes[0], *axes[1]),
                ]
            moved = support.get("displacements", {})
            for index, dof in enumerate(_DOFS, 1):
                if dof in fixed or dof in extra:
                    self.boundaries.append(_row(label, index, index))
                if moved.get(dof):
                    self.moved.append(_row(label, index, index, float(moved[dof])))
            if springs:
                self._ground_springs(label, number, springs, axes if turned else None)

    def _ground_springs(
        self, label: str, number: int, springs: dict, axes: tuple | None
    ) -> None:
        orientation = ""
        if axes:
            orientation = f", ORIENTATION=AXES-{label}"
            self.properties += [
                f"*ORIENTATION, NAME=AXES-{label}",
                _row(*axes[0], *axes[1]),
                "1, 0.",
            ]
        for dof, stiffness in springs.items():
            self._spring_element(
                f"SPRING-{label}-{dof}",
                "SPRING1",
                (number,),
                str(_DOFS.index(dof) + 1),
                stiffness,
                orientation,
            )

    def _spring_element(
        self,
        label: str,
        kind: str,
        nodes: tuple[int, ...],
        directions: str,
        stiffness: float,
        orientation: str = "",
    ) -> None:
        self.count += 1
        self.elements += [
            f"*ELEMENT, TYPE={kind}, ELSET={label}",
            _row(self.count, *nodes),
        ]
        self.properties += [
            f"*SPRING, ELSET={label}{orientation}",
            directions,
            _value(float(stiffness)),
        ]

    def _springs(self) -> None:
        for spring in self.model.get("springs", []):
            name = spring["id"]
            nodes = tuple(
                self.numbers[spring[f"node_{end}"]] for end in ("start", "end")
            )
            apart = (
                math.dist(*(self.nodes[number - 1] for number in nodes)) > _TOLERANCE
            )
            for direction, stiffness in spring["springs"].items():
                label = f"{self.labels[name]}-{direction}"
                if direction == "axial":
                    self._spring_element(label, "SPRINGA", nodes, "", stiffness)
                    continue
                _refuse(
                    apart and direction[0] == "D",
                    f"Spring {name}: {direction} between nodes at different places is not "
                    "exported.",
                )
                dof = _DOFS.index(direction) + 1
                self._spring_element(
                    label, "SPRING2", nodes, f"{dof}, {dof}", stiffness
                )

    # Loads

    def _loads(self, factors: dict[str, float]) -> tuple[list[str], list[str]]:
        """Return the lines for forces at nodes and for loads per length."""
        nodal: dict[int, list[float]] = {}
        spread: dict[tuple[int, str], float] = {}
        for load in self.model["loads"]:
            factor = factors.get(load["case"], 0.0)
            if not factor:
                continue
            kind = load["type"]
            if kind == "self_weight":
                self._weight(load, factor, spread)
            elif kind == "beam_distributed":
                self._line_load(load, factor, spread)
            else:
                number = (
                    self.numbers[load["node"]]
                    if kind == "node"
                    else self._load_node(load)
                )
                forces = nodal.setdefault(number, [0.0] * 6)
                forces[_FORCES.index(load["direction"])] += factor * load["value"]
        turned = {
            self.numbers[name]: support_axes(support)
            for name, support in self.supports.items()
            if any(support.get("rotation", {}).values())
        }
        lines = []
        for number, forces in sorted(nodal.items()):
            if number in turned:
                forces = [
                    sum(a * b for a, b in zip(axis, part, strict=True))
                    for part in (forces[:3], forces[3:])
                    for axis in turned[number]
                ]
            size = max(map(abs, forces))
            lines += [
                _row(number, dof, value)
                for dof, value in enumerate(forces, 1)
                if abs(value) > 1e-12 * size
            ]
        return lines, [
            _row(number, direction, value)
            for (number, direction), value in sorted(spread.items())
            if value
        ]

    def _load_node(self, load: dict) -> int:
        """Return the node for a load on a beam."""
        joints = self.joints[load["beam"]]
        index = min(
            range(len(joints)), key=lambda i: abs(joints[i][0] - load["position"])
        )
        ends = {0: "releases_start", len(joints) - 1: "releases_end"}
        beam = next(b for b in self.model["beams"] if b["id"] == load["beam"])
        _refuse(
            load["direction"][0] == "M" and index in ends and beam.get(ends[index]),
            f"Beam {load['beam']}: a moment at a hinge is not exported.",
        )
        return joints[index][1]

    def _weight(
        self, load: dict, factor: float, spread: dict[tuple[int, str], float]
    ) -> None:
        for beam in self.model["beams"]:
            rho = self.materials[beam["material"]]["rho"]
            given = [self.sections[item] for item in section_names(beam)]
            length = self.parts[beam["id"]][-1][2]
            for number, begin, end in self.parts[beam["id"]]:
                area = section_at(given, (begin + end) / 2 / length)["A"]
                key = number, f"P{load['direction'][1]}"
                spread[key] = (
                    spread.get(key, 0.0) + factor * load["factor"] * rho * area
                )

    def _line_load(
        self, load: dict, factor: float, spread: dict[tuple[int, str], float]
    ) -> None:
        begin, end = load["position_start"], load["position_end"]
        first, last = load["value_start"], load["value_end"]
        for number, start, stop in self.parts[load["beam"]]:
            middle = (start + stop) / 2
            if begin < middle < end:
                share = (middle - begin) / (end - begin)
                key = number, f"P{load['direction'][1]}"
                spread[key] = spread.get(key, 0.0) + factor * (
                    first + share * (last - first)
                )

    # File

    def text(self) -> str:
        """Return the whole file."""
        lines = [
            "*HEADING",
            "Exported from MyFEM. Units: N, m, kg, s",
            "** Results must be verified by a qualified person.",
            "*NODE",
            *(
                _row(number, *(place[:2] if self.flat else place))
                for number, place in enumerate(self.nodes, 1)
            ),
        ]
        for name, number in self.numbers.items():
            lines += [f"*NSET, NSET={self.node_labels[name]}", str(number)]
        lines += self.elements + self.properties
        for title, rows in (
            ("*NORMAL, TYPE=ELEMENT", self.normals),
            ("*RELEASE", self.releases),
            ("*MPC", self.arms),
            ("*FOUNDATION", self.foundations),
        ):
            if rows:
                lines += [title, *rows]
        lines += self.transforms
        if self.boundaries:
            lines += ["*BOUNDARY", *self.boundaries]
        combinations = self.model["load_combinations"]
        steps = _labels(item["id"] for item in combinations)
        for item in combinations:
            lines += self._step(steps[item["id"]], item["cases"])
        return "\n".join(lines) + "\n"

    def _step(self, name: str, factors: dict[str, float]) -> list[str]:
        _refuse(
            any(isinstance(factor, (list, dict)) for factor in factors.values()),
            "Envelopes are not exported. Use load combinations.",
        )
        nodal, spread = self._loads(factors)
        # Linear steps are independent; the others replace the loads before them.
        new = ", OP=NEW" if self.order > 1 else ""
        if self.order > 1:
            lines = [
                f"*STEP, NAME={name}, NLGEOM=YES, INC=1000",
                "*STATIC",
                "0.1, 1., 1e-08, 1.",
            ]
        else:
            lines = [f"*STEP, NAME={name}, PERTURBATION", "*STATIC"]
        if self.moved:
            lines += ["*BOUNDARY", *self.moved]
        for title, rows in (("*CLOAD", nodal), ("*DLOAD", spread)):
            if rows or new:
                lines += [f"{title}{new}", *rows]
        return [
            *lines,
            "*OUTPUT, FIELD",
            "*NODE OUTPUT",
            "U, UR, RF, RM, CF, CM",
            "*ELEMENT OUTPUT",
            "SF, SE",
            "*NODE PRINT, GLOBAL=YES",
            "U",
            "*NODE PRINT, GLOBAL=YES",
            "RF",
            "*EL PRINT, POSITION=NODES",
            "SF, SM",
            "*END STEP",
        ]


def _keeps(axes: tuple, dof: str) -> bool:
    """Return whether a direction stays the same in turned axes."""
    index = "XYZ".index(dof[1])
    return abs(axes[index][index] - 1) < _TOLERANCE


def _places(loads: list[dict], length: float, parts: int) -> list[float]:
    """Divide a beam, also at point loads and at the ends of distributed loads."""
    cuts = {0.0, length}
    for load in loads:
        if load["type"] == "beam_point":
            cuts.add(float(load["position"]))
        elif load["type"] == "beam_distributed":
            cuts |= {float(load["position_start"]), float(load["position_end"])}
    kept: list[float] = []
    for place in sorted(cuts):
        if not kept or place - kept[-1] > _TOLERANCE * length:
            kept.append(place)
    kept[-1] = length
    places = [0.0]
    for begin, end in pairwise(kept):
        count = max(1, math.ceil((end - begin) / length * parts - _TOLERANCE))
        places += [begin + (end - begin) * step / count for step in range(1, count)]
        places.append(end)
    return places
