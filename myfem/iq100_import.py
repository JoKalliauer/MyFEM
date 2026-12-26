# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 04:31 CET: Claude Opus 5.6: Reads plane frames of IQ 100
# 2026-12-25 04:42 CET: Claude Opus 5.6: Imports load combinations, jumps along beams, and all
#   constant sections; moves the reading to iq100_reader
# 2026-12-25 05:16 CET: Claude Opus 5.6: Imports bedding of sloping beams and against rotation
# 2026-12-25 05:25 CET: Claude Opus 5.6: Imports varying sections and uses the true axial force for initial rotations
# 2026-12-25 05:38 CET: Claude Opus 5.6: Imports optional and reversing loads as envelopes
# 2026-12-25 07:50 CET: Claude Opus 5.6: Uses first-order theory for more variable loads than the limit
# 2026-12-26 15:48 CET: Claude Opus 5.6: Imports temperature with second-order theory for the analytical solver
# 2026-12-26 16:22 CET: Claude Opus 5.6: Imports IQ 100 files as model IQ100 in the x-y plane
# 2026-12-26 20:03 CET: Claude Opus 5.6: Imports jumps, kinks, and springs inside beams
# 2026-12-26 20:27 CET: Claude Opus 5.6: Names the different bedding against rotation of IQ 100
# 2026-12-26 20:37 CET: Claude Opus 5.6: Chooses varying sections that are right on average

"""Turn plane frames of IQ 100 (.esw) into MyFEM commands.

Everything that MyFEM cannot take over is named in the notes of the import.
"""

import math
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from itertools import pairwise, product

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
from myfem.relevant import (
    DEFAULT_VARIABLE_LOADS,
    FIRST_ORDER_ONLY,
    MAX_VARIABLE_LOADS,
)
from myfem.script import compile_commands, split_beams_at_node
from myfem.transform import local_axes
from myfem.varying_sections import interpolate

_FREE, _FIXED, _SPRING, _DISPLACED = 0, 1, 2, 3
_NU = 0.3
_ALPHA = 1.2e-5  # IQ 100 stores strains; MyFEM needs a temperature.
_MOST_PARTS = 16  # of a beam with a varying section
_SECTION_TOLERANCE = 3e-3
_MEAN_ROUNDS = 6  # to find sections that are right on average
_INERTIAS = ("I_yy", "I_zz", "I_T")
_TOLERANCE = 1e-9
# IQ 100 users enter huge areas for rigid beams, which makes the solver singular. Beams
# with this A * L**2 / I are still rigid compared with bending.
_RIGID = 1e8
# Beams of a plane program cannot buckle out of the plane, so they are stiff there.
_OUT_OF_PLANE = 100
Factor = float | tuple[float, float]
_LOADS, _IMPERFECTIONS = "IQ100", "imperfections"
# Values 5 to 10 of a point load: forces, moment, kink, and jumps across and along
_PARTS = ("Py", "Px", "Me", "phi", "W", "U")
# Values 11 to 16: springs to the ground along, across, and against rotation, then
# springs in the beam across, along, and against rotation
_GROUND, _INSIDE = slice(10, 13), slice(13, 16)


def iq100_commands(
    data: bytes, source: str, variable_loads: int = DEFAULT_VARIABLE_LOADS
) -> tuple[str, list[str]]:
    """Return the commands for an .esw file, and notes on what differs.

    ``variable_loads`` is the largest number of loads that can be absent or reversed
    in a combination for second-order theory. With more, the model gets first-order
    theory and an envelope.

    A ``ValueError`` explains why a file cannot be read.
    """
    file = read_iq100(data)
    if not file.beams:
        raise ValueError("The file contains no beams")
    _set_names(file)
    writer = _Writer(file, variable_loads)
    commands = writer.with_springs(writer.commands())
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


def _polynomial(coefficients: list[float], x: float) -> float:
    return sum(value * x**power for power, value in enumerate(coefficients))


