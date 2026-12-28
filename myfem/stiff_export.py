# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-26

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-26 11:45 CET: Claude Opus 5.6: Writes input files for STIFF
# 2026-12-26 12:03 CET: Claude Opus 5.6: Rejects construction stages
# 2026-12-26 16:06 CET: Claude Opus 5.6: Adds third-order theory (large deformations)
# 2026-12-26 20:03 CET: Claude Opus 5.6: Refuses jumps and kinks in beams
# 2026-12-28 23:47 CET: Claude Opus 5.6: Refuses rigid beams

"""Write plane models as input files (.xlsx) for STIFF 2D of TU Munich.

STIFF reads them with its button Import. Neither Excel nor STIFF is needed for writing.
"""

import math
from itertools import pairwise

from myfem.stiff_format import (
    BEDDED,
    ELEMENT_COLUMNS,
    ELEMENTS,
    ENDS,
    FIRST_ELEMENT,
    FIRST_NODE,
    FIRST_ORDER,
    MOST_ITEMS,
    NODE_COLUMNS,
    NODES,
    SECOND_ORDER,
    SETUP,
    SETUP_VALUES,
    SHEAR,
    STEP_NAMES,
    STEPS,
    THEORY,
    titles,
)
from myfem.structural_options import JUMP_LOAD, analysis_order
from myfem.xlsx import Sheet, write_xlsx

_KILO = 1000.0
_ALPHA = 1.2e-5  # for prestress, if the material has none
_TOLERANCE = 1e-9


def stiff_file(model: dict[str, object], combination: dict[str, object]) -> bytes:
    """Return the file for one load combination, whose factors are in the loads.

    A ``ValueError`` names what STIFF or this export cannot represent.
    """
    return write_xlsx(_sheets(_Writer(model, combination)))


def _refuse(condition: object, text: str) -> None:
    if condition:
        raise ValueError(text)


class _Plane:
    """Names of the plane directions; both views become x to the right, z down."""

    def __init__(self, view: str) -> None:
        xz = view == "xz"
        self.normal, self.vertical = ("y", "z") if xz else ("z", "y")
        self.turn = "Y" if xz else "Z"
        self.moves = {"X": "u", ("Z" if xz else "Y"): "w"}
        self.hinge = "Ry" if xz else "Rz"
        self.across = "z" if xz else "y"
        self.inertia = "I_yy" if xz else "I_zz"
        self.shear = "A_Vz" if xz else "A_Vy"
        # Upwards is positive in the x-y view.
        self.sign = 1.0 if xz else -1.0

    def side(self, cosine: float) -> float:
        """Return 1 if the local axis across a beam is the one of STIFF, else -1.

        STIFF turns its axis with the beam. In the x-y view, local y points up for
        beams in both directions.
        """
        return 1.0 if self.sign > 0 or cosine < -_TOLERANCE else -1.0

    def force(self, direction: str, value: float) -> tuple[float, float, float]:
        """Return the force to the right, the force down, and the moment."""
        kind, axis = direction
        if kind == "M" and axis == self.turn:
            return 0.0, 0.0, value
        _refuse(kind == "M" or axis not in self.moves, "A load acts out of the plane.")
        if self.moves[axis] == "u":
            return value, 0.0, 0.0
        return 0.0, self.sign * value, 0.0


def _by_id(records: list[dict]) -> dict[str, dict]:
    return {record["id"]: record for record in records}


