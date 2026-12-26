# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-26

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes

"""Third-order theory: equilibrium of beams with large displacements and rotations.

The beam is geometrically exact (Reissner, Simo). With the axes D of a cross section, its
place r, and the internal force n and moment m in global axes::

    r' = D (e1 + strains of n)    D' = D * hat(curvatures of m)
    n' = -loads                   m' = -r' x n

The material stays linear elastic, and strains are small. These equations are integrated
along each part of a beam (Runge-Kutta, fourth order). Newton's method finds the movements
of the nodes and the internal forces at the start of each part. Its derivatives come from
complex steps, so they have no rounding or truncation errors.

Loads keep their direction, and loads per length belong to the original length.
"""

import math
from itertools import pairwise

import numpy as np
from scipy.linalg import eigh
from scipy.sparse import csc_matrix
from scipy.sparse.linalg import splu

from myfem.analytic import (
    _DENSE,
    AnalyticError,
    Frame,
    _factorized,
    _flexibility,
    _strains,
)
from myfem.structural_options import GLOBAL_DOFS, LOCAL_DOFS, is_planar

_PARTS = 8  # Parts of a beam between two loads, at least
_STEPS = 8  # Steps of the integration in a part
_MOST_PARTS = 256
_TURN = 0.8  # Largest rotation in rad within a part, and between two load steps
_ARGUMENT = 2.0  # Largest sqrt(N / EI) * length of a part
_ITERATIONS = 14
_SMALLEST_STEP = 1e-3
_TINY = 1e-40  # Step in the complex plane


def _hat(vector: np.ndarray) -> np.ndarray:
    """Return the matrices whose product with x is the cross product vector x x."""
    x, y, z = np.moveaxis(vector, -1, 0)
    zero = np.zeros_like(x)
    rows = [[zero, -z, y], [z, zero, -x], [-y, x, zero]]
    return np.stack([np.stack(row, -1) for row in rows], -2)