def _section_places(beam: Beam, length: float) -> list[float]:
    """Return places of equal distance whose sections describe the whole beam.

    Between them, MyFEM changes areas and radii of gyration linearly.
    """
    if _constant(beam.inertia, length) and _constant(beam.area, length):
        return [0.0]
    for count in (1, 2, 4, 8, _MOST_PARTS):
        places = [length * index / count for index in range(count + 1)]
        sections = [
            {
                "A": _polynomial(beam.area, x),
                **dict.fromkeys(_INERTIAS, _polynomial(beam.inertia, x)),
            }
            for x in places
        ]
        if min(min(item.values()) for item in sections) <= 0:
            raise ValueError(f"Beam {beam.name} needs positive I and A everywhere")
        if all(
            math.isclose(
                interpolate(first, last, share)[key],
                _polynomial(values, start + share * length / count),
                rel_tol=_SECTION_TOLERANCE,
            )
            for start, (first, last) in zip(places, pairwise(sections))
            for share in (0.25, 0.5, 0.75)
            for key, values in (("A", beam.area), ("I_yy", beam.inertia))
        ):
            break
    return places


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


def _factor(factor: Factor) -> str:
    if isinstance(factor, tuple):
        return "..".join(_value(limit) for limit in factor)
    return _value(factor)


def _most_variable_loads(file: Iq100File) -> int:
    """Return the largest number of loads in a combination that act in several ways."""
    keys = list(_load_keys(file))
    return max(
        (
            sum(
                combination.loads[key].kind != PERMANENT
                and combination.loads[key].factor != 0
                for key in keys
                if key in combination.loads
            )
            for combination in file.combinations or []
        ),
        default=0,
    )


def _mean_sections(beam: Beam, places: list[float]) -> list[tuple[float, float]]:
    """Return A and I at the places so that they are right on average between them.

    With the values of the file at these places, a beam with a curved outline would be
    too soft everywhere, because the values between them would be too small.
    """
    exact = [(_polynomial(beam.area, x), _polynomial(beam.inertia, x)) for x in places]
    if len(places) == 1 or min(map(min, exact)) <= 0:
        return exact
    shares = [(index + 0.5) / 10 for index in range(10)]
    values = exact
    for _ in range(_MEAN_ROUNDS):
        sections = [{"A": a, **dict.fromkeys(_INERTIAS, i)} for a, i in values]
        factors = []
        for (start, end), (first, last) in zip(
            pairwise(places), pairwise(sections), strict=True
        ):
            between = [interpolate(first, last, share) for share in shares]
            factors.append(
                [
                    sum(
                        _polynomial(polynomial, start + share * (end - start))
                        / item[key]
                        for share, item in zip(shares, between, strict=True)
                    )
                    / len(shares)
                    for key, polynomial in (("A", beam.area), ("I_yy", beam.inertia))
                ]
            )
        # A place belongs to the parts before and behind it.
        sides = zip([factors[0], *factors], [*factors, factors[-1]], strict=True)
        values = [
            tuple(
                v * (a + b) / 2 for v, a, b in zip(value, before, behind, strict=True)
            )
            for value, (before, behind) in zip(values, sides, strict=True)
        ]
    return values


