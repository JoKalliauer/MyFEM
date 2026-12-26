# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 01:25 CET: Claude Opus 5.6: Copies, moves, rotates, and mirrors parts of a script
# 2026-12-22 01:49 CET: Claude Opus 5.6: Scales objects and turns supports into inclined ones
# 2026-12-22 02:21 CET: Claude Opus 5.6: Writes support angles as multiples of pi
# 2026-12-22 02:26 CET: Claude Opus 5.6: Understands formulas in scripts
# 2026-12-23 22:24 CET: Claude Opus 5.6: Turns local and projected distributed loads
# 2026-12-25 05:16 CET: Claude Opus 5.6: Adds bedding along and about local axes
# 2026-12-25 05:25 CET: Claude Opus 5.6: Handles beams with a varying cross section
# 2026-12-25 21:36 CET: Claude Opus 5.6: Checks normal stresses and deflections
# 2026-12-25 21:51 CET: Claude Opus 5.6: Adds springs between nodes and at beam ends, and offset beam ends
# 2026-12-26 20:03 CET: Claude Opus 5.6: Adds jumps and kinks in beams

"""Copy, move, rotate, and mirror nodes and beams of an ``.mfs`` script.

The functions work on the script text, so comments and other commands stay as they
are, and one undo step reverts the whole change.
"""

import itertools
import math
import re
import shlex
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import Literal

from myfem.connections import beam_ends
from myfem.formula import angle_text
from myfem.script import (
    _script_line,
    _split_command_comment,
    compile_commands,
    option_number,
)
from myfem.structural_options import GLOBAL_DOFS, LOCAL_DOFS
from myfem.varying_sections import section_names

Vector = tuple[float, float, float]
Matrix = tuple[Vector, Vector, Vector]
# What happens to supports or loads: they turn with the objects, keep their global
# directions, or are left out of a copy.
Attached = Literal["turn", "keep", "none"]

_AXES = "xyz"
_SAME_PLACE = 1e-6  # m
_DECIMALS = 9  # of new coordinates in m; removes rounding noise such as 6e-17
_IDENTITY: Matrix = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))


@dataclass(frozen=True)
class Transformation:
    """Rigid motion or reflection: ``matrix * position + offset``."""

    matrix: Matrix
    offset: Vector

    @staticmethod
    def translation(x: float, y: float, z: float) -> Transformation:
        """Return a displacement in m."""
        return Transformation(_IDENTITY, (x, y, z))

    @staticmethod
    def rotation(
        axis: Literal["x", "y", "z"], degrees: float, centre: Vector
    ) -> Transformation:
        """Return a right-handed rotation about an axis through ``centre``."""
        quarter, rest = divmod(degrees, 90.0)
        if rest:
            angle = math.radians(degrees)
            cosine, sine = math.cos(angle), math.sin(angle)
        else:
            # Exact values keep vertical beams exactly vertical.
            cosine, sine = ((1.0, 0.0), (0.0, 1.0), (-1.0, 0.0), (0.0, -1.0))[
                int(quarter) % 4
            ]
        first = (_AXES.index(axis) + 1) % 3
        second = (first + 1) % 3
        rows = [list(row) for row in _IDENTITY]
        rows[first][first] = rows[second][second] = cosine
        rows[first][second], rows[second][first] = -sine, sine
        return _about(tuple(tuple(row) for row in rows), centre)

    @staticmethod
    def reflection(normal: Literal["x", "y", "z"], position: float) -> Transformation:
        """Return a reflection in the plane ``normal = position``."""
        index = _AXES.index(normal)
        rows = [list(row) for row in _IDENTITY]
        rows[index][index] = -1.0
        centre = tuple(position if axis == index else 0.0 for axis in range(3))
        return _about(tuple(tuple(row) for row in rows), centre)

    def turned(self, vector: Iterable[float]) -> Vector:
        """Return a direction or force after the motion."""
        values = tuple(vector)
        return tuple(
            sum(a * b for a, b in zip(row, values, strict=True)) for row in self.matrix
        )

    def turned_axial(self, vector: Iterable[float]) -> Vector:
        """Return a moment or rotation after the motion; reflections reverse it."""
        sign = -1.0 if self.is_reflection() else 1.0
        return tuple(sign * value for value in self.turned(vector))

    def moved(self, point: Vector) -> Vector:
        """Return a point after the motion, without rounding noise."""
        return tuple(
            round(value + shift, _DECIMALS) + 0.0
            for value, shift in zip(self.turned(point), self.offset, strict=True)
        )

    def after(self, other: Transformation) -> Transformation:
        """Return the motion that performs ``other`` first."""
        columns = [self.turned(column) for column in zip(*other.matrix, strict=True)]
        offset = tuple(
            a + b for a, b in zip(self.turned(other.offset), self.offset, strict=True)
        )
        return Transformation(tuple(zip(*columns, strict=True)), offset)

    def is_reflection(self) -> bool:
        """Return whether left and right are exchanged."""
        a, b, c = self.matrix
        return _dot(a, _cross(b, c)) < 0

    def turns(self) -> bool:
        """Return whether directions change."""
        return self.matrix != _IDENTITY


