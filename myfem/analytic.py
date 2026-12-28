# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 08:16 CET: Claude Opus 5.6: Solves frames with the exact solution of the beam equations
# 2026-12-26 12:03 CET: Claude Opus 5.6: Adds construction stages
# 2026-12-26 15:48 CET: Claude Opus 5.6: Solves large models faster and divides beams by their own axial force
# 2026-12-26 16:06 CET: Claude Opus 5.6: Adds third-order theory (large deformations)
# 2026-12-26 20:03 CET: Claude Opus 5.6: Adds springs at beam ends, jumps, and the moment of the axial force at sliding ends
# 2026-12-26 20:52 CET: Claude Opus 5.6: Shows results with three decimals
# 2026-12-26 20:59 CET: Claude Opus 5.6: Solves the transcendental equations of second-order axial forces with Newton's method
# 2026-12-27 00:19 CET: Claude Opus 5.6: Holds model IQ100 out of its plane with every solver
# 2026-12-28 23:46 CET: Claude Opus 5.6: Adds rigid beams (EA, GA, EI, GI_T)

"""Analytical solver: frames from the exact solution of the beam equations.

Along a beam, the displacements and internal forces are one vector y that follows
``y' = A y + b`` with constant A and linear b. The matrix exponential solves this
exactly, so a beam needs no finite elements, also with second-order theory, shear
strains, and elastic bedding. The unknowns are the displacements of the nodes.

It does not use PyNite and is therefore an independent check of it. The results also
contain the formulas of the internal forces.
"""

import json
import math
from dataclasses import dataclass, field
from itertools import pairwise
from pathlib import Path
from typing import TextIO

import numpy as np
from scipy.linalg import eigvalsh, expm
from scipy.optimize import brentq
from scipy.sparse import csc_matrix, diags
from scipy.sparse.linalg import SuperLU, splu

from myfem.connections import ENDS
from myfem.distributed_loads import beam_axes
from myfem.stages import STAGE_CASE, release_loads
from myfem.structural_options import (
    GLOBAL_DOFS,
    LOCAL_DOFS,
    RIGID_PARTS,
    analysis_order,
)

FORCES = ("N", "Vy", "Vz", "T", "My", "Mz")
_MAX_ITERATIONS = 100
_MAX_DIVISIONS = 4
_MAX_HALVINGS = 10  # Of a step of Newton's method
_CRITICAL = "The loads exceed the critical load, so second-order theory has no stable equilibrium"
_DENSE = 600  # Unknowns up to which matrices are treated as full ones
# Growth of the solution in one part. Clamped at both ends, it buckles at 2 pi, so the
# sign of the global stiffness alone shows whether a load is critical.
_MAX_ARGUMENT = 3.0
_STEPS = 16  # Places of a part between which extremes are searched
_VARYING_PIECES = 8  # Pieces of a part whose axial force varies
# An axial force with an offset along y or z has a moment about z or y.
_MOMENTS = {1: (5, -1), 2: (4, 1)}
# Rigid beams strain a million times less than their cross section would. This is not
# zero, so that forces are also defined between several rigid beams.
_RIGID = 1e-6
# Their equations have a singular block where cos = 0, so their parts are this much
# shorter to stay below pi / 2.
_RIGID_DIVISION = 4
_GIVES_WAY = 0.01  # Largest share of an imposed displacement that rigid beams may take
# State: displacements 0 to 5, internal forces 6 to 11, loads per length 12, 13
_SIZE = 14


class AnalyticError(ValueError):
    """The structure cannot be calculated; the message explains why."""


class _CriticalLoadError(AnalyticError):
    """The axial forces are larger than the structure can carry."""