class _Cases:
    """Sort the loads into cases, so that combinations can have their factors.

    Loads with the same factors in all combinations share a case. A factor of an
    envelope is a pair of the smallest and the largest one.
    """

    def __init__(self, file: Iq100File, second_order: bool) -> None:
        self.notes: list[str] = []
        self._second_order = second_order
        self._combinations: dict[str, dict[LoadKey, Factor]] = {}
        self._envelopes: set[str] = set()
        self._labels: dict[LoadKey, str] = {}
        self._names: dict[tuple[tuple[Factor, ...], object], str] = {}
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
        """Add a combination, or an envelope if its loads can act in several ways."""
        factors = {key: load.factor for key, load in loads.items()}
        variable = [
            key for key, load in loads.items() if load.kind != PERMANENT and load.factor
        ]
        if not variable:
            self._combinations[name] = factors
            return
        if not self._second_order:
            for key in variable:
                size = abs(factors[key])
                limits = {0.0, factors[key]}
                if loads[key].kind == REVERSING:
                    limits = {-size, size}
                factors[key] = min(limits), max(limits)
            self._combinations[name] = factors
            self._envelopes.add(name)
            self.notes.append(
                f"Combination {name} has loads of the types '{REVERSING}' or "
                f"'{OPTIONAL}'. MyFEM calculates it as an envelope with the extreme "
                "values."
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

    def factors(self, key: LoadKey) -> tuple[Factor, ...]:
        """Return the factors of a load in all combinations."""
        return tuple(factors[key] for factors in self._combinations.values())

    def case(self, key: LoadKey, imperfection: bool = False) -> str:
        """Return the name of the case for a load."""
        factors = self.factors(key)
        # In an envelope, loads that can be absent do not depend on each other.
        varies = any(isinstance(factor, tuple) for factor in factors)
        group = (factors, key if varies else imperfection)
        name = self._names.get(group)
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
            self._names[group] = name
        return name

    def has_envelopes(self) -> bool:
        return bool(self._envelopes)

    def commands(self) -> list[str]:
        """Return the combinations with all cases that were used."""
        if not self._names:
            self._names[(1.0,) * len(self._combinations), False] = _LOADS
        lines = []
        for index, name in enumerate(self._combinations):
            factors = " ".join(
                f"{case}={_factor(key[0][index])}" for key, case in self._names.items()
            )
            command = "envelope" if name in self._envelopes else "combination"
            lines.append(f"{command} {name} {factors}")
        return lines


@dataclass
class _Springs:
    """Springs at a place of a beam in N/m and N·m/rad."""

    place: float
    ground: list[float]  # Along the beam, across it, and against rotation
    inside: list[float]  # Across the beam, along it, and against rotation


def _add_end_springs(
    lines: list[str], beam: str, end: str, springs: list[float]
) -> None:
    """Put springs between the end of a beam and its node."""
    place = next(i for i, line in enumerate(lines) if line.startswith(f"beam {beam} "))
    for dof, value in zip(("Dy", "Dx", "Rz"), springs, strict=True):
        # A hinge in the same direction leaves no force for the spring.
        if value and f"release_{end}={dof}" not in lines[place]:
            lines[place] += f" k_{end}_{dof}={_value(value)}"


class _Writer:
    """Turn a file into commands, in N and m, in the x-y plane as in IQ 100."""

    def __init__(self, file: Iq100File, variable_loads: int) -> None:
        self.file = file
        self.second_order = any(beam.second_order for beam in file.beams.values())
        self.notes: list[str] = []
        count = _most_variable_loads(file)
        if self.second_order and count > variable_loads:
            self.second_order = False
            self.notes.append(
                f"{FIRST_ORDER_ONLY}. A combination has {count} loads of the types "
                f"'{REVERSING}' or '{OPTIONAL}', which need {2**count} combinations; "
                f"the limit is {variable_loads} loads (Settings > Preferences, up to "
                f"{MAX_VARIABLE_LOADS}). THIS MODEL USES FIRST-ORDER THEORY, which can "
                "be on the unsafe side. File > Export > Nonlinear MyFEM then writes "
                "the relevant combinations for second-order theory."
            )
        self.cases = _Cases(file, self.second_order)
        self.notes += self.cases.notes
        self.loads: list[str] = []
        self.areas: dict[int, float] = {}
        # Only the analytical solver knows temperature and prestress in second-order
        # theory, but no varying cross sections. Jumps in bedded beams need it as well.
        self.constant = not any(
            len(_section_places(beam, self._length(beam))) > 1
            for beam in file.beams.values()
        )
        self.analytic = self.second_order and self.constant
        self.needs_analytic = False
        self.bedded_jumps = False  # They need the analytical solver in any theory.

    def commands(self) -> list[str]:
        nodes = {i: node for i, node in enumerate(self.file.nodes, 1) if node.name}
        self._prepare_springs()
        properties, beams = self._beams()
        lines = ["model IQ100", *properties]
        lines += [
            f"node {node.name} x={_value(node.x)} y={_value(node.y)}"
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
            solver = " solver=analytic" if self.needs_analytic else ""
            lines.append(f"analysis order=2{solver}")
            if self.needs_analytic:
                self.notes.append(
                    "The model uses the analytical solver, because PyNite cannot "
                    "calculate temperature, jumps in beams, or springs across beams "
                    "with second-order theory."
                )
            self.notes.append(
                "Second-order theory: MyFEM uses it for all beams, with its own axial "
                "forces instead of N Ⅱ of the file."
            )
        elif self.bedded_jumps:
            lines.append("analysis solver=analytic")
            self.notes.append(
                "The model uses the analytical solver, because PyNite cannot calculate "
                "jumps in beams with bedding."
            )
        if any(beam.vibrates for beam in self.file.beams.values()):
            self.notes.append("Not imported: harmonic vibration.")
        self.notes.append(
            "IQ 100 has no weight and no values out of the plane. rho=0 and I_yy = I_T = "
            f"{_OUT_OF_PLANE} * I_zz are placeholders: MyFEM does not check buckling "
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

    def _sections(
        self, number: int, beam: Beam, shortest: float
    ) -> list[tuple[float, ...]]:
        """Return area, second moment of area, and shear area along a beam."""
        places = _section_places(beam, self._length(beam))
        values = _mean_sections(beam, places)
        if min(beam.modulus, *map(min, values)) <= 0:
            raise ValueError(f"Beam {beam.name} needs positive E, I, and A")
        rigid_area = _RIGID * min(inertia for _, inertia in values) / shortest**2
        if max(area for area, _ in values) > rigid_area:
            rigid_area = float(f"{rigid_area:.3g}")
            values = [(min(area, rigid_area), inertia) for area, inertia in values]
            self.notes.append(
                "Very large areas were reduced, because MyFEM cannot calculate with "
                "them. The beams stay practically rigid along their axis."
            )
        # The area with the same change of length, for an axial force
        parts = [(a + b) / 2 for (a, _), (b, _) in pairwise(values)]
        self.areas[number] = (
            len(parts) / sum(1 / area for area in parts) if parts else values[0][0]
        )
        shear = beam.shear_stiffness if beam.shear else 0.0
        if beam.shear and shear <= 0:
            raise ValueError(f"Beam {beam.name} needs a positive shear stiffness")
        shear_area = shear / (beam.modulus / (2 * (1 + _NU)))
        return [(area, inertia, shear_area) for area, inertia in values]

    def _beams(self) -> tuple[list[str], list[str]]:
        """Return the commands for materials and sections, and those for beams."""
        materials: dict[tuple[float, bool], str] = {}
        sections: dict[tuple[float, ...], str] = {}
        lines, beam_lines = [], []
        shortest = min(self._length(beam) for beam in self.file.beams.values())
        for number, beam in self.file.beams.items():
            strain = any(beam.strain) or beam.strain_difference != 0
            material = materials.setdefault(
                (beam.modulus, strain and (self.analytic or not self.second_order)),
                f"M{len(materials) + 1}",
            )
            names = [
                sections.setdefault(values, f"Q{len(sections) + 1}")
                for values in self._sections(number, beam, shortest)
            ]
            start, end = nodes = self._nodes(beam)
            line = f"beam {beam.name} {start.name} {end.name}"
            line += f" material={material} section={names[0]}"
            if len(names) > 1:
                line += f" section_end={names[-1]}"
            if len(names) > 2:
                line += f" sections_between={','.join(names[1:-1])}"
            for key, node in zip(("start", "end"), nodes, strict=True):
                rigid = node.rigid.get(number)
                if rigid is None:
                    raise ValueError(
                        f"Node {node.name} does not know its beam {beam.name}"
                    )
                if not rigid[0] and not self._all_hinged(node):
                    line += f" release_{key}=Rz"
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
                f"section {name} A={_value(area)} I_yy={other} I_zz={text} I_T={other}"
            )
            lines.append(line + (f" A_Vy={_value(shear_area)}" if shear_area else ""))
        return lines, beam_lines

    def _bedding(self, beam: Beam) -> str:
        """Return the bedding across the beam and against rotation."""
        options = ""
        for dof, bedding in (("Dy", beam.bedding), ("Rz", beam.rotational_bedding)):
            if not any(bedding):
                continue
            if _constant(bedding, self._length(beam)):
                options += f" bedding_{dof}={_value(bedding[0] * 1e3)}"
            else:
                self.notes.append(
                    f"NOT IMPORTED: THE BEDDING of beam {beam.name}, because it varies "
                    "along the beam."
                )
        if beam.shear and "bedding_Rz" in options:
            self.notes.append(
                f"Beam {beam.name} has bedding against rotation and shear deformation. In "
                "MyFEM, this bedding holds the rotation of the cross section; in IQ 100, "
                "the slope of the axis. The results differ."
            )
        return options

    def _support(self, number: int, node: Node) -> list[str]:
        restraints, extra = [], []
        # Prescribed displacements are positive to the left, upwards, and clockwise.
        for place, dof in enumerate(("DX", "DY", "RZ")):
            kind, amount = node.supports[place], node.amounts[place]
            if kind not in (_FREE, _FIXED, _SPRING, _DISPLACED):
                raise ValueError(f"Node {node.name} has the unknown support {kind}")
            held = kind in (_FIXED, _DISPLACED)
            restraints.append(f"{dof}={str(held).lower()}")
            if kind == _SPRING and amount:
                extra.append(f"k_{dof}={_value(amount * 1e3)}")
            elif kind == _DISPLACED and amount:
                extra.append(f"u_{dof}={_value(amount if dof == 'DY' else -amount)}")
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
            (5, "FY", -down),
            (6, "MZ", -moment),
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
        """Return the parts of a force to the right and upwards."""
        (dx, dy), length = self._axis(beam), self._length(beam)
        cos, sin = dx / length, dy / length
        right = across * sin - along * cos
        up = -across * cos - along * sin
        limit = _TOLERANCE * max(abs(right), abs(up))
        return tuple(0.0 if abs(part) <= limit else part for part in (right, up))

    def _side(self, beam: Beam) -> float:
        """Return 1 if local y points to the reference fiber of IQ 100, else -1."""
        dx, dy = self._axis(beam)
        axis = local_axes((0.0, 0.0, 0.0), (dx, dy, 0.0))[1]
        return math.copysign(1.0, axis[0] * dy - axis[1] * dx)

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
                self._add_across(beam, across, (start, end), case)
                continue
            first = self._turned(beam, across[0], along[0])
            last = self._turned(beam, across[1], along[1])
            for index, direction in enumerate(("FX", "FY")):
                values = [first[index], last[index]]
                if any(values):
                    self._add_line(beam, direction, values, (start, end), case)

    def _add_across(
        self,
        beam: Beam,
        values: Iterable[float],
        places: tuple[float, float],
        case: str,
    ) -> None:
        """Add a load that is positive towards the reference fiber of IQ 100."""
        side = self._side(beam)
        self._add_line(beam, "Fy", [side * value for value in values], places, case)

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
        forces: dict[str, list[float]] = {}
        for index, part in enumerate(("Py", "Px")):
            if parts[part]:
                case = self.cases.case(point_key(number, load, part))
                forces.setdefault(case, [0.0, 0.0])[index] = parts[part]
        values = [
            (direction, value, case)
            for case, force in forces.items()
            for direction, value in zip(
                ("FX", "FY"), self._turned(beam, *force), strict=True
            )
        ]
        if parts["Me"]:
            case = self.cases.case(point_key(number, load, "Me"))
            values.append(("MZ", -parts["Me"], case))
        for direction, value, case in values:
            if value:
                self.loads.append(
                    f"load point {beam.name} direction={direction} "
                    f"value={_value(value * 1e3)} position={position} case={case}"
                )
        side = self._side(beam)
        for part, direction, sign in (("phi", "Rz", -side), ("W", "Dy", side)):
            if parts[part]:
                key = point_key(number, load, part)
                self._jump(beam, direction, sign * parts[part], position, key)
        if parts["U"]:
            key = point_key(number, load, "U")
            if self.constant or self.second_order:
                self._jump(beam, "Dx", parts["U"], position, key)
            else:
                self._prestress(number, beam, parts["U"], key)

    def _jump(
        self, beam: Beam, direction: str, value: float, position: str, key: LoadKey
    ) -> None:
        """Add a jump of a displacement or a kink."""
        bedded = any(beam.bedding) or any(beam.rotational_bedding)
        if self.second_order or bedded or not self.constant:
            varying = len(_section_places(beam, self._length(beam))) > 1
            if varying or ((self.second_order or bedded) and not self._use_analytic()):
                self.notes.append(
                    f"NOT IMPORTED: JUMP OR KINK IN BEAM {beam.name}. With varying "
                    "cross sections, MyFEM cannot calculate it. With envelopes, it "
                    "cannot calculate it in bedded beams."
                )
                return
        self.loads.append(
            f"load jump {beam.name} direction={direction} value={_value(value)} "
            f"position={position} case={self.cases.case(key)}"
        )

    def _use_analytic(self) -> bool:
        """Choose the analytical solver if it can calculate the model."""
        possible = self.constant and not self.cases.has_envelopes()
        self.needs_analytic |= possible
        self.bedded_jumps |= possible and not self.second_order
        return possible

    def _springs(self, beam: Beam) -> list[_Springs]:
        """Return the springs of a beam, ordered by their places."""
        found: dict[float, _Springs] = {}
        for load in beam.points:
            record = self.file.points[load - 1]
            if not any(record[10:16]):
                continue
            place = self._place(beam, record[3])
            place = 0.0 if place < 1e-5 * self._length(beam) else place
            springs = found.setdefault(place, _Springs(place, [0.0] * 3, [0.0] * 3))
            for total, values in (
                (springs.ground, record[_GROUND]),
                (springs.inside, record[_INSIDE]),
            ):
                for index, value in enumerate(values):
                    total[index] += value * 1e3
        return [found[place] for place in sorted(found)]

    def _prepare_springs(self) -> None:
        """Choose the solver for springs across beams in second-order theory."""
        for beam in self.file.beams.values():
            if not self.second_order or not any(
                s.inside[0] for s in self._springs(beam)
            ):
                continue
            if self._use_analytic():
                self.notes.append(
                    f"A spring in beam {beam.name} acts across the beam. In MyFEM, it "
                    "turns with the beam; in IQ 100, it keeps its direction. With "
                    "second-order theory, the results differ."
                )
            else:
                raise ValueError(
                    f"Beam {beam.name} has a spring across the beam. With varying cross "
                    "sections, MyFEM cannot calculate it with second-order theory"
                )

    def with_springs(self, lines: list[str]) -> list[str]:
        """Divide the beams at the springs inside them, and add the springs."""
        for beam in self.file.beams.values():
            length, part = self._length(beam), beam.name
            first, last = self._nodes(beam)
            (dx, dy), parts = self._axis(beam), []
            for springs in self._springs(beam):
                place = springs.place
                if place in (0.0, length):
                    end, node = ("end", last) if place else ("start", first)
                    _add_end_springs(lines, part, end, springs.inside)
                    self._add_ground(lines, beam, node.name, springs.ground)
                    continue
                used = {line.split()[1] for line in lines if line.startswith("node ")}
                node = f"{beam.name}_{len(parts) + 1}"
                while node in used:
                    node += "_"
                share = place / length
                x, y = first.x + share * dx, first.y + share * dy
                before = {line.split()[1] for line in lines if line.startswith("beam ")}
                command = f"node {node} x={_value(x)} y={_value(y)}"
                text = split_beams_at_node("\n".join(lines), command, [part])
                lines = text.split("\n")
                names = [line.split()[1] for line in lines if line.startswith("beam ")]
                left, part = (name for name in names if name not in before)
                parts.append(left)
                _add_end_springs(lines, left, "end", springs.inside)
                self._add_ground(lines, beam, node, springs.ground)
            if parts:
                self.notes.append(
                    f"Beam {beam.name} has springs, so it became the beams "
                    f"{', '.join([*parts, part])}."
                )
        return lines

    def _add_ground(
        self, lines: list[str], beam: Beam, node: str, springs: list[float]
    ) -> None:
        """Support a node by springs along and across a beam, and against rotation."""
        if not any(springs):
            return
        along, across, turning = springs
        dx, dy = self._axis(beam)
        angle = math.atan2(dy, dx)
        turns = angle / (math.pi / 2)
        square = abs(turns - round(turns)) < 1e-9
        if square and round(turns) % 2:
            along, across = across, along
        place = next(
            (i for i, line in enumerate(lines) if line.startswith(f"support {node} ")),
            None,
        )
        hinged = any(
            line.startswith("beam ")
            and any(
                line.split()[place] == node and f"release_{end}=Rz" in line
                for place, end in ((2, "start"), (3, "end"))
            )
            for line in lines
        )
        hinged |= any(
            line.startswith(f"node {node} ") and "hinge=true" in line for line in lines
        )
        crossed = place is not None and not square and (along or across)
        if crossed or (turning and hinged):
            self.notes.append(
                f"NOT IMPORTED: THE SPRING TO THE GROUND at the end of beam {beam.name}, "
                "because the node has a hinge or another support."
            )
            return
        support = {"DX": "false", "DY": "false", "RZ": "false"}
        if place is not None:
            support |= dict(item.split("=") for item in lines[place].split()[2:])
        elif not square and (along or across):
            support["rotate_RZ"] = _value(angle)
        for dof, value in (("DX", along), ("DY", across), ("RZ", turning)):
            if value and support[dof] == "false":
                key = f"k_{dof}"
                support[key] = _value(float(support.get(key, 0.0)) + value)
        line = " ".join(["support", node, *(f"{k}={v}" for k, v in support.items())])
        if place is not None:
            lines[place] = line
            return
        last = max(
            i for i, text in enumerate(lines) if text.startswith(("beam ", "support "))
        )
        lines.insert(last + 1, line)

    def _prestress(self, number: int, beam: Beam, jump: float, key: LoadKey) -> None:
        """Replace a jump along the beam by a beam that is too long or too short."""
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
        if self.second_order and not self.analytic:
            self.notes.append(
                f"NOT IMPORTED: TEMPERATURE OF BEAM {beam.name}. With varying cross "
                "sections, MyFEM only calculates it with first-order theory."
            )
            return
        self.needs_analytic = True
        length = self._length(beam)
        if not _constant(beam.strain, length):
            raise ValueError(f"The strain of beam {beam.name} varies along the beam")
        if difference and len(_section_places(beam, length)) > 1:
            ratios = [
                _polynomial(beam.inertia_by_height, x) / _polynomial(beam.inertia, x)
                for x in (0.0, length / 2, length)
            ]
            if max(ratios) - min(ratios) > _TOLERANCE * abs(max(ratios)):
                self.notes.append(
                    f"NOT IMPORTED: THE STRAIN DIFFERENCE of beam {beam.name}, because "
                    "its height varies."
                )
                difference = 0.0
        if difference and beam.inertia_by_height[0] <= 0:
            raise ValueError(
                f"Beam {beam.name} has a strain difference, but the value I/h is missing"
            )
        for kind, option, value in (
            (STRAIN, "uniform", beam.strain[0]),
            (
                STRAIN_DIFFERENCE,
                "gradient_y",
                difference
                and self._side(beam)
                * difference
                * beam.inertia_by_height[0]
                / beam.inertia[0],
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
                "ignores it too, because N Ⅱ is 0."
            )
            return
        start, end = self._nodes(beam)
        if beam.rotation:
            case = self.cases.case(beam_key(number, ROTATION), imperfection=True)
            # The deviation force follows the axial force, up to a parabola of it.
            forces = [axial, axial]
            if not any(beam.axial[3:]):
                forces = [_polynomial(beam.axial, x) for x in (0.0, length)]
                slopes = [
                    beam.rotation * power * value * length ** (power - 1)
                    for power, value in enumerate([*beam.axial, 0.0, 0.0][:3])
                    if power
                ]
                if any(slopes):
                    self._add_across(
                        beam, (slopes[0], sum(slopes)), (0.0, length), case
                    )
            self._across(beam, start, forces[0] * beam.rotation, case)
            self._across(beam, end, -forces[1] * beam.rotation, case)
        if beam.bow:
            case = self.cases.case(beam_key(number, BOW), imperfection=True)
            load = -8 * axial * beam.bow / length**2
            self._across(beam, start, -load * length / 2, case)
            self._across(beam, end, -load * length / 2, case)
            self._add_across(beam, (load, load), (0.0, length), case)
        self.notes.append(
            "Initial rotations and bows became loads in the case 'imperfections', "
            "calculated with N Ⅱ of the beams in the file. They do not follow later "
            "changes."
        )

    def _across(self, beam: Beam, node: Node, force: float, case: str) -> None:
        """Add a force across a beam to a node."""
        for direction, value in zip(
            ("FX", "FY"), self._turned(beam, force, 0.0), strict=True
        ):
            if value:
                self._add_node_load(node, direction, value, case)