@dataclass
class TransformResult:
    """New script text, the affected objects, and points to check."""

    text: str
    nodes: list[str] = field(default_factory=list)
    beams: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _about(matrix: Matrix, centre: Vector) -> Transformation:
    turned = Transformation(matrix, (0.0, 0.0, 0.0)).turned(centre)
    return Transformation(
        matrix, tuple(c - t for c, t in zip(centre, turned, strict=True))
    )


def _dot(a: Vector, b: Vector) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


def _cross(a: Vector, b: Vector) -> Vector:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _unit(vector: Vector) -> Vector:
    length = math.sqrt(_dot(vector, vector))
    return tuple(value / length for value in vector)


def local_axes(start: Vector, end: Vector) -> tuple[Vector, Vector, Vector]:
    """Return the local x, y, and z axes that the solver gives to a beam."""
    x = _unit(tuple(b - a for a, b in zip(start, end, strict=True)))
    if math.hypot(x[0], x[2]) < 1e-9:  # parallel to global y
        return x, (-1.0 if x[1] > 0 else 1.0, 0.0, 0.0), (0.0, 0.0, 1.0)
    if abs(x[1]) < 1e-9:
        y = (0.0, 1.0, 0.0)
        return x, y, _unit(_cross(x, y))
    level = (x[0], 0.0, x[2])
    z = _unit(_cross(level, x) if x[1] > 0 else _cross(x, level))
    return x, _unit(_cross(z, x)), z


def support_axes(support: dict) -> Matrix:
    """Return the x, y, and z axes in which a support acts, as rows."""
    rotation = support.get("rotation", {})
    vector = tuple(float(rotation.get(dof, 0.0)) for dof in GLOBAL_DOFS[3:])
    angle = math.sqrt(_dot(vector, vector))
    if not angle:
        return _IDENTITY
    unit = tuple(value / angle for value in vector)
    cosine, sine = math.cos(angle), math.sin(angle)
    return tuple(
        tuple(
            cosine * a + sine * b + (1 - cosine) * _dot(unit, axis) * c
            for a, b, c in zip(axis, _cross(unit, axis), unit, strict=True)
        )
        for axis in _IDENTITY
    )


def _rotation_vector(axes: Matrix) -> Vector:
    """Return the rotation that turns the global axes into right-handed ``axes``."""
    x, y, z = axes
    double_sine = (y[2] - z[1], z[0] - x[2], x[1] - y[0])
    length = math.sqrt(_dot(double_sine, double_sine))
    if not length:
        return (0.0, 0.0, 0.0)
    angle = math.atan2(length, x[0] + y[1] + z[2] - 1)
    return tuple(angle * value / length for value in double_sine)


def _number(value: float) -> str:
    return format(value + 0.0, ".12g")


def _with_options(tokens: list[str], values: dict[str, str]) -> list[str]:
    """Replace ``key=value`` tokens and append missing ones."""
    rest = dict(values)
    result = []
    for token in tokens:
        key = token.partition("=")[0]
        result.append(f"{key}={rest.pop(key)}" if key in rest else token)
    return result + [f"{key}={value}" for key, value in rest.items()]


def _diagonal(motion: Transformation, values: list[float]) -> list[float] | None:
    """Turn values that belong to axes, or return None if they need inclined axes."""
    return _turned_diagonal(motion.matrix, values)


def _turned_diagonal(
    matrix: Sequence[Sequence[float]], values: list[float]
) -> list[float] | None:
    largest = max((abs(value) for value in values), default=0.0)
    turned = [
        [
            sum(a * value * b for a, value, b in zip(row, values, column, strict=True))
            for column in matrix
        ]
        for row in matrix
    ]
    for i in range(3):
        for j in range(3):
            if i != j and abs(turned[i][j]) > 1e-9 * largest:
                return None
    return [turned[i][i] for i in range(3)]