@dataclass
class _Part:
    """A piece of a beam without point loads inside, in local axes."""

    beam: str
    start: float
    length: float
    flexibility: np.ndarray
    strain: np.ndarray
    bedding: np.ndarray
    loads: np.ndarray  # Six loads per length at the start (row 0) and end (row 1)
    # What the ends move more than their nodes, because of jumps
    shift: np.ndarray = field(default_factory=lambda: np.zeros(12))
    # Which strains are zero. The internal forces of a rigid beam cannot follow from
    # displacements without rounding errors, so they are unknowns of their own.
    rigid: tuple[int, ...] = ()
    # Unknowns that move the ends, and the matrix from them to both ends
    used: np.ndarray | None = None
    place: np.ndarray | None = None
    axial: tuple[float, float, float] = (0.0, 0.0, 0.0)  # At the start, middle, and end
    pieces: list[tuple[float, np.ndarray]] | None = None
    state: np.ndarray | None = None  # At the start
    starts: list[tuple[float, np.ndarray]] | None = None  # State where pieces start
    curve: tuple[np.ndarray, np.ndarray, np.ndarray] | None = None

    def generator(self, axial: float) -> np.ndarray:
        """Return A, extended by the loads, for an axial force."""
        result = np.zeros((_SIZE, _SIZE))
        result[:6, 6:12] = np.diag(self.flexibility)
        result[:6, 12] = self.strain
        result[1, 5], result[2, 4] = 1.0, -1.0
        result[6:12, :6] = self.bedding
        # Shear forces act across the undeformed beam. Second-order theory adds the
        # moment of the axial force and its part across the deformed beam.
        result[10, 8], result[11, 7] = 1.0, -1.0
        if axial:
            for move, turn, shear, moment, sign in (
                (2, 4, 8, 10, 1),
                (1, 5, 7, 11, -1),
            ):
                soft = self.flexibility[move]
                slope = np.zeros(_SIZE)
                slope[turn], slope[shear] = -sign, soft
                slope /= 1 + axial * soft
                result[move] = slope
                result[moment] -= sign * axial * slope
        result[6:12, 12] = -self.loads[0]
        result[6:12, 13] = -(self.loads[1] - self.loads[0]) / self.length
        result[13, 12] = 1.0
        return result

    def prepare(self, second_order: bool) -> None:
        """Divide the part if its axial force varies, and set the equations."""
        first, middle, last = self.axial if second_order else (0.0, 0.0, 0.0)
        size = max(abs(first), abs(middle), abs(last))
        if max(abs(first - middle), abs(last - middle)) <= 1e-12 * size:
            self.pieces = [(self.length, self.generator(middle))]
            return
        step = self.length / _VARYING_PIECES
        self.pieces = []
        for index in range(_VARYING_PIECES):
            # Magnus expansion of fourth order with two Gauss points
            one, two = (
                self.generator(self._axial_at((index + 0.5 + shift) * step))
                for shift in (-math.sqrt(3) / 6, math.sqrt(3) / 6)
            )
            twist = math.sqrt(3) / 12 * step * (two @ one - one @ two)
            self.pieces.append((step, (one + two) / 2 + twist))

    def _axial_at(self, place: float) -> float:
        """Return the quadratic curve through the three axial forces."""
        first, middle, last = self.axial
        share = place / self.length
        return (
            first * (1 - share) * (1 - 2 * share)
            + middle * 4 * share * (1 - share)
            + last * share * (2 * share - 1)
        )

    def transfer(self, place: float) -> np.ndarray:
        """Return the matrix from the state at the start to the one at a place."""
        result = np.eye(_SIZE)
        for size, matrix in self.pieces:
            step = min(size, place)
            if step <= 0:
                break
            result = expm(step * matrix) @ result
            place -= size
        return result

    def stiffness(self) -> tuple[np.ndarray, np.ndarray]:
        """Return the forces on both ends: a matrix for their displacements, and loads.

        For a rigid beam, six rows and columns for its internal forces follow. These
        rows say that both ends fit together, and the matrix is symmetric again.
        """
        whole = self.transfer(self.length)
        loads = whole[:12, 12]
        if self.rigid:
            moves, soft = whole[:6, :6], whole[:6, 6:12]
            bent, carried = whole[6:12, :6], whole[6:12, 6:12]
            one = np.eye(6)
            matrix = np.block(
                [
                    [-bent.T @ moves, bent.T, -moves.T],
                    [bent, np.zeros((6, 6)), one],
                    [-moves, one, -soft @ np.linalg.inv(carried)],
                ]
            )
            return matrix, np.concatenate([-bent.T @ loads[:6], loads[6:], -loads[:6]])
        inverse = np.linalg.inv(whole[:6, 6:12])
        # Internal forces at the start from the displacements of both ends
        start = np.hstack([-inverse @ whole[:6, :6], inverse])
        start_loads = -inverse @ loads[:6]
        end = whole[6:12, 6:12] @ start
        end[:, :6] += whole[6:12, :6]
        end_loads = whole[6:12, 6:12] @ start_loads + loads[6:]
        return np.vstack([-start, end]), np.concatenate([-start_loads, end_loads])

    def axial_places(self) -> tuple[slice, ...]:
        """Return which of the three axial forces are equal by the equations."""
        if self.loads[:, 0].any() or self.bedding.any():
            return slice(0, 1), slice(1, 2), slice(2, 3)
        return (slice(0, 3),)

    def moved(self, unknowns: np.ndarray) -> np.ndarray:
        """Return the local displacements of both ends."""
        return self.place @ unknowns[self.used] + self.shift

    def axial_rows(self, ends: tuple[np.ndarray, ...]) -> tuple[np.ndarray, np.ndarray]:
        """Return the three axial forces: a matrix for the displacements, and loads."""
        stiffness, loads = ends
        rows, constants = [], []
        for place in (0.0, self.length / 2, self.length):
            transfer = self.transfer(place)[6]
            row = -transfer[6:12] @ stiffness[:6]
            row[:6] += transfer[:6]
            rows.append(row)
            constants.append(transfer[12] - transfer[6:12] @ loads[:6])
        return np.array(rows), np.array(constants)

    def set_state(self, unknowns: np.ndarray, ends: tuple[np.ndarray, ...]) -> None:
        """Set the state at the start from the displacements."""
        stiffness, loads = ends
        moved = self.moved(unknowns)
        forces = -(stiffness[:6] @ moved + loads[:6])
        self.state = np.concatenate([moved[:6], forces, [1.0, 0.0]])
        self.curve = None
        self.starts = [(0.0, self.state)]
        for size, matrix in self.pieces[:-1]:
            place, state = self.starts[-1]
            self.starts.append((place + size, expm(size * matrix) @ state))

    def _state_at(
        self, place: float, piece: int | None = None
    ) -> tuple[np.ndarray, np.ndarray]:
        """Return the state at a place and the equations there."""
        index = piece or 0
        while (
            piece is None
            and index + 1 < len(self.starts)
            and place > self.starts[index + 1][0] * (1 + 1e-12)
        ):
            index += 1
        begin, state = self.starts[index]
        matrix = self.pieces[index][1]
        return expm(max(place - begin, 0.0) * matrix) @ state, matrix

    def at(self, place: float) -> np.ndarray:
        return self._state_at(place)[0][:12]

    def slope(self, place: float, piece: int | None = None) -> np.ndarray:
        """Return the derivative of the state at a place."""
        state, matrix = self._state_at(place, piece)
        return (matrix @ state)[:12]

    def sampled(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Return places along the part with the states and their derivatives there."""
        if self.curve is None:
            count = max(1, _STEPS // len(self.pieces))
            places, states, slopes = [], [], []
            for (begin, state), (size, matrix) in zip(
                self.starts, self.pieces, strict=True
            ):
                step = expm(size / count * matrix)
                for index in range(count + 1):
                    places.append(begin + index * size / count)
                    states.append(state[:12])
                    slopes.append((matrix @ state)[:12])
                    state = step @ state
            self.curve = np.array(places), np.array(states), np.array(slopes)
        return self.curve


class Frame:
    """A model of one load combination, solved exactly."""

    def __init__(
        self,
        data: dict[str, object],
        factors: dict[str, float],
        expected: dict[str, float] | None = None,
    ) -> None:
        """Solve the model, in second-order theory if axial forces are expected."""
        self.data, self.factors = data, factors
        self.second_order = expected is not None
        self._expected = expected or {}
        self.axes = {
            name: np.array(axes, dtype=float) for name, axes in beam_axes(data).items()
        }
        self.materials = {item["id"]: item for item in data["materials"]}
        self.sections = {item["id"]: item for item in data["sections"]}
        self.count = 0
        self.nodes: dict[str, np.ndarray] = {}  # Unknowns to global displacements
        self.known: dict[int, float] = {}
        self.springs: dict[int, float] = {}
        self.turned: dict[str, np.ndarray] = {}
        self._pushes: list[tuple[np.ndarray, np.ndarray]] = []
        self._add_nodes()
        self.parts: dict[str, list[_Part]] = {}
        # Rows that select unknowns are completed when their number is known.
        self._rows: list[tuple[_Part, dict, dict]] = []
        self._ends: list[tuple[dict, np.ndarray]] = []
        # Springs between unknowns: their factors in the elongation, and the stiffness
        self._ties: list[tuple[dict[int, float], float]] = []
        # Where the beam can slide or jumps across its axis, the axial force acts with
        # an offset: factors of the offset in the unknowns, factors of the rotation
        # that its moment works on, beam, and end of its part
        self._slides: list[tuple[dict, dict, str, int, int]] = []
        self._steps: list[tuple[dict, np.ndarray, str, int, int]] = []
        for beam in data["beams"]:
            self._add_beam(beam)
        self._complete()
        self._solve()

    def _add_nodes(self) -> None:
        supports = {support["node"]: support for support in self.data["supports"]}
        self._node_maps: dict[str, dict[int, np.ndarray]] = {}
        for node in self.data["nodes"]:
            first = self.count
            self.count += 6
            turn = np.eye(6)
            support = supports.get(node["id"])
            if support is not None:
                axes = _support_axes(support)
                if axes is not None:
                    turn = np.kron(np.eye(2), axes.T)
                    self.turned[node["id"]] = axes
                for index, dof in enumerate(GLOBAL_DOFS):
                    if dof in support.get("springs", {}):
                        self.springs[first + index] = support["springs"][dof]
                    elif support[dof]:
                        moved = support.get("displacements", {}).get(dof, 0.0)
                        self.known[first + index] = moved
            for dof in node.get("held_directions", []):
                self.known.setdefault(first + GLOBAL_DOFS.index(dof), 0.0)
            self._node_maps[node["id"]] = {
                first + index: turn[:, index] for index in range(6)
            }

    def _cases(self, beam: str | None = None) -> list[tuple[dict, float]]:
        """Return the acting loads with their factors, of a beam or of all."""
        return [
            (load, float(self.factors[load["case"]]))
            for load in self.data["loads"]
            if self.factors.get(load["case"])
            and (beam is None or load.get("beam") == beam)
        ]

    def _add_beam(self, beam: dict) -> None:
        name, length, axes = beam["id"], beam["length"], self.axes[beam["id"]]
        material = self.materials[beam["material"]]
        section = self.sections[beam["section"]]
        turn = np.kron(np.eye(2), axes)
        own = self._cases(name)
        flexibility = _flexibility(material, section)
        rigid = tuple(i for part in beam.get("rigid", []) for i in RIGID_PARTS[part])
        flexibility[list(rigid)] *= _RIGID
        strain = _strains(own, material, section)
        bedding = _bedding(beam, axes)
        spread = self._spread_loads(name, own, material, section, axes, length)

        cuts = {0.0, length}
        for load, _ in own:
            if load["type"] in ("beam_point", "beam_jump"):
                cuts.add(load["position"])
        for begin, end, _, _ in spread:
            cuts |= {begin, end}
        places = [0.0]
        for place in sorted(cuts):
            if place - places[-1] > 1e-9 * length:
                places.append(place)
        places[-1] = length
        places = self._refined(
            places, flexibility, bedding, self._expected.get(name, 0.0), bool(rigid)
        )

        ends = []
        for end in ENDS:
            springs = beam.get(f"springs_{end}", {})
            rows = {
                unknown: turn @ column
                for unknown, column in self._node_maps[beam[f"node_{end}"]].items()
            }
            held = {unknown: column.copy() for unknown, column in rows.items()}
            for dof in (*beam.get(f"releases_{end}", []), *springs):
                index = LOCAL_DOFS.index(dof)
                tie = {unknown: float(c[index]) for unknown, c in held.items()}
                tie[self.count] = -1.0
                if dof in springs:
                    self._ties.append((tie, float(springs[dof])))
                if index in _MOMENTS:
                    # The part behind minus the one before
                    after = 1 if end == "end" else -1
                    about, sign = _MOMENTS[index]
                    turns = {u: sign * float(c[about]) for u, c in held.items()}
                    slide = {unknown: after * value for unknown, value in tie.items()}
                    place = (-1, 2) if end == "end" else (0, 0)
                    self._slides.append((slide, turns, name, *place))
                for column in rows.values():
                    column[index] = 0.0
                rows[self.count] = np.eye(6)[index]
                self.count += 1
            ends.append(rows)
        chain = [ends[0]]
        for _ in places[1:-1]:
            chain.append({self.count + index: np.eye(6)[index] for index in range(6)})
            self.count += 6
        chain.append(ends[1])

        for load, factor in own:
            if load["type"] == "beam_point":
                index = int(np.argmin(np.abs(np.array(places) - load["position"])))
                vector = turn @ _unit(load["direction"]) * load["value"] * factor
                self._ends.append((chain[index], vector))
        self.parts[name] = []
        for index, (begin, end) in enumerate(pairwise(places)):
            loads = np.zeros((2, 6))
            for start, stop, one, two in spread:
                if start <= (begin + end) / 2 <= stop:
                    for row, place in enumerate((begin, end)):
                        share = (place - start) / (stop - start)
                        loads[row, :3] += one + share * (two - one)
            part = _Part(name, begin, end - begin, flexibility, strain, bedding, loads)
            part.rigid = rigid
            self.parts[name].append(part)
            self._rows.append((part, chain[index], chain[index + 1]))
        for load, factor in own:
            if load["type"] == "beam_jump":
                index = int(np.argmin(np.abs(np.array(places) - load["position"])))
                jump = np.eye(6)[LOCAL_DOFS.index(load["direction"])]
                jump = jump * load["value"] * factor
                if index < len(self.parts[name]):
                    self.parts[name][index].shift[:6] += jump
                    self._steps.append((chain[index], jump, name, index, 0))
                else:
                    self.parts[name][-1].shift[6:] -= jump
                    self._steps.append((chain[index], jump, name, -1, 2))

    def _spread_loads(
        self,
        beam: str,
        own: list,
        material: dict,
        section: dict,
        axes: np.ndarray,
        length: float,
    ) -> list[tuple[float, float, np.ndarray, np.ndarray]]:
        """Return loads per length as start, end, and local forces at both."""
        result = []
        for load, factor in own:
            if load["type"] == "beam_distributed":
                direction = load["direction"]
                vector = _unit(direction)[:3]
                if direction[1].isupper():
                    vector = axes @ vector
                result.append(
                    (
                        load["position_start"],
                        load["position_end"],
                        vector * load["value_start"] * factor,
                        vector * load["value_end"] * factor,
                    )
                )
        for load, factor in self._cases():
            # In a construction stage, it can belong to some beams only.
            if load["type"] == "self_weight" and beam in load.get("beams", [beam]):
                weight = load["factor"] * material["rho"] * section["A"] * factor
                vector = axes @ _unit(load["direction"])[:3] * weight
                result.append((0.0, length, vector, vector))
        return result

    def _refined(
        self,
        places: list[float],
        flexibility: np.ndarray,
        bedding: np.ndarray,
        axial: float,
        rigid: bool,
    ) -> list[float]:
        """Divide long parts, so that the exponentials neither overflow nor buckle."""
        growth = 0.0
        if bedding.any():
            matrix = np.zeros((12, 12))
            matrix[:6, 6:] = np.diag(flexibility)
            matrix[1, 5], matrix[2, 4], matrix[10, 8], matrix[11, 7] = 1, -1, 1, -1
            matrix[6:, :6] = bedding
            growth = np.abs(np.linalg.eigvals(_balanced(matrix))).max()
        growth += math.sqrt(axial * max(flexibility[4], flexibility[5]))
        growth *= _RIGID_DIVISION if rigid else 1
        result = places[:1]
        for begin, end in pairwise(places):
            count = max(1, math.ceil((end - begin) * growth / _MAX_ARGUMENT))
            if count > 1000:
                raise AnalyticError(
                    "The loads or the bedding are too large for the bending stiffness"
                )
            result += [begin + (end - begin) * i / count for i in range(1, count + 1)]
        return result

    def _complete(self) -> None:
        def matrix(rows: dict[int, np.ndarray]) -> np.ndarray:
            result = np.zeros((6, self.count))
            for unknown, column in rows.items():
                result[:, unknown] = column
            return result

        self._inner: list[int] = []  # Unknown internal forces of rigid beams
        for part, first, last in self._rows:
            inner = [self.count + index for index in range(6 if part.rigid else 0)]
            self.count += len(inner)
            self._inner += inner
            part.used = np.array([*first, *last, *inner])
            part.shift = np.concatenate([part.shift, np.zeros(len(inner))])
            part.place = np.eye(
                12 + len(inner), len(part.used), len(first) + len(last) - 12
            )
            part.place[:12] = 0.0
            for index, column in enumerate(first.values()):
                part.place[:6, index] = column
            for index, column in enumerate(last.values(), len(first)):
                part.place[6:12, index] = column
        self.nodes = {name: matrix(rows) for name, rows in self._node_maps.items()}
        self.loads = np.zeros(self.count)
        for rows, vector in self._ends:
            self.loads += matrix(rows).T @ vector
        for load, factor in self._cases():
            if load["type"] == "node":
                vector = _unit(load["direction"]) * load["value"] * factor
                self.loads += self.nodes[load["node"]].T @ vector

    def _all_parts(self) -> list[_Part]:
        return [part for parts in self.parts.values() for part in parts]

    def _solve(self) -> None:
        """Solve the equations, in second-order theory with R(N) = N - N*(N) = 0.

        N* are the axial forces from the equilibrium K(N) u = F(N), where K contains
        transcendental functions of N. Newton's method finds the solution.
        """
        self.residuals: list[float] = []
        self._balance(loaded=False)
        if not self.second_order:
            self._check_rigid()
            return
        self._set_axial(self._axial_forces())
        ends = self._balance(loaded=True)
        for _ in range(_MAX_ITERATIONS):
            found = self._axial_forces()
            used = np.array([part.axial for part in self._all_parts()])
            size = max(float(np.abs(found).max()), 1e-9)
            self.residuals.append(float(np.abs(used - found).max()))
            if self.residuals[-1] <= 1e-10 * size + self._rounding():
                self._check_rigid()
                return
            step = self._newton_step(ends, found - used)
            for _ in range(_MAX_HALVINGS):
                self._set_axial(used + step)
                try:
                    ends = self._balance(loaded=True)
                    break
                except _CriticalLoadError:
                    step = step / 2
            else:
                raise _CriticalLoadError(_CRITICAL)
        raise AnalyticError("Second-order theory found no equilibrium")

    def _check_rigid(self) -> None:
        """Reject imposed displacements that only a deformed rigid beam can follow."""
        for beam, parts in self.parts.items():
            if not parts[0].rigid:
                continue
            length = self.length(beam)
            sizes = np.repeat([1.0, length], 3)  # Rotations become displacements
            imposed = max((abs(value) for value in self.known.values()), default=0.0)
            for part in self._all_parts():
                imposed = max(
                    imposed,
                    np.abs(part.shift[:12] * np.tile(sizes, 2)).max(),
                    np.abs(part.strain * sizes).max() * part.length,
                )
            for part in parts:
                rigid = list(part.rigid)
                forces = [part.at(share * part.length)[6:] for share in (0.0, 0.5, 1.0)]
                strain = np.abs(forces).max(axis=0) * part.flexibility * sizes
                if strain[rigid].max() * length > _GIVES_WAY * imposed > 0:
                    raise AnalyticError(
                        f"Beam {beam!r} is rigid, but temperature, prescribed "
                        "displacements, or jumps force it to deform"
                    )

    def _axial_forces(self) -> np.ndarray:
        """Return the axial forces at the start, middle, and end of each part."""
        return np.array(
            [
                [part.at(place)[6] for place in (0.0, part.length / 2, part.length)]
                for part in self._all_parts()
            ]
        )

    def _set_axial(self, axial: np.ndarray) -> None:
        size = max(float(np.abs(axial).max()), 1e-9)
        for part, values in zip(self._all_parts(), axial, strict=True):
            # Rounding errors shall not look like a small axial force.
            part.axial = tuple(
                0.0 if abs(value) <= 1e-9 * size else float(value) for value in values
            )

    def _newton_step(self, ends: list, missing: np.ndarray) -> np.ndarray:
        """Return the change of the axial forces that makes R(N) = 0 in linear terms.

        The unknowns are the displacements and the axial forces:
        K du + d(K u - F)/dN dN = 0 and dN - dN*/du du - dN*/dN dN = N* - N.
        """
        parts = self._all_parts()
        step = 1e-6 * max(float(np.abs([part.axial for part in parts]).max()), 1.0)
        rows, columns, values = [], [], []
        right = [np.zeros(self.count)]
        place_of = {}
        count = self.count

        def add(row: np.ndarray, column: np.ndarray, block: np.ndarray) -> None:
            rows.append(np.repeat(row, len(column)))
            columns.append(np.tile(column, len(row)))
            values.append(np.ravel(block))

        for index, part in enumerate(parts):
            places = part.axial_places()
            own = np.arange(count, count + len(places))
            count += len(places)
            for number, place in enumerate(places):
                for end in range(3)[place]:
                    place_of[id(part), end] = own[number]
            chosen = [
                min(range(3)[place], key=lambda k: abs(k - 1)) for place in places
            ]
            stiffness, loads = ends[index]
            matrix, constants = part.axial_rows(ends[index])
            moved = part.moved(self.unknowns)
            forces, axial = stiffness @ moved + loads, matrix @ moved + constants
            add(own, own, np.eye(len(own)))
            add(own, part.used, -(matrix @ part.place)[chosen])
            right.append(missing[index][chosen])
            before, pieces = part.axial, part.pieces
            for number, place in enumerate(places):
                changed = np.array(before)
                changed[place] += step
                part.axial = tuple(changed)
                part.prepare(True)
                other = part.stiffness()
                more = (other[0] @ moved + other[1] - forces) / step
                add(part.used, own[number : number + 1], part.place.T @ more)
                if part.bedding.any():
                    matrix, constants = part.axial_rows(other)
                    more = (matrix @ moved + constants - axial) / step
                    add(own, own[number : number + 1], -more[chosen])
            part.axial, part.pieces = before, pieces

        def add_forces(factors: dict, beam: str, number: int, end: int, size: float):
            column = place_of[id(self.parts[beam][number]), end]
            unknowns = np.array(list(factors))
            add(unknowns, np.array([column]), size * np.array(list(factors.values())))

        for slide, turns, beam, number, end in self._slides:
            for one, two in ((turns, slide), (slide, turns)):
                offset = sum(f * self.unknowns[u] for u, f in two.items())
                add_forces(one, beam, number, end, -offset)
        for joint, jump, beam, number, end in self._steps:
            for move, (turn, sign) in _MOMENTS.items():
                factors = {unknown: column[turn] for unknown, column in joint.items()}
                add_forces(factors, beam, number, end, -sign * jump[move])
        stiffness = self._matrix.tocoo()
        rows.append(stiffness.row)
        columns.append(stiffness.col)
        values.append(stiffness.data)
        matrix = csc_matrix(
            (np.concatenate(values), (np.concatenate(rows), np.concatenate(columns))),
            shape=(count, count),
        )
        free = np.array([i for i in range(count) if i not in self.known])
        matrix = matrix[np.ix_(free, free)]
        # Displacements and forces have very different sizes.
        size = np.ones(len(free))
        inner = free < self.count
        size[inner] = self._scales(matrix[np.ix_(inner, inner)])
        scale = diags(size)
        found = np.zeros(count)
        found[free] = size * splu((scale @ matrix @ scale).tocsc()).solve(
            size * np.concatenate(right)[free]
        )
        return np.array(
            [[found[place_of[id(part), end]] for end in range(3)] for part in parts]
        )

    def _balance(self, loaded: bool) -> list[tuple[np.ndarray, np.ndarray]]:
        """Solve K(N) u = F(N) with the axial forces of the parts if they are loaded.

        Return the stiffness and the loads at the ends of each part.
        """
        free = np.array(
            [i for i in range(self.count) if i not in self.known], dtype=int
        )
        right = self.loads.copy()
        held = np.array(list(self.springs), dtype=int)
        rows, columns = [held], [held]
        values = [np.array(list(self.springs.values()), dtype=float)]
        ends = []
        for tie, stiffness in self._ties:
            used, factors = np.array(list(tie)), np.array(list(tie.values()))
            rows.append(np.repeat(used, len(used)))
            columns.append(np.tile(used, len(used)))
            values.append(stiffness * np.outer(factors, factors).ravel())
        for slide, turns, beam, number, end in self._slides:
            axial = self.parts[beam][number].axial[end]
            if loaded and axial:
                pairs = np.outer(list(turns.values()), list(slide.values()))
                for one, two, value in (
                    (turns, slide, pairs),
                    (slide, turns, pairs.T),
                ):
                    rows.append(np.repeat(list(one), len(two)))
                    columns.append(np.tile(list(two), len(one)))
                    values.append(-axial * value.ravel())
        for joint, jump, beam, number, end in self._steps:
            axial = self.parts[beam][number].axial[end]
            if loaded and axial:
                for move, (turn, sign) in _MOMENTS.items():
                    for unknown, column in joint.items():
                        right[unknown] += sign * axial * jump[move] * column[turn]
        for part in self._all_parts():
            part.prepare(loaded)
            stiffness, loads = part.stiffness()
            ends.append((stiffness, loads))
            small, used = part.place, part.used
            rows.append(np.repeat(used, len(used)))
            columns.append(np.tile(used, len(used)))
            values.append((small.T @ stiffness @ small).ravel())
            right[used] -= small.T @ (loads + stiffness @ part.shift)
        places = np.concatenate(rows), np.concatenate(columns)
        matrix = csc_matrix(
            (np.concatenate(values), places), shape=(self.count, self.count)
        )
        unknowns = np.zeros(self.count)
        for index, value in self.known.items():
            unknowns[index] = value
        if len(free):
            unknowns[free] = self._equilibrium(
                matrix[np.ix_(free, free)],
                right[free] - (matrix @ unknowns)[free],
                loaded,
            )
        for part, end in zip(self._all_parts(), ends, strict=True):
            part.set_state(unknowns, end)
        self.unknowns = unknowns
        self.unbalanced = matrix @ unknowns - right
        for unknown, stiffness in self.springs.items():
            self.unbalanced[unknown] -= stiffness * unknowns[unknown]
        self._matrix = matrix
        return ends

    def _rounding(self) -> float:
        """Return how exact axial forces can be, which matters for rigid beams."""
        return max(
            1e-13
            * float(np.abs(part.state[:3]).max())
            / part.flexibility[0]
            / part.length
            * (_RIGID if 0 in part.rigid else 1.0)
            for part in self._all_parts()
        )

    def _scales(self, matrix: csc_matrix) -> np.ndarray:
        """Return factors for rows and columns that make their sizes similar."""
        size = np.sqrt(np.abs(matrix.diagonal()))
        if not self._inner:
            if not size.all():
                raise AnalyticError("The structure is unstable: it can move freely")
            return 1 / size
        # Nodes between rigid beams have no stiffness on the diagonal.
        size = np.ones(matrix.shape[0])
        for _ in range(20):
            rows = abs(diags(size) @ matrix @ diags(size)).max(axis=1).toarray().ravel()
            if not rows.all():
                raise AnalyticError("The structure is unstable: it can move freely")
            size /= np.sqrt(rows)
        return size

    def _is_stable(self, scaled: np.ndarray) -> bool:
        """Return whether a structure with rigid beams has a stable equilibrium.

        Its matrix has one negative eigenvalue for each unknown internal force, unless
        the beam itself buckles, and all others must be positive.
        """
        negative = 0
        for part in self._all_parts():
            if part.rigid:
                block = part.stiffness()[0][12:, 12:]
                negative += int(
                    (np.linalg.eigvalsh(_balanced_symmetric(block)) < 0).sum()
                )
        return int((eigvalsh(scaled) > 1e-11).sum()) >= len(scaled) - negative

    def _equilibrium(
        self, matrix: csc_matrix, right: np.ndarray, loaded: bool
    ) -> np.ndarray:
        """Return the displacements; reject mechanisms and more than the critical load."""
        diagonal = 1 / self._scales(matrix)
        scale = diags(1 / diagonal)
        scaled = (scale @ matrix @ scale).tocsc()
        if self._inner:
            full = scaled.toarray()
            if self._is_stable((full + full.T) / 2):
                return np.linalg.solve(full, right / diagonal) / diagonal
            smallest = 0.0
        elif len(right) <= _DENSE:
            full = scaled.toarray()
            smallest = eigvalsh(full, subset_by_index=[0, 0])[0]
        else:
            solver, smallest = _factorized(scaled)
        if smallest > 1e-11:
            right = right / diagonal
            found = (
                np.linalg.solve(full, right)
                if len(right) <= _DENSE
                else solver.solve(right)
            )
            return found / diagonal
        if loaded:
            raise _CriticalLoadError(_CRITICAL)
        raise AnalyticError("The structure is unstable: it can move freely")

    def longest(self) -> float:
        """Return the largest argument of the functions that second order causes."""
        return max(
            part.length
            * math.sqrt(max(map(_growing, part.axial)) * max(part.flexibility[4:]))
            * (_RIGID_DIVISION if part.rigid else 1)
            for part in self._all_parts()
        )

    def largest_axial(self) -> dict[str, float]:
        """Return the axial force of each beam that decides how to divide it."""
        return {
            beam: max(
                _growing(float(part.at(place)[6]))
                for part in parts
                for place in (0.0, part.length / 2, part.length)
            )
            for beam, parts in self.parts.items()
        }

    def _located(self, beam: str, position: float, behind: bool) -> tuple[_Part, float]:
        """Return the part and the place in it just before or behind a position."""
        parts = self.parts[beam]
        gap = 1e-9 * (parts[-1].start + parts[-1].length)
        for part in parts:
            end = part.start + part.length
            if position < end - gap or (position <= end + gap and not behind):
                break
        return part, min(max(position - part.start, 0.0), part.length)

    def state(self, beam: str, position: float, behind: bool = False) -> np.ndarray:
        """Return local displacements and internal forces at a position of a beam."""
        part, place = self._located(beam, position, behind)
        return part.at(place)

    def slope(self, beam: str, position: float, behind: bool = False) -> np.ndarray:
        """Return the derivative of the state at a position of a beam."""
        part, place = self._located(beam, position, behind)
        return part.slope(place)

    def cuts(self, beam: str) -> list[float]:
        """Return the places that divide a beam into parts."""
        return [part.start for part in self.parts[beam]] + [self.length(beam)]

    def length(self, beam: str) -> float:
        last = self.parts[beam][-1]
        return last.start + last.length

    def displacement(self, node: str) -> np.ndarray:
        """Return the global displacements and rotations of a node."""
        return self.nodes[node] @ self.unknowns

    def fitted(self, beam: str, position: float) -> np.ndarray:
        """Return the local displacements from before a beam was built: none."""
        return np.zeros(12)

    def extremes(self, beam: str, index: int) -> tuple[float, float]:
        """Return the largest and smallest value of a component of the state."""
        values = []
        for part in self.parts[beam]:
            places, states, derivatives = part.sampled()
            slopes = derivatives[:, index]
            values += list(states[:, index])
            size = np.abs(slopes).max()
            count = len(places) // len(part.pieces)
            for number, ((left, one), (right, two)) in enumerate(
                pairwise(zip(places, slopes, strict=True))
            ):
                # The equations change a little between pieces, so stay within one.
                piece = number // count
                if (number + 1) % count == 0:
                    continue
                if one * two < 0 and min(abs(one), abs(two)) > 1e-9 * size:

                    def curve(x: float, p: _Part = part, k: int = piece) -> float:
                        return p.slope(x, k)[index]

                    # Rounding errors can change the sign of a slope that is zero.
                    if curve(left) * curve(right) < 0:
                        values.append(part.at(brentq(curve, left, right))[index])
        return max(values), min(values)

    def reaction(self, node: str) -> np.ndarray:
        """Return the global forces and moments of a support on the structure."""
        first = next(iter(self._node_maps[node]))
        return (
            self.nodes[node][:, first : first + 6] @ self.unbalanced[first : first + 6]
        )


def _balanced_symmetric(matrix: np.ndarray) -> np.ndarray:
    """Return a symmetric matrix with a diagonal of 1 or -1."""
    size = np.sqrt(np.abs(matrix.diagonal()))
    return (matrix + matrix.T) / 2 / np.outer(size, size)


def _growing(axial: float) -> float:
    """Return the size of an axial force; tension does not buckle and may be larger."""
    return max(-axial, axial / 9)


def _factorized(matrix: csc_matrix) -> tuple[SuperLU | None, float]:
    """Return the solver of a large symmetric matrix and its smallest eigenvalue.

    Without exchanged rows, as many pivots are negative as eigenvalues are. The value
    is only exact enough to tell whether the matrix is positive definite.
    """
    try:
        solver = splu(
            matrix,
            permc_spec="MMD_AT_PLUS_A",
            diag_pivot_thresh=0.0,
            options={"SymmetricMode": True},
        )
    except RuntimeError:  # Exactly singular
        return None, 0.0
    smallest = float(solver.U.diagonal().min())
    if smallest <= 0 or not np.array_equal(solver.perm_r, solver.perm_c):
        return solver, min(smallest, 0.0)
    vector = np.random.default_rng(0).standard_normal(matrix.shape[0])
    for _ in range(30):
        vector = solver.solve(vector / np.linalg.norm(vector))
    return solver, 1 / float(np.linalg.norm(vector))


def solve(data: dict[str, object], factors: dict[str, float]) -> Frame:
    """Return the exact solution for the factors of the load cases.

    Second-order theory divides long slender beams. The axial forces of first-order
    theory show how; if they grow a lot, the beams are divided again. Third-order
    theory returns a ``LargeFrame``, which offers the same results.
    """
    if analysis_order(data) == 3:
        from myfem.large_deformation import LargeFrame  # It uses this module.

        return LargeFrame(data, factors)
    frame = Frame(data, factors)
    if analysis_order(data) != 2:
        return frame
    for _ in range(_MAX_DIVISIONS):
        expected = {beam: 2 * size for beam, size in frame.largest_axial().items()}
        frame = Frame(data, factors, expected)
        if frame.longest() <= 2 * _MAX_ARGUMENT:
            return frame
    raise AnalyticError("Second-order theory found no equilibrium")


def _support_axes(support: dict) -> np.ndarray | None:
    """Return the axes of an inclined support as rows, or None.

    The global axes are turned about the rotation vector by its length in rad.
    """
    rotation = support.get("rotation", {})
    vector = np.array([rotation.get(dof, 0.0) for dof in GLOBAL_DOFS[3:]])
    if not vector.any():
        return None
    x, y, z = vector
    return expm(np.array([[0.0, -z, y], [z, 0.0, -x], [-y, x, 0.0]])).T


def _unit(direction: str) -> np.ndarray:
    return np.eye(6)["FM".index(direction[0]) * 3 + "XYZ".index(direction[1].upper())]


def _flexibility(material: dict, section: dict) -> np.ndarray:
    """Return the strains, shear strains, twist, and curvatures from unit forces."""
    areas = [section.get(key) for key in ("A_Vy", "A_Vz")]
    return np.array(
        [
            1 / (material["E"] * section["A"]),
            *(1 / (material["G"] * area) if area else 0.0 for area in areas),
            1 / (material["G"] * section["I_T"]),
            1 / (material["E"] * section["I_yy"]),
            1 / (material["E"] * section["I_zz"]),
        ]
    )


def _strains(loads: list, material: dict, section: dict) -> np.ndarray:
    """Return the strains and curvatures of temperature and prestress."""
    result = np.zeros(6)
    for load, factor in loads:
        if load["type"] == "beam_prestress":
            result[0] -= factor * load["value"] / (material["E"] * section["A"])
        elif load["type"] == "beam_temperature":
            alpha = factor * material["alpha"]
            result[0] += alpha * load["uniform"]
            result[4] += alpha * load["gradient_z"]
            result[5] -= alpha * load["gradient_y"]
    return result


def _bedding(beam: dict, axes: np.ndarray) -> np.ndarray:
    values = beam.get("bedding", {})
    result = np.diag([float(values.get(dof, 0.0)) for dof in LOCAL_DOFS])
    along_global = np.diag([float(values.get(dof, 0.0)) for dof in GLOBAL_DOFS[:3]])
    result[:3, :3] += axes @ along_global @ axes.T
    return result


def _number(value: float) -> str:
    text = f"{value:.7g}"
    mantissa, letter, exponent = text.partition("e")
    return f"{mantissa}E{int(exponent)}" if letter else text


def _sum(terms: list[tuple[float, str]]) -> str:
    """Return a formula from factors and functions, without negligible terms."""
    size = max((abs(factor) for factor, _ in terms), default=0.0)
    text = ""
    for factor, name in terms:
        if abs(factor) <= 1e-9 * size or not factor:
            continue
        sign = "-" if factor < 0 else "+"
        shown = _number(abs(factor)) + (f"*{name}" if name else "")
        text += f" {sign} {shown}" if text else f"{'-' if factor < 0 else ''}{shown}"
    return text or "0"


def _powers(factors: list[float]) -> list[tuple[float, str]]:
    names = ["", "s", *(f"s^{power}" for power in range(2, len(factors)))]
    return list(zip(factors, names, strict=False))


def formula(
    part: _Part, index: int, plane: tuple[int, ...], scale: float
) -> str | None:
    """Return a component of the state as a formula of s, or None without one.

    ``plane`` are the components that depend on each other: displacement, rotation,
    shear force, and moment, or displacement and force.
    """
    if len(part.pieces) == 1:
        matrix = part.pieces[0][1] * part.length
    elif part.bedding.any() or index in (1, 2, 4, 5, 10, 11):
        return None
    else:
        # The axial force only changes moments and deflections across the beam.
        matrix = part.generator(0.0) * part.length
    others = [i for i in range(12) if i not in plane]
    if np.abs(matrix[np.ix_(plane, others)]).max() > 0:
        return None  # An inclined bedding couples the directions.
    roots = np.roots(np.poly(_balanced(matrix[np.ix_(plane, plane)])))
    largest = float(np.abs(roots).max()) if len(roots) else 0.0

    def derivatives(count: int) -> np.ndarray:
        state, result = part.state.copy(), []
        for _ in range(count):
            result.append(state[index])
            state = matrix @ state
        return scale * np.array(result)

    # A short part, or first-order theory: a polynomial of the displacements
    if largest < 0.7:
        count = 6 if largest < 1e-3 else 14
        values = derivatives(count)
        factors = [value / math.factorial(n) for n, value in enumerate(values)]
        size = max(map(abs, factors)) if factors else 0.0
        factors = [f if abs(f) > 1e-9 * size else 0.0 for f in factors]
        return _sum(_powers([f / part.length**n for n, f in enumerate(factors)]))

    # Each function: name, and its value for the n-th derivative at the start
    functions: list[tuple[str, object]] = []
    for power, name in enumerate(("", "s", "s^2", "s^3")):
        functions.append((name, _power_derivative(power)))
    for root in roots:
        if abs(root) < 1e-3 * largest or root.imag < -1e-9 * largest:
            continue
        real, wave = root.real / part.length, root.imag / part.length
        growing = abs(root.real) > 1e-6 * largest
        waving = abs(root.imag) > 1e-6 * largest
        front = f"exp({_number(real)}*s)" if growing else ""
        for name, factor in (("cos", 1.0), ("sin", -1j)):
            if not waving and name == "sin":
                continue
            wave_text = f"{name}({_number(wave)}*s)" if waving else ""
            text = "*".join(filter(None, (front, wave_text)))
            exact = complex(root.real if growing else 0, root.imag if waving else 0)
            functions.append((text, _exponential_derivative(exact, factor)))
    count = len(functions)
    system = np.array([[value(n) for _, value in functions] for n in range(count)])
    rows = np.abs(system).max(axis=1)
    factors = np.linalg.solve(system / rows[:, None], derivatives(count) / rows)
    lengths = [part.length**n for n in range(4)] + [1.0] * (count - 4)
    return _sum(
        [
            (factor / length, name)
            for factor, length, (name, _) in zip(
                factors, lengths, functions, strict=True
            )
        ]
    )


def _balanced(matrix: np.ndarray) -> np.ndarray:
    """Scale the forces, so that all entries have a similar size."""
    half = len(matrix) // 2
    softness = np.abs(matrix[:half, half:]).max()
    scale = np.array([1.0] * half + [1 / softness] * half)
    return matrix * scale[None, :] / scale[:, None]


def _power_derivative(power: int):
    return lambda n: float(math.factorial(power)) if n == power else 0.0


def _exponential_derivative(root: complex, factor: complex):
    return lambda n: (factor * root**n).real


def _format(value: float, scale: float, divisor: float = 1000.0) -> str:
    shown = value / divisor
    if abs(value) <= 1e-9 * scale or abs(shown) < 0.0005:
        shown = 0.0
    return f"{shown:.3f}"


def write_results(data: dict[str, object], log: TextIO) -> None:
    """Solve all load combinations and write the results like PyNite's results."""
    log.write("Analytical solution of the beam equations\n")
    order = analysis_order(data)
    if order == 2:
        log.write("Second-order theory\n")
    elif order == 3:
        log.write("Third-order theory: large displacements and rotations\n")
    compression = data.get("conventions", {}).get("axial", "tension") == "compression"
    for combination in data["load_combinations"]:
        name = combination["id"]
        try:
            frame = solve(data, combination["cases"])
        except AnalyticError as error:
            raise AnalyticError(f"Load combination {name}: {error}") from error
        if order == 3 and frame.gives_way:
            log.write(
                f"WARNING: {name}: The results are only valid if the structure is held "
                f"in its plane. Without that, {frame.gives_way}\n"
            )
        if order == 2:
            _write_axial_equations(frame, name, log)
        _write_combination(frame, name, -1 if compression else 1, log)
        if order == 3:
            continue  # There are no formulas for large deformations.
        _write_formulas(frame, name, -1 if compression else 1, log)
    history = _History(data)
    for stage in data.get("stage_models", []):
        history.add(stage)
        _write_combination(history, stage["id"], -1 if compression else 1, log)


class _History:
    """The sum of all construction stages up to one, with the results of a frame."""

    def __init__(self, data: dict[str, object]) -> None:
        self.complete, self.data = data, data
        self.axes = {name: np.array(axes) for name, axes in beam_axes(data).items()}
        self.turned: dict[str, np.ndarray] = {}
        self.parts: dict[str, list[Frame]] = {}  # The steps since a beam was built
        self._chords: dict[str, np.ndarray] = {}  # Local displacements of both ends
        self._moved: dict[str, np.ndarray] = {}
        self._reactions: dict[str, np.ndarray] = {}

    def add(self, stage: dict[str, object]) -> None:
        """Calculate what changes in a stage, and add it."""
        model = stage["model"]
        nodes = {node["id"]: node for node in model["nodes"]}
        loads = [
            *model["loads"],
            *release_loads(nodes, self._released(stage), stage["id"]),
        ]
        try:
            frame = solve({**model, "loads": loads}, {STAGE_CASE: 1.0})
        except AnalyticError as error:
            raise AnalyticError(f"Stage {stage['id']}: {error}") from error
        moved = {name: self._moved.get(name, np.zeros(6)) for name in nodes}
        for beam in model["beams"]:
            if beam["id"] not in self.parts:
                self.parts[beam["id"]] = []
                self._chords[beam["id"]] = np.array(
                    [
                        self.axes[beam["id"]] @ moved[beam[key]][:3]
                        for key in ("node_start", "node_end")
                    ]
                )
            self.parts[beam["id"]].append(frame)
        for name in set(self.parts) - {beam["id"] for beam in model["beams"]}:
            del self.parts[name]
        self._moved = {name: moved[name] + frame.displacement(name) for name in nodes}
        self._reactions = {
            support["node"]: self._reactions.get(support["node"], np.zeros(6))
            + frame.reaction(support["node"])
            for support in model["supports"]
        }
        self.data, self.turned = model, frame.turned

    def _released(self, stage: dict[str, object]) -> list[tuple[str, np.ndarray]]:
        """Return the forces that the removed parts exerted on the nodes."""
        result = [(name, self._reactions[name]) for name in stage["removed_supports"]]
        beams = {beam["id"]: beam for beam in self.data["beams"]}
        for name in stage["removed_beams"]:
            beam = beams[name]
            turn = np.kron(np.eye(2), self.axes[name].T)
            first = self.state(name, 0.0, True)[6:]
            last = self.state(name, beam["length"])[6:]
            result.append((beam["node_start"], turn @ first))
            result.append((beam["node_end"], -turn @ last))
        return result

    def fitted(self, beam: str, position: float) -> np.ndarray:
        """Return the displacements that the nodes had before a beam was built."""
        share = position / self.parts[beam][0].length(beam)
        first, last = self._chords[beam]
        return np.concatenate([(1 - share) * first + share * last, np.zeros(9)])

    def state(self, beam: str, position: float, behind: bool = False) -> np.ndarray:
        """Return local displacements and internal forces at a position of a beam."""
        return self.fitted(beam, position) + sum(
            frame.state(beam, position, behind) for frame in self.parts[beam]
        )

    def _slope(self, beam: str, position: float) -> np.ndarray:
        first, last = self._chords[beam]
        chord = (last - first) / self.parts[beam][0].length(beam)
        return np.concatenate([chord, np.zeros(9)]) + sum(
            frame.slope(beam, position) for frame in self.parts[beam]
        )

    def extremes(self, beam: str, index: int) -> tuple[float, float]:
        """Return the largest and smallest value of a component of the state."""
        frames = self.parts[beam]
        length, values = frames[0].length(beam), []
        cuts = sorted({cut for frame in frames for cut in frame.cuts(beam)})
        for start, end in pairwise(cuts):
            if end - start <= 1e-8 * length:
                continue
            values += [
                self.state(beam, start, True)[index],
                self.state(beam, end)[index],
            ]
            # Just inside, because the slope can jump at the ends
            places = np.linspace(start, end, _STEPS + 1)
            places[0] += 1e-6 * (end - start)
            slopes = [self._slope(beam, place)[index] for place in places]
            values += [self.state(beam, place)[index] for place in places[1:-1]]
            size = max(map(abs, slopes))
            for (left, one), (right, two) in pairwise(zip(places, slopes, strict=True)):
                if one * two < 0 and min(abs(one), abs(two)) > 1e-9 * size:
                    place = brentq(lambda x: self._slope(beam, x)[index], left, right)
                    values.append(self.state(beam, place)[index])
        return max(values), min(values)

    def reaction(self, node: str) -> np.ndarray:
        """Return the global forces and moments of a support on the structure."""
        return self._reactions[node]


def _write_axial_equations(frame: Frame, name: str, log: TextIO) -> None:
    """Write which equations give the axial forces, and how well they are fulfilled."""
    log.write(
        f"=== AXIAL FORCES: {name} ===\n"
        "The axial forces N solve the transcendental equations R(N) = N - N*(N) = 0.\n"
        "N*(N) follows from the exact equilibrium K(N) u = F(N) of second-order theory; K\n"
        "contains sin and cos (tension: sinh and cosh) of L*sqrt(|N|/EI). Newton's method:\n"
    )
    for step, size in enumerate(frame.residuals):
        start = " (N of first-order theory)" if not step else ""
        log.write(f"  Step {step}: largest |R| = {size / 1000:.2g} kN{start}\n")
    log.write("\n")


def _write_combination(
    frame: Frame | _History, name: str, axial: int, log: TextIO
) -> None:
    data = frame.data
    limits = {
        beam: [frame.extremes(beam, index) for index in range(12)]
        for beam in frame.parts
    }
    reactions = {
        support["node"]: frame.reaction(support["node"]) for support in data["supports"]
    }

    def scale(first: int, last: int) -> float:
        inner = [
            abs(v) for rows in limits.values() for r in rows[first:last] for v in r
        ]
        outer = [abs(v) for r in reactions.values() for v in r[first - 6 : last - 6]]
        return max([*inner, *(outer if first >= 6 else [])], default=0.0)

    force, moment, move = scale(6, 9), scale(9, 12), scale(0, 3)
    log.write(f"=== RESULTS: {name} ===\n--- Support reactions ---\n")
    for node, values in reactions.items():
        entries = [
            f"{'FM'[i // 3]}{'XYZ'[i % 3]}="
            + _format(values[i], force if i < 3 else moment)
            + (" kN" if i < 3 else " kN·m")
            for i in (0, 2, 1, 3, 4, 5)
        ]
        log.write(f"{node}: {', '.join(entries)}\n")
        if node in frame.turned:
            turned = np.kron(np.eye(2), frame.turned[node]) @ values
            entries = [
                f"{'fm'[i // 3]}{'xyz'[i % 3]}="
                + _format(value, force if i < 3 else moment)
                + (" kN" if i < 3 else " kN·m")
                for i, value in enumerate(turned)
            ]
            log.write(f"{node} along its inclined axes: {', '.join(entries)}\n")
    log.write("--- Beam results ---\n")
    log.write(
        "Sign convention: positive on the face towards the beam end, along the local "
        f"axes; N is positive in {'tension' if axial > 0 else 'compression'}\n"
    )
    for beam in data["beams"]:
        beam_id, length, axes = beam["id"], beam["length"], frame.axes[beam["id"]]
        log.write(f"{beam_id}:\n  Local axes: ")
        log.write(
            ", ".join(
                f"{letter}=" + " ".join(f"{value + 0.0:.6g}" for value in row.round(9))
                for letter, row in zip("xyz", axes, strict=True)
            )
        )
        places = _sample_places(frame, beam_id, length)
        states = [frame.state(beam_id, x * length, behind) for x, behind in places]
        log.write("\n  Positions: " + ", ".join(f"{x:.6g}" for x, _ in places) + "\n")
        for index, title in enumerate(FORCES, 6):
            sign = axial if title == "N" else 1
            size, unit = (force, "kN") if index < 9 else (moment, "kNm")
            values = ", ".join(_format(sign * state[index], size) for state in states)
            pair = sorted(
                (sign * value for value in limits[beam_id][index]), reverse=True
            )
            log.write(f"  {title} diagram: {values} {unit}\n")
            log.write(
                f"  {title} max/min: "
                + " / ".join(_format(value, size) for value in pair)
                + f" {unit}\n"
            )
        log.write(f"  dz max: {_format(limits[beam_id][2][0], move, 0.001)} mm\n")
        pair = " / ".join(_format(value, move, 0.001) for value in limits[beam_id][1])
        log.write(f"  dy max/min: {pair} mm\n  Deflection line: ")
        shape = []
        for x in (index / 20 for index in range(21)):
            moved = axes.T @ frame.state(beam_id, x * length)[:3]
            moved = [
                0.0 if abs(value) <= 1e-9 * move else 1000 * value for value in moved
            ]
            shape.append(" ".join(f"{value + 0.0:.6g}" for value in (x, *moved)))
        log.write("; ".join(shape) + "\n")
        _write_bedding(frame, beam, axes, log)
    log.write("\n")


def _write_bedding(frame: Frame, beam: dict, axes: np.ndarray, log: TextIO) -> None:
    # The bedding only feels what moved since the beam was built.
    places = [beam["length"] * index / 100 for index in range(101)]
    states = [
        frame.state(beam["id"], place) - frame.fitted(beam["id"], place)
        for place in places
    ]
    for direction, stiffness in beam.get("bedding", {}).items():
        turn = direction[0] == "R"
        axis = np.eye(3)["xyz".index(direction[1].lower())]
        if direction[1].isupper():
            axis = axes @ axis
        first = 3 if turn else 0
        values = [stiffness * float(axis @ s[first : first + 3]) / 1000 for s in states]
        log.write(
            f"  Bedding {'moment' if turn else 'pressure'} {direction} max/min: "
            f"{max(values):.3f} / {min(values):.3f} {'kNm/m' if turn else 'kN/m'}\n"
        )


def _sample_places(
    frame: Frame | _History, beam: str, length: float
) -> list[tuple[float, bool]]:
    """Return 11 equal steps, and both sides of the places of point loads."""
    loads = getattr(frame, "complete", frame.data)["loads"]
    result = [(index / 10, False) for index in range(11)]
    jumps = {
        load["position"] / length
        for load in loads
        if load["type"] == "beam_point"
        and load["beam"] == beam
        and 1e-6 * length < load["position"] < (1 - 1e-6) * length
    }
    result = [item for item in result if all(abs(item[0] - x) > 1e-9 for x in jumps)]
    return sorted(result + [(x, behind) for x in jumps for behind in (False, True)])


def _write_formulas(frame: Frame, name: str, axial: int, log: TextIO) -> None:
    """Write the exact functions of the internal forces and deflections."""
    log.write(f"=== FORMULAS: {name} ===\n")
    log.write(
        "s in m from the start of each part; N and V in kN, M and T in kNm, d in mm\n"
    )
    along, twist = (0, 6), (3, 9)
    in_y, in_z = (1, 5, 7, 11), (2, 4, 8, 10)
    components = (
        ("N", 6, along, axial / 1000), ("Vy", 7, in_y, 1e-3), ("Vz", 8, in_z, 1e-3),
        ("T", 9, twist, 1e-3), ("My", 10, in_z, 1e-3), ("Mz", 11, in_y, 1e-3),
        ("dx", 0, along, 1e3), ("dy", 1, in_y, 1e3), ("dz", 2, in_z, 1e3),
    )  # fmt: skip
    states = [
        np.abs(part.at(place))
        for part in frame._all_parts()
        for place in (0, part.length)
    ]
    sizes = np.max(states, axis=0)
    limits = [sizes[:3].max()] * 6 + [sizes[6:9].max()] * 3 + [sizes[9:].max()] * 3
    for beam, parts in frame.parts.items():
        for part in parts:
            start, end = _number(part.start), _number(part.start + part.length)
            shift = "" if not part.start else f", s = x - {start}"
            log.write(f"{beam}, x = {start} to {end}{shift}:\n")
            middle = np.abs(part.at(part.length / 2))
            missing = []
            for title, index, plane, scale in components:
                largest = max(abs(part.state[index]), middle[index])
                if largest <= 1e-9 * limits[index]:
                    continue
                text = formula(part, index, plane, scale)
                if text is None:
                    missing.append(title)
                else:
                    log.write(f"  {title} = {text}\n")
            if missing:
                reason = (
                    "the axial force varies"
                    if len(part.pieces) > 1
                    else "the bedding couples the directions"
                )
                log.write(f"  {', '.join(missing)}: no elementary formula, {reason}\n")
    log.write("\n")


def run(data: dict[str, object], warnings: list[str], output: Path) -> None:
    """Solve a prepared model and write its result file."""
    with output.open("w", encoding="utf-8") as log:
        for text in warnings:
            log.write(f"WARNING: {text}\n")
        try:
            write_results(data, log)
        except AnalyticError as error:
            log.write(f"CALCULATION FAILED: {error}\n")
            raise


def run_json(text: str, warnings: list[str], output: Path) -> None:
    """Solve a prepared model from JSON text; used by the generated Python file."""
    run(json.loads(text), warnings, output)