class _Writer:
    """Collect the rows for nodes and elements by the names of ``stiff_format``."""

    def __init__(self, model: dict, combination: dict) -> None:
        self.model = model
        self.plane = _Plane(model.get("view_plane", "xz"))
        self.factors = combination["cases"]
        order = analysis_order(model)
        if order == 3:
            raise ValueError(
                "The STIFF export does not support third-order theory. Use order=2"
            )
        self.second_order = order == 2
        self.nodes: list[dict[str, float]] = []
        self.elements: list[dict[str, float | str]] = []
        self.numbers: dict[str, int] = {}
        self._reject_unsupported()
        self.loads = [load for load in model["loads"] if self.factors.get(load["case"])]
        self.hinged = {node["id"] for node in model["nodes"] if node.get("hinge")}
        used = {
            beam[key] for beam in model["beams"] for key in ("node_start", "node_end")
        }
        for node in model["nodes"]:
            if node["id"] in used:
                self.numbers[node["id"]] = self._add_node(
                    node["x"], self.plane.sign * node[self.plane.vertical]
                )
        for support in model["supports"]:
            if support["node"] in used:
                self._support(support)
        materials, sections = _by_id(model["materials"]), _by_id(model["sections"])
        for beam in model["beams"]:
            _refuse(
                beam.get("material") not in materials
                or beam.get("section") not in sections,
                f"Beam {beam['id']} needs a defined material and cross section.",
            )
            self._beam(beam, materials[beam["material"]], sections[beam["section"]])
        for load in self.loads:
            if load["type"] == "node" and load["node"] in used:
                self._push(
                    self.numbers[load["node"]],
                    self.plane.force(load["direction"], load["value"]),
                    self.factors[load["case"]],
                )
        self._constant_loads()
        self._turn_loads()
        self._hold_hinged_nodes()
        for name, items in (("nodes", self.nodes), ("elements", self.elements)):
            _refuse(
                len(items) > MOST_ITEMS,
                f"STIFF has room for {MOST_ITEMS} {name}, but {len(items)} are needed. "
                "Point loads and partial loads divide a beam into several elements.",
            )

    def _reject_unsupported(self) -> None:
        model, plane = self.model, self.plane
        _refuse(not model["beams"], "The model has no beams.")
        _refuse(
            len({round(node[plane.normal], 9) for node in model["nodes"]}) > 1,
            f"STIFF is plane, but the nodes have different {plane.normal} coordinates.",
        )
        _refuse(model.get("imperfections"), "Imperfections are not exported.")
        _refuse(model.get("stages"), "Construction stages are not exported.")
        _refuse(model.get("springs"), "Springs between nodes are not exported.")
        _refuse(
            any(load["type"] == JUMP_LOAD for load in model["loads"]),
            "Jumps and kinks in beams are not exported.",
        )
        _refuse(
            model.get("analysis", {}).get("plastic"), "Plastic hinges are not exported."
        )
        _refuse(
            any(isinstance(factor, (list, dict)) for factor in self.factors.values()),
            "Envelopes are not exported. Use load combinations.",
        )
        for beam in model["beams"]:
            for key in (
                *(
                    "tension_only",
                    "compression_only",
                    "section_end",
                    "sections_between",
                    "rigid",
                ),
                *("springs_start", "springs_end", "offset_start", "offset_end"),
            ):
                _refuse(beam.get(key), f"Beam {beam['id']}: {key} is not exported.")

    def _add_node(self, x: float, z: float) -> int:
        number = len(self.nodes) + 1
        # Every free direction has a number of its own.
        free = {name: 3 * number - 2 + i for i, name in enumerate(("u", "w", "phi"))}
        self.nodes.append({"number": number, "x": x, "z": z, **free})
        return number

    def _push(
        self, number: int, forces: tuple[float, float, float], factor: float
    ) -> None:
        node = self.nodes[number - 1]
        for name, value in zip(("Px", "Pz", "My"), forces, strict=True):
            node[name] = node.get(name, 0.0) + value * factor / _KILO

    def _support(self, support: dict) -> None:
        plane, node = self.plane, self.nodes[self.numbers[support["node"]] - 1]
        name = f"Support {support['node']}"
        turns = {k: v for k, v in support.get("rotation", {}).items() if v}
        _refuse(
            set(turns) - {f"R{plane.turn}"}, f"{name} is inclined out of the plane."
        )
        if turns:
            node["angle"] = math.degrees(turns[f"R{plane.turn}"])
        dofs = {f"D{axis}": move for axis, move in plane.moves.items()}
        dofs[f"R{plane.turn}"] = "phi"
        for dof, move in dofs.items():
            spring = support.get("springs", {}).get(dof)
            if spring:
                node[f"k{move}"] = spring / _KILO
            elif support[dof]:
                node[move] = 0
                moved = support.get("displacements", {}).get(dof)
                if moved:
                    node[f"{move}0"] = moved * (plane.sign if move == "w" else 1.0)

    def _beam(self, beam: dict, material: dict, section: dict) -> None:
        plane, name, length = self.plane, beam["id"], beam["length"]
        ends = [beam["node_start"], beam["node_end"]]
        released = [
            set(beam.get(key, [])) & {"Dx", "Dy", "Dz", plane.hinge}
            for key in ("releases_start", "releases_end")
        ]
        _refuse(
            any(release - {plane.hinge, f"D{plane.normal}"} for release in released),
            f"Beam {name}: only hinges can be released.",
        )
        hinges = [
            plane.hinge in release or node in self.hinged
            for release, node in zip(released, ends, strict=True)
        ]
        start, end = (self.nodes[self.numbers[node] - 1] for node in ends)
        cosine, sine = ((end[key] - start[key]) / length for key in ("x", "z"))
        base = self._stiffness(beam, material, section, cosine)
        own = [load for load in self.loads if load.get("beam") == name]
        places = _places(own, length)
        chain = [self.numbers[ends[0]]]
        chain += [
            self._add_node(start["x"] + cosine * place, start["z"] + sine * place)
            for place in places[1:-1]
        ]
        chain.append(self.numbers[ends[1]])
        for load in own:
            if load["type"] == "beam_point":
                self._point_load(load, places, chain, hinges)
        last = len(places) - 2
        for part, (begin, stop) in enumerate(pairwise(places)):
            element = {
                "number": len(self.elements) + 1,
                "a": chain[part],
                "b": chain[part + 1],
                "length": stop - begin,
                "angle": math.degrees(math.atan2(-sine, cosine)),
                **base,
                "ends": ENDS[hinges[0] and part == 0, hinges[1] and part == last],
            }
            for load in self.loads:
                self._element_load(
                    element,
                    load,
                    name,
                    (begin, stop),
                    (cosine, sine),
                    material,
                    section,
                )
            self.elements.append(element)

    def _stiffness(
        self, beam: dict, material: dict, section: dict, cosine: float
    ) -> dict[str, float]:
        plane, name = self.plane, beam["id"]
        found: dict[str, float] = {
            "EI": material["E"] * section[plane.inertia] / _KILO,
            "EA": material["E"] * section["A"] / _KILO,
        }
        if section.get(plane.shear):
            _refuse(
                self.second_order,
                "STIFF has either shear strains or second-order theory. Remove "
                f"{plane.shear} of section {beam['section']}.",
            )
            found |= {
                "GAs": material["G"] * section[plane.shear] / _KILO,
                "theory": SHEAR,
            }
        across = {f"D{plane.across}"}
        if abs(abs(cosine) - 1) < _TOLERANCE:
            across.add(f"D{plane.vertical.upper()}")
        # Bedding out of the plane has no influence.
        ignored = {f"D{plane.normal}", f"D{plane.normal.upper()}"}
        bedding = {k: v for k, v in beam.get("bedding", {}).items() if k not in ignored}
        if bedding:
            _refuse(
                set(bedding) - across,
                f"Beam {name}: STIFF has bedding only across the beam.",
            )
            _refuse(
                self.second_order or "GAs" in found,
                f"Beam {name}: STIFF has no bedding with shear strains or second-order "
                "theory.",
            )
            found |= {"bedding": sum(bedding.values()) / _KILO, "theory": BEDDED}
        return found

    def _point_load(
        self, load: dict, places: list[float], chain: list[int], hinges: list[bool]
    ) -> None:
        index = min(range(len(places)), key=lambda i: abs(places[i] - load["position"]))
        forces = self.plane.force(load["direction"], load["value"])
        _refuse(
            forces[2]
            and (
                (index == 0 and hinges[0]) or (index == len(places) - 1 and hinges[1])
            ),
            f"Beam {load['beam']}: a moment at a hinge is not exported.",
        )
        self._push(chain[index], forces, self.factors[load["case"]])

    def _element_load(
        self,
        element: dict[str, float | str],
        load: dict,
        beam: str,
        part: tuple[float, float],
        axis: tuple[float, float],
        material: dict,
        section: dict,
    ) -> None:
        """Add the share of a load for the part of a beam."""
        kind, factor = load["type"], self.factors[load["case"]]
        if kind == "self_weight":
            weight = load["factor"] * material["rho"] * section["A"]
            self._spread(element, load, (weight, weight), factor, axis)
        elif load.get("beam") != beam or kind == "beam_point":
            return
        elif kind == "beam_distributed":
            begin, end = load["position_start"], load["position_end"]
            if end - _TOLERANCE <= part[0] or begin + _TOLERANCE >= part[1]:
                return
            first, last = load["value_start"], load["value_end"]
            values = tuple(
                first + (x - begin) / (end - begin) * (last - first) for x in part
            )
            self._spread(element, load, values, factor, axis)
        else:
            self._strain(element, load, factor, material, section, axis[0])

    def _spread(
        self,
        element: dict[str, float | str],
        load: dict,
        values: tuple[float, ...],
        factor: float,
        axis: tuple[float, float],
    ) -> None:
        """Add a load per length to an element."""
        direction, scale = load["direction"], factor / _KILO
        if direction[1].islower():
            _refuse(direction[1] != self.plane.across, "A load acts out of the plane.")
            sizes = {"qz": self.plane.side(axis[0])}
        else:
            right, down, _ = self.plane.force(direction, 1.0)
            sizes = {"gx": right, "gz": down}
            if load.get("reference") == "projected":
                scale *= abs(axis[1] if right else axis[0])
        for key, size in sizes.items():
            for number, value in enumerate(values, 1):
                if size:
                    name = f"{key}{number}"
                    element[name] = element.get(name, 0.0) + size * scale * value

    def _strain(
        self,
        element: dict[str, float | str],
        load: dict,
        factor: float,
        material: dict,
        section: dict,
        cosine: float,
    ) -> None:
        """Add temperature, or prestress as the cooling that gives the same force."""
        _refuse(
            element.get("theory") == BEDDED,
            f"Beam {load['beam']}: temperature and prestress of a beam with bedding are "
            "not exported.",
        )
        alpha = material.get("alpha") or _ALPHA
        gradient = 0.0
        if load["type"] == "beam_prestress":
            uniform = -load["value"] / (material["E"] * section["A"] * alpha)
        else:
            _refuse(
                load.get(f"gradient_{self.plane.normal}"),
                "A temperature gradient acts out of the plane.",
            )
            uniform = load.get("uniform", 0.0)
            gradient = load.get(f"gradient_{self.plane.across}", 0.0)
        element |= {
            "alpha": alpha,
            "height": 1.0,
            "T": element.get("T", 0.0) + factor * uniform,
            "dT": element.get("dT", 0.0) + factor * self.plane.side(cosine) * gradient,
        }

    def _constant_loads(self) -> None:
        """Move loads that do not vary to the columns for constant loads."""
        for element in self.elements:
            for key in ("qz", "gx", "gz"):
                first, last = (element.get(f"{key}{end}", 0.0) for end in (1, 2))
                if abs(first - last) <= _TOLERANCE * max(abs(first), abs(last)):
                    element.pop(f"{key}1", None)
                    element.pop(f"{key}2", None)
                    if first:
                        element[key] = first
                else:
                    _refuse(
                        self.second_order,
                        "STIFF ignores loads that vary along a beam in second-order "
                        "theory. Divide them into constant loads.",
                    )
                    _refuse(
                        element.get("theory") == BEDDED,
                        "Loads that vary along a beam with bedding are not exported. "
                        "Divide them into constant loads.",
                    )

    def _turn_loads(self) -> None:
        """Turn the loads of inclined supports to the axes of the support."""
        for node in self.nodes:
            angle = math.radians(node.get("angle", 0.0))
            right, down = node.get("Px", 0.0), node.get("Pz", 0.0)
            if angle and (right or down):
                node["Px"] = right * math.cos(angle) - down * math.sin(angle)
                node["Pz"] = right * math.sin(angle) + down * math.cos(angle)

    def _hold_hinged_nodes(self) -> None:
        """Restrain rotations that no element holds; their value has no meaning."""
        rigid = set()
        for element in self.elements:
            if element["ends"] in (1, "2b"):
                rigid.add(element["a"])
            if element["ends"] in (1, "2a"):
                rigid.add(element["b"])
        for node in self.nodes:
            if node["number"] not in rigid and not node.get("kphi") and node["phi"]:
                _refuse(node.get("My"), "A moment acts on a node with hinges only.")
                node["phi"] = 0