def _turned_support(
    tokens: list[str], support: dict, motion: Transformation, required: tuple[str, ...]
) -> list[str]:
    """Return a support command with restraints in the turned directions.

    The support stays in global axes where possible and becomes inclined otherwise.
    """
    turned_axes = [motion.turned(axis) for axis in support_axes(support)]
    motion = Transformation(
        tuple(zip(*turned_axes, strict=True)),
        (0.0, 0.0, 0.0),
    )
    fixed: dict[str, bool] = {}
    springs: dict[str, float] = {}
    displacements: dict[str, float] = {}
    for dofs, turned in (
        (GLOBAL_DOFS[:3], motion.turned),
        (GLOBAL_DOFS[3:], motion.turned_axial),
    ):
        restraint = _diagonal(motion, [float(support[dof]) for dof in dofs])
        given = [support.get("springs", {}).get(dof, 0.0) for dof in dofs]
        stiffness = _diagonal(motion, given)
        if restraint is None or stiffness is None:
            return _inclined_support(tokens, support, turned_axes, required)
        moved = turned(support.get("displacements", {}).get(dof, 0.0) for dof in dofs)
        for dof, held, spring, displacement in zip(
            dofs, restraint, stiffness, moved, strict=True
        ):
            fixed[dof] = held > 0.5
            if spring > 1e-9 * max(given):
                springs[dof] = spring
            if abs(displacement) > 1e-12:
                displacements[dof] = displacement
    return _support_tokens(tokens, required, fixed, springs, displacements, {})


def _inclined_support(
    tokens: list[str], support: dict, axes: list[Vector], required: tuple[str, ...]
) -> list[str]:
    """Return a support command that acts along the given axes.

    An axis may point either way. Of all right-handed choices, the one with the
    smallest rotation is used; displacements along reversed axes change their sign.
    """
    mirrored = _dot(axes[0], _cross(axes[1], axes[2])) < 0
    signs = max(
        (
            choice
            for choice in itertools.product((1.0, -1.0), repeat=3)
            if (math.prod(choice) < 0) == mirrored
        ),
        key=lambda choice: sum(choice[i] * axes[i][i] for i in range(3)),
    )
    vector = _rotation_vector(
        tuple(
            tuple(sign * value for value in axis)
            for sign, axis in zip(signs, axes, strict=True)
        )
    )
    given = support.get("displacements", {})
    displacements = {}
    for index, dof in enumerate(GLOBAL_DOFS):
        if given.get(dof):
            sign = signs[index % 3] * (-1.0 if mirrored and index > 2 else 1.0)
            displacements[dof] = sign * given[dof]
    return _support_tokens(
        tokens,
        required,
        {dof: support[dof] for dof in GLOBAL_DOFS},
        support.get("springs", {}),
        displacements,
        {
            dof: value
            for dof, value in zip(GLOBAL_DOFS[3:], vector, strict=True)
            if abs(value) > 1e-12
        },
    )


def _support_tokens(
    tokens: list[str],
    required: tuple[str, ...],
    fixed: dict[str, bool],
    springs: dict[str, float],
    displacements: dict[str, float],
    rotation: dict[str, float],
) -> list[str]:
    return [
        *tokens[:2],
        *(
            f"{dof}={str(value).lower()}"
            for dof, value in fixed.items()
            if dof in required or not value
        ),
        *(f"k_{dof}={_number(value)}" for dof, value in springs.items()),
        *(f"u_{dof}={_number(value)}" for dof, value in displacements.items()),
        *(f"rotate_{dof}={angle_text(value)}" for dof, value in rotation.items()),
    ]


def _turned_local_load(
    tokens: list[str],
    motion: Transformation,
    old_axes: tuple[Vector, ...],
    new_axes: tuple[Vector, ...],
) -> list[list[str]]:
    """Return a load in local axes, which can turn over or swap with the beam."""
    options = dict(token.split("=", 1) for token in tokens[3:])
    force = motion.turned(old_axes["xyz".index(options["direction"][1])])
    parts = [
        (f"F{name}", _dot(force, axis))
        for name, axis in zip("yz", new_axes[1:], strict=True)
    ]
    return _load_parts(tokens, [part for part in parts if abs(part[1]) > 1e-12])