def _turned(vector: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return the rotation matrix of a rotation vector, and T: spin = T * change."""
    square = (vector * vector).sum(-1)
    near = np.abs(square) < 1e-3
    safe = np.where(near, 1.0, square)
    angle = np.sqrt(safe)
    one = np.where(
        near, 1 - square / 6 + square**2 / 120 - square**3 / 5040, np.sin(angle) / angle
    )
    two = np.where(
        near,
        0.5 - square / 24 + square**2 / 720 - square**3 / 40320,
        (1 - np.cos(angle)) / safe,
    )
    three = np.where(
        near,
        1 / 6 - square / 120 + square**2 / 5040 - square**3 / 362880,
        (angle - np.sin(angle)) / (safe * angle),
    )
    hat = _hat(vector)
    double = hat @ hat
    one, two, three = (value[..., None, None] for value in (one, two, three))
    return np.eye(3) + one * hat + two * double, np.eye(3) + two * hat + three * double


def _vector(matrix: np.ndarray) -> np.ndarray:
    """Return the rotation vector of a real rotation matrix, up to pi."""
    axis = np.array(
        [
            matrix[2, 1] - matrix[1, 2],
            matrix[0, 2] - matrix[2, 0],
            matrix[1, 0] - matrix[0, 1],
        ]
    )
    sine, cosine = np.linalg.norm(axis) / 2, (np.trace(matrix) - 1) / 2
    angle = math.atan2(sine, cosine)
    if sine > 1e-6:
        return axis * angle / (2 * sine)
    if cosine > 0:
        return axis / 2
    index = int(np.argmax(np.diag(matrix)))
    column = (matrix + np.eye(3))[:, index]
    return angle * column / np.linalg.norm(column)


class _Beams:
    """All parts of all beams, with one row for each part."""

    def __init__(self) -> None:
        self.beam: list[str] = []
        self.start: list[float] = []
        self.length: list[float] = []
        self.axes: list[np.ndarray] = []  # Columns are the local axes
        self.flexibility: list[np.ndarray] = []
        self.strain: list[np.ndarray] = []
        self.loads: list[np.ndarray] = []  # Global, at the start and the end
        self.bedding: list[np.ndarray] = []  # Global
        self.ends: list[tuple[int, int]] = []  # Joints
        self.released: list[tuple[dict[int, int], dict[int, int]]] = []

    def finish(self) -> None:
        for name in (
            *("start", "length", "axes", "flexibility", "strain", "loads", "bedding"),
        ):
            setattr(self, name, np.array(getattr(self, name), dtype=float))

    def change(
        self,
        rows: np.ndarray,
        place: np.ndarray,
        state: tuple[np.ndarray, ...],
        level: float,
    ) -> tuple[np.ndarray, ...]:
        """Return the derivatives of place, axes, force, and moment along the parts.

        Places count from the original start of the part, which keeps rounding small.
        """
        where, axes, force, moment = state
        more = (slice(None),) + (None,) * (where.ndim - 2)
        across = np.swapaxes(axes, -1, -2)
        flexibility, strain = self.flexibility[rows][more], self.strain[rows][more]
        inner = (across @ force[..., None])[..., 0]
        turning = (across @ moment[..., None])[..., 0]
        stretch = flexibility[..., :3] * inner + level * strain[..., :3]
        stretch = stretch + np.array([1.0, 0.0, 0.0])
        bend = flexibility[..., 3:] * turning + level * strain[..., 3:]
        along = (axes @ stretch[..., None])[..., 0]
        share = (place / self.length[rows])[:, None]
        first, last = self.loads[rows, 0], self.loads[rows, 1]
        load = (level * (first + share * (last - first)))[more]
        if self.bedding[rows].any():
            original = place[:, None] * self.axes[rows][:, :, 0]
            moved = where - original[more]
            load = load - (self.bedding[rows][more] @ moved[..., None])[..., 0]
        return along, axes @ _hat(bend), -load, -np.cross(along, force)

    def step(
        self,
        rows: np.ndarray,
        place: np.ndarray,
        size: np.ndarray,
        state: tuple[np.ndarray, ...],
        level: float,
    ) -> tuple[np.ndarray, ...]:
        """Go one Runge-Kutta step along the parts."""

        def moved(changes: tuple[np.ndarray, ...], share: float) -> tuple:
            return tuple(
                value + share * size.reshape((-1,) + (1,) * (value.ndim - 1)) * change
                for value, change in zip(state, changes, strict=True)
            )

        one = self.change(rows, place, state, level)
        two = self.change(rows, place + size / 2, moved(one, 0.5), level)
        three = self.change(rows, place + size / 2, moved(two, 0.5), level)
        four = self.change(rows, place + size, moved(three, 1.0), level)
        mean = tuple(
            (a + 2 * b + 2 * c + d) / 6
            for a, b, c, d in zip(one, two, three, four, strict=True)
        )
        return moved(mean, 1.0)


class LargeFrame:
    """A model of one load combination in third-order theory.

    It offers the results in the same way as ``analytic.Frame``. Displacements are along
    the original axes of a beam, internal forces along those of the turned cross section.
    """

    def __init__(self, data: dict[str, object], factors: dict[str, float]) -> None:
        # The first-order model checks the structure and prepares supports and loads.
        self.first = Frame(data, factors)
        self.data, self.factors = data, factors
        self.axes, self.turned = self.first.axes, self.first.turned
        self._lengths = {beam["id"]: float(beam["length"]) for beam in data["beams"]}
        counts = dict.fromkeys(self._lengths, _PARTS)
        while True:
            self._prepare(counts)
            finer = self._solve(counts)
            if finer == counts:
                break
            counts = finer
        free = np.setdiff1d(np.arange(self.count), list(self.known))
        self.gives_way = (  # A plane frame can still give way sideways.
            self._instability(1.0, free) if len(self.moving) < self.count else None
        )
        self.parts = {
            beam: [i for i, name in enumerate(self.beams.beam) if name == beam]
            for beam in self._lengths
        }

    # Preparation

    def _prepare(self, counts: dict[str, int]) -> None:
        nodes = [node["id"] for node in self.data["nodes"]]
        self.index = {name: number for number, name in enumerate(nodes)}
        self.places = [
            np.array([node[axis] for axis in "xyz"], dtype=float)
            for node in self.data["nodes"]
        ]
        supports = {support["node"]: support for support in self.data["supports"]}
        self.frames = [np.eye(3) for _ in nodes]  # Rows: axes of the unknowns
        for name, axes in self.turned.items():
            self.frames[self.index[name]] = axes
        self.known: dict[int, float] = dict(self.first.known)
        self.springs: dict[int, float] = dict(self.first.springs)
        # The rotation of a node held about some axes is a rotation vector in total.
        self.whole = [
            any(
                6 * number + dof in store
                for dof in (3, 4, 5)
                for store in (self.known, self.springs)
            )
            for number, _ in enumerate(nodes)
        ]
        self.supported = supports
        self.forces: list[np.ndarray] = [np.zeros(6) for _ in nodes]
        for load, factor in self.first._cases():
            if load["type"] == "node":
                self.forces[self.index[load["node"]]] += self._six(load) * factor
        self.beams = _Beams()
        self.count_released = 0
        for beam in self.data["beams"]:
            self._add_beam(beam, counts[beam["id"]])
        self.beams.finish()
        joints = len(self.places)
        self.frames += [np.eye(3)] * (joints - len(self.frames))
        self.whole += [False] * (joints - len(self.whole))
        self.whole = np.array(self.whole)
        self.forces = np.array(self.forces)
        self.count = 6 * joints + self.count_released
        self.moving = self._in_plane(6 * joints)
        self._map()

    def _in_plane(self, first: int) -> np.ndarray:
        """Return the unknowns that can move; plane frames stay in their plane."""
        everything = np.arange(self.count)
        plane = str(self.data["view_plane"])
        if not is_planar(self.data, plane):
            return everything
        normal = 1 if plane == "xz" else 2
        directions = [i for i in range(6) if (i % 3 == normal) == (i >= 3)]
        result = [i for i in everything[:first] if i % 6 in directions]
        for name, released in zip(self.beams.beam, self.beams.released, strict=True):
            for numbers in released:
                for dof, number in numbers.items():
                    across = abs(self.axes[name][dof % 3][normal]) > 0.5
                    if across == (dof >= 3):
                        result.append(first + number)
        return np.array(sorted(result))

    @staticmethod
    def _six(load: dict) -> np.ndarray:
        result = np.zeros(6)
        kind, axis = load["direction"][0], load["direction"][1].upper()
        result["FM".index(kind) * 3 + "XYZ".index(axis)] = load["value"]
        return result

    def _add_beam(self, beam: dict, count: int) -> None:
        name, length = beam["id"], self._lengths[beam["id"]]
        axes = self.axes[name]
        material = self.first.materials[beam["material"]]
        section = self.first.sections[beam["section"]]
        own = self.first._cases(name)
        spread = self.first._spread_loads(name, own, material, section, axes, length)
        points = [
            (load["position"], self._six(load) * factor)
            for load, factor in own
            if load["type"] == "beam_point"
        ]
        cuts = {0.0, length, *(place for place, _ in points)}
        cuts |= {place for row in spread for place in row[:2]}
        rough = [0.0]
        for place in sorted(cuts):
            if place - rough[-1] > 1e-9 * length:
                rough.append(place)
        rough[-1] = length
        fine = [0.0]
        for begin, end in pairwise(rough):
            number = max(2, math.ceil(count * (end - begin) / length))
            fine += [begin + (end - begin) * i / number for i in range(1, number + 1)]
        start, end = (self.index[beam[key]] for key in ("node_start", "node_end"))
        origin = self.places[start]
        joints = [start]
        for place in fine[1:-1]:
            joints.append(len(self.places))
            self.places.append(origin + place * axes[0])
            self.forces.append(np.zeros(6))
        joints.append(end)
        released = []
        for key in ("releases_start", "releases_end"):
            numbers = {}
            for dof in beam.get(key, []):
                numbers[LOCAL_DOFS.index(dof)] = self.count_released
                self.count_released += 1
            released.append(numbers)
        for place, force in points:
            nearest = int(np.argmin(np.abs(np.array(fine) - place)))
            if nearest in (0, len(fine) - 1) and released[0 if not nearest else 1]:
                raise AnalyticError(
                    f"Beam {name} has a point load at a released end. Load the node "
                    "instead, or move the load a little"
                )
            self.forces[joints[nearest]] += force
        bedding = beam.get("bedding", {})
        if any(bedding.get(dof) for dof in LOCAL_DOFS[3:]):
            raise AnalyticError(
                "Third-order theory does not support bedding against rotation"
            )
        local = np.diag([float(bedding.get(dof, 0.0)) for dof in LOCAL_DOFS[:3]])
        whole = np.diag([float(bedding.get(dof, 0.0)) for dof in ("DX", "DY", "DZ")])
        store = self.beams
        for number, (begin, stop) in enumerate(pairwise(fine)):
            loads = np.zeros((2, 3))
            for first, last, one, two in spread:
                if first <= (begin + stop) / 2 <= last:
                    for row, place in enumerate((begin, stop)):
                        share = (place - first) / (last - first)
                        loads[row] += (one + share * (two - one)) @ axes
            store.beam.append(name)
            store.start.append(begin)
            store.length.append(stop - begin)
            store.axes.append(axes.T)
            store.flexibility.append(_flexibility(material, section))
            store.strain.append(_strains(own, material, section))
            store.loads.append(loads)
            store.bedding.append(axes.T @ local @ axes + whole)
            store.ends.append((joints[number], joints[number + 1]))
            store.released.append(
                (
                    released[0] if number == 0 else {},
                    released[1] if number == len(fine) - 2 else {},
                )
            )

    def _map(self) -> None:
        """Prepare the unknowns and the matrices from them to the 24 of each part.

        Each end of a part has six movements of its joint in global axes, and six
        released movements along its local axes.
        """
        count = len(self.beams.beam)
        self.used = np.full((count, 24), -1)
        self.place = np.zeros((count, 24, 24))
        first = 6 * len(self.places)
        for part, (ends, released) in enumerate(
            zip(self.beams.ends, self.beams.released, strict=True)
        ):
            for side, (joint, numbers) in enumerate(zip(ends, released, strict=True)):
                at = 12 * side
                self.used[part, at : at + 6] = 6 * joint + np.arange(6)
                turn = np.kron(np.eye(2), self.frames[joint].T)
                self.place[part, at : at + 6, at : at + 6] = turn
                for dof, number in numbers.items():
                    self.used[part, at + 6 + dof] = first + number
                    self.place[part, at + 6 + dof, at + 6 + dof] = 1.0
        self.ends = np.array(self.beams.ends)

    # Equilibrium

    def _start_values(self) -> None:
        joints = len(self.places)
        self.unknowns = np.zeros(self.count)
        self.rotations = np.tile(np.eye(3), (joints, 1, 1))
        self.inner = np.zeros((len(self.beams.beam), 6))

    def _ends_of(
        self, unknowns: np.ndarray, side: int, moving: np.ndarray
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Return place, axes, and the matrix from 12 movements to those of an end.

        ``moving`` has the shape parts x columns x 12.
        """
        joints = self.ends[:, side]
        turn, spin = _turned(moving[..., 3:6])
        turn = turn @ self.rotations[joints][:, None]
        relative, inner = _turned(moving[..., 9:12])
        axes = turn @ self.beams.axes[:, None]
        shift = (axes @ moving[..., 6:9, None])[..., 0]
        where = moving[..., :3] + shift
        if side:
            where = where + self._along()[:, None]
        matrix = np.zeros((*moving.shape[:-1], 6, 12), dtype=complex)
        matrix[..., :3, :3] = np.eye(3)
        matrix[..., :3, 3:6] = -_hat(shift) @ spin
        matrix[..., 3:, 3:6] = spin
        matrix[..., :3, 6:9] = axes
        matrix[..., 3:, 9:12] = axes @ inner
        return where, axes @ relative, matrix

    def _along(self) -> np.ndarray:
        """Return the original vector from the start to the end of each part."""
        return self.beams.length[:, None] * self.beams.axes[:, :, 0]

    def _moving(self) -> np.ndarray:
        """Return the 24 movements of each part, without the rotations of free joints."""
        values = np.append(self.unknowns, 0.0)[self.used]
        return (self.place @ values[..., None])[..., 0]

    def _tangent(
        self, level: float
    ) -> tuple[csc_matrix, np.ndarray, np.ndarray, np.ndarray]:
        """Return stiffness, unbalanced forces, and how the inner forces follow."""
        parts = len(self.beams.beam)
        columns = 31
        moving = np.repeat(self._moving()[:, None], columns, axis=1).astype(complex)
        inner = np.repeat(self.inner[:, None], columns, axis=1).astype(complex)
        for column in range(24):
            moving[:, column + 1, column] += 1j * _TINY
        for column in range(6):
            inner[:, column + 25, column] += 1j * _TINY * self.unit[column]
        where, axes, first = self._ends_of(self.unknowns, 0, moving[..., :12])
        wanted, target, last = self._ends_of(self.unknowns, 1, moving[..., 12:])
        rows = np.arange(parts)
        size = self.beams.length / _STEPS
        state = where, axes, inner[..., :3], inner[..., 3:]
        for number in range(_STEPS):
            state = self.beams.step(rows, number * size, size, state, level)
        where, axes, force, moment = state
        gap = axes @ np.swapaxes(target, -1, -2)
        turned = (
            np.stack(
                [
                    gap[..., 2, 1] - gap[..., 1, 2],
                    gap[..., 0, 2] - gap[..., 2, 0],
                    gap[..., 1, 0] - gap[..., 0, 1],
                ],
                -1,
            )
            / 2
        )
        open_ends = np.concatenate([where - wanted, turned], -1)
        outer = np.concatenate([force, moment], -1)
        pushed = np.concatenate(
            [
                (np.swapaxes(first, -1, -2) @ inner[..., None])[..., 0],
                -(np.swapaxes(last, -1, -2) @ outer[..., None])[..., 0],
            ],
            -1,
        )

        def derivative(values: np.ndarray) -> np.ndarray:
            return np.swapaxes(values[:, 1:].imag / _TINY, 1, 2)

        miss, push = open_ends[:, 0].real, pushed[:, 0].real
        by_miss, by_push = derivative(open_ends), derivative(pushed)
        by_inner = np.linalg.solve(
            by_miss[:, :, 24:], np.concatenate([by_miss[:, :, :24], miss[..., None]], 2)
        )
        follow, correct = by_inner[:, :, :24], by_inner[:, :, 24]
        stiffness = -(by_push[:, :, :24] - by_push[:, :, 24:] @ follow)
        push = push - (by_push[:, :, 24:] @ correct[..., None])[..., 0]
        across = np.swapaxes(self.place, 1, 2)
        stiffness = across @ stiffness @ self.place
        push = (across @ push[..., None])[..., 0]
        unbalanced = np.zeros(self.count + 1)
        np.add.at(unbalanced, self.used, push)
        row = np.repeat(self.used[:, :, None], 24, axis=2).ravel()
        column = np.repeat(self.used[:, None], 24, axis=1).ravel()
        valid = (row >= 0) & (column >= 0)
        places = [row[valid]], [column[valid]]
        values = [stiffness.ravel()[valid]]
        unbalanced = unbalanced[:-1]
        self._add_loads(level, unbalanced, places, values)
        matrix = csc_matrix(
            (
                np.concatenate(values),
                (np.concatenate(places[0]), np.concatenate(places[1])),
            ),
            shape=(self.count, self.count),
        )
        return matrix, unbalanced, follow, correct

    def _add_loads(
        self,
        level: float,
        unbalanced: np.ndarray,
        places: tuple[list, list],
        values: list,
    ) -> None:
        for joint in np.flatnonzero(self.forces.any(axis=1)):
            force, frame = level * self.forces[joint], self.frames[joint]
            at = 6 * joint
            unbalanced[at : at + 3] += frame @ force[:3]
            if force[3:].any():
                moving = np.repeat(self._rotation(joint)[None], 4, 0).astype(complex)
                moving[1:] += 1j * _TINY * np.eye(3)
                acting = np.swapaxes(_turned(moving)[1], -1, -2) @ force[3:]
                unbalanced[at + 3 : at + 6] += frame @ acting[0].real
                change = -frame @ (acting[1:].imag / _TINY).T @ frame.T
                grid = np.mgrid[0:3, 0:3] + at + 3
                places[0].append(grid[0].ravel())
                places[1].append(grid[1].ravel())
                values.append(change.ravel())
        for unknown, stiffness in self.springs.items():
            unbalanced[unknown] -= stiffness * self.unknowns[unknown]
            places[0].append([unknown])
            places[1].append([unknown])
            values.append([stiffness])

    def _rotation(self, joint: int) -> np.ndarray:
        """Return the global rotation vector among the unknowns; free joints have 0."""
        at = 6 * joint
        return self.frames[joint].T @ self.unknowns[at + 3 : at + 6]

    def _solve(self, counts: dict[str, int]) -> dict[str, int]:
        """Increase the loads in steps and follow the equilibrium.

        If parts bend too much for an exact result, return more parts for their beams.
        """
        self._start_values()
        size = self.first.largest_axial()
        moments = [abs(v) for b in size for v in self.first.extremes(b, 10)]
        moments += [abs(v) for b in size for v in self.first.extremes(b, 11)]
        length = max(self._lengths.values())
        largest = max([*moments, *(v * length for v in size.values()), 1e-6])
        self.unit = np.array([largest / length] * 3 + [largest] * 3)
        self._length = length
        stiffest = 1 / self.beams.flexibility[:, 0].min()
        self._rounding = 1e-15 * stiffest / self.unit[0]
        level, step = 0.0, 1.0
        while level < 1:
            stored = self.unknowns.copy(), self.rotations.copy(), self.inner.copy()
            aim = min(level + step, 1.0)
            problem = self._reach(aim, stored)
            if problem is None:
                level, step = aim, 1.5 * step
                finer = self._finer(counts, level)
                if finer != counts:
                    return finer
                continue
            self.unknowns, self.rotations, self.inner = stored
            step = (aim - level) / 2
            if step < _SMALLEST_STEP:
                raise AnalyticError(
                    f"Third-order theory: at about {100 * level:.3g} % of the loads, "
                    f"{problem}"
                )
        return counts

    def _reach(self, level: float, before: tuple[np.ndarray, ...]) -> str | None:
        """Find the equilibrium for a share of the loads, or return the problem."""
        lost = (
            "there is no equilibrium nearby. The structure loses its stability, or it "
            "is a mechanism"
        )
        free = np.setdiff1d(self.moving, list(self.known))
        turning = (np.arange(self.count) % 6 >= 3) & (
            np.arange(self.count) < 6 * len(self.places)
        )
        for _ in range(_ITERATIONS):
            try:
                with np.errstate(all="ignore"):
                    matrix, unbalanced, follow, correct = self._tangent(level)
                    change = np.zeros(self.count)
                    for unknown, value in self.known.items():
                        change[unknown] = level * value - self.unknowns[unknown]
                    if len(free):
                        right = unbalanced[free] - (matrix @ change)[free]
                        scale = 1 / np.sqrt(np.abs(matrix.diagonal()[free]) + 1e-300)
                        reduced = matrix[np.ix_(free, free)].multiply(
                            scale[:, None] * scale[None] if len(free) <= _DENSE else 1.0
                        )
                        if len(free) <= _DENSE:
                            change[free] = scale * np.linalg.solve(
                                reduced.toarray(), scale * right
                            )
                        else:
                            change[free] = splu(reduced.tocsc()).solve(right)
            except np.linalg.LinAlgError, RuntimeError:
                return lost
            if not np.isfinite(change).all():
                return lost
            moved = np.append(change, 0.0)[self.used]
            moved = (self.place @ moved[..., None])[..., 0]
            self.inner -= self.unit * ((follow @ moved[..., None])[..., 0] + correct)
            self._move(change)
            if np.abs(change[turning]).max() > 3:
                return lost
            largest = max(
                np.abs(change[turning]).max(),
                np.abs(change[~turning]).max() / self._length,
            )
            forces = np.abs(correct).max()
            if largest < 1e-10 and forces < 1e-6 + self._rounding:
                break
        else:
            return lost
        if self._largest_turn(before) > _TURN and level > _SMALLEST_STEP:
            return "the rotations change too quickly"
        return self._instability(level, free)

    def _move(self, change: np.ndarray) -> None:
        """Add a change; the rotations of free joints are collected as matrices."""
        self.unknowns += change
        free = np.flatnonzero(~self.whole)
        at = 6 * free[:, None] + np.arange(3, 6)
        turns = self.unknowns[at]
        frames = np.array([self.frames[joint] for joint in free])
        if len(free):
            turns = (np.swapaxes(frames, 1, 2) @ turns[..., None])[..., 0]
            self.rotations[free] = _turned(turns)[0] @ self.rotations[free]
            self.unknowns[at] = 0.0

    def _joint_rotations(
        self, unknowns: np.ndarray, rotations: np.ndarray
    ) -> np.ndarray:
        result = rotations.copy()
        for joint in np.flatnonzero(self.whole):
            at = 6 * joint
            vector = self.frames[joint].T @ unknowns[at + 3 : at + 6]
            result[joint] = _turned(vector)[0]
        return result

    def _largest_turn(self, before: tuple[np.ndarray, ...]) -> float:
        now = self._joint_rotations(self.unknowns, self.rotations)
        old = self._joint_rotations(before[0], before[1])
        trace = np.einsum("nij,nij->n", now, old)
        return float(np.arccos(np.clip((trace - 1) / 2, -1, 1)).max())

    def _instability(self, level: float, free: np.ndarray) -> str | None:
        """Return a text if the equilibrium is not stable."""
        if not len(free):
            return None
        matrix = self._tangent(level)[0][np.ix_(free, free)]
        matrix = (matrix + matrix.T) / 2
        diagonal = matrix.diagonal()
        if (diagonal <= 0).any():
            return self._unstable(free[int(np.argmin(diagonal))])
        scale = 1 / np.sqrt(diagonal)
        entries = matrix.tocoo()
        scaled = csc_matrix(
            (
                entries.data * scale[entries.row] * scale[entries.col],
                (entries.row, entries.col),
            ),
            shape=matrix.shape,
        )
        if len(free) > _DENSE and _factorized(scaled)[1] > 1e-12:
            return None
        values, modes = eigh(scaled.toarray(), subset_by_index=[0, 0])
        if values[0] > 1e-12:
            return None
        return self._unstable(free[int(np.argmax(np.abs(modes[:, 0])))])

    def _unstable(self, unknown: int) -> str:
        """Explain where the structure gives way."""
        text = (
            "the loads reach the critical load; beyond it, the equilibrium is not "
            "stable. The structure gives way mainly in "
        )
        joint, dof = divmod(int(unknown), 6)
        if joint >= len(self.places):
            return text + "a hinge"
        if joint < len(self.index):
            place = f"node {list(self.index)[joint]}"
        else:
            part = int(np.flatnonzero(self.ends[:, 0] == joint)[0])
            beam, start = self.beams.beam[part], self.beams.start[part]
            place = f"x={start:.4g} m of beam {beam}"
        axis = " (inclined support axis)" if not self._straight(joint) else ""
        return f"{text}{GLOBAL_DOFS[dof]}{axis} at {place}"

    def _straight(self, joint: int) -> bool:
        return np.array_equal(self.frames[joint], np.eye(3))

    def _finer(self, counts: dict[str, int], level: float) -> dict[str, int]:
        """Return more parts for beams whose parts bend too much."""
        self.curves = self._curves(level)
        result = dict(counts)
        flexible = self.beams.flexibility[:, 4:].max(axis=1)
        for part, beam in enumerate(self.beams.beam):
            _, axes, force, _ = (values[part] for values in self.curves)
            trace = np.trace(axes[0].T @ axes[-1])
            turn = math.acos(min(max((trace - 1) / 2, -1.0), 1.0))
            axial = np.linalg.norm(force, axis=1).max()
            argument = self.beams.length[part] * math.sqrt(axial * flexible[part])
            need = max(turn / _TURN, argument / _ARGUMENT)
            if need > 1.0001:
                wanted = math.ceil(counts[beam] * need * 1.1 / max(level, 0.3))
                result[beam] = max(result[beam], wanted)
        if max(result.values()) > _MOST_PARTS:
            raise AnalyticError(
                "Third-order theory: the loads are too large for the bending stiffness"
            )
        return result

    # Results

    def _curves(self, level: float) -> tuple[np.ndarray, ...]:
        """Return the states of all parts after each step."""
        moving = self._moving()[:, None].astype(complex)
        where, axes, _ = self._ends_of(self.unknowns, 0, moving[..., :12])
        state = tuple(
            value.real
            for value in (
                *(where[:, 0], axes[:, 0]),
                *(self.inner[:, :3], self.inner[:, 3:]),
            )
        )
        rows = np.arange(len(self.beams.beam))
        size = self.beams.length / _STEPS
        states = [state]
        for number in range(_STEPS):
            states.append(self._single(rows, number * size, size, states[-1], level))
        return tuple(np.stack(values, 1) for values in zip(*states, strict=True))

    def _single(self, rows, place, size, state, level=1.0) -> tuple[np.ndarray, ...]:
        wide = tuple(value[:, None] for value in state)
        return tuple(
            value[:, 0] for value in self.beams.step(rows, place, size, wide, level)
        )

    def _result(self, part: int, place: float, state: tuple) -> np.ndarray:
        """Return the 12 local values: movements, and forces of the turned section."""
        where, axes, force, moment = state
        original = self.beams.axes[part]
        moved = where - place * original[:, 0]
        turned = _vector(axes @ original.T)
        return np.concatenate(
            [original.T @ moved, original.T @ turned, axes.T @ force, axes.T @ moment]
        )

    def state(self, beam: str, position: float, behind: bool = False) -> np.ndarray:
        parts = self.parts[beam]
        gap = 1e-9 * self._lengths[beam]
        shift = gap if behind else -gap
        part = parts[0]
        for candidate in parts:
            if self.beams.start[candidate] <= position + shift:
                part = candidate
        length = self.beams.length[part]
        place = min(max(position - self.beams.start[part], 0.0), length)
        number = min(int(place / length * _STEPS), _STEPS - 1)
        begin = number * length / _STEPS
        state = tuple(values[part : part + 1, number] for values in self.curves)
        state = self._single(
            np.array([part]), np.array([begin]), np.array([place - begin]), state
        )
        return self._result(part, place, tuple(value[0] for value in state))

    def cuts(self, beam: str) -> list[float]:
        return [self.beams.start[i] for i in self.parts[beam]] + [self._lengths[beam]]

    def length(self, beam: str) -> float:
        return self._lengths[beam]

    def displacement(self, node: str) -> np.ndarray:
        """Return the global displacements and the rotation vector of a node."""
        joint = self.index[node]
        moved = self.frames[joint].T @ self.unknowns[6 * joint : 6 * joint + 3]
        turn = self._joint_rotations(self.unknowns, self.rotations)[joint]
        return np.concatenate([moved, _vector(turn)])

    def fitted(self, beam: str, position: float) -> np.ndarray:
        return np.zeros(12)

    def extremes(self, beam: str, index: int) -> tuple[float, float]:
        """Return the largest and smallest value of a component of the state."""
        values = []
        for part in self.parts[beam]:
            step = self.beams.length[part] / _STEPS
            row = [
                self._sampled(part, number, step)[index] for number in range(_STEPS + 1)
            ]
            values += row
            for left, middle, right in zip(row, row[1:], row[2:], strict=False):
                bend = left - 2 * middle + right
                if (middle - left) * (right - middle) < 0 and bend:
                    values.append(middle - (right - left) ** 2 / (8 * bend))
        return max(values), min(values)

    def _sampled(self, part: int, number: int, step: float) -> np.ndarray:
        key = part, number
        store = self.__dict__.setdefault("_samples", {})
        if key not in store:
            state = tuple(values[part, number] for values in self.curves)
            store[key] = self._result(part, number * step, state)
        return store[key]

    def reaction(self, node: str) -> np.ndarray:
        """Return the global forces and moments of a support on the structure."""
        joint = self.index[node]
        result = -self.forces[joint].copy()
        for side, sign, number in ((0, -1, 0), (1, 1, -1)):
            for part in np.flatnonzero(self.ends[:, side] == joint):
                where, _, force, moment = (v[part, number] for v in self.curves)
                shift = where - (self._along()[part] if side else 0.0)
                shift = (
                    shift
                    - self.frames[joint].T @ self.unknowns[6 * joint : 6 * joint + 3]
                )
                result[:3] += sign * force
                result[3:] += sign * (moment + np.cross(shift, force))
        return result