def _places(loads: list[dict], length: float) -> list[float]:
    """Return the ends of the parts between point loads and ends of partial loads."""
    cuts = {0.0, length}
    for load in loads:
        if load["type"] == "beam_point":
            cuts.add(load["position"])
        elif load["type"] == "beam_distributed":
            cuts |= {load["position_start"], load["position_end"]}
    places: list[float] = []
    for place in sorted(cuts):
        if not places or place - places[-1] > _TOLERANCE * length:
            places.append(place)
    places[-1] = length
    return places


def _sheets(writer: _Writer) -> dict[str, Sheet]:
    sheets: dict[str, Sheet] = {key: dict(names) for key, names in titles().items()}
    for sheet, columns, first, items in (
        (NODES, NODE_COLUMNS, FIRST_NODE, writer.nodes),
        (ELEMENTS, ELEMENT_COLUMNS, FIRST_ELEMENT, writer.elements),
    ):
        for row, item in enumerate(items, first):
            for key, (column, *_) in columns.items():
                # STIFF expects numbers in all columns of an element.
                if key in item or sheet == ELEMENTS:
                    value = item.get(key, 0.0)
                    sheets[sheet][column, row] = (
                        value if isinstance(value, str) else value + 0.0
                    )
    sheets[STEPS] = {
        **{(column, 1): name for column, name in STEP_NAMES.items()},
        ("A", 2): 1.0,
        ("B", 2): 0.0,
        ("C", 2): 1.0,
        ("D", 2): 0.0,
    }
    setup: Sheet = {}
    for row, (name, value) in enumerate(SETUP_VALUES, 1):
        setup["A", row] = name
        if value is not None:
            setup["B", row] = value
    xs, zs = ([node[key] for node in writer.nodes] for key in ("x", "z"))
    margin = max(max(xs) - min(xs), max(zs) - min(zs)) / 4
    limits = (min(xs) - margin, max(xs) + margin, min(zs) - margin, max(zs) + margin)
    for row, value in enumerate(limits, 3):
        setup["B", row] = value
    setup[THEORY] = SECOND_ORDER if writer.second_order else FIRST_ORDER
    sheets[SETUP] = setup
    return sheets