def _turned_loads(
    tokens: list[str], motion: Transformation, default: str, along: Vector | None
) -> list[list[str]]:
    """Return the load commands for the global components of a turned load.

    ``along`` is the direction of the loaded beam before the motion.
    """
    options = dict(token.split("=", 1) for token in tokens[3:])
    direction = options.get("direction", default)
    unit = tuple(float(axis == direction[1].lower()) for axis in _AXES)
    turned = (motion.turned if direction[0] == "F" else motion.turned_axial)(unit)
    parts = [
        (f"{direction[0]}{axis.upper()}", factor)
        for axis, factor in zip(_AXES, turned, strict=True)
        if abs(factor) > 1e-12
    ]
    if len(parts) > 1 and options.get("reference") == "projected":
        # The components have other projected lengths, so use the true length.
        share = math.hypot(*_cross(along, unit))
        parts = [(name, share * factor) for name, factor in parts]
        tokens = [token for token in tokens if token != "reference=projected"]
    return _load_parts(tokens, parts)


def _load_parts(tokens: list[str], parts: list[tuple[str, float]]) -> list[list[str]]:
    """Return one load command for each direction and its share of the load."""
    options = dict(token.split("=", 1) for token in tokens[3:])
    if len(parts) > 1 and option_number(options.get("height", "0"), "height"):
        raise ValueError(
            f"A load with height on beam {tokens[2]} would become inclined, which "
            "MyFEM cannot represent. Let loads keep their global directions."
        )
    result = []
    for name, factor in parts:
        values = {
            key: _number(factor * option_number(options[key], key))
            for key in ("value", "value_start", "value_end")
            if key in options
        }
        if name != options.get("direction", "FZ"):
            values["direction"] = name
        result.append(_with_options(tokens, values))
    return result


def _next_name(identifier: str, used: set[str]) -> str:
    """Return the next free identifier with the same leading letters."""
    prefix = re.fullmatch(r"(.*?)(?:\d+[a-z]*)?", identifier)[1] or "N"
    number = 1
    while f"{prefix}{number}" in used:
        number += 1
    used.add(f"{prefix}{number}")
    return f"{prefix}{number}"


def _connection(
    ends: Iterable[str], beam: dict[str, object], motion: Transformation
) -> frozenset:
    """Return the nodes and offsets of a moved beam, which no second beam may have."""
    return frozenset(
        (
            node,
            *(round(v, 6) + 0.0 for v in motion.turned(beam.get(key, (0.0,) * 3))),
        )
        for node, key in zip(ends, ("offset_start", "offset_end"), strict=True)
    )


class _Transformer:
    """Shared data of copying and moving parts of one script."""

    def __init__(
        self,
        text: str,
        nodes: Iterable[str],
        beams: Iterable[str],
        supports: Attached,
        loads: Attached,
    ) -> None:
        self.text = text
        self.model = compile_commands(text)
        self.position: dict[str, Vector] = {
            node["id"]: (node["x"], node["y"], node["z"])
            for node in self.model["nodes"]
        }
        self.beam = {beam["id"]: beam for beam in self.model["beams"]}
        self.spring = {item["id"]: item for item in self.model.get("springs", [])}
        self.support = {item["node"]: item for item in self.model["supports"]}
        self.section = {item["id"]: item for item in self.model["sections"]}
        wanted = set(beams)
        self.beams = [name for name in self.beam if name in wanted]
        ends = {
            self.beam[name][key]
            for name in self.beams
            for key in ("node_start", "node_end")
        }
        chosen = ends | set(nodes)
        self.nodes = [name for name in self.position if name in chosen]
        unknown = sorted((wanted - set(self.beam)) | (chosen - set(self.position)))
        if unknown:
            raise ValueError(f"Unknown objects: {', '.join(unknown)}")
        if not self.nodes:
            raise ValueError("Select at least one node or beam")
        self.supports, self.loads = supports, loads
        in_xz = self.model["view_plane"] == "xz"
        self.required = ("DX", "DZ", "RY") if in_xz else ("DX", "DY", "RZ")
        self.in_plane = _AXES.replace("y" if in_xz else "z", "")
        self.commands = []
        for line in text.split("\n"):
            source, comment = _split_command_comment(line)
            self.commands.append((shlex.split(source), comment, line))
        self.warnings: list[str] = []

    def node_command(self, tokens: list[str], name: str, place: Vector) -> list[str]:
        """Return a node command at a new place."""
        given = {token.partition("=")[0] for token in tokens[2:]}
        return _with_options(
            ["node", name, *tokens[2:]],
            {
                axis: _number(value)
                for axis, value in zip(_AXES, place, strict=True)
                if axis in self.in_plane or axis in given or value
            },
        )

    def beam_tokens(self, tokens: list[str], motion: Transformation) -> list[str]:
        """Return a beam command with offsets and bedding in the turned directions."""
        if motion.turns():
            offsets = {
                key: ",".join(
                    _number(round(value, _DECIMALS))
                    for value in motion.turned(self.beam[tokens[1]][key])
                )
                for key in ("offset_start", "offset_end")
                if key in self.beam[tokens[1]]
            }
            tokens = _with_options(tokens, offsets)
        bedding = self.beam[tokens[1]].get("bedding")
        if not bedding or self.supports == "keep" or not motion.turns():
            return tokens
        rest = [token for token in tokens if not token.startswith("bedding_")]
        if self.supports == "none":
            return rest
        turned = _diagonal(motion, [bedding.get(dof, 0.0) for dof in GLOBAL_DOFS[:3]])
        # Local axes follow the beam, but y and z can swap or stay behind.
        change = [
            [_dot(motion.turned(old), new) for old in self.axes(tokens[1])]
            for new in self.axes(tokens[1], motion)
        ]
        local = [
            _turned_diagonal(change, [bedding.get(dof, 0.0) for dof in dofs])
            for dofs in (LOCAL_DOFS[:3], LOCAL_DOFS[3:])
        ]
        if turned is None or None in local:
            raise ValueError(
                f"The bedding of beam {tokens[1]} would become inclined, which MyFEM "
                "cannot represent. Let supports keep their global directions."
            )
        return rest + [
            f"bedding_{dof}={_number(value)}"
            for dofs, values in (
                (GLOBAL_DOFS[:3], turned),
                (LOCAL_DOFS[:3], local[0]),
                (LOCAL_DOFS[3:], local[1]),
            )
            for dof, value in zip(dofs, values, strict=True)
            if value > 1e-9 * max(values)
        ]

    def spring_tokens(self, tokens: list[str], motion: Transformation) -> list[str]:
        """Return a spring command between nodes with turned directions."""
        if not motion.turns():
            return tokens
        values = self.spring[tokens[1]]["springs"]
        turned = {"axial": values.get("axial", 0.0)}
        for dofs in (GLOBAL_DOFS[:3], GLOBAL_DOFS[3:]):
            diagonal = _diagonal(motion, [values.get(dof, 0.0) for dof in dofs])
            if diagonal is None:
                raise ValueError(
                    f"The spring {tokens[1]} would become inclined, which MyFEM cannot "
                    "represent. Use only its axial stiffness, or leave out its nodes."
                )
            largest = max(diagonal)
            turned |= {
                dof: value if value > 1e-9 * largest else 0.0
                for dof, value in zip(dofs, diagonal, strict=True)
            }
        return [
            *tokens[:4],
            *(f"k_{key}={_number(value)}" for key, value in turned.items() if value),
        ]

    def axes(
        self, name: str, motion: Transformation | None = None
    ) -> tuple[Vector, ...]:
        """Return the local axes of a beam, before or after a motion."""
        ends = beam_ends(self.position, self.beam[name])
        if motion is not None:
            ends = [motion.moved(end) for end in ends]
        return local_axes(*ends)

    def load_tokens(self, tokens: list[str], motion: Transformation) -> list[list[str]]:
        """Return the commands that replace a load on a moved node or beam."""
        kind = tokens[1]
        if not motion.turns() or kind == "prestress":
            return [tokens]
        if kind == "temperature":
            # The gradients belong to the beam, whose local axes can turn over.
            options = dict(token.split("=", 1) for token in tokens[3:])
            keys = ("gradient_y", "gradient_z")
            _, old_y, old_z = self.axes(tokens[2])
            _, new_y, new_z = self.axes(tokens[2], motion)
            given = [option_number(options.pop(key, "0"), key) for key in keys]
            gradient = motion.turned(
                given[0] * y + given[1] * z for y, z in zip(old_y, old_z, strict=True)
            )
            values = {
                key: _dot(gradient, axis)
                for key, axis in zip(keys, (new_y, new_z), strict=True)
            }
            largest = max(map(abs, given))
            return [
                [
                    *tokens[:3],
                    *(f"{key}={value}" for key, value in options.items()),
                    *(
                        f"{key}={_number(value)}"
                        for key, value in values.items()
                        if abs(value) > 1e-9 * largest
                    ),
                ]
            ]
        options = dict(token.split("=", 1) for token in tokens[3:])
        if kind == "jump":
            name = options["direction"]
            old, new = self.axes(tokens[2]), self.axes(tokens[2], motion)
            turned = motion.turned if name[0] == "D" else motion.turned_axial
            moved = turned(old["xyz".index(name[1])])
            parts = [
                (f"{name[0]}{letter}", _dot(moved, axis))
                for letter, axis in zip("xyz", new, strict=True)
            ]
            return _load_parts(tokens, [part for part in parts if abs(part[1]) > 1e-12])
        axes = self.axes(tokens[2]) if kind in ("point", "distributed") else None
        if options.get("direction") in ("Fy", "Fz"):
            # Like gradients, local loads belong to the beam.
            return _turned_local_load(
                tokens, motion, axes, self.axes(tokens[2], motion)
            )
        if self.loads == "keep":
            return [tokens]
        return _turned_loads(tokens, motion, "FZ", axes and axes[0])

    def check_axes(self, motion: Transformation) -> None:
        """Warn about beams whose cross section cannot turn with them."""
        affected = []
        for name in self.beams if motion.turns() else ():
            _, old_y, old_z = self.axes(name)
            _, new_y, new_z = self.axes(name, motion)
            if (
                min(
                    abs(_dot(motion.turned(old_y), new_y)),
                    abs(_dot(motion.turned(old_z), new_z)),
                )
                > 1 - 1e-6
            ):
                continue
            sections = [self.section[key] for key in section_names(self.beam[name])]
            releases = {
                dof[1]
                for key in (
                    *("releases_start", "releases_end"),
                    *("springs_start", "springs_end"),
                )
                for dof in self.beam[name].get(key, [])
            }
            if releases & {"y", "z"} or any(
                not math.isclose(section.get(a, 0), section.get(b, 0), rel_tol=1e-9)
                for section in sections
                for a, b in (
                    ("I_yy", "I_zz"),
                    ("A_Vy", "A_Vz"),
                    ("W_pl_y", "W_pl_z"),
                    ("W_el_y", "W_el_z"),
                )
            ):
                affected.append(name)
        if affected:
            self.warnings.append(
                "MyFEM sets the local y and z axes from the beam direction, so the cross "
                "sections and releases of these beams do not turn with them: "
                + ", ".join(affected)
            )

    def finish(self, text: str, nodes: list[str], beams: list[str]) -> TransformResult:
        """Check the new script and return it."""
        compile_commands(text)
        return TransformResult(text, nodes, beams, list(dict.fromkeys(self.warnings)))


def move_objects(
    text: str,
    nodes: Iterable[str],
    beams: Iterable[str],
    motion: Transformation,
    *,
    supports: Attached = "turn",
    loads: Attached = "turn",
) -> TransformResult:
    """Move the named nodes and the end nodes of the named beams.

    Other beams at these nodes are stretched. ``"none"`` acts like ``"keep"``.
    """
    supports = "keep" if supports == "none" else supports
    loads = "keep" if loads == "none" else loads
    work = _Transformer(text, nodes, beams, supports, loads)
    moving = set(work.nodes)
    places = {name: motion.moved(work.position[name]) for name in work.nodes}
    for name, place in places.items():
        for other, position in work.position.items():
            if other not in moving and math.dist(place, position) < _SAME_PLACE:
                raise ValueError(f"Node {name} would be moved onto node {other}")
    work.check_axes(motion)
    lines = []
    for tokens, comment, line in work.commands:
        changed = [tokens]
        if len(tokens) >= 2 and tokens[0] == "node" and tokens[1] in moving:
            changed = [work.node_command(tokens, tokens[1], places[tokens[1]])]
        elif len(tokens) >= 2 and tokens[0] == "beam" and tokens[1] in work.beams:
            changed = [work.beam_tokens(tokens, motion)]
        elif len(tokens) >= 4 and tokens[0] == "spring" and moving >= set(tokens[2:4]):
            changed = [work.spring_tokens(tokens, motion)]
        elif len(tokens) >= 2 and tokens[0] == "support" and tokens[1] in moving:
            if work.supports == "turn" and motion.turns():
                support = work.support[tokens[1]]
                changed = [_turned_support(tokens, support, motion, work.required)]
        elif len(tokens) >= 3 and tokens[0] == "load" and tokens[1] != "self_weight":
            if tokens[2] in (moving if tokens[1] == "node" else work.beams):
                changed = work.load_tokens(tokens, motion)
        elif (
            tokens[:2] == ["imperfection", "bow"]
            and tokens[2] in work.beams
            and motion.turns()
        ):
            work.warnings.append(
                "Bow imperfections of the moved beams keep their direction"
            )
        if changed == [tokens]:
            lines.append(line)
        else:
            lines += [
                _script_line(part, "", comment if index == 0 else "")
                for index, part in enumerate(changed)
            ]
    return work.finish("\n".join(lines), work.nodes, work.beams)


def scale_objects(
    text: str,
    nodes: Iterable[str],
    beams: Iterable[str],
    factors: Vector,
    centre: Vector,
) -> TransformResult:
    """Multiply the distances of nodes from ``centre`` by one factor per axis.

    Loads keep their values and their relative positions on beams that change
    their length. Cross sections, supports, and springs stay as they are.
    """
    if any(not math.isfinite(factor) or factor <= 0 for factor in factors):
        raise ValueError(
            "Scale factors must be positive; use Mirror to reverse an axis"
        )
    work = _Transformer(text, nodes, beams, "keep", "keep")
    places = dict(work.position)
    for name in work.nodes:
        places[name] = tuple(
            float(_number(round(c + factor * (value - c), _DECIMALS)))
            for value, c, factor in zip(places[name], centre, factors, strict=True)
        )
    moving = set(work.nodes)
    for name in work.nodes:
        for other, position in places.items():
            if other != name and (
                math.dist(places[name], position) < _SAME_PLACE
                and (other not in moving or work.position[name] != work.position[other])
            ):
                raise ValueError(f"Node {name} would be moved onto node {other}")
    lengths = {}
    for name, beam in work.beam.items():
        ends = (beam["node_start"], beam["node_end"])
        if moving.intersection(ends):
            lengths[name] = (
                math.dist(*beam_ends(work.position, beam)),
                math.dist(*beam_ends(places, beam)),
            )
            if "offset_start" in beam or "offset_end" in beam:
                work.warnings.append("Offsets of scaled beams keep their size")
    lines = []
    for tokens, comment, line in work.commands:
        changed = tokens
        if len(tokens) >= 2 and tokens[0] == "node" and tokens[1] in moving:
            changed = work.node_command(tokens, tokens[1], places[tokens[1]])
        elif len(tokens) >= 3 and (
            (tokens[0] == "load" and tokens[1] in ("point", "distributed", "jump"))
            or tokens[:2] == ["influence", "section"]
        ):
            old, new = lengths.get(tokens[2], (1.0, 1.0))
            if old != new:
                options = dict(token.split("=", 1) for token in tokens[3:])
                shares = {
                    key: option_number(options[key], key) / old
                    for key in ("position", "position_start", "position_end")
                    if key in options
                }
                changed = _with_options(
                    tokens,
                    {
                        # The beam end must be met exactly, as it may not be exceeded.
                        key: _number(share * new) if share < 1 - 1e-12 else repr(new)
                        for key, share in shares.items()
                    },
                )
        elif tokens[:2] == ["imperfection", "bow"] and tokens[2] in lengths:
            work.warnings.append("Bow imperfections of scaled beams keep their size")
        lines.append(line if changed == tokens else _script_line(changed, "", comment))
    return work.finish("\n".join(lines), work.nodes, work.beams)


def copy_objects(
    text: str,
    nodes: Iterable[str],
    beams: Iterable[str],
    motion: Transformation,
    *,
    copies: int = 1,
    supports: Attached = "turn",
    loads: Attached = "turn",
) -> TransformResult:
    """Append copies of nodes and beams; each copy repeats the motion once more.

    A copy uses an existing node at the same place instead of a second one, so that
    the copy is connected. Existing beams and supports are not duplicated.
    """
    if copies < 1:
        raise ValueError("At least one copy is needed")
    work = _Transformer(text, nodes, beams, supports, loads)
    positions = dict(work.position)
    used_nodes, used_beams = set(positions), {*work.beam, *work.spring}
    sprung = {
        (tuple(tokens[2:4]), tuple(tokens[4:]))
        for tokens, *_ in work.commands
        if tokens[:1] == ["spring"]
    }
    supported = set(work.support)
    joined = {
        _connection(
            (beam["node_start"], beam["node_end"]),
            beam,
            Transformation(_IDENTITY, (0.0, 0.0, 0.0)),
        )
        for beam in work.beam.values()
    }
    load_lines = {
        tuple(tokens) for tokens, *_ in work.commands if tokens[:1] == ["load"]
    }
    added: dict[str, list[list[str]]] = {
        key: [] for key in ("node", "beam", "spring", "support", "load")
    }
    new_nodes: list[str] = []
    new_beams: list[str] = []
    source_beams: dict[str, str] = {}
    step = motion
    for number in range(copies):
        if number:
            step = motion.after(step)
        work.check_axes(step)
        node_names: dict[str, str] = {}
        beam_names: dict[str, str] = {}
        for tokens, *_ in work.commands:
            if tokens[:1] != ["node"] or tokens[1] not in work.nodes:
                continue
            if tokens[1] in node_names:
                continue
            place = step.moved(work.position[tokens[1]])
            name = next(
                (
                    other
                    for other, position in positions.items()
                    if math.dist(place, position) < _SAME_PLACE
                ),
                None,
            )
            if name is None:
                name = _next_name(tokens[1], used_nodes)
                positions[name] = place
                new_nodes.append(name)
                added["node"].append(work.node_command(tokens, name, place))
            node_names[tokens[1]] = name
        for tokens, *_ in work.commands:
            if tokens[:1] != ["beam"] or tokens[1] not in work.beams:
                continue
            ends = [node_names[name] for name in tokens[2:4]]
            connection = _connection(ends, work.beam[tokens[1]], step)
            if tokens[1] in beam_names or connection in joined:
                continue
            joined.add(connection)
            name = _next_name(tokens[1], used_beams)
            beam_names[tokens[1]] = name
            source_beams[name] = tokens[1]
            new_beams.append(name)
            options = work.beam_tokens(tokens, step)[4:]
            added["beam"].append(["beam", name, *ends, *options])
        for tokens, *_ in work.commands:
            if tokens[:1] == ["spring"] and set(tokens[2:4]) <= set(node_names):
                ends = [node_names[name] for name in tokens[2:4]]
                if ends[0] == ends[1]:
                    raise ValueError(
                        f"The copies of both nodes of spring {tokens[1]} would be one "
                        "node, because they lie at the same place"
                    )
                turned = work.spring_tokens(tokens, step)
                if (tuple(ends), tuple(turned[4:])) in sprung:
                    continue
                sprung.add((tuple(ends), tuple(turned[4:])))
                name = _next_name(tokens[1], used_beams)
                added["spring"].append(["spring", name, *ends, *turned[4:]])
            elif tokens[:1] == ["support"] and work.supports != "none":
                name = node_names.get(tokens[1])
                if name is None or name in supported:
                    continue
                supported.add(name)
                if work.supports == "turn" and step.turns():
                    tokens = _turned_support(
                        tokens, work.support[tokens[1]], step, work.required
                    )
                added["support"].append(["support", name, *tokens[2:]])
            elif (
                len(tokens) >= 3 and tokens[0] == "load" and tokens[1] != "self_weight"
            ):
                names = node_names if tokens[1] == "node" else beam_names
                name = names.get(tokens[2])
                if name is None or work.loads == "none" or name == tokens[2]:
                    continue
                for part in work.load_tokens(tokens, step):
                    part = [*part[:2], name, *part[3:]]
                    # At a shared node, the same load is there already.
                    if tokens[1] != "node" or tuple(part) not in load_lines:
                        added["load"].append(part)
            elif tokens[:2] == ["imperfection", "bow"] and tokens[2] in beam_names:
                work.warnings.append("Bow imperfections are not copied")
        load_lines |= {tuple(part) for part in added["load"]}
    if not new_nodes and not new_beams:
        raise ValueError("The copy would lie exactly on existing nodes and beams")
    result = "\n".join(
        [
            text.rstrip(),
            *(_script_line(part, "") for parts in added.values() for part in parts),
        ]
    )
    finished = work.finish(result, new_nodes, new_beams)
    copied = {beam["id"]: beam for beam in compile_commands(result)["beams"]}
    changed = [
        name
        for name, source in source_beams.items()
        for key in ("material", "section")
        if copied[name][key] != work.beam[source][key]
    ]
    if changed:
        raise ValueError(
            "The default material or section changes within the script. Give these "
            f"beams a material and section first: {', '.join(map(str, changed))}"
        )
    return finished
