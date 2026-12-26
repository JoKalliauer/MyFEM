# AI created the file
# Author: Copilot
# Copyright, License: GPLv3
# Created: 2026-11-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-11-22 19:28 CET: Copilot: Generated and ran standalone PyNite scripts
# 2026-11-22 19:40 CET: Copilot: Defaulted result output to a matching .out file
# 2026-11-23 21:17 CET: Copilot: Migrated model metadata and filtered fallback deflections
# 2026-11-23 21:33 CET: Copilot: Migrated legacy model versions to format 0.1
# 2026-11-23 21:53 CET: Copilot: Applied precision output and retained format 0.1
# 2026-11-23 22:15 CET: Copilot: Preserved centered PyNite statics cells
# 2026-11-24 22:02 CET: Copilot: Exported beams from format 0.2 and rejected older versions
# 2026-11-24 23:39 CET: Copilot: Accepts compatible timestamped 0.2 model versions
# 2026-11-27 20:06 CET: Copilot: Exports sampled N, V, and M diagrams
# 2026-11-28 22:03 CET: Copilot: Exports nodal loads and member point loads
# 2026-12-05 19:45 CET: Copilot: Validates format 0.3 and all 3D load directions
# 2026-12-07 20:00 CET: Claude: Generated scripts locate a sibling result file
#   relative to themselves, so they stay runnable after moving to another computer
# 2026-12-21 23:27 CET: Claude Opus 5.6: Exports releases, axial behavior, springs,
#   prescribed displacements, self-weight, and second-order (P-Delta) analysis
# 2026-12-21 23:59 CET: Claude Opus 5.6: Exports buckling loads and shapes
# 2026-12-22 00:06 CET: Claude Opus 5.6: Adds lateral-torsional buckling and initial imperfections
# 2026-12-22 00:35 CET: Claude Opus 5.6: Adds temperature, prestress, bedding, mechanism detection,
#   and influence lines
# 2026-12-22 00:55 CET: Claude Opus 5.6: Prints all six internal forces with right-handed signs
# 2026-12-22 00:59 CET: Claude Opus 5.6: Adds the plastic hinge analysis
# 2026-12-22 01:09 CET: Claude Opus 5.6: Reduces plastic moments by the axial force
# 2026-12-22 01:17 CET: Claude Opus 5.6: Adds the shear deformation of beams
# 2026-12-22 01:49 CET: Claude Opus 5.6: Solves inclined supports in their own axes
# 2026-12-22 02:11 CET: Claude Opus 5.6: Prints the deflection line of each beam
# 2026-12-22 09:37 CET: Claude Opus 5.6: Warns about sections with a product of inertia
# 2026-12-23 22:24 CET: Claude Opus 5.6: Solves distributed loads in local axes and per projected length
# 2026-12-25 03:17 CET: Claude Opus 5.6: Solves nodes with hinge=true
# 2026-12-25 05:05 CET: Claude Opus 5.6: Corrects trapezoidal loads on divided beams
# 2026-12-25 05:16 CET: Claude Opus 5.6: Adds bedding along and about local axes
# 2026-12-25 05:25 CET: Claude Opus 5.6: Adds cross sections that vary along a beam
# 2026-12-25 05:38 CET: Claude Opus 5.6: Adds envelopes and trains of moving loads
# 2026-12-25 07:50 CET: Claude Opus 5.6: Prints which loads give the extreme values of envelopes
# 2026-12-25 08:16 CET: Claude Opus 5.6: Adds the analytical solver
# 2026-12-25 18:19 CET: Claude Opus 5.6: Takes the solver of models that do not name one
# 2026-12-25 21:02 CET: Claude Opus 5.6: Calculates buckling lengths
# 2026-12-25 21:36 CET: Claude Opus 5.6: Checks normal stresses and deflections
# 2026-12-25 21:51 CET: Claude Opus 5.6: Adds springs between nodes and at beam ends, and offset beam ends
# 2026-12-25 22:00 CET: Claude Opus 5.6: Calculates natural frequencies
# 2026-12-25 22:23 CET: Claude Opus 5.6: Designs steel by EN 1993-1-1 and timber by EN 1995-1-1
# 2026-12-26 12:03 CET: Claude Opus 5.6: Adds construction stages
# 2026-12-26 15:48 CET: Claude Opus 5.6: Iterates axial forces in second-order theory and corrects moments behind loads
# 2026-12-26 16:31 CET: Claude Opus 5.6: Connects beams only at their ends, like the analytical solver
# 2026-12-26 19:40 CET: Claude Opus 5.6: Selects the governing load combinations of each beam
# 2026-12-26 20:03 CET: Claude Opus 5.6: Adds jumps and kinks in beams
# 2026-12-26 20:37 CET: Claude Opus 5.6: Adds a setting for the number of elements
# 2026-12-26 20:52 CET: Claude Opus 5.6: Shows results with three decimals, and accepts axial forces that only vary by rounding errors
# 2026-12-26 23:43 CET: Claude Opus 5.6: Names second- and third-order theory instead of P-Delta
# 2026-12-27 00:19 CET: Claude Opus 5.6: Holds model IQ100 out of its plane with every solver

"""Generate and run a standalone PyNite script from a MyFEM JSON model."""

import argparse
import json
import math
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from string import Template

from myfem.catalogue import validate_profile, validate_timber
from myfem.connections import validate_connections
from myfem.design_options import validate_design
from myfem.distributed_loads import with_true_lengths
from myfem.envelopes import (
    envelope_warnings,
    validate_envelopes,
    with_train_positions,
)
from myfem.node_hinges import (
    hinge_warnings,
    touching_node_warnings,
    with_held_plane,
    with_node_hinges,
)
from myfem.section_shapes import section_warnings
from myfem.stages import stage_warnings, validate_stages, with_stage_models
from myfem.structural_options import (
    ELASTIC_MODULI,
    IMPOSED_LOADS,
    analysis_order,
    analysis_solver,
    buckling_mode_count,
    is_planar,
    plastic_analysis,
    validate_beam_options,
    validate_beddings,
    validate_conventions,
    validate_distributed_load,
    validate_imperfections,
    validate_influence_lines,
    validate_load_height,
    validate_section_shape,
    validate_self_weight,
    validate_shear_areas,
    validate_strain_loads,
    validate_strength,
    validate_support_options,
    validate_thermal_expansion,
    validate_warping_constant,
    vibration_mode_count,
)
from myfem.varying_sections import validate_varying_sections, with_section_tables
from myfem.versioning import is_compatible_format_version

# Factors for the number of elements that the settings offer
REFINEMENTS = (1, 2, 4)

PYTHON_TEMPLATE = Template('''# AI created the file
# Author: MyFEM generator
# Copyright, License: GPLv3
# Created: $created_date

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# $created_time: MyFEM: Generated this PyNite model from JSON

"""Standalone PyNite model generated by MyFEM."""

$combination_comment

from contextlib import redirect_stdout
from copy import copy
from io import StringIO
from itertools import product
import json
from pathlib import Path

import numpy as np
from Pynite import FEModel3D, PhysMember
from Pynite.Analysis import (
    _calc_reactions,
    _check_statics,
    _check_TC_convergence,
    _partition,
    _partition_D,
    _store_displacements,
)
from Pynite.Member3D import Member3D
from Pynite.Spring3D import Spring3D
from scipy.linalg import cholesky, eigh, solve_triangular
from scipy.optimize import nnls
from scipy.sparse import coo_matrix, csc_matrix, diags
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import LinearOperator, eigsh, splu, spsolve

MODEL_DATA = json.loads($model_data)
OUTPUT_LOG = $output_log
SECOND_ORDER = MODEL_DATA.get("analysis", {}).get("order", 1) == 2
BUCKLING_MODES = MODEL_DATA.get("analysis", {}).get("buckling_modes", 0)
VIBRATION_MODES = MODEL_DATA.get("analysis", {}).get("vibration_modes", 0)
GRAVITY = 9.81  # m/s²
# Second-order and buckling accuracy need several elements per beam
# (see _add_inner_nodes).
REFINEMENT = $refinement  # multiplies the number of elements
BEAM_SEGMENTS = 8 * REFINEMENT
# Every element of a beam with a varying section has a constant one.
VARYING_SEGMENTS = 40 * REFINEMENT
MAX_EIGENVALUES = 300
# Buckling lengths use this many modes of every part that buckles independently.
LENGTH_MODES = 10
PLASTIC = MODEL_DATA.get("analysis", {}).get("plastic", False)
MODEL_WARNINGS = $model_warnings
# A hinge between two nodes is only found at a node, so loaded beams need many.
PLASTIC_SEGMENTS = 40
MAX_PLASTIC_STEPS = 2000
MAX_MOTIONS = 6
COMPRESSION_IS_POSITIVE = (
    MODEL_DATA.get("conventions", {}).get("axial", "tension") == "compression"
)
MAX_IMPERFECTION_STEPS = 30
MAX_AXIAL_STEPS = 100
INNER_NODE_PREFIX = "__myfem_"
GLOBAL_DOFS = ("DX", "DY", "DZ", "RX", "RY", "RZ")
LOCAL_DOFS = ("Dx", "Dy", "Dz", "Rx", "Ry", "Rz")


def _shear_ratios(part) -> tuple[float, float]:
    """Return 12 * E * I / (G * A_V * L^2) for bending about local y and z.

    It compares shear with bending deformation. Without a shear area it is 0, and
    the beam is rigid in shear.
    """
    section, material = part.section, part.material
    factor = 12 * material.E / (material.G * part.L() ** 2)
    along_y, along_z = section.shear_areas
    return (
        factor * section.Iy / along_z if along_z else 0.0,
        factor * section.Iz / along_y if along_y else 0.0,
    )


def _soften(stiffness: np.ndarray, ratios: tuple[float, float]) -> np.ndarray:
    """Add shear deformation to a stiffness matrix of bending only.

    A constant shear force V shifts the beam ends by V * L / (G * A_V) against each
    other. This flexibility acts in series with the bending of the beam.
    """
    for end, ratio in ((8, ratios[0]), (7, ratios[1])):
        if ratio:
            column = stiffness[:, end]
            share = ratio / (1 + ratio) / column[end]
            stiffness = stiffness - share * np.outer(column, column)
    return stiffness


class ShearFlexibleMember(Member3D):
    """PyNite element that also deforms in shear (Timoshenko beam).

    Cross sections stay plane but need not stay normal to the beam axis. The
    rotations of the nodes are those of the cross sections.
    """

    # Stiffness of springs between the beam and its nodes by local unknown (0 to 11).
    hinge_springs: dict[int, float] = {}

    def _ke_unc(self) -> np.ndarray:
        return _soften(super()._ke_unc(), _shear_ratios(self))

    def _loose(self) -> tuple[list[int], np.ndarray]:
        """Return the released and sprung unknowns and the springs that hold them."""
        loose = [
            index
            for index in range(12)
            if self.Releases[index] or index in self.hinge_springs
        ]
        return loose, np.diag([self.hinge_springs.get(index, 0.0) for index in loose])

    def _condensed(self, stiffness: np.ndarray) -> np.ndarray:
        """Return the stiffness between the nodes instead of between the beam ends."""
        loose, springs = self._loose()
        inner = stiffness[np.ix_(loose, loose)] + springs
        return stiffness - stiffness[:, loose] @ np.linalg.solve(inner, stiffness[loose])

    def ke(self, combo_name: str | None = None) -> np.ndarray:
        if not self.hinge_springs:
            return super().ke(combo_name)
        if combo_name is not None and not self.active.get(combo_name, True):
            return np.zeros((12, 12))
        return self._condensed(self._ke_unc())

    def fer(self, combo_name: str = "Combo 1") -> np.ndarray:
        if not self.hinge_springs:
            return super().fer(combo_name)
        loose, springs = self._loose()
        stiffness, reactions = self._ke_unc(), self._fer_unc(combo_name)
        inner = stiffness[np.ix_(loose, loose)] + springs
        return reactions - stiffness[:, loose] @ np.linalg.solve(inner, reactions[loose])

    # The unknowns of a node with an inclined support act along the support axes.
    def Ke(self) -> np.ndarray:
        turn = _node_turn(self)
        return turn.T @ (super().Ke() + _bedding_stiffness(self)) @ turn

    def Kg(self, P: float = 0.0) -> np.ndarray:
        turn = _node_turn(self)
        return turn.T @ super().Kg(P) @ turn

    def F(self, combo_name: str = "Combo 1") -> np.ndarray:
        forces = _node_turn(self).T @ super().F(combo_name)
        if self.model.solution == "P-Delta" and _has_offset(self):
            forces = forces + _offset_stiffness(self, combo_name) @ super().D(combo_name)
        return forces

    def FER(self, combo_name: str = "Combo 1") -> np.ndarray:
        return _node_turn(self).T @ super().FER(combo_name)

    def D(self, combo_name: str = "Combo 1") -> np.ndarray:
        """Return the global displacements, also while they are being calculated."""
        return _node_turn(self, only_while_solving=True) @ super().D(combo_name)

    def _fer_unc(self, combo_name: str = "Combo 1") -> np.ndarray:
        reactions = super()._fer_unc(combo_name)
        ratios = _shear_ratios(self)
        if not any(ratios):
            return reactions
        # With the reactions of a beam that is rigid in shear, the end would move by
        # the integral of V / (G * A_V). The end is fixed, so this is taken back.
        axes = self.T()[:3, :3]
        couple = np.zeros(3)
        for direction, value, _, case in self.PtLoads:
            factor = self.model.load_combos[combo_name].factors.get(case, 0.0)
            if direction[0] == "M":
                local = np.eye(3)["xyz".index(direction[1].lower())]
                if direction[1].isupper():
                    local = axes @ local
                couple += factor * value * local
        stiffness, reactions = self._ke_unc(), reactions.copy()
        ends = reactions[:, 0]
        shear_z = ends[4] + ends[10] + couple[1]
        shear_y = -(ends[5] + ends[11] + couple[2])
        for end, integral, area in (
            (7, shear_y, self.section.shear_areas[0]),
            (8, shear_z, self.section.shear_areas[1]),
        ):
            if area:
                gap = integral / (self.material.G * area)
                reactions -= gap * stiffness[:, [end]]
        return reactions

    def kg(self, P: float = 0) -> np.ndarray:
        """Return the geometric stiffness for the axial force P (tension positive).

        PyNite takes P from the distance of the nodes. Axial hinges and their springs
        take a part of it, or all. Its term P/L along the beam is left out: the
        elongation of a beam does not depend on its axial force in second-order theory.
        """
        if P and any(self.Releases[i] or i in self.hinge_springs for i in (0, 6)):
            P *= self.ke()[0, 0] * self.L() / (self.material.E * self.section.A)
        if self.hinge_springs:
            released, springs = self.Releases, self.hinge_springs
            self.Releases, self.hinge_springs = [False] * 12, {}
            whole = self.kg(P)  # Now without its hinges
            self.Releases, self.hinge_springs = released, springs
            elastic = self._ke_unc()
            return self._condensed(elastic + whole) - self._condensed(elastic)
        ratios = _shear_ratios(self)
        if not any(ratios) or not P:
            matrix = np.array(super().kg(P))
            matrix[[0, 6], :] = matrix[:, [0, 6]] = 0.0
            return matrix
        section, length = self.section, self.L()
        matrix = np.zeros((14, 14))
        polar = (section.Iy + section.Iz) / section.A
        matrix[[3, 9], [3, 9]] = polar / length
        matrix[[3, 9], [9, 3]] = -polar / length
        points, weights = np.polynomial.legendre.leggauss(4)
        for point, weight in zip((points + 1) * length / 2, weights * length / 2):
            for ratio, place in zip(ratios, (LATERAL_Z, LATERAL_Y)):
                row = _place_functions(_hermite(point, length, ratio)[1], *place)
                matrix += weight * np.outer(row, row)
        matrix = P * matrix[:12, :12]
        fixed, loose = self._partition_D()
        result = np.zeros((12, 12))
        result[np.ix_(fixed, fixed)] = matrix[np.ix_(fixed, fixed)]
        if loose:
            result[np.ix_(fixed, fixed)] -= matrix[np.ix_(fixed, loose)] @ np.linalg.solve(
                matrix[np.ix_(loose, loose)], matrix[np.ix_(loose, fixed)]
            )
        return result

    def _end_displacements(self, combo_name: str) -> np.ndarray:
        """Return the local displacements of the beam, which hinges let differ."""
        ends = self.d(combo_name)[:, 0].copy()
        loose, springs = self._loose()
        if not any(index % 6 < 3 for index in loose):
            return ends  # Rotations follow from the bending moments.
        stiffness, reactions = self._ke_unc(), self._fer_unc(combo_name)[:, 0]
        if self.model.solution == "P-Delta":
            axial = float((ends[6] - ends[0]) * self.section.A * self.material.E / self.L())
            fixed = copy(self)
            fixed.Releases, fixed.hinge_springs = [False] * 12, {}
            if any(index in (0, 6) for index in loose):
                axial *= self.ke()[0, 0] * self.L() / (self.material.E * self.section.A)
            stiffness = stiffness + fixed.kg(axial)
        tight = [index for index in range(12) if index not in loose]
        forces = springs @ ends[loose] - reactions[loose]
        forces -= stiffness[np.ix_(loose, tight)] @ ends[tight]
        inner = stiffness[np.ix_(loose, loose)] + springs
        ends[loose] = np.linalg.lstsq(inner, forces, rcond=1e-12)[0]
        return ends

    def _segment_member(self, combo_name: str = "Combo 1") -> None:
        """Turn the bending curve so that it also meets the end of the beam."""
        super()._segment_member(combo_name)
        displacements, length = self._end_displacements(combo_name), self.L()
        second_order = self.model.solution == "P-Delta"
        gaps = displacements - self.d(combo_name)[:, 0]
        for segments, start, end, sign in (
            (self.SegmentsZ, 1, 7, 1),
            (self.SegmentsY, 2, 8, -1),
        ):
            turn = (gaps[end] - gaps[start]) / length
            for segment in segments:
                segment.delta1 += gaps[start] + turn * segment.x1
                segment.theta1 += sign * turn
        for segment in (*self.SegmentsY, *self.SegmentsZ):
            segment.delta_x1 += gaps[0]
        for segments, end, sign, ratio in zip(
            (self.SegmentsY, self.SegmentsZ), (8, 7), (-1, 1), _shear_ratios(self)
        ):
            if ratio:
                last = segments[-1]
                reached = last.deflection(last.length(), second_order)
                turn = (displacements[end] - reached) / length
                for segment in segments:
                    segment.delta1 += turn * segment.x1
                    segment.theta1 += sign * turn

    def deflection(
        self, Direction: str, x: float, combo_name: str = "Combo 1"
    ) -> float:
        """Return the deflection due to bending and shear."""
        value = super().deflection(Direction, x, combo_name)
        if Direction == "dx" or not self.active[combo_name]:
            return value
        along_y = Direction == "dy"
        area = self.section.shear_areas[0 if along_y else 1]
        if not area:
            return value
        # Shear adds the integral of V / (G * A_V); its straight part is already in
        # the bending curve. PyNite's shear force has the opposite sign.
        segments = self.SegmentsZ if along_y else self.SegmentsY
        part = whole = 0.0
        for segment in segments:
            size = segment.length()
            whole += _shear_integral(segment, size)
            part += _shear_integral(segment, min(max(x - segment.x1, 0.0), size))
        return value - (part - whole * x / self.L()) / (self.material.G * area)

    def moment(self, Direction: str, x: float, combo_name: str = "Combo 1") -> float:
        """Return the bending moment, in second-order theory with the axial force.

        Behind a load within the element, PyNite forgets the moment of the axial force
        from before the load, and its deflection is only approximate. Here, the
        deflection agrees with both nodes and has the curvature M / (E * I) between.
        """
        value = super().moment(Direction, x, combo_name)
        if self.model.solution != "P-Delta" or not self.active[combo_name]:
            return value
        places, added = self._axial_moments(Direction == "My", combo_name)
        segments = self.SegmentsY if Direction == "My" else self.SegmentsZ
        return _static_moment(segments, x) + float(np.interp(x, places, added))

    def _axial_moments(
        self, about_y: bool, combo_name: str
    ) -> tuple[np.ndarray, np.ndarray]:
        """Return places and the moments of the axial force there."""
        store = self.__dict__.setdefault("_second_order_moments", {})
        moved = self.d(combo_name)[[2, 8] if about_y else [1, 7], 0]
        segments = self.SegmentsY if about_y else self.SegmentsZ
        stamp = id(segments), float(moved[0]), float(moved[1]), segments[0].M1
        known = store.get((about_y, combo_name))
        if known is not None and known[0] == stamp:
            return known[1]
        places = np.linspace(0.0, self.L(), 33)
        step, share = places[1], places / places[-1]
        axial = np.array([_segment_at(segments, x).P1 for x in places[:-1] + step / 2])
        inertia = self.section.Iy if about_y else self.section.Iz
        straight = (moved[1] - moved[0]) * share
        moments = np.array([_static_moment(segments, x) for x in places])
        curvature = -(moments + axial[0] * straight) / (self.material.E * inertia)
        slope = np.concatenate([[0.0], np.cumsum(curvature[1:] + curvature[:-1])])
        slope *= step / 2
        bow = np.concatenate([[0.0], np.cumsum(slope[1:] + slope[:-1])]) * step / 2
        deflection = straight + bow - bow[-1] * share
        added = np.concatenate([[0.0], np.cumsum(axial * np.diff(deflection))])
        store[about_y, combo_name] = stamp, (places, added)
        return places, added


def _segment_at(segments: list, x: float):
    """Return the segment of PyNite at a place; at a load, the one behind it."""
    for segment in segments:
        if round(x, 10) < round(segment.x2, 10):
            return segment
    return segments[-1]


def _static_moment(segments: list, x: float) -> float:
    """Return the bending moment without that of the axial force."""
    segment = _segment_at(segments, x)
    return float(segment.moment(x - segment.x1, False))


def _shear_integral(segment, x: float) -> float:
    growth = (segment.w2 - segment.w1) / segment.length()
    return segment.V1 * x + segment.w1 * x**2 / 2 + growth * x**3 / 6


class OffsetNode:
    """The end of a beam that is rigidly connected to a node beside it.

    It has its own place. Everything else, such as the displacements, is that of the
    node; ``_node_turn`` moves them to the beam end.
    """

    def __init__(self, node, offset: list[float]) -> None:
        self.node, self.offset = node, np.array(offset, dtype=float)
        self.X, self.Y, self.Z = (
            float(getattr(node, axis) + value) for axis, value in zip("XYZ", offset)
        )

    def __getattr__(self, name: str):
        if name == "node":  # Not yet set, for example while copying
            raise AttributeError(name)
        return getattr(self.node, name)

    def __eq__(self, other: object) -> bool:
        return self.node is getattr(other, "node", other)

    def __hash__(self) -> int:
        return hash(self.node)

    def distance(self, other) -> float:
        """Return the distance to another node."""
        return float(
            np.linalg.norm([self.X - other.X, self.Y - other.Y, self.Z - other.Z])
        )


def _lever(arm: np.ndarray) -> np.ndarray:
    """Return the matrix from rotations to the displacements at the end of an arm."""
    x, y, z = arm
    return np.array([[0.0, z, -y], [-z, 0.0, x], [y, -x, 0.0]])


def _offset_of(node) -> np.ndarray:
    return getattr(node, "offset", np.zeros(3))


def _has_offset(part) -> bool:
    return bool(_offset_of(part.i_node).any() or _offset_of(part.j_node).any())


def _arm_stiffness(arm: np.ndarray, force: np.ndarray) -> np.ndarray:
    """Return the moments per rotation of a rigid arm with a force at its end.

    An arm that turns also moves its end towards the node, by half the square of the
    angle. A force on the end of a compressed arm therefore pushes it over.
    """
    both = np.outer(force, arm)
    return (both + both.T) / 2 - float(force @ arm) * np.eye(3)


def _offset_stiffness(part, combination_id: str) -> np.ndarray:
    """Return the geometric stiffness of the offsets of an element."""
    forces = part.T().T @ part.f(combination_id)[:, 0]
    matrix = np.zeros((12, 12))
    for start, node in ((0, part.i_node), (6, part.j_node)):
        place = slice(start + 3, start + 6)
        matrix[place, place] = _arm_stiffness(_offset_of(node), forces[start : start + 3])
    turn = _support_turn(part)
    return turn.T @ matrix @ turn


def _connection_stiffness(
    model: FEModel3D, combination_id: str
) -> dict[tuple[int, int], float]:
    """Return the geometric stiffness of offsets and of springs between nodes."""
    parts = [
        (part, _offset_stiffness(part, combination_id))
        for member in model.members.values()
        if member.active[combination_id]
        for part in member.sub_members.values()
        if _has_offset(part)
    ]
    parts += [
        (spring, spring.geometric_stiffness(combination_id))
        for spring in model.springs.values()
    ]
    result: dict[tuple[int, int], float] = {}
    for part, matrix in parts:
        unknowns = [
            node.ID * 6 + index for node in (part.i_node, part.j_node) for index in range(6)
        ]
        for row, column in zip(*np.nonzero(matrix)):
            place = unknowns[row], unknowns[column]
            result[place] = result.get(place, 0.0) + float(matrix[row, column])
    return result


class ConnectedModel(FEModel3D):
    """PyNite model whose offsets and springs also act in the deformed structure."""

    def Kg(self, combo_name="Combo 1", log=False, sparse=True, first_step=True):
        matrix = super().Kg(combo_name, log, sparse, first_step)
        extra = {} if first_step else _connection_stiffness(self, combo_name)
        if not extra:
            return matrix
        rows, columns = zip(*extra)
        added = coo_matrix((list(extra.values()), (rows, columns)), shape=matrix.shape)
        return (matrix + added).tocoo() if sparse else matrix + added.toarray()


def _moved_at(node, shape: np.ndarray) -> np.ndarray:
    """Return the global translation of a node or of an offset beam end."""
    row = shape[node.ID]
    return row[:3] + _lever(_offset_of(node)) @ row[3:]


def _node_turn(part, only_while_solving: bool = False) -> np.ndarray:
    """Return the matrix from the unknowns of both end nodes to the beam ends.

    The result has global directions. Offset ends also move with the node's rotation.
    """
    turn = _support_turn(part, only_while_solving)
    for start, node in ((0, part.i_node), (6, part.j_node)):
        offset = _offset_of(node)
        if offset.any():
            turn[start : start + 3] += _lever(offset) @ turn[start + 3 : start + 6]
    return turn


def _support_turn(part, only_while_solving: bool = False) -> np.ndarray:
    turn = np.eye(12)
    for start, node in ((0, part.i_node), (6, part.j_node)):
        axes = getattr(node, "support_axes", None)
        if axes is None or (only_while_solving and not node.is_turned):
            continue
        for first in (start, start + 3):
            turn[first : first + 3, first : first + 3] = axes.T
    return turn


def _bedding(beam: dict, axes: np.ndarray) -> np.ndarray | None:
    """Return the bedding per length in local axes, or None.

    The rows of ``axes`` are the local axes. The bedding can be given along global
    and local axes and against rotation about local axes.
    """
    values = beam.get("bedding")
    if not values:
        return None
    result = np.diag([float(values.get(dof, 0.0)) for dof in LOCAL_DOFS])
    along_global = np.diag([float(values.get(dof, 0.0)) for dof in GLOBAL_DOFS[:3]])
    result[:3, :3] += axes @ along_global @ axes.T
    return result


def _bedding_stiffness(part) -> np.ndarray:
    """Return the global stiffness of the bedding, which acts at both end nodes."""
    result = np.zeros((12, 12))
    if part.bedding is not None:
        turn = part.T()[:6, :6]
        half = turn.T @ part.bedding @ turn * part.L() / 2
        result[:6, :6] = result[6:, 6:] = half
    return result


def _support_axes(support: dict) -> np.ndarray | None:
    """Return the axes of an inclined support as rows, or None.

    The global axes are turned about the rotation vector by its length in rad.
    """
    rotation = support.get("rotation", {})
    vector = np.array([rotation.get(dof, 0.0) for dof in GLOBAL_DOFS[3:]])
    angle = float(np.linalg.norm(vector))
    if not angle:
        return None
    x, y, z = vector / angle
    cross = np.array([[0.0, -z, y], [z, 0.0, -x], [-y, x, 0.0]])
    turned = np.eye(3) + np.sin(angle) * cross + (1 - np.cos(angle)) * cross @ cross
    return turned.T


def _inclined_nodes(model: FEModel3D) -> list:
    return [
        node
        for node in model.nodes.values()
        if getattr(node, "support_axes", None) is not None
    ]


def _in_global_axes(model: FEModel3D, shape: np.ndarray) -> np.ndarray:
    """Turn nodal unknowns (one row per node) into global directions."""
    shape = shape.copy()
    for node in _inclined_nodes(model):
        for part in (slice(0, 3), slice(3, 6)):
            shape[node.ID, part] = node.support_axes.T @ shape[node.ID, part]
    return shape


NODE_RESULTS = (
    ("DX", "DY", "DZ"),
    ("RX", "RY", "RZ"),
    ("RxnFX", "RxnFY", "RxnFZ"),
    ("RxnMX", "RxnMY", "RxnMZ"),
)


def _analyze(
    model: FEModel3D, check_statics: bool = False, second_order: bool = False
) -> None:
    """Run PyNite, with the directions of inclined supports as nodal unknowns.

    PyNite knows global supports only. The nodes of inclined supports are therefore
    solved in the support axes; loads and results are global before and after.
    """
    inclined = _inclined_nodes(model)
    loads = {node.name: node.NodeLoads for node in inclined}
    for node in inclined:
        node.is_turned = True
        node.NodeLoads = [
            (f"{direction[0]}{axis}", float(value * share), case)
            for direction, value, case in node.NodeLoads
            for axis, share in zip(
                "XYZ", node.support_axes[:, "XYZ".index(direction[1])]
            )
            if share
        ]
    if second_order:
        model.analyze_PDelta()
        _settle_axial_forces(model)
    else:
        model.analyze()
    for node in inclined:
        node.is_turned = False
        node.NodeLoads = loads[node.name]
        for names in NODE_RESULTS:
            fields = [getattr(node, name) for name in names]
            for combination_id in list(fields[0]):
                turned = [field[combination_id] for field in fields]
                for field, value in zip(fields, node.support_axes.T @ turned):
                    field[combination_id] = float(value)
    if check_statics:
        # The bedding also carries loads, but it is not a support.
        _add_bedding_forces(model, 1)
        _check_statics(model)
        _add_bedding_forces(model, -1)


def _axial_forces(model: FEModel3D, combination_id: str) -> np.ndarray:
    """Return what the geometric stiffness depends on: the forces of beams and springs."""
    values = [0.0]
    for member in model.members.values():
        if member.active[combination_id]:
            for part in member.sub_members.values():
                ends = part.d(combination_id)[:, 0]
                strain = (ends[6] - ends[0]) / part.L()
                values.append(strain * part.material.E * part.section.A)
        else:
            values += [0.0] * len(member.sub_members)
    for spring in model.springs.values():
        axial, others = spring.divided_force(combination_id)
        values += [axial, *others]
    return np.array(values)


def _axial_rounding(model: FEModel3D, combination_id: str) -> float:
    """Return how exact axial forces can be, which matters for rigid beams."""
    moved = max(
        abs(getattr(node, dof)[combination_id])
        for node in model.nodes.values()
        for dof in GLOBAL_DOFS[:3]
    )
    stiffest = max(
        (
            part.material.E * part.section.A / part.L()
            for member in model.members.values()
            for part in member.sub_members.values()
        ),
        default=0.0,
    )
    return 1e-13 * stiffest * moved


def _has_settled(change: float, before: float, size: float, rounding: float) -> bool:
    """Return whether axial forces of this size no longer change from step to step.

    Many short elements make the solution of the equations less exact. The change then
    stays small, but does not get smaller than ``before``. Close to the critical load,
    it would still get smaller in each step.
    """
    if change <= 1e-8 * size + 1e-6 + rounding:
        return True
    return change <= 1e-6 * size and change >= before


def _settle_axial_forces(model: FEModel3D) -> None:
    """Repeat second-order analysis until the axial forces no longer change.

    PyNite calculates only once with the axial forces of first-order theory. The
    deflections can change them, for example by the overturning moment of a frame.
    """
    free, held, moved = _partition_D(model)
    for combination in model.load_combos.values():
        name = combination.name
        forces = _partition(model, model.P(name) - model.FER(name), free, held)[0]
        before = _axial_forces(model, name)
        last_change = np.inf
        for _ in range(MAX_AXIAL_STEPS):
            stiffness = model.Ke(name, check_stability=False) + model.Kg(
                name, first_step=False
            )
            inner, outer, _, _ = _partition(model, stiffness.tocsr(), free, held)
            if free:
                right = forces - outer @ np.asarray(moved).reshape(-1, 1)
                found = spsolve(inner.tocsc(), right).reshape(-1, 1)
                if not np.isfinite(found).all():
                    raise RuntimeError(f"Load combination {name} is unstable")
                _store_displacements(model, found, moved, free, held, combination)
            # Beams that act in tension or compression only can change, too.
            settled = _check_TC_convergence(model, name, log=False)
            after = _axial_forces(model, name)
            change, size = np.abs(after - before).max(), np.abs(after).max()
            rounding = _axial_rounding(model, name)
            if settled and _has_settled(change, last_change, size, rounding):
                break
            before, last_change = after, change
        else:
            model.analyze_PDelta()
            _check_buckling(model)
            raise RuntimeError(
                f"The axial forces of load combination {name} do not settle in "
                "second-order theory. The loads are probably close to or above the "
                "critical (buckling) load."
            )
    _calc_reactions(model)


class CouplingSpring(Spring3D):
    """Springs between two nodes along and about the global axes and along their line.

    The springs sit in the middle between the nodes, on rigid arms. Their forces are
    therefore in equilibrium, also with a distance between the nodes.
    """

    def __init__(self, model: FEModel3D, data: dict, i_node, j_node) -> None:
        super().__init__(data["id"], i_node, j_node, 0.0, model.load_combos)
        self.model = model
        start, end = (np.array([n.X, n.Y, n.Z]) for n in (i_node, j_node))
        arm = (end - start) / 2
        self.gap = np.hstack([-np.eye(6), np.eye(6)])
        self.gap[:3, 3:6] = -_lever(arm)
        self.gap[:3, 9:] = _lever(-arm)
        values = data["springs"]
        self.arm, self.axial_stiffness = arm, float(values.get("axial", 0.0))
        self.stiffness = np.diag([float(values.get(dof, 0.0)) for dof in GLOBAL_DOFS])
        self.along = np.zeros(6)
        if self.axial_stiffness:
            self.along[:3] = arm / np.linalg.norm(arm)
            self.stiffness += self.axial_stiffness * np.outer(self.along, self.along)

    def L(self) -> float:
        return self.i_node.distance(self.j_node)

    def Ke(self) -> np.ndarray:
        turn = _support_turn(self)
        gap = self.gap @ turn
        return gap.T @ self.stiffness @ gap

    def F(self, combo_name: str = "Combo 1") -> np.ndarray:
        matrix = self.Ke()
        if self.model.solution == "P-Delta":
            matrix = matrix + self.geometric_stiffness(combo_name)
        return matrix @ self.D(combo_name)

    def divided_force(self, combination_id: str) -> tuple[float, np.ndarray]:
        """Return the force of the axial spring and the force of the other ones."""
        gap = self.gap @ _support_turn(self) @ self.D(combination_id)[:, 0]
        axial = self.axial_stiffness * float(self.along @ gap)
        return axial, (self.stiffness @ gap)[:3] - axial * self.along[:3]

    def geometric_stiffness(self, combination_id: str) -> np.ndarray:
        """Return the stiffness from the forces of the springs, like that of a truss."""
        turn = _support_turn(self)
        axial, forces = self.divided_force(combination_id)
        matrix = np.zeros((12, 12))
        if self.axial_stiffness:
            along = self.along[:3]
            across = axial / self.L() * (np.eye(3) - np.outer(along, along))
            both = np.hstack([-np.eye(3), np.zeros((3, 3)), np.eye(3), np.zeros((3, 3))])
            matrix += both.T @ across @ both
        matrix[3:6, 3:6] += _arm_stiffness(self.arm, -forces)
        matrix[9:, 9:] += _arm_stiffness(-self.arm, forces)
        return turn.T @ matrix @ turn

    def forces(self, combination_id: str) -> np.ndarray:
        """Return the global forces and moments that the springs exert on their end."""
        return self.stiffness @ self.gap @ self.D(combination_id)[:, 0]


def _add_bedding_forces(model: FEModel3D, sign: int) -> None:
    """Add the forces of the bedding to the reactions of the nodes."""
    names = [name for group in NODE_RESULTS[2:] for name in group]
    for member in model.members.values():
        for part in member.sub_members.values():
            if part.bedding is None:
                continue
            stiffness = _bedding_stiffness(part)
            for combination_id in model.load_combos:
                forces = -sign * stiffness @ part.D(combination_id)[:, 0]
                for start, node in ((0, part.i_node), (6, part.j_node)):
                    arm = _offset_of(node)
                    forces[start + 3 : start + 6] += np.cross(arm, forces[start : start + 3])
                for node, values in ((part.i_node, forces[:6]), (part.j_node, forces[6:])):
                    for name, value in zip(names, values):
                        getattr(node, name)[combination_id] += float(value)


# PyNite divides every beam into elements of this class.
PhysMember.Member3D = ShearFlexibleMember
_divide = PhysMember.PhysMember.descritize


def _section_at(beam: dict, share: float) -> dict[str, float]:
    """Return the section properties at a relative position of a beam.

    Between the places of the table, areas and radii of gyration change linearly.
    """
    table = beam.get("section_table")
    if not table:
        return _record("sections", beam["section"])
    place = min(max(share, 0.0), 1.0) * (len(table) - 1)
    index = min(int(place), len(table) - 2)
    first, last, share = table[index], table[index + 1], place - index
    area = first["A"] * (1 - share) + last["A"] * share
    result = {"A": area}
    for key in first.keys() & last.keys() - {"A"}:
        if key.startswith("A_"):
            result[key] = first[key] * (1 - share) + last[key] * share
            continue
        power = 1 if key.startswith("W") else 2
        low, high = (
            (item[key] / item["A"]) ** (1 / power) for item in (first, last)
        )
        result[key] = area * (low * (1 - share) + high * share) ** power
    return result


def _set_section(section, values: dict):
    """Give a section of PyNite the properties and return it."""
    section.A, section.J = values["A"], values["I_T"]
    section.Iy, section.Iz = values["I_yy"], values["I_zz"]
    section.shear_areas = values.get("A_Vy"), values.get("A_Vz")
    section.warping_constant = values.get("I_w", 0.0)
    return section


def _divided(beam: dict) -> bool:
    """Return whether a beam always needs several elements."""
    return bool(beam.get("bedding") or beam.get("section_table"))


def _divide_beam(member) -> None:
    """Divide a beam at its inner nodes and give every element its share of the loads.

    PyNite would also divide it at every other node on its axis, and connect both.
    In MyFEM, only the ends of a beam connect it to nodes.

    PyNite's own shares are wrong where a load that is not uniform spans more than
    two elements: it changes the start value before it calculates the end value.
    """
    everything = member.model.nodes
    member.model.nodes = {
        name: node
        for name, node in everything.items()
        if getattr(node, "inner_of", None) == member.name
    }
    try:
        _divide(member)
    finally:
        member.model.nodes = everything
    beam = _record("beams", member.name)
    bedding = _bedding(beam, member.T()[:3, :3])
    start, previous = 0.0, None
    for part in member.sub_members.values():
        length = part.L()
        part.bedding = bedding
        if beam.get("section_table"):
            middle = (start + length / 2) / member.L()
            part.section = _set_section(copy(part.section), _section_at(beam, middle))
        part.hinge_springs = {}
        for first, node, key in (
            (0, member.i_node, "springs_start"),
            (6, member.j_node, "springs_end"),
        ):
            if part.i_node is node if first == 0 else part.j_node is node:
                part.hinge_springs = part.hinge_springs | {
                    first + LOCAL_DOFS.index(dof): float(value)
                    for dof, value in beam.get(key, {}).items()
                }
        part.section_before = previous or part.section
        previous = part.section

        def local(x: float) -> float:
            """Avoid places that are rounded to just before the end of the element.

            PyNite would add loads at the end to the internal forces there.
            """
            return length if abs(x - length) <= 1e-9 * length else x

        part.PtLoads = [
            (direction, value, local(x), case)
            for direction, value, x, case in part.PtLoads
        ]
        part.DistLoads = []
        for direction, w1, w2, x1, x2, *rest in member.DistLoads:
            low, high = max(x1, start), min(x2, start + length)
            if high - low <= 1e-9 * length:
                continue
            values = [w1 + (w2 - w1) * (x - x1) / (x2 - x1) for x in (low, high)]
            places = low - start, local(high - start)
            part.DistLoads.append([direction, *values, *places, *rest])
        start += length


PhysMember.PhysMember.descritize = _divide_beam


def _segment_count(beam: dict, length: float) -> int:
    """Return the number of elements; bedded and varying beams need short ones.

    Bedding acts through springs at the nodes. Twenty of them per characteristic
    length represent the continuous support well. This length is (4 * E * I / k)^(1/4)
    for a bedding k and (E * I / k)^(1/2) for a bedding k against rotation.
    """
    fewest = BEAM_SEGMENTS
    if beam.get("section_table"):
        fewest = 2 * (len(beam["section_table"]) - 1) * REFINEMENT
        fewest = max(VARYING_SEGMENTS, fewest)
    if not beam.get("bedding"):
        return min(fewest, 200 * REFINEMENT)
    material = _record("materials", beam["material"])
    table = beam.get("section_table") or [_record("sections", beam["section"])]
    section = {key: min(item.get(key, 0.0) for item in table) for key in table[0]}
    bending = material["E"] * min(section["I_yy"], section["I_zz"])
    lengths = []
    for dof, value in beam["bedding"].items():
        if dof == "Rx":
            lengths.append((material["G"] * section["I_T"] / value) ** 0.5)
        elif dof[0] == "R":
            lengths.append((bending / value) ** 0.5)
        else:
            lengths.append((4 * bending / value) ** 0.25)
            # Beams that are soft in shear bend within an even shorter length.
            lengths += [
                (material["G"] * section[key] / value) ** 0.5
                for key in ("A_Vy", "A_Vz")
                if key in section
            ]
    halves = int(np.ceil(10 * REFINEMENT * length / min(lengths)))
    return 2 * min(max(halves, fewest // 2), 100 * REFINEMENT)


def _add_inner_node(model: FEModel3D, beam_id: str, label: object, point) -> None:
    """Add a node that divides one beam."""
    name = f"{INNER_NODE_PREFIX}{beam_id}_{label}"
    model.add_node(name, *(float(value) for value in point))
    model.nodes[name].inner_of = beam_id


def _add_inner_nodes(
    model: FEModel3D, beam_ids: set[str], fractions: dict[str, list[float]]
) -> None:
    """Subdivide beams, because one element per beam overestimates buckling loads.

    ``fractions`` lists relative positions to use instead of equal elements.
    """
    position = {
        node["id"]: np.array([node["x"], node["y"], node["z"]], dtype=float)
        for node in MODEL_DATA["nodes"]
    }
    axes = {
        beam["id"]: tuple(
            position[beam[f"node_{end}"]]
            + np.array(beam.get(f"offset_{end}", (0.0, 0.0, 0.0)))
            for end in ("start", "end")
        )
        for beam in MODEL_DATA["beams"]
    }

    for beam in MODEL_DATA["beams"]:
        if beam["id"] not in beam_ids:
            continue
        start, end = axes[beam["id"]]
        segments = _segment_count(beam, float(np.linalg.norm(end - start)))
        equal = [index / segments for index in range(1, segments)]
        for index, fraction in enumerate(fractions.get(beam["id"], equal), 1):
            point = start + (end - start) * fraction
            _add_inner_node(model, beam["id"], index, point)


def _one_sided(beam: dict) -> bool:
    return bool(beam.get("tension_only") or beam.get("compression_only"))


def _imposed_forces(load: dict, section) -> tuple[float, float, float]:
    """Return N, My and Mz that would cause the imposed strain of a free beam."""
    beam = next(b for b in MODEL_DATA["beams"] if b["id"] == load["beam"])
    if load["type"] == "beam_prestress":
        return -load["value"], 0.0, 0.0
    material = next(m for m in MODEL_DATA["materials"] if m["id"] == beam["material"])
    factor = material["E"] * material["alpha"]
    return (
        factor * section.A * load["uniform"],
        factor * section.Iy * load["gradient_z"],
        -factor * section.Iz * load["gradient_y"],
    )


def _imposed(beam_id: str, combination_id: str, section) -> np.ndarray:
    """Return the imposed N, My and Mz of a beam in a load combination."""
    cases = next(
        c["cases"] for c in MODEL_DATA["load_combinations"] if c["id"] == combination_id
    )
    total = np.zeros(3)
    for load in MODEL_DATA["loads"]:
        if (
            load["type"] in ("beam_temperature", "beam_prestress")
            and load["beam"] == beam_id
        ):
            forces = np.array(_imposed_forces(load, section))
            total += cases.get(load["case"], 0.0) * forces
    return total


def _saint_venant(part) -> np.ndarray:
    """Return the elastic stiffness of an element whose twist changes linearly."""
    section, modulus, length = part.section, part.material.E, part.L()
    bending = modulus * section.Iy, modulus * section.Iz
    matrix = _elastic_matrix(
        length, modulus * section.A, bending, (0.0, 0.0), _shear_ratios(part)
    )
    torsion = part.material.G * section.J / length
    matrix[np.ix_([3, 9], [3, 9])] += torsion * np.array([[1, -1], [-1, 1]])
    return matrix


def _jump_motion(load: dict, distance: float) -> np.ndarray:
    """Return the local motion that a jump causes at a distance behind it.

    The part behind the jump moves like a rigid body.
    """
    motion = np.zeros(6)
    index = LOCAL_DOFS.index(load["direction"])
    motion[index] = load["value"]
    if index == 4:
        motion[2] = -load["value"] * distance
    elif index == 5:
        motion[1] = load["value"] * distance
    return motion


def _jump_forces(part, load: dict, position: float) -> np.ndarray:
    """Return the end forces that would cause a jump at a position of an element."""
    ends = np.zeros(14)
    ends[6:12] = _jump_motion(load, part.L() - position)
    return _saint_venant(part) @ ends


def _jumps(beam_id: str, combination_id: str) -> list[tuple[dict, float]]:
    """Return the jumps in a beam with their factors in a load combination."""
    found = [
        load
        for load in MODEL_DATA["loads"]
        if load["type"] == "beam_jump" and load["beam"] == beam_id
    ]
    if not found:
        return []
    cases = _record("load_combinations", combination_id)["cases"]
    return [(load, cases.get(load["case"], 0.0)) for load in found]


def _jump_change(
    member, beam_id: str, position: float, combination_id: str
) -> np.ndarray:
    """Return what PyNite's N, Vy, Vz, T, My, and Mz lack because of jumps.

    PyNite only knows the equivalent end loads of the whole beam, so its forces
    belong to the total deformation. Signs are those of the results, with tension
    positive.
    """
    change = np.zeros(6)
    jumps = _jumps(beam_id, combination_id)
    if not jumps:
        return change
    whole = member.model.members[beam_id]
    if member is not whole:
        nodes = whole.i_node, member.i_node
        first, second = (np.array([node.X, node.Y, node.Z]) for node in nodes)
        position += float(np.linalg.norm(second - first))
    for load, factor in jumps:
        change += factor * _jump_forces(whole, load, load["position"])[:6]
    change[4] += position * change[2]
    change[5] -= position * change[1]
    return change


def _deflection(
    member, beam_id: str, direction: str, position: float, combination_id: str
) -> float:
    """Return the displacement of a beam along a local axis, with its jumps."""
    value = float(member.deflection(direction, position, combination_id))
    row = ("dx", "dy", "dz").index(direction)
    for load, factor in _jumps(beam_id, combination_id):
        ends = np.zeros(14)
        ends[6:12] = _jump_motion(load, member.L() - load["position"])
        value -= factor * float((_Superposition._motion(member, position) @ ends)[row])
        if position > load["position"]:
            behind = _jump_motion(load, position - load["position"])
            value += factor * float(behind[row])
    return value


def _deflection_extremes(
    member, beam_id: str, direction: str, combination_id: str
) -> tuple[float, float]:
    """Return the largest and smallest displacement of a beam along a local axis."""
    jumps = _jumps(beam_id, combination_id)
    if not jumps:
        return (
            float(member.max_deflection(direction, combination_id)),
            float(member.min_deflection(direction, combination_id)),
        )
    length = member.L()
    places = {float(place) for place in np.linspace(0, length, 201)}
    for load, _ in jumps:
        places |= {load["position"], min(load["position"] + 1e-9 * length, length)}
    values = [
        _deflection(member, beam_id, direction, place, combination_id)
        for place in places
    ]
    return max(values), min(values)


def _section_of(member, position: float):
    """Return the section of the element at a position of a beam or element."""
    if getattr(member, "sub_members", None):
        member = member.find_member(position)[0]
    return member.section


def _axial(member, beam_id: str, position: float, combination_id: str) -> float:
    """Return the axial force in PyNite's convention (compression is positive)."""
    imposed = _imposed(beam_id, combination_id, _section_of(member, position))
    jump = _jump_change(member, beam_id, position, combination_id)[0]
    return float(member.axial(position, combination_id) + imposed[0] - jump)


def _moment(
    member, beam_id: str, direction: str, position: float, combination_id: str
) -> float:
    """Return the bending moment in PyNite's convention."""
    imposed = _imposed(beam_id, combination_id, _section_of(member, position))
    shift = -imposed[1] if direction == "My" else imposed[2]
    jump = _jump_change(member, beam_id, position, combination_id)
    shift += jump[4] if direction == "My" else -jump[5]
    return float(member.moment(direction, position, combination_id) + shift)


def _axial_sign() -> int:
    """Return -1 if the model asks for positive compression, else 1."""
    return -1 if COMPRESSION_IS_POSITIVE else 1


def _internal_force(
    member, beam_id: str, name: str, position: float, combination_id: str
) -> float:
    """Return N, Vy, Vz, T, My, or Mz as acting on the positive face.

    A force or moment on the face with the outward normal +x is positive along
    the positive local axis. PyNite uses the opposite sign, except for My.
    """
    spread = _spread_bedding(member, name, position, combination_id)
    if name == "N":
        axial = _axial(member, beam_id, position, combination_id)
        return -_axial_sign() * (axial - spread)
    if name in ("Vy", "Vz", "T"):
        jump = _jump_change(member, beam_id, position, combination_id)
        spread += float(jump[("N", "Vy", "Vz", "T").index(name)])
    if name in ("Vy", "Vz"):
        return spread - float(member.shear(f"F{name[1]}", position, combination_id))
    if name == "T":
        return spread - float(member.torque(position, combination_id))
    sign = 1 if name == "My" else -1
    return spread + sign * _moment(member, beam_id, name, position, combination_id)


def _spread_bedding(member, name: str, position: float, combination_id: str) -> float:
    """Return the change of an internal force if the bedding acts along the beam.

    The springs at the nodes make steps in the diagrams. Half of each step belongs
    to either side of its node, so a line between them gives the smooth diagram.
    """
    part, position = member.find_member(position)
    if part.bedding is None:
        return 0.0
    row = part.bedding[("N", "Vy", "Vz", "T", "My", "Mz").index(name)]
    if not row.any():
        return 0.0
    ends = (part.T() @ part.D(combination_id))[:, 0]
    share = position / part.L()
    return float(
        (share * row @ ends[6:] - (1 - share) * row @ ends[:6]) * part.L() / 2
    )


def _internal_extremes(
    member, beam_id: str, name: str, combination_id: str
) -> tuple[float, float]:
    """Return maximum and minimum of an internal force along a beam."""
    beam = _record("beams", beam_id)
    imposed = _imposed(beam_id, combination_id, member.section)
    # PyNite's own search ignores the deflection within an element, which makes the
    # largest moments of second-order theory too small.
    deformed = member.model.solution == "P-Delta" and name in ("My", "Mz")
    varying = beam.get("section_table") and imposed.any()
    if beam.get("bedding") or varying or deformed or _jumps(beam_id, combination_id):
        nodes = [position for position, _ in _nodes_along(member.model, beam_id)]
        # Steps between the elements hide the exact extremes, so look at 200 places.
        steps = int(np.ceil(200 / (len(nodes) - 1)))
        places = {
            float(place)
            for ends in zip(nodes, nodes[1:])
            for place in np.linspace(*ends, steps + 1)
        }
        places.update(_sample_positions(member.model, beam))
        values = [
            _internal_force(member, beam_id, name, place * member.L(), combination_id)
            for place in places
        ]
        return max(values), min(values)
    normal, moment_y, moment_z = imposed
    if name == "N":
        values = [
            -_axial_sign() * (extreme(combination_id) + normal)
            for extreme in (member.max_axial, member.min_axial)
        ]
    elif name in ("Vy", "Vz"):
        values = [
            -extreme(f"F{name[1]}", combination_id)
            for extreme in (member.max_shear, member.min_shear)
        ]
    elif name == "T":
        values = [
            -extreme(combination_id) for extreme in (member.max_torque, member.min_torque)
        ]
    else:
        sign, shift = (1, -moment_y) if name == "My" else (-1, moment_z)
        values = [
            sign * (extreme(name, combination_id) + shift)
            for extreme in (member.max_moment, member.min_moment)
        ]
    return float(max(values)), float(min(values))


def build_model(
    subdivided: set[str] | None = None,
    fractions: dict[str, list[float]] | None = None,
) -> FEModel3D:
    """Build the model; beams named in ``subdivided`` get inner nodes.

    A one-sided beam goes slack as a whole, which would leave inner nodes
    unsupported. A subdivided beam therefore always acts in both directions.
    """
    if subdivided is None:
        subdivided = {beam["id"] for beam in MODEL_DATA["beams"] if _divided(beam)}
        if SECOND_ORDER or MODEL_DATA.get("imperfections"):
            subdivided = {
                beam["id"] for beam in MODEL_DATA["beams"] if not _one_sided(beam)
            }
    model = ConnectedModel()

    for node in MODEL_DATA["nodes"]:
        model.add_node(node["id"], node["x"], node["y"], node["z"])

    for material in MODEL_DATA["materials"]:
        model.add_material(
            material["id"],
            material["E"],
            material["G"],
            material["nu"],
            material["rho"],
        )

    for section in MODEL_DATA["sections"]:
        model.add_section(
            section["id"],
            section["A"],
            section["I_yy"],
            section["I_zz"],
            section["I_T"],
        )
        _set_section(model.sections[section["id"]], section)

    for beam in MODEL_DATA["beams"]:
        model.add_member(
            beam["id"],
            beam["node_start"],
            beam["node_end"],
            beam["material"],
            beam["section"],
            tension_only=beam.get("tension_only", False)
            and beam["id"] not in subdivided,
            comp_only=beam.get("compression_only", False)
            and beam["id"] not in subdivided,
        )
        member = model.members[beam["id"]]
        for name, key in (("i_node", "offset_start"), ("j_node", "offset_end")):
            if key in beam:
                setattr(member, name, OffsetNode(getattr(member, name), beam[key]))
        releases = {
            f"{direction}{end}": True
            for end, key in (("i", "releases_start"), ("j", "releases_end"))
            for direction in beam.get(key, [])
        }
        if releases:
            model.def_releases(beam["id"], **releases)

    for support in MODEL_DATA["supports"]:
        model.def_support(
            support["node"],
            support["DX"],
            support["DY"],
            support["DZ"],
            support["RX"],
            support["RY"],
            support["RZ"],
        )
        model.nodes[support["node"]].support_axes = _support_axes(support)
        model.nodes[support["node"]].is_turned = False
        for direction, value in support.get("displacements", {}).items():
            model.def_node_disp(support["node"], direction, value)
    # No beam holds the rotation of a hinged node (see its beam releases), and
    # model IQ100 is held out of its plane.
    for node in MODEL_DATA["nodes"]:
        for direction in node.get("held_directions", []):
            setattr(model.nodes[node["id"]], f"support_{direction}", True)

    _add_inner_nodes(model, subdivided, fractions or {})
    for support in MODEL_DATA["supports"]:
        for direction, stiffness in support.get("springs", {}).items():
            model.def_support_spring(support["node"], direction, stiffness)

    for spring in MODEL_DATA.get("springs", []):
        ends = (model.nodes[spring[key]] for key in ("node_start", "node_end"))
        model.springs[spring["id"]] = CouplingSpring(model, spring, *ends)

    for load in MODEL_DATA["loads"]:
        if load["type"] == "node":
            model.add_node_load(
                load["node"],
                load["direction"],
                load["value"],
                case=load["case"],
            )
        elif load["type"] == "beam_point":
            model.add_member_pt_load(
                load["beam"],
                load["direction"],
                load["value"],
                load["position"],
                case=load["case"],
            )
        elif load["type"] == "beam_distributed":
            model.add_member_dist_load(
                load["beam"],
                load["direction"],
                load["value_start"],
                load["value_end"],
                load["position_start"],
                load["position_end"],
                case=load["case"],
            )
        elif load["type"] in ("beam_temperature", "beam_prestress"):
            # End loads that strain a free beam by the imposed amount. PyNite then
            # returns forces of the total strain; _axial and _moment correct them.
            # With a varying section, they act at the ends of all elements.
            member = model.members[load["beam"]]
            member.descritize()
            position, before = 0.0, np.zeros(3)
            steps = []
            for part in member.sub_members.values():
                imposed = np.array(_imposed_forces(load, part.section))
                steps.append((position, before - imposed))
                position, before = position + part.L(), imposed
            steps.append((member.L(), before))
            for position, values in steps:
                for direction, value in zip(("Fx", "My", "Mz"), values):
                    if value:
                        model.add_member_pt_load(
                            load["beam"],
                            direction,
                            float(value),
                            position,
                            case=load["case"],
                        )
        elif load["type"] == "beam_jump":
            # End loads that deform the beam like the jump; _jump_change and
            # _deflection correct the results.
            member = model.members[load["beam"]]
            forces = _jump_forces(member, load, load["position"])
            for position, first in ((0.0, 0), (member.L(), 6)):
                for direction, value in zip(
                    ("Fx", "Fy", "Fz", "Mx", "My", "Mz"), forces[first : first + 6]
                ):
                    if value:
                        model.add_member_pt_load(
                            load["beam"],
                            direction,
                            float(value),
                            position,
                            case=load["case"],
                        )
        elif load["type"] == "self_weight":
            for beam in MODEL_DATA["beams"]:
                member = model.members[beam["id"]]
                parts = [member]
                if beam.get("section_table"):
                    member.descritize()
                    parts = list(member.sub_members.values())
                position = 0.0
                for part in parts:
                    weight = load["factor"] * member.material.rho * part.section.A
                    model.add_member_dist_load(
                        beam["id"],
                        load["direction"],
                        weight,
                        weight,
                        position,
                        min(position + part.L(), member.L()),
                        case=load["case"],
                        self_weight=True,
                    )
                    position += part.L()
        else:
            raise ValueError(f"Unsupported load type: {load['type']!r}")

    for combination in MODEL_DATA["load_combinations"]:
        model.add_load_combo(combination["id"], combination["cases"])
        for spring in model.springs.values():
            spring.active[combination["id"]] = True

    return model


def _free_dofs(model: FEModel3D) -> dict[int, tuple[str, str]]:
    """Return direction and node name of every unrestrained equation."""
    return {
        node.ID * 6 + index: (dof, node.name)
        for node in model.nodes.values()
        for index, dof in enumerate(GLOBAL_DOFS)
        if not getattr(node, f"support_{dof}")
        and getattr(node, f"Enforced{dof}") is None
    }


def _place(node_name: str) -> str:
    if node_name.startswith(INNER_NODE_PREFIX):
        beam_id = node_name.removeprefix(INNER_NODE_PREFIX).rsplit("_", 1)[0]
        return f"beam {beam_id}"
    return f"node {node_name}"


def _check_buckling(model: FEModel3D) -> None:
    """Reject loads beyond the critical load.

    P-Delta analysis solves a linear system and returns finite but meaningless
    results there. Equilibrium is stable only while the elastic plus geometric
    stiffness of the free directions is positive definite.
    """
    labels = _free_dofs(model)
    free = list(labels)
    if not free:
        return
    for combination in MODEL_DATA["load_combinations"]:
        name = combination["id"]
        stiffness = (
            model.Ke(name, check_stability=False) + model.Kg(name, first_step=False)
        ).tocsr()[free][:, free].toarray()
        scale = 1.0 / np.sqrt(np.maximum(np.abs(np.diag(stiffness)), 1e-300))
        scaled = stiffness * scale[:, None] * scale[None, :]
        scaled = (scaled + scaled.T) / 2 + 1e-12 * np.eye(len(free))
        try:
            np.linalg.cholesky(scaled)
        except np.linalg.LinAlgError:
            mode = np.linalg.eigh(scaled)[1][:, 0]
            dof, node_name = labels[free[int(np.argmax(np.abs(mode)))]]
            axes = getattr(model.nodes[node_name], "support_axes", None)
            inclined = " (inclined support axis)" if axes is not None else ""
            raise RuntimeError(
                f"Load combination {name} exceeds the critical (buckling) load; "
                f"the structure gives way mainly in {dof} at {_place(node_name)}"
                f"{inclined}. "
                "Torsional buckling is judged without warping stiffness."
            ) from None


def _nodes_along(model: FEModel3D, beam_id: str) -> list[tuple[float, object]]:
    """Return (relative position, node) of all nodes of a beam in order."""
    member = model.members[beam_id]
    origin = np.array([member.i_node.X, member.i_node.Y, member.i_node.Z])
    nodes = {
        node.name: node
        for part in member.sub_members.values()
        for node in (part.i_node, part.j_node)
    }
    length = member.L()
    return sorted(
        (
            (float(np.linalg.norm([node.X, node.Y, node.Z] - origin)) / length, node)
            for node in nodes.values()
        ),
        key=lambda entry: entry[0],
    )


def _hermite(
    position: float, length: float, shear_ratio: float = 0.0
) -> tuple[np.ndarray, ...]:
    """Return cubic shape functions and their first and second derivatives.

    The unknowns are value and slope at the start, then value and slope at the end.
    With a ``shear_ratio`` (see _shear_ratios), the slopes are the rotations of the
    cross sections, and the shear strain is constant along the element.
    """
    s = position / length
    functions = (
        np.array(
            [
                1 - 3 * s**2 + 2 * s**3,
                length * (s - 2 * s**2 + s**3),
                3 * s**2 - 2 * s**3,
                length * (s**3 - s**2),
            ]
        ),
        np.array(
            [
                6 * (s**2 - s) / length,
                1 - 4 * s + 3 * s**2,
                6 * (s - s**2) / length,
                3 * s**2 - 2 * s,
            ]
        ),
        np.array(
            [
                (12 * s - 6) / length**2,
                (6 * s - 4) / length,
                (6 - 12 * s) / length**2,
                (6 * s - 2) / length,
            ]
        ),
    )
    if not shear_ratio:
        return functions
    # Part of the relative end displacement is shear: a straight line replaces the
    # same part of the bending curve.
    share = shear_ratio / (1 + shear_ratio)
    relative = share * np.array([-1.0, -length / 2, 1.0, -length / 2])
    straight = (s, 1 / length, 0.0)
    return tuple(
        function + (line - function[2]) * relative
        for function, line in zip(functions, straight)
    )


def _place_functions(shape: np.ndarray, indices: list[int], signs: list[int]):
    row = np.zeros(14)
    row[indices] = shape * signs
    return row


# Element unknowns: DX DY DZ RX RY RZ at the start (0-5) and end (6-11) in local
# axes, then the twist per length at the start (12) and end (13).
LATERAL_Y = ([1, 5, 7, 11], [1, 1, 1, 1])
LATERAL_Z = ([2, 4, 8, 10], [1, -1, 1, -1])
TWIST = ([3, 12, 9, 13], [1, 1, 1, 1])


def _warping_constant(beam_id: str) -> float:
    return _section_at(_record("beams", beam_id), 0.5).get("I_w", 0.0)


def _elastic_matrix(
    length: float,
    axial: float,
    bending: tuple,
    torsion: tuple,
    shear_ratios: tuple[float, float] = (0.0, 0.0),
) -> np.ndarray:
    """Return the elastic element stiffness from E*A, (E*Iy, E*Iz), (G*J, E*Iw)."""
    stiffness = np.zeros((14, 14))
    strain = np.zeros(14)
    strain[[0, 6]] = -1 / length, 1 / length
    stiffness += axial * length * np.outer(strain, strain)
    points, weights = np.polynomial.legendre.leggauss(4)
    for point, weight in zip((points + 1) * length / 2, weights * length / 2):
        _, slope, curvature = _hermite(point, length)
        for factor, shape, place in (
            (bending[1], curvature, LATERAL_Y),
            (bending[0], curvature, LATERAL_Z),
            (torsion[0], slope, TWIST),
            (torsion[1], curvature, TWIST),
        ):
            row = _place_functions(shape, *place)
            stiffness += weight * factor * np.outer(row, row)
    return _soften(stiffness, shear_ratios)


def _element_elastic(part) -> np.ndarray:
    section, modulus = part.section, part.material.E
    return _elastic_matrix(
        part.L(),
        modulus * section.A,
        (modulus * section.Iy, modulus * section.Iz),
        (part.material.G * section.J, modulus * section.warping_constant),
        _shear_ratios(part),
    )


def _element_geometric(part, beam_id: str, combination_id: str, scale: dict):
    """Return the geometric stiffness of one element in local axes.

    The geometric stiffness is the second-order work of the axial force and both
    bending moments of a doubly symmetric section, including the coupling of
    bending and twist that causes lateral-torsional buckling. The boundary terms
    make the end moments semitangential, as required at the corners of frames.
    """
    length, section = part.L(), part.section
    polar = (section.Iy + section.Iz) / section.A
    about_y, about_z = _shear_ratios(part)
    geometric = np.zeros((14, 14))

    def moments(position: float) -> tuple[float, float]:
        values = (
            _moment(part, beam_id, "My", position, combination_id),
            -_moment(part, beam_id, "Mz", position, combination_id),
        )
        return tuple(
            float(v) if abs(v) > 1e-9 * scale["moment"] else 0.0 for v in values
        )

    points, weights = np.polynomial.legendre.leggauss(4)
    for point, weight in zip((points + 1) * length / 2, weights * length / 2):
        v1, v2 = (
            _place_functions(d, *LATERAL_Y) for d in _hermite(point, length, about_z)[1:]
        )
        w1, w2 = (
            _place_functions(d, *LATERAL_Z) for d in _hermite(point, length, about_y)[1:]
        )
        t0, t1 = (_place_functions(d, *TWIST) for d in _hermite(point, length)[:2])
        normal = -_axial(part, beam_id, point, combination_id)
        if abs(normal) > 1e-9 * scale["force"]:
            geometric += (
                weight
                * normal
                * (np.outer(v1, v1) + np.outer(w1, w1) + polar * np.outer(t1, t1))
            )
        moment_y, moment_z = moments(point)
        coupling = np.outer(t0, moment_y * v2 + moment_z * w2)
        geometric += weight * (coupling + coupling.T)
    for start, position, sign in ((0, 0.0, 1), (6, length, -1)):
        moment_y, moment_z = moments(position)
        for index, value in ((5, moment_y), (4, -moment_z)):
            geometric[start + 3, start + index] += sign * value / 2
            geometric[start + index, start + 3] += sign * value / 2
    return geometric


def _load_height_stiffness(part, beam: dict, offset: float, combination: dict):
    """Return the geometric stiffness of loads acting beside the shear centre."""
    stiffness = np.zeros((14, 14))
    length = part.L()
    axis = part.T()[0, :3]
    for load in MODEL_DATA["loads"]:
        height = load.get("height", 0.0)
        factor = combination["cases"].get(load.get("case"), 0.0)
        if not height or not factor or load.get("beam") != beam["id"]:
            continue
        # Local loads are perpendicular to the beam.
        name = load["direction"][1]
        along = axis["XYZ".index(name)] if name.isupper() else 0.0
        # Twisting moves the load by -height * twist^2 / 2 against its direction.
        effect = -height * factor * np.sqrt(max(0.0, 1.0 - along**2))
        if load["type"] == "beam_point":
            position = load["position"] - offset
            # A load on an element boundary belongs to the element before it.
            first = offset <= 1e-9
            if not (-1e-9 if first else 1e-9) < position <= length + 1e-9:
                continue
            row = _place_functions(_hermite(position, length)[0], *TWIST)
            stiffness += effect * abs(load["value"]) * np.outer(row, row)
            continue
        start, end = load["position_start"], load["position_end"]
        low, high = max(start - offset, 0.0), min(end - offset, length)
        if high <= low:
            continue
        # The load side is fixed by the resultant, also where the load changes sign.
        sign = np.sign(load["value_start"] + load["value_end"])
        points, weights = np.polynomial.legendre.leggauss(4)
        for point, weight in zip(
            low + (points + 1) * (high - low) / 2, weights * (high - low) / 2
        ):
            share = (point + offset - start) / (end - start)
            value = load["value_start"] * (1 - share) + load["value_end"] * share
            row = _place_functions(_hermite(point, length)[0], *TWIST)
            stiffness += weight * effect * sign * value * np.outer(row, row)
    return stiffness


def _force_scale(model: FEModel3D, combination_id: str) -> dict[str, float]:
    """Return the largest force and moment; far smaller values are rounding errors."""
    force = moment = 0.0
    longest = max(member.L() for member in model.members.values())
    for member in model.members.values():
        for part in member.sub_members.values():
            ends = np.abs(part.f(combination_id)[:, 0]).reshape(4, 3)
            force = max(force, float(ends[0::2].max()))
            moment = max(moment, float(ends[1::2].max()))
    return {
        "force": max(force, moment / longest),
        "moment": max(moment, force * longest),
    }


def _elements(model: FEModel3D, combination_id: str | None = None):
    """Return all elements, the number of unknowns, and the free unknowns.

    An element is (beam, element, distance from the beam start, transformation
    from its unknowns to local axes, unknowns). Without a load combination, all
    beams count as active.

    Besides the nodal unknowns there is one unknown per released beam end
    direction and one for the warping (twist per length) at every beam node.
    Beam ends warp freely, except where a beam continues straight into another
    beam with the same section.
    """
    nodal = len(model.nodes) * 6
    count = nodal
    warping_at: dict[str, list[tuple]] = {}
    elements = []
    for beam in MODEL_DATA["beams"]:
        member = model.members[beam["id"]]
        if combination_id is not None and not member.active[combination_id]:
            continue
        nodes = _nodes_along(model, beam["id"])
        released = {
            first: {
                first + LOCAL_DOFS.index(dof)
                for dof in (*beam.get(f"releases_{end}", []), *beam.get(f"springs_{end}", {}))
            }
            for first, end in ((0, "start"), (6, "end"))
        }
        axis = member.T()[0, :3]
        warping_unknown = {}
        for position, node in nodes:
            is_end = node is nodes[0][1] or node is nodes[-1][1]
            section_here = beam["section"]
            if node is nodes[-1][1]:
                section_here = beam.get("section_end", section_here)
            hinged = bool(released[0] if node is nodes[0][1] else released[6])
            continued = None
            if is_end and not hinged:
                for other_axis, section_id, unknown in warping_at.get(node.name, []):
                    if (
                        section_id == section_here
                        and abs(np.dot(axis, other_axis)) > 1 - 1e-9
                    ):
                        continued = unknown
            if continued is None:
                continued = count
                count += 1
                if is_end and not hinged:
                    warping_at.setdefault(node.name, []).append(
                        (axis, section_here, continued)
                    )
            warping_unknown[node.name] = continued

        parts = sorted(
            member.sub_members.values(),
            key=lambda part: min(
                position
                for position, node in nodes
                if node is part.i_node or node is part.j_node
            ),
        )
        for part in parts:
            offset = member.L() * min(
                position
                for position, node in nodes
                if node is part.i_node or node is part.j_node
            )
            transformation = np.zeros((14, 14))
            transformation[:12, :12] = part.T() @ _node_turn(part)
            transformation[12, 12] = transformation[13, 13] = 1.0
            unknowns = [part.i_node.ID * 6 + index for index in range(6)]
            unknowns += [part.j_node.ID * 6 + index for index in range(6)]
            unknowns += [
                warping_unknown[part.i_node.name],
                warping_unknown[part.j_node.name],
            ]
            loose = set()
            if part.i_node is nodes[0][1]:
                loose |= released[0]
            if part.j_node is nodes[-1][1]:
                loose |= released[6]
            for local in sorted(loose):
                extra = np.zeros((14, 1))
                extra[local] = 1.0
                transformation[local] = 0.0
                transformation = np.hstack([transformation, extra])
                unknowns.append(count)
                count += 1
            elements.append((beam, part, offset, transformation, unknowns))
    free = np.array([*_free_dofs(model), *range(nodal, count)], dtype=int)
    return elements, count, free


def _assemble(elements: list, matrices: list, count: int, springs: dict) -> csc_matrix:
    """Sum element matrices in local axes and springs {(row, column): stiffness}."""
    rows, columns = [row for row, _ in springs], [column for _, column in springs]
    values = [*springs.values()]
    for (*_, transformation, unknowns), matrix in zip(elements, matrices):
        size = len(unknowns)
        rows.extend(np.repeat(unknowns, size))
        columns.extend(np.tile(unknowns, size))
        values.extend((transformation.T @ matrix @ transformation).ravel())
    return csc_matrix((values, (rows, columns)), shape=(count, count))


def _springs(
    model: FEModel3D, elements: list, reference: float | None = None
) -> dict[tuple[int, int], float]:
    """Return all springs and the bedding as {(row, column): stiffness}.

    These are the springs of supports, between nodes, and at the ends of beams. With a
    ``reference`` length, all of them get a similar stiffness instead.
    """
    springs: dict[tuple[int, int], float] = {}

    def add(row: int, column: int, value: float) -> None:
        springs[row, column] = springs.get((row, column), 0.0) + value

    for support in MODEL_DATA["supports"]:
        for dof, value in support.get("springs", {}).items():
            unknown = model.nodes[support["node"]].ID * 6 + GLOBAL_DOFS.index(dof)
            if reference is not None:
                value = 1 / reference if dof[0] == "D" else reference
            add(unknown, unknown, value)
    for spring in model.springs.values():
        if reference is not None:
            sizes = np.repeat([1 / reference, reference], 3)
            values, axes = np.linalg.eigh(spring.stiffness)
            used = (axes * (values > 0)) @ axes.T
            spring = copy(spring)
            spring.stiffness = np.sqrt(np.outer(sizes, sizes)) * used
        unknowns = [
            node.ID * 6 + index
            for node in (spring.i_node, spring.j_node)
            for index in range(6)
        ]
        matrix = spring.Ke()
        for row, column in zip(*np.nonzero(matrix)):
            add(unknowns[row], unknowns[column], float(matrix[row, column]))
    for _, part, _, transformation, unknowns in elements:
        for column in range(14, len(unknowns)):
            # This unknown is the motion of the beam end beside the spring.
            local = int(np.argmax(transformation[:, column]))
            stiffness = part.hinge_springs.get(local)
            if stiffness is None:
                continue
            if reference is not None:
                stiffness = 1 / reference if local % 6 < 3 else reference
            gap = np.append(-(part.T() @ _node_turn(part))[local], 1.0)
            places = [*unknowns[:12], unknowns[column]]
            for row, first in zip(places, gap):
                for other, second in zip(places, gap):
                    if first and second:
                        add(row, other, float(stiffness * first * second))
    for member in model.members.values():
        for part in member.sub_members.values():
            if part.bedding is None:
                continue
            turn = _node_turn(part)
            matrix = turn.T @ _bedding_stiffness(part) @ turn
            if reference is not None:
                size = np.sqrt(np.where(np.diag(matrix) > 0, np.diag(matrix), 1.0))
                size *= np.tile(np.repeat([reference**0.5, reference**-0.5], 3), 2)
                matrix = matrix / np.outer(size, size)
            unknowns = [
                node.ID * 6 + index
                for node in (part.i_node, part.j_node)
                for index in range(6)
            ]
            for row, column in zip(*np.nonzero(matrix)):
                add(unknowns[row], unknowns[column], float(matrix[row, column]))
    return springs


def _stability_matrices(model: FEModel3D, combination: dict):
    """Return elastic and geometric stiffness of the free unknowns, and these."""
    combination_id = combination["id"]
    scale = _force_scale(model, combination_id)
    elements, count, free = _elements(model, combination_id)
    geometric = [
        _element_geometric(part, beam["id"], combination_id, scale)
        + _load_height_stiffness(part, beam, offset, combination)
        for beam, part, offset, *_ in elements
    ]
    elastic = [_element_elastic(part) for _, part, *_ in elements]
    return (
        _assemble(elements, elastic, count, _springs(model, elements))[free][:, free],
        _assemble(
            elements, geometric, count, _connection_stiffness(model, combination_id)
        )[free][:, free],
        free,
    )


def _number_nodes(model: FEModel3D) -> None:
    """Prepare a model that is not analyzed by PyNite."""
    for index, node in enumerate(model.nodes.values()):
        node.ID = index
    for member in model.members.values():
        member.descritize()


def _describe_motion(names: list[str], shape: np.ndarray) -> str:
    part = 0 if shape[:, :3].any() else 3
    values = np.abs(shape[:, part : part + 3])
    node, axis = np.unravel_index(
        np.argmax(values > 0.999 * values.max()), values.shape
    )
    return f"{GLOBAL_DOFS[part + axis]} at {_place(names[node])}"


def find_mechanisms() -> list[tuple[str, dict[str, list[tuple]]]]:
    """Return description and beam shapes of motions without resistance.

    Whether a structure is movable depends on its geometry only. All beams get
    similar stiffness here, so that realistic values cannot blur the result.
    One-sided beams count as acting in both directions.
    """
    model = build_model(set())
    _number_nodes(model)
    elements, count, free = _elements(model)
    if not len(free):
        return []
    reference = float(np.mean([member.L() for member in model.members.values()] or [1]))
    unit = [
        _elastic_matrix(
            part.L(), 1.0, (reference**2, reference**2), (reference**2, 0.0)
        )
        for _, part, *_ in elements
    ]
    springs = _springs(model, elements, reference)
    stiffness = _assemble(elements, unit, count, springs)[free][:, free]
    diagonal = stiffness.diagonal()
    scale = diags(1 / np.sqrt(np.where(diagonal > 0, diagonal, 1.0)))
    stiffness = (scale @ stiffness @ scale).tocsc()
    stiffness = (stiffness + stiffness.T) / 2
    size = len(free)
    if size <= 800:
        values, vectors = eigh(
            stiffness.toarray(), subset_by_index=[0, min(size, MAX_MOTIONS) - 1]
        )
    else:
        values, vectors = eigsh(
            stiffness,
            k=MAX_MOTIONS,
            sigma=-1e-6,
            which="LM",
            v0=np.random.default_rng(0).standard_normal(size),
        )
    names = [node.name for node in model.nodes.values()]
    motions = []
    for value, vector in zip(values, vectors.T):
        if value > 1e-11:
            continue
        unknowns = np.zeros(count)
        unknowns[free] = scale @ vector
        shape = _in_global_axes(model, unknowns[: len(names) * 6].reshape(-1, 6))
        translation = np.abs(shape[:, :3]).max()
        if translation > 1e-6 * reference * np.abs(shape[:, 3:]).max():
            shape = shape / translation
            shape[np.abs(shape) < 1e-9] = 0.0
        else:
            shape[:, :3] = 0.0
        lines = {
            beam["id"]: [
                (position, *_moved_at(node, shape))
                for position, node in _nodes_along(model, beam["id"])
            ]
            for beam in MODEL_DATA["beams"]
        }
        motions.append((_describe_motion(names, shape), lines))
    return motions


def _print_shapes(shapes: dict[str, list[tuple]]) -> None:
    for beam_id, points in shapes.items():
        text = "; ".join(
            " ".join(f"{round(float(value), 4) + 0.0:.4f}" for value in point)
            for point in points
        )
        print(f"  shape {beam_id}: {text}")


def _reject_mechanisms(log_file) -> None:
    motions = find_mechanisms()
    if not motions:
        return
    with redirect_stdout(log_file):
        print("=== MECHANISM ===")
        for number, (place, shapes) in enumerate(motions, 1):
            print(f"Motion {number}: mainly {place}")
            _print_shapes(shapes)
    count = f"{len(motions)}" if len(motions) < MAX_MOTIONS else f"at least {MAX_MOTIONS}"
    raise RuntimeError(
        f"The structure is unstable: it can move freely in {count} "
        f"{'way' if count == '1' else 'ways'}, mainly "
        + "; ".join(place for place, _ in motions)
        + ". Add supports or remove hinges."
    )


# Quantity: unknown at the end and at the start of an element, sign at the end and
# at the start. The signs are those of _internal_force with positive tension.
SECTION_FORCES = {
    "N": (6, 0, 1, -1),
    "Vy": (7, 1, 1, -1),
    "Vz": (8, 2, 1, -1),
    "T": (9, 3, 1, -1),
    "My": (10, 4, 1, -1),
    "Mz": (11, 5, 1, -1),
}


def _influence_line(line: dict) -> dict[str, list[tuple[float, float]]]:
    """Return {beam: [(relative position, value)]} for a moving unit load.

    By the Mueller-Breslau principle, the influence line equals the deflection
    caused by a unit dislocation in the direction of the wanted quantity.
    """
    model = build_model({beam["id"] for beam in MODEL_DATA["beams"] if _divided(beam)})
    _number_nodes(model)
    if line["type"] == "section":
        member = model.members[line["beam"]]
        relative = line["position"] / member.L()
        nodes = _nodes_along(model, line["beam"])
        if all(abs(position - relative) > 1e-9 for position, _ in nodes):
            start, end = nodes[0][1], nodes[-1][1]
            point = [
                getattr(start, axis) * (1 - relative) + getattr(end, axis) * relative
                for axis in "XYZ"
            ]
            _add_inner_node(model, line["beam"], "section", point)
            _number_nodes(model)
    elements, count, free = _elements(model)
    springs = _springs(model, elements)
    matrices = [_element_elastic(part) for _, part, *_ in elements]
    stiffness = _assemble(elements, matrices, count, springs)
    force, displacement = np.zeros(count), np.zeros(count)
    dislocation: dict[int, np.ndarray] = {}
    if line["type"] == "section":
        length = model.members[line["beam"]].L()
        at_end, at_start, end_sign, start_sign = SECTION_FORCES[line["component"]]
        # Between the springs of a bedding, the mean of both sides is most accurate.
        inside = 1e-8 * length < line["position"] < (1 - 1e-8) * length
        halved = inside and bool(_record("beams", line["beam"]).get("bedding"))
        for index, (beam, part, offset, transformation, unknowns) in enumerate(elements):
            if beam["id"] != line["beam"]:
                continue
            if abs(offset + part.L() - line["position"]) <= 1e-8 * length:
                entry, sign = at_end, end_sign
            elif abs(line["position"] - offset) <= 1e-8 * length and (
                halved or offset == 0
            ):
                entry, sign = at_start, start_sign
            else:
                continue
            jump = np.zeros(14)
            jump[entry] = -sign * (_axial_sign() if line["component"] == "N" else 1)
            if halved:
                jump /= 2
            dislocation[index] = jump
            np.add.at(force, unknowns, -transformation.T @ matrices[index] @ jump)
            if not halved:
                break
    else:
        unknown = model.nodes[line["node"]].ID * 6 + GLOBAL_DOFS.index(
            "DR"["FM".index(line["component"][0])] + line["component"][1]
        )
        support = next(s for s in MODEL_DATA["supports"] if s["node"] == line["node"])
        spring = support.get("springs", {}).get(GLOBAL_DOFS[unknown % 6])
        if spring is not None:
            force[unknown] = -spring
        else:
            displacement[unknown] = -1.0
            force -= stiffness @ displacement
    displacement[free] += spsolve(stiffness[free][:, free], force[free])

    direction = np.eye(3)["XYZ".index(line["direction"][1])] * line["factor"]
    values: dict[str, list[tuple[float, float]]] = {name: [] for name in line["path"]}
    for index, (beam, part, offset, transformation, unknowns) in enumerate(elements):
        if beam["id"] not in values:
            continue
        local = transformation @ displacement[unknowns] + dislocation.get(index, 0.0)
        length, total = part.L(), model.members[beam["id"]].L()
        axes = part.T()[:3, :3]
        about_y, about_z = _shear_ratios(part)
        steps = max(2, int(np.ceil(20 * length / total)))
        for share in np.linspace(0, 1, steps + 1):
            along_y = _hermite(share * length, length, about_z)[0]
            along_z = _hermite(share * length, length, about_y)[0]
            moved = (
                local[0] * (1 - share) + local[6] * share,
                _place_functions(along_y, *LATERAL_Y) @ local,
                _place_functions(along_z, *LATERAL_Z) @ local,
            )
            values[beam["id"]].append(
                ((offset + share * length) / total, float(direction @ axes.T @ moved))
            )
    return values


def print_influence_lines() -> None:
    """Print all requested influence lines in SI units."""
    if not MODEL_DATA.get("influence_lines"):
        return
    print("=== INFLUENCE LINES ===")
    for number, line in enumerate(MODEL_DATA["influence_lines"], 1):
        values = _influence_line(line)
        largest = max(abs(v) for points in values.values() for _, v in points)
        place = (
            f"beam {line['beam']} at {line['position']:g} m"
            if line["type"] == "section"
            else f"node {line['node']}"
        )
        load = f"{'-' if line['factor'] < 0 else ''}{line['direction']}"
        size = f"{abs(line['factor']):g}"
        print(
            f"Influence line {number}: {line['component']} of {place}, "
            f"moving load {load} = {size}"
        )
        entries = []
        for beam_id, points in values.items():
            points = [(p, v if abs(v) > 1e-9 * largest else 0.0) for p, v in points]
            text = "; ".join(f"{position:.6g} {value:.6g}" for position, value in points)
            print(f"  line {beam_id}: {text}")
            length = next(b["length"] for b in MODEL_DATA["beams"] if b["id"] == beam_id)
            entries += [(value, beam_id, position * length) for position, value in points]
        for name, (value, beam_id, position) in (
            ("max", max(entries, key=lambda entry: entry[0])),
            ("min", min(entries, key=lambda entry: entry[0])),
        ):
            print(f"  {name}: {value:.6g} with the load on {beam_id} at {position:.6g} m")
    print()


class _Superposition:
    """Linear effects of every load case and of every position of the trains.

    Each of them is one column of the results. The last column has the prescribed
    displacements, which always act.
    """

    def __init__(self) -> None:
        self.model = build_model({beam["id"] for beam in MODEL_DATA["beams"]})
        self.supports = MODEL_DATA["supports"]
        _number_nodes(self.model)
        self.elements, self.count, free = _elements(self.model)
        # Without warping, the twist changes linearly along an element.
        warping = [unknown for *_, unknowns in self.elements for unknown in unknowns[12:14]]
        free = free[~np.isin(free, warping)]
        self.stiffness = [_saint_venant(part) for _, part, *_ in self.elements]

        self.columns: dict[str, list[int]] = {}
        wanted = {
            case
            for envelope in MODEL_DATA["envelopes"]
            for term in envelope["terms"]
            for case in term["cases"]
        }
        number = 0
        for case in sorted({load["case"] for load in MODEL_DATA["loads"]} & wanted):
            self.columns[case], number = [number], number + 1
        for train in MODEL_DATA.get("trains", []):
            if train["id"] in wanted:
                last = number + len(train["positions"])
                self.columns[train["id"]], number = [*range(number, last)], last
        self.size = number + 1

        self.of_beam: dict[str, list[int]] = {}
        for index, (beam, *_) in enumerate(self.elements):
            self.of_beam.setdefault(beam["id"], []).append(index)
        self.fixed = np.zeros((len(self.elements), 14, self.size))
        # Point loads (column, place, six local forces) and spread loads (column,
        # start, end, local forces per length at both) by element.
        self.points: list[list[tuple]] = [[] for _ in self.elements]
        self.spreads: list[list[tuple]] = [[] for _ in self.elements]
        # Jumps (column, load, place) by element
        self.jumps: list[list[tuple]] = [[] for _ in self.elements]
        forces = np.zeros((self.count, self.size))
        self._add_loads(forces)
        self.nodal = forces.copy()
        for index, element in enumerate(self.elements):
            self._fix_loads(index)
            *_, transformation, unknowns = element
            np.add.at(forces, unknowns, transformation.T @ self.fixed[index])

        self.moved = np.zeros((self.count, self.size))
        for support in MODEL_DATA["supports"]:
            for dof, value in support.get("displacements", {}).items():
                self.moved[self._unknown(support["node"], dof), -1] = value
        stiffness = _assemble(
            self.elements, self.stiffness, self.count, _springs(self.model, self.elements)
        )
        right = (forces - stiffness @ self.moved)[free]
        self.moved[free] += splu(stiffness[free][:, free].tocsc()).solve(right)
        self.unbalanced = -forces
        self.starts = []
        for matrix, fixed, (*_, transformation, unknowns) in zip(
            self.stiffness, self.fixed, self.elements
        ):
            local = matrix @ (transformation @ self.moved[unknowns])
            np.add.at(self.unbalanced, unknowns, transformation.T @ local)
            self.starts.append((local - fixed)[:6])
        for spring in self.model.springs.values():
            unknowns = [
                node.ID * 6 + index
                for node in (spring.i_node, spring.j_node)
                for index in range(6)
            ]
            np.add.at(self.unbalanced, unknowns, spring.Ke() @ self.moved[unknowns])

    def _unknown(self, node: str, dof: str) -> int:
        return self.model.nodes[node].ID * 6 + GLOBAL_DOFS.index(dof)

    def _add_loads(self, forces: np.ndarray) -> None:
        """Sort all loads by element; loads on nodes go into ``forces``."""
        for load in MODEL_DATA["loads"]:
            if load["case"] not in self.columns:
                continue
            column = self.columns[load["case"]][0]
            if load["type"] == "node":
                vector = self._direction(load["direction"]) * load["value"]
                node = self.model.nodes[load["node"]]
                if node in _inclined_nodes(self.model):
                    vector = np.kron(np.eye(2), node.support_axes) @ vector
                first = node.ID * 6
                forces[first : first + 6, column] += vector
            elif load["type"] == "beam_point":
                self._add_point(
                    column, load["beam"], load["position"], load["direction"], load["value"]
                )
            elif load["type"] == "beam_distributed":
                self._add_spread(column, load)
            elif load["type"] == "self_weight":
                # In a construction stage, it can belong to some beams only.
                heavy = load.get("beams", self.of_beam)
                for index, (beam, part, *_) in enumerate(self.elements):
                    if beam["id"] not in heavy:
                        continue
                    weight = load["factor"] * part.material.rho * part.section.A
                    vector = self._local(part, load["direction"])[:3] * weight
                    self.spreads[index].append((column, 0.0, part.L(), vector, vector))
            elif load["type"] == "beam_jump":
                index, place = self._located(load["beam"], load["position"])
                forces_here = _jump_forces(self.elements[index][1], load, place)
                self.fixed[index][:, column] += forces_here
                self.jumps[index].append((column, load, place))
            else:
                for index in self.of_beam[load["beam"]]:
                    part = self.elements[index][1]
                    imposed = np.array(_imposed_forces(load, part.section))
                    self.fixed[index][[0, 4, 5], column] -= imposed
                    self.fixed[index][[6, 10, 11], column] += imposed
        for train in MODEL_DATA.get("trains", []):
            for column, axles in zip(self.columns.get(train["id"], []), train["positions"]):
                for beam_id, position, value in axles:
                    self._add_point(column, beam_id, position, train["direction"], value)

    @staticmethod
    def _direction(name: str) -> np.ndarray:
        """Return the unit vector of FX to MZ, or of a local direction."""
        return np.eye(6)["FM".index(name[0]) * 3 + "XYZ".index(name[1].upper())]

    def _local(self, part, name: str) -> np.ndarray:
        vector = self._direction(name)
        return vector if name[1].islower() else part.T()[:6, :6] @ vector

    def _located(self, beam_id: str, position: float) -> tuple[int, float]:
        """Return the element at a position of a beam, and the place in it."""
        for index in self.of_beam[beam_id]:
            _, part, offset, *_ = self.elements[index]
            if position <= offset + part.L() * (1 + 1e-9):
                break
        return index, min(max(position - offset, 0.0), part.L())

    def _add_point(
        self, column: int, beam_id: str, position: float, direction: str, value: float
    ) -> None:
        index, place = self._located(beam_id, position)
        part = self.elements[index][1]
        self.points[index].append((column, place, self._local(part, direction) * value))

    def _add_spread(self, column: int, load: dict) -> None:
        begin, end = load["position_start"], load["position_end"]
        for index in self.of_beam[load["beam"]]:
            _, part, offset, *_ = self.elements[index]
            low, high = max(begin, offset), min(end, offset + part.L())
            if high - low <= 1e-9 * part.L():
                continue
            vector = self._local(part, load["direction"])[:3]
            first, last = (
                vector
                * np.interp(x, [begin, end], [load["value_start"], load["value_end"]])
                for x in (low, high)
            )
            self.spreads[index].append((column, low - offset, high - offset, first, last))

    @staticmethod
    def _spread_points(spread: tuple, limit: float, count: int) -> list[tuple]:
        """Return point loads that replace a spread load from its start to a limit."""
        column, begin, end, first, last = spread
        reached = min(end, limit)
        if reached <= begin:
            return []
        points, weights = np.polynomial.legendre.leggauss(count)
        half = (reached - begin) / 2
        result = []
        for point, weight in zip(points, weights):
            place = begin + half * (1 + point)
            value = first + (last - first) * (place - begin) / (end - begin)
            result.append((column, place, np.append(value * weight * half, np.zeros(3))))
        return result

    @staticmethod
    def _motion(part, place: float) -> np.ndarray:
        """Return the local motion at a place of an element from its unknowns."""
        length, share = part.L(), place / part.L()
        rows = np.zeros((6, 14))
        rows[0, [0, 6]] = rows[3, [3, 9]] = 1 - share, share
        for shift, turn, sign, ratio, indices in zip(
            (2, 1), (4, 5), (-1, 1), _shear_ratios(part), (LATERAL_Z, LATERAL_Y)
        ):
            value, slope, _ = _hermite(place, length, ratio)
            # The shear strain does not turn the cross section.
            strain = ratio / (1 + ratio) * np.array([-1 / length, -0.5, 1 / length, -0.5])
            rows[shift] = _place_functions(value, *indices)
            rows[turn] = sign * _place_functions(slope - strain, *indices)
        return rows

    def _fix_loads(self, index: int) -> None:
        """Replace the loads on an element by forces at its nodes."""
        part = self.elements[index][1]
        points = list(self.points[index])
        for spread in self.spreads[index]:
            points += self._spread_points(spread, part.L(), 3)
        for column, place, force in points:
            self.fixed[index][:, column] += self._motion(part, place).T @ force

    def _forces_at(self, index: int, place: float, behind: bool) -> np.ndarray:
        """Return N, Vy, Vz, T, My and Mz (rows) just before or behind a place."""
        beam, part, _, _, unknowns = self.elements[index]
        limit = place + (1e-9 if behind else -1e-9) * beam["length"]
        points = [point for point in self.points[index] if point[1] <= limit]
        for spread in self.spreads[index]:
            points += self._spread_points(spread, place, 2)
        total = self.starts[index].copy()
        total[4] += place * total[2]
        total[5] -= place * total[1]
        for column, position, force in points:
            lever = position - place
            total[:, column] += force
            total[4, column] -= lever * force[2]
            total[5, column] += lever * force[1]
        if part.bedding is not None:
            # See _spread_bedding.
            ends = part.T() @ _node_turn(part) @ self.moved[unknowns[:12]]
            share = place / part.L()
            spread = share * ends[6:] - (1 - share) * ends[:6]
            total -= part.bedding @ spread * part.L() / 2
        total[0] *= _axial_sign()
        return -total

    def internal_forces(self, beam: dict, position: float) -> list[np.ndarray]:
        """Return the forces on both sides of a position; the beam ends have one."""
        length, result = beam["length"], []
        for behind in (False, True):
            for index in self.of_beam[beam["id"]]:
                _, part, offset, *_ = self.elements[index]
                gap = 1e-9 * length
                low, high = offset - gap, offset + part.L() - gap
                if not behind:
                    low, high = low + 2 * gap, high + 2 * gap
                if low <= position < high if behind else low < position <= high:
                    place = min(max(position - offset, 0.0), part.L())
                    result.append(self._forces_at(index, place, behind))
                    break
        return result

    def deflections(self, beam: dict, position: float) -> np.ndarray:
        """Return the displacements along the local axes (rows)."""
        index, place = self._located(beam["id"], position)
        _, part, _, transformation, unknowns = self.elements[index]
        motion = self._motion(part, place)[:3]
        result = motion @ (transformation @ self.moved[unknowns])
        for column, load, start in self.jumps[index]:
            ends = np.zeros(14)
            ends[6:12] = _jump_motion(load, part.L() - start)
            result[:, column] -= motion @ ends
            if place > start:
                result[:, column] += _jump_motion(load, place - start)[:3]
        return result

    def reactions(self, support: dict) -> np.ndarray:
        """Return the forces and moments (rows) along the axes of a support."""
        result = np.zeros((6, self.size))
        for row, dof in enumerate(GLOBAL_DOFS):
            unknown = self._unknown(support["node"], dof)
            if dof in support.get("springs", {}):
                result[row] = -support["springs"][dof] * self.moved[unknown]
            elif support[dof]:
                result[row] = self.unbalanced[unknown]
        return result

    def limits(self, envelope: dict, values: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Return the largest and smallest sums that the envelope allows.

        Every place and every quantity gets its own most unfavourable loads.
        """
        largest = values[..., -1].copy()
        smallest = largest.copy()
        for term in envelope["terms"]:
            columns = [c for case in term["cases"] for c in self.columns.get(case, [])]
            if columns:
                sizes = values[..., columns]
                both = term["min"] * sizes, term["max"] * sizes
                largest += np.maximum(*both).max(axis=-1)
                smallest += np.minimum(*both).min(axis=-1)
        return largest, smallest

    def governing_loads(self, envelope: dict, values: np.ndarray) -> dict[str, float]:
        """Return the factors that give the largest sum of one row of effects.

        ``T@5`` is the train T at its position number 5. Without influence on the sum,
        a load acts with its larger factor, and a train with its smaller one.
        """
        trains = {train["id"] for train in MODEL_DATA.get("trains", [])}
        tolerance = 1e-9 * float(np.abs(values).max())
        result = {}
        for term in envelope["terms"]:
            options = []
            for case in term["cases"]:
                factors = (term["max"], term["min"])
                for number, column in enumerate(self.columns.get(case, [])):
                    name = f"{case}@{number}" if case in trains else case
                    for factor in reversed(factors) if case in trains else factors:
                        options.append((factor * values[column], name, factor))
            if options:
                best = max(value for value, *_ in options) - tolerance
                _, name, factor = next(item for item in options if item[0] >= best)
                if factor:
                    result[name] = factor
        return result

    def sum_of(self, factors: dict[str, float], values: np.ndarray) -> np.ndarray:
        """Return the results of governing loads from rows of effects."""
        total = values[..., -1].copy()
        for name, factor in factors.items():
            case, number = name, "0"
            if case not in self.columns:
                case, number = name.rsplit("@", 1)
            total += factor * values[..., self.columns[case][int(number)]]
        return total


def print_envelopes() -> None:
    """Print the extreme values of all envelopes in the layout of the combinations."""
    structure = _Superposition()
    beams = []
    for beam in MODEL_DATA["beams"]:
        samples = _sample_positions(structure.model, beam)
        # Between the samples, look for the extremes at 40 equal steps.
        places = sorted({*samples, *(index / 40 for index in range(41))})
        sides = [
            (place, values)
            for place in places
            for values in structure.internal_forces(beam, place * beam["length"])
        ]
        shapes = [
            structure.deflections(beam, index / 40 * beam["length"]) for index in range(41)
        ]
        beams.append(
            (
                beam,
                samples,
                np.array([place for place, _ in sides]),
                np.array([values for _, values in sides]),
                np.array(shapes),
            )
        )
    reactions = [
        (support, structure.reactions(support)) for support in MODEL_DATA["supports"]
    ]
    for envelope in MODEL_DATA["envelopes"]:
        _print_envelope(structure, envelope, beams, reactions)


def _print_envelope(
    structure: _Superposition, envelope: dict, beams: list, reactions: list
) -> None:
    supported = []
    for support, values in reactions:
        axes = structure.model.nodes[support["node"]].support_axes
        turned = [("", values)]
        if axes is not None:
            turned = [
                ("", np.kron(np.eye(2), axes.T) @ values),
                (" along its inclined axes", values),
            ]
        supported += [
            (f"{support['node']}{text}", bool(text), structure.limits(envelope, sizes))
            for text, sizes in turned
        ]
    forces = [structure.limits(envelope, values) for *_, values, _ in beams]
    shapes = [structure.limits(envelope, values) for *_, values in beams]

    def scale(limits: list, columns=slice(None)) -> float:
        return max(
            (float(np.abs(side[..., columns]).max()) for pair in limits for side in pair),
            default=0.0,
        )

    held = [limits for *_, limits in supported]
    scales = {
        "force": max(scale(forces, slice(0, 3)), scale(held, slice(0, 3))),
        "moment": max(scale(forces, slice(3, 6)), scale(held, slice(3, 6))),
        "length": scale(shapes),
    }
    print(f"=== RESULTS: {envelope['id']} ===")
    print("--- Support reactions ---")
    print("Largest and smallest values. They do not act at the same time.")
    for name, inclined, (largest, smallest) in supported:
        entries = []
        for index in range(6) if inclined else (0, 2, 1, 3, 4, 5):
            kind, unit = ("force", "kN") if index < 3 else ("moment", "kN·m")
            axis = "FM"[index // 3] + "XYZ"[index % 3]
            entries.append(
                f"{axis.lower() if inclined else axis} max/min "
                f"{_format_result(largest[index], scales[kind])} / "
                f"{_format_result(smallest[index], scales[kind])} {unit}"
            )
        print(f"{name}: " + ", ".join(entries))
    print("--- Beam results ---")
    for (beam, samples, places, *_), (upper, lower), (high, low) in zip(
        beams, forces, shapes
    ):
        print(f"{beam['id']}:")
        axes = structure.model.members[beam["id"]].T()[:3, :3]
        print(
            "  Local axes: "
            + ", ".join(
                f"{name}=" + " ".join(f"{value + 0.0:.6g}" for value in row.round(9))
                for name, row in zip("xyz", axes)
            )
        )
        print("  Positions: " + ", ".join(f"{position:.6g}" for position in samples))
        for column, name in enumerate(("N", "Vy", "Vz", "T", "My", "Mz")):
            kind, unit = ("force", "kN") if column < 3 else ("moment", "kNm")
            for text, limits, choose in (("max", upper, np.max), ("min", lower, np.min)):
                values = [choose(limits[places == place, column]) for place in samples]
                print(
                    f"  {name} {text} diagram: "
                    + ", ".join(_format_result(value, scales[kind]) for value in values)
                    + f" {unit}"
                )
            print(
                f"  {name} max/min: {_format_result(upper[:, column].max(), scales[kind])}"
                f" / {_format_result(lower[:, column].min(), scales[kind])} {unit}"
            )
        for column, name in ((2, "dz"), (1, "dy")):
            values = high[:, column].max(), low[:, column].min()
            print(
                f"  {name} max/min: "
                + " / ".join(
                    _format_result(value, scales["length"], 0.001) for value in values
                )
                + " mm"
            )
    _print_governing_loads(structure, envelope, beams, scales)
    print()


def _print_governing_loads(
    structure: _Superposition, envelope: dict, beams: list, scales: dict[str, float]
) -> None:
    """Print which loads belong to the extreme values, the most important ones first."""
    groups: dict[str, list] = {}
    for beam, _, places, values, _ in beams:
        section = "-".join(filter(None, (beam["section"], beam.get("section_end"))))
        groups.setdefault(section, []).append((beam, places, values))
    everything = [item for items in groups.values() for item in items]

    def found(label: str, items: list, weights: list[tuple], positive: bool) -> tuple:
        """Return the largest sum of the weighted forces: its share and its line."""
        best = None
        for beam, places, values in items:
            for weight in weights:
                row = np.tensordot(weight, values, axes=(0, 1))
                largest = structure.limits(envelope, row)[0]
                # The first of equal places, in spite of rounding errors
                limit = largest.max() - 1e-9 * np.abs(largest).max()
                index = int(np.argmax(largest >= limit))
                factors = structure.governing_loads(envelope, row[index])
                forces = structure.sum_of(factors, values[index])
                size = float(np.dot(weight, forces))
                if len(weights) > 1:
                    size = float(np.linalg.norm(forces[np.any(weights, axis=0)]))
                if best is None or size > best[0] + 1e-9 * abs(best[0]):
                    best = size, beam, places[index] * beam["length"], factors, weight
        size, beam, position, factors, weight = best
        kind, unit = ("force", "kN") if np.any(weight[:3]) else ("moment", "kNm")
        if abs(size) <= 1e-6 * scales[kind] or (positive and size < 0):
            return 0.0, ""
        value = -size if label.startswith("smallest") else size
        return abs(size) / scales[kind], (
            f"{label}: {_format_result(value, scales[kind])} {unit} in beam {beam['id']} "
            f"at {position:.4g} m; loads: {json.dumps(factors, ensure_ascii=False)}"
        )

    axes = np.eye(6)
    names = ("N", "Vy", "Vz", "T", "My", "Mz")

    def around(first: int) -> list[np.ndarray]:
        angles = np.arange(36) * np.pi / 18
        return [np.cos(a) * axes[first] + np.sin(a) * axes[first + 1] for a in angles]

    lines = []
    for name, axis in zip(names, axes):
        lines.append(found(f"largest {name}", everything, [axis], False))
        lines.append(found(f"smallest {name}", everything, [-axis], False))
    tension = _axial_sign() * axes[0]
    for text, weights in (
        ("largest resultant moment", around(4)),
        ("largest compression", [-tension]),
        ("largest tension", [tension]),
        ("largest resultant shear force", around(1)),
        ("largest torsion", [axes[3], -axes[3]]),
    ):
        for section, items in groups.items():
            lines.append(found(f"{text} of section {section}", items, weights, True))
    # A beam can need other loads than the whole structure, such as sway to its side.
    of_beams = [
        found(f"{text} {name} of beam {item[0]['id']}", [item], [sign * axis], False)
        for item in everything
        for name, axis in zip(names, axes)
        for text, sign in (("largest", 1), ("smallest", -1))
    ]
    lines += sorted(of_beams, key=lambda line: -line[0])
    print("--- Governing loads ---")
    for _, line in lines:
        if line:
            print(line)


class _History:
    """The sum of all construction stages up to one.

    What changes in a stage is calculated on the structure that exists then. The
    models of the changes are in ``stage_models`` of the complete model.
    """

    def __init__(self) -> None:
        complete = build_model(set())
        self.samples = {
            beam["id"]: _sample_positions(complete, beam) for beam in MODEL_DATA["beams"]
        }
        self.model: dict = {}
        self.structure = None
        # The steps since a beam was built, and the displacements of its ends before
        self.steps: dict[str, list[tuple[_Superposition, dict]]] = {}
        self.chords: dict[str, np.ndarray] = {}
        self.moved: dict[str, np.ndarray] = {}
        self.held: dict[str, np.ndarray] = {}  # Global reactions

    def add(self, stage: dict) -> None:
        """Calculate what changes in a stage, and add it."""
        global MODEL_DATA
        complete, name = MODEL_DATA, stage["id"]
        model = stage["model"]
        nodes = {node["id"]: node for node in model["nodes"]}
        terms = [{"cases": ["stage"], "min": 1.0, "max": 1.0}]
        released = self._released(stage)
        try:
            MODEL_DATA = {
                **model,
                "loads": [*model["loads"], *self._release_loads(nodes, released, name)],
                "envelopes": [{"id": name, "terms": terms}],
            }
            motions = find_mechanisms()
            if motions:
                raise RuntimeError(
                    f"Stage {name} is unstable: it can move freely, mainly "
                    + "; ".join(place for place, _ in motions)
                    + ". Add supports or remove hinges."
                )
            structure = _Superposition()
        finally:
            MODEL_DATA = complete
        before = {node: self.moved.get(node, np.zeros(6)) for node in nodes}
        for beam in model["beams"]:
            if beam["id"] not in self.steps:
                self.steps[beam["id"]] = []
                self.chords[beam["id"]] = np.array(
                    [
                        before[beam[end]][:3]
                        + np.cross(before[beam[end]][3:], beam.get(offset, np.zeros(3)))
                        for end, offset in (
                            ("node_start", "offset_start"),
                            ("node_end", "offset_end"),
                        )
                    ]
                )
            self.steps[beam["id"]].append((structure, beam))
        for beam_id in set(self.steps) - {beam["id"] for beam in model["beams"]}:
            del self.steps[beam_id]
        self.moved = {}
        for node in nodes:
            first = structure.model.nodes[node].ID * 6
            step = structure.moved[first : first + 6].sum(axis=1)
            self.moved[node] = before[node] + self._global(structure, node) @ step
        self.held = {
            support["node"]: self.held.get(support["node"], np.zeros(6))
            + self._global(structure, support["node"])
            @ structure.reactions(support).sum(axis=1)
            for support in model["supports"]
        }
        self.model, self.structure = model, structure

    @staticmethod
    def _global(structure: _Superposition, node: str) -> np.ndarray:
        """Return the matrix from the axes of a support to the global ones."""
        axes = structure.model.nodes[node].support_axes if any(
            support["node"] == node for support in structure.supports
        ) else None
        return np.eye(6) if axes is None else np.kron(np.eye(2), axes.T)

    def _released(self, stage: dict) -> list[tuple[str, np.ndarray]]:
        """Return the forces that the removed parts exerted on the nodes."""
        result = [(node, self.held[node]) for node in stage["removed_supports"]]
        for beam_id in stage["removed_beams"]:
            structure, beam = self.steps[beam_id][0]
            axes = structure.model.members[beam_id].T()[:3, :3]
            for place, sign, end, offset in (
                (0.0, 1, "node_start", "offset_start"),
                (beam["length"], -1, "node_end", "offset_end"),
            ):
                forces = self.internal_forces(beam_id, place)[0]
                forces[0] *= _axial_sign()
                force, moment = (sign * axes.T @ part for part in (forces[:3], forces[3:]))
                moment = moment + np.cross(beam.get(offset, np.zeros(3)), force)
                result.append((beam[end], np.concatenate([force, moment])))
        return result

    @staticmethod
    def _release_loads(nodes: dict, released: list[tuple], stage: str) -> list[dict]:
        """Return loads that take the forces of the removed parts away."""
        largest = max((np.abs(forces).max() for _, forces in released), default=0.0)
        totals: dict[str, np.ndarray] = {}
        for node, forces in released:
            if node in nodes:
                totals[node] = totals.get(node, np.zeros(6)) + forces
        result = []
        for node, forces in totals.items():
            for dof, value in zip(GLOBAL_DOFS, forces):
                if abs(value) <= 1e-9 * largest:
                    continue
                direction = ("F" if dof[0] == "D" else "M") + dof[1]
                if dof in nodes[node].get("held_directions", []):
                    raise RuntimeError(
                        f"Stage {stage}: node {node} is a hinge after the removal, so "
                        f"nothing carries its moment {direction}"
                    )
                result.append(
                    {
                        "type": "node",
                        "node": node,
                        "direction": direction,
                        "value": float(-value),
                        "case": "stage",
                    }
                )
        return result

    def internal_forces(self, beam_id: str, position: float) -> list[np.ndarray]:
        """Return the forces on both sides of a position; the beam ends have one."""
        sides = [
            [side.sum(axis=1) for side in structure.internal_forces(beam, position)]
            for structure, beam in self.steps[beam_id]
        ]
        return [sum(steps) for steps in zip(*sides)]

    def displacement(self, beam_id: str, share: float) -> np.ndarray:
        """Return the global displacement at a position from 0 to 1."""
        structure, beam = self.steps[beam_id][0]
        axes = structure.model.members[beam_id].T()[:3, :3]
        first, last = self.chords[beam_id]
        return (1 - share) * first + share * last + axes.T @ sum(
            structure.deflections(beam, share * beam["length"]).sum(axis=1)
            for structure, beam in self.steps[beam_id]
        )


def print_stages() -> None:
    """Print the results after each construction stage like those of combinations."""
    history = _History()
    for stage in MODEL_DATA["stage_models"]:
        history.add(stage)
        _print_stage(history, stage["id"])


def _print_stage(history: _History, name: str) -> None:
    beams = []
    for beam in history.model["beams"]:
        beam_id, length = beam["id"], beam["length"]
        # The first side of each sample; the samples have both sides of all jumps.
        samples = history.samples[beam_id]
        values = [history.internal_forces(beam_id, x * length)[0] for x in samples]
        # Between the samples, look for the extremes at 100 equal steps.
        between = [
            side
            for index in range(101)
            for side in history.internal_forces(beam_id, index / 100 * length)
        ]
        axes = history.structure.model.members[beam_id].T()[:3, :3]
        shape = np.array([history.displacement(beam_id, i / 40) for i in range(41)])
        beams.append((beam, samples, np.array(values), np.array(between), axes, shape))

    def largest(arrays: list) -> float:
        return max((float(np.abs(array).max()) for array in arrays), default=0.0)

    held = list(history.held.values())
    scales = {
        "force": largest([*(b[3][:, :3] for b in beams), *(h[:3] for h in held)]),
        "moment": largest([*(b[3][:, 3:] for b in beams), *(h[3:] for h in held)]),
        "length": largest([b[5] for b in beams]),
    }
    print(f"=== RESULTS: {name} ===")
    print("--- Support reactions ---")

    def entries(values: np.ndarray, letters: str, order: tuple) -> str:
        return ", ".join(
            f"{letters[index // 3]}{letters[2 + index % 3]}="
            + _format_result(values[index], scales["force" if index < 3 else "moment"])
            + (" kN" if index < 3 else " kN·m")
            for index in order
        )

    for node, values in history.held.items():
        print(f"{node}: " + entries(values, "FMXYZ", (0, 2, 1, 3, 4, 5)))
        turn = history._global(history.structure, node)
        if not np.array_equal(turn, np.eye(6)):
            text = entries(turn.T @ values, "fmxyz", tuple(range(6)))
            print(f"{node} along its inclined axes: {text}")
    print("--- Beam results ---")
    print(
        "Sign convention: positive on the face towards the beam end, along the "
        f"local axes; N is positive in {'compression' if COMPRESSION_IS_POSITIVE else 'tension'}"
    )
    for beam, samples, values, between, axes, shape in beams:
        print(f"{beam['id']}:")
        print(
            "  Local axes: "
            + ", ".join(
                f"{letter}=" + " ".join(f"{value + 0.0:.6g}" for value in row.round(9))
                for letter, row in zip("xyz", axes)
            )
        )
        print("  Positions: " + ", ".join(f"{position:.6g}" for position in samples))
        for column, title in enumerate(("N", "Vy", "Vz", "T", "My", "Mz")):
            scale, unit = scales["force"], "kN"
            if column > 2:
                scale, unit = scales["moment"], "kNm"
            both = np.concatenate([values[:, column], between[:, column]])
            print(
                f"  {title} diagram: "
                + ", ".join(_format_result(value, scale) for value in values[:, column])
                + f" {unit}"
            )
            print(
                f"  {title} max/min: {_format_result(both.max(), scale)} / "
                f"{_format_result(both.min(), scale)} {unit}"
            )
        local = shape @ axes.T
        for column, title in ((2, "dz"), (1, "dy")):
            limits = [local[:, column].max(), local[:, column].min()]
            if title == "dz":
                limits, title = limits[:1], "dz max"
            else:
                title = "dy max/min"
            print(
                f"  {title}: "
                + " / ".join(
                    _format_result(value, scales["length"], 0.001) for value in limits
                )
                + " mm"
            )
        points = []
        for index in range(0, 41, 2):
            moved = [
                0.0 if _below_precision(value, scales["length"]) else 1000 * value
                for value in shape[index]
            ]
            points.append(" ".join(f"{v + 0.0:.6g}" for v in (index / 40, *moved)))
        print("  Deflection line: " + "; ".join(points))
    print()


def _reduced_moments(web: float | None, axis: str) -> list[tuple[float, float]]:
    """Return points (N / N_pl, M / M_pl) of the limit curve from N = 0 to N_pl.

    ``web`` is the web area divided by the whole area; 1 means a solid rectangle.
    Straight lines between the points stay inside the convex exact curve. Without
    a web area, the single line from (0, 1) to (1, 0) is safe for every section
    that is symmetric about both axes.
    """
    if web is None:
        return [(0.0, 1.0), (1.0, 0.0)]
    if web == 1:
        return [(float(n), float(1 - n**2)) for n in np.linspace(0, 1, 11)]
    if axis == "y":
        # The neutral axis lies in the web up to n = web, then in a flange.
        points = [
            (float(n), float(1 - n**2 / (web * (2 - web))))
            for n in np.linspace(0, web, 11)
        ]
        return [*points, (1.0, 0.0)]
    # About the weak axis, the web carries the axial force first.
    points = [
        (float(web + (1 - web) * share), float(1 - share**2))
        for share in np.linspace(0, 1, 11)
    ]
    return [(0.0, 1.0), *points]


class _PlasticStructure:
    """Elastic response to loads and to plastic deformations at beam sections.

    All end forces are collected in one vector with 12 local values per element.
    The limit curve of N and one moment consists of straight sides. Every side of
    every section is one limit: ``axial * f[n] + bending * f[m] <= 1``.
    """

    def __init__(self, combination: dict) -> None:
        self.combination_id = combination["id"]
        fractions = _plastic_fractions()
        self.model = build_model(set(fractions), fractions)
        _analyze(self.model)
        self.elements, self.count, self.free = _elements(self.model)
        springs = _springs(self.model, self.elements)
        self.matrices = [_element_elastic(part) for _, part, *_ in self.elements]
        stiffness = _assemble(self.elements, self.matrices, self.count, springs)
        self.solver = splu(stiffness[self.free][:, self.free].tocsc())
        self.elastic = np.concatenate(
            [self._end_forces(*element[:3]) for element in self.elements]
        )
        self.moment_capacity = np.full(len(self.elastic), np.inf)
        self.axial_capacity = np.zeros(len(self.elements))
        limits = []
        for index, (beam, part, offset, *_) in enumerate(self.elements):
            material = _record("materials", beam["material"])
            places = {
                first: _section_at(beam, (offset + first / 6 * part.L()) / beam["length"])
                for first in (0, 6)
            }
            self.axial_capacity[index] = material["f_y"] * min(
                section["A"] for section in places.values()
            )
            for (first, section), (axis, inertia, column) in product(
                places.items(), (("y", "I_yy", 4), ("z", "I_zz", 5))
            ):
                if f"W_pl_{axis}" not in section:
                    continue
                axial_capacity = material["f_y"] * section["A"]
                web = section["A_web"] / section["A"] if "A_web" in section else None
                capacity = material["f_y"] * section[f"W_pl_{axis}"]
                self.moment_capacity[12 * index + column + first] = capacity
                if first == 0 and self._repeats(index, offset):
                    continue
                sides = []
                points = _reduced_moments(web, axis)
                for (n1, m1), (n2, m2) in zip(points, points[1:]):
                    # The line through both points, written as a * n + b * m = 1.
                    area = n2 * m1 - n1 * m2
                    sides.append(((m1 - m2) / area, (n2 - n1) / area))
                for a, b in sides:
                    axial, bending = a / axial_capacity, b / capacity
                    reference = (
                        material["E"]
                        / beam["length"]
                        * (section["A"] * axial**2 + section[inertia] * bending**2)
                    )
                    limits += [
                        (
                            12 * index + first,
                            12 * index + first + column,
                            sign_n * axial,
                            sign_m * bending,
                            reference,
                        )
                        for sign_n in ((1, -1) if a else (1,))
                        for sign_m in (1, -1)
                    ]
        table = np.array(limits)
        self.axial_place, self.moment_place = table[:, :2].astype(int).T
        self.axial, self.bending, self.reference = table[:, 2:].T
        self.responses: dict[int, tuple[np.ndarray, np.ndarray]] = {}

    def _repeats(self, index: int, offset: float) -> bool:
        """Return whether an element start has the forces of the end before it."""
        beam, part, *_ = self.elements[index]
        if offset <= 1e-9 * beam["length"] or _divided(beam):
            return False
        if not part.i_node.name.startswith(INNER_NODE_PREFIX):
            return False
        before = self.elastic[12 * index - 6 : 12 * index]
        after = self.elastic[12 * index : 12 * index + 6]
        for places in ([0], [3, 4, 5]):
            sizes = np.abs(self.elastic.reshape(-1, 12)[:, places]).max()
            if np.abs(before + after)[places].max() > 1e-7 * sizes:
                return False
        return True

    def _end_forces(self, beam: dict, part, offset: float) -> np.ndarray:
        """Return elastic end forces without the forces of imposed free strains.

        The equivalent loads of temperature and prestress act at the beam ends and
        correct the forces only there, not at inner nodes.
        """
        forces = part.f(self.combination_id)[:, 0].copy()
        length = beam["length"]
        if offset > 1e-9 * length:
            forces[[0, 4, 5]] += _imposed(
                beam["id"], self.combination_id, part.section_before
            )
        if offset + part.L() < (1 - 1e-9) * length:
            forces[[6, 10, 11]] -= _imposed(
                beam["id"], self.combination_id, part.section
            )
        return forces

    def _unit_response(self, place: int) -> tuple[np.ndarray, np.ndarray]:
        """Return end forces and displacements due to a unit gap or kink."""
        if place not in self.responses:
            index, end = divmod(place, 12)
            deformation = np.zeros(14)
            deformation[end] = 1.0
            *_, transformation, unknowns = self.elements[index]
            force = np.zeros(self.count)
            np.add.at(
                force, unknowns, -transformation.T @ self.matrices[index] @ deformation
            )
            moved = np.zeros(self.count)
            moved[self.free] = self.solver.solve(force[self.free])
            ends = []
            for number, (*_, change, places) in enumerate(self.elements):
                local = change @ moved[places]
                if number == index:
                    local = local + deformation
                ends.append((self.matrices[number] @ local)[:12])
            self.responses[place] = np.concatenate(ends), moved
        return self.responses[place]

    def response(self, limit: int) -> tuple[np.ndarray, np.ndarray]:
        """Return forces and displacements due to unit plastic flow at a limit.

        The flow is normal to the limit curve, so it lowers the forces there.
        """
        axial = self._unit_response(int(self.axial_place[limit]))
        moment = self._unit_response(int(self.moment_place[limit]))
        return tuple(
            -self.axial[limit] * first - self.bending[limit] * second
            for first, second in zip(axial, moment)
        )

    def use(self, forces: np.ndarray, limits=slice(None)) -> np.ndarray:
        """Return how far the limits are used; 1 means plastic."""
        return (
            self.axial[limits] * forces[self.axial_place[limits]]
            + self.bending[limits] * forces[self.moment_place[limits]]
        )

    def place(self, limit: int, forces: np.ndarray) -> tuple[str, float]:
        """Return the name of a plastic section and its M / M_pl."""
        moment = int(self.moment_place[limit])
        index, end = divmod(moment, 12)
        beam, part, offset, *_ = self.elements[index]
        position = offset + (part.L() if end > 5 else 0.0)
        ratio = abs(forces[moment]) / self.moment_capacity[moment]
        name = "My" if end in (4, 10) else "Mz"
        if ratio < 1e-3:
            name = "N"
        return f"{name} of beam {beam['id']} at {round(position, 6) + 0.0:g} m", ratio


def _record(collection: str, identifier: str) -> dict:
    return next(item for item in MODEL_DATA[collection] if item["id"] == identifier)


def _plastic_fractions() -> dict[str, list[float]]:
    """Return relative node positions: point loads and dense where loads spread."""
    result = {}
    for beam in MODEL_DATA["beams"]:
        length = beam["length"]
        positions = set()
        count = _segment_count(beam, length) if _divided(beam) else 1
        for load in MODEL_DATA["loads"]:
            if load["type"] == "self_weight":
                count = max(count, PLASTIC_SEGMENTS)
            elif load.get("beam") != beam["id"]:
                continue
            elif load["type"] == "beam_point":
                positions.add(load["position"])
            elif load["type"] == "beam_distributed":
                positions |= {load["position_start"], load["position_end"]}
                count = max(count, PLASTIC_SEGMENTS)
        kept: list[float] = []
        for position in sorted(positions):
            if all(abs(position - other) > 1e-4 * length for other in (0, length, *kept)):
                kept.append(position)
        kept += [
            position
            for position in (length * index / count for index in range(1, count))
            if all(abs(position - other) > 1e-4 * length for other in kept)
        ]
        if kept:
            result[beam["id"]] = [position / length for position in sorted(kept)]
    return result


def _plastic_flow(
    structure: _PlasticStructure, forces: np.ndarray
) -> tuple[list[int], np.ndarray, bool]:
    """Return flowing limits, their flow per load factor, and if they collapse.

    Flow never runs backwards, and it keeps the forces on the limit curve. These
    conditions form a least-squares problem with non-negative unknowns. At
    collapse, the flow describes the mechanism instead.
    """
    reached = np.flatnonzero(structure.use(forces) > 1 - 1e-7)
    if not len(reached):
        return [], np.zeros(0), False
    scale = 1 / np.sqrt(structure.reference[reached])
    responses = [structure.response(int(limit))[0] for limit in reached]
    stiffness = -np.array([structure.use(change, reached) for change in responses]).T
    stiffness = scale[:, None] * (stiffness + stiffness.T) / 2 * scale
    load = scale * structure.use(structure.elastic, reached)
    if np.abs(load).max() == 0:
        return [], np.zeros(0), False

    # Two beams that continue each other share their hinge; keep the first.
    rows = np.column_stack([stiffness, load / np.abs(load).max()])
    kept: list[int] = []
    for number, row in enumerate(rows):
        if all(np.abs(row - rows[other]).max() > 1e-6 for other in kept):
            kept.append(number)
    stiffness, load, scale = stiffness[np.ix_(kept, kept)], load[kept], scale[kept]

    # A slight extra stiffness makes the solution unique, also at collapse.
    factor = cholesky(stiffness + 1e-7 * np.eye(len(kept)), lower=False)
    flow, _ = nnls(factor, solve_triangular(factor, load, trans="T"))
    active = np.flatnonzero(flow > 1e-9 * flow.max(initial=0.0))
    if not len(active):
        return [], np.zeros(0), False
    values, vectors = eigh(stiffness[np.ix_(active, active)])
    parts = vectors.T @ load[active]
    resisting = values > 1e-6
    work = np.where(resisting, 0.0, parts)
    collapse = bool(np.linalg.norm(work) > 1e-5 * np.linalg.norm(load))
    if collapse:
        flow = vectors @ work
    else:
        flow = vectors[:, resisting] @ (parts[resisting] / values[resisting])
    limits = [int(reached[kept[number]]) for number in active]
    flow = scale[active] * flow
    if collapse:
        moving = flow > 1e-6 * flow.max()
        limits = [limit for limit, moves in zip(limits, moving) if moves]
        flow = flow[moving]
    return limits, flow, collapse


def _plastic_analysis(structure: _PlasticStructure) -> tuple:
    """Follow the loads from hinge to hinge until the structure is a mechanism."""
    forces = np.zeros(len(structure.elastic))
    factor, history, known = 0.0, [], set()
    for _ in range(MAX_PLASTIC_STEPS):
        limits, flow, collapse = _plastic_flow(structure, forces)
        for limit in limits:
            section = int(structure.moment_place[limit])
            if section not in known:
                known.add(section)
                history.append((factor, *structure.place(limit, forces)))
        if collapse:
            _check_collapse(structure, forces, limits, flow, factor)
            return factor, forces, limits, flow, history
        rates = structure.elastic.copy()
        for limit, amount in zip(limits, flow):
            rates += amount * structure.response(limit)[0]
        used, growth = structure.use(forces), structure.use(rates)
        open_limits = (used <= 1 - 1e-7) & (
            growth > 1e-9 * np.abs(structure.use(structure.elastic)).max()
        )
        if not open_limits.any():
            return None, forces, limits, flow, history
        step = float(((1 - used)[open_limits] / growth[open_limits]).min())
        factor += step
        forces += step * rates
    raise RuntimeError("The plastic hinge analysis did not converge")


def _check_collapse(
    structure: _PlasticStructure,
    forces: np.ndarray,
    limits: list[int],
    flow: np.ndarray,
    factor: float,
) -> None:
    """Confirm the load factor by both limit theorems.

    The forces are in equilibrium and must respect all limits (lower bound). The
    work of the loads on the mechanism must equal the plastic work (upper bound).
    """
    upper = flow.sum() / float(flow @ structure.use(structure.elastic, limits))
    if structure.use(forces).max() > 1 + 1e-5 or abs(upper / factor - 1) > 1e-4:
        raise RuntimeError(
            f"The collapse load factor could not be confirmed: the lower bound is "
            f"{factor:.6g}, the upper bound {upper:.6g}"
        )


def _plastic_warnings(structure: _PlasticStructure, forces: np.ndarray) -> list[str]:
    """Name effects that the limit curves neglect but that matter here."""
    warnings = []
    capacity = structure.moment_capacity.reshape(-1, 12)
    largest: dict[str, float] = {}
    combined, elastic = set(), set()
    for (beam, *_), force, limit, axial in zip(
        structure.elements, forces.reshape(-1, 12), capacity, structure.axial_capacity
    ):
        ratio = max(abs(force[0]), abs(force[6])) / axial
        largest[beam["id"]] = max(largest.get(beam["id"], 0.0), ratio)
        for n, y, z in ((0, 4, 5), (6, 10, 11)):
            finite = min(limit[y], limit[z])
            shares = [abs(force[place]) / limit[place] for place in (y, z)]
            if min(shares) > 0.05 and sum(shares) + abs(force[n]) / axial > 1.001:
                combined.add(beam["id"])
            for place in (y, z):
                if np.isinf(limit[place]) and abs(force[place]) > 0.01 * finite:
                    elastic.add(
                        f"{beam['id']} (W_pl_{'y' if place == y else 'z'} missing)"
                    )
    beam_id = max(largest, key=largest.get)
    print(
        f"Largest axial force: {largest[beam_id]:.3g} of the plastic axial force, "
        f"in beam {beam_id}"
    )
    if combined:
        warnings.append(
            "Bending about both axes acts together, which is not considered: the load "
            f"factor is too high. Beams: {', '.join(sorted(combined))}"
        )
    if elastic:
        warnings.append(
            f"Bending without a plastic limit in beams: {', '.join(sorted(elastic))}"
        )
    return warnings


def print_plastic_analysis() -> None:
    """Print plastic hinges and collapse loads of all combinations."""
    for combination in MODEL_DATA["load_combinations"]:
        structure = _PlasticStructure(combination)
        factor, forces, hinges, flow, history = _plastic_analysis(structure)
        print(f"=== PLASTIC ANALYSIS: {combination['id']} ===")
        for number, (at_factor, place, ratio) in enumerate(history, 1):
            reduced = "" if place.startswith("N ") else f" ({ratio:.3g} of M_pl)"
            print(f"Hinge {number}: load factor {at_factor:.5g}, {place}{reduced}")
        if factor is None:
            print(
                "No collapse: the structure can carry any load factor, because "
                + ("no plastic limit is reached" if not history else "supports resist")
            )
        else:
            moved = sum(
                amount * structure.response(limit)[1]
                for limit, amount in zip(hinges, flow)
            )
            nodes = list(structure.model.nodes.values())
            shape = _in_global_axes(
                structure.model, moved[: len(nodes) * 6].reshape(-1, 6)
            )
            translation = np.abs(shape[:, :3]).max()
            if translation > 0:
                shape = shape / translation
            shape[np.abs(shape) < 1e-6] = 0.0
            place = _describe_motion([node.name for node in nodes], shape)
            print(f"Collapse: load factor {factor:.5g}, mainly {place}")
            print(
                "Hinges at collapse: "
                + "; ".join(
                    dict.fromkeys(
                        structure.place(limit, forces)[0] for limit in sorted(hinges)
                    )
                )
            )
            _print_shapes(
                {
                    beam["id"]: [
                        (position, *_moved_at(node, shape))
                        for position, node in _nodes_along(structure.model, beam["id"])
                    ]
                    for beam in MODEL_DATA["beams"]
                }
            )
            ends = forces.reshape(-1, 12)
            for beam in MODEL_DATA["beams"]:
                points = []
                for (owner, part, offset, *_), force in zip(structure.elements, ends):
                    if owner["id"] != beam["id"]:
                        continue
                    for position, n, y, z in (
                        (offset, -force[0], -force[4], -force[5]),
                        (offset + part.L(), force[6], force[10], force[11]),
                    ):
                        points.append(
                            f"{position / beam['length']:.6g} "
                            f"{round(_axial_sign() * n / 1000, 3) + 0.0:.3f} "
                            f"{round(y / 1000, 3) + 0.0:.3f} {round(z / 1000, 3) + 0.0:.3f}"
                        )
                print(f"  N My Mz in kN, kNm {beam['id']}: " + "; ".join(points))
        for text in _plastic_warnings(structure, forces):
            print(f"WARNING: {combination['id']}: {text}")
        if factor is not None and factor < 1:
            print(
                f"WARNING: {combination['id']}: the loads exceed the plastic collapse "
                "load, so the elastic results above are not valid"
            )
        print()


def _compression(model: FEModel3D, combination_id: str) -> dict[str, float]:
    """Return the largest compression of beams without a warping constant."""
    limit = 1e-9 * _force_scale(model, combination_id)["force"]
    compression = {}
    for beam in MODEL_DATA["beams"]:
        member = model.members[beam["id"]]
        if not member.active[combination_id] or _warping_constant(beam["id"]):
            continue
        largest = max(
            max(
                _axial(part, beam["id"], position, combination_id)
                for position in (0.0, part.L())
            )
            for part in member.sub_members.values()
        )
        if largest > limit:
            compression[beam["id"]] = largest
    return compression


def _torsional_factor(
    model: FEModel3D, compression: dict[str, float]
) -> tuple[float, str]:
    """Return the smallest St. Venant torsional load factor and its beam."""
    factors = []
    for beam_id, force in compression.items():
        member = model.members[beam_id]
        for part in member.sub_members.values():
            section = part.section
            polar = (section.Iy + section.Iz) / section.A
            critical = member.material.G * section.J / polar
            factors.append((critical / force, beam_id))
    return min(factors)


def _largest_eigenpairs(stress, elastic, count: int) -> tuple[np.ndarray, np.ndarray]:
    """Solve stress * x = mu * elastic * x for the largest mu, in descending order."""
    size = elastic.shape[0]
    scale = diags(1.0 / np.sqrt(elastic.diagonal()))
    elastic = (scale @ elastic @ scale).tocsc()
    stress = (scale @ stress @ scale).tocsc()
    elastic = (elastic + elastic.T) / 2
    stress = (stress + stress.T) / 2
    if size <= 600 or count >= size - 1:
        values, vectors = eigh(
            stress.toarray(),
            elastic.toarray(),
            subset_by_index=[max(0, size - count), size - 1],
        )
    else:
        solver = splu(elastic.tocsc())
        values, vectors = eigsh(
            stress,
            k=count,
            M=elastic,
            Minv=LinearOperator((size, size), matvec=solver.solve, dtype=float),
            which="LA",
            v0=np.random.default_rng(0).standard_normal(size),
        )
    order = np.argsort(values)[::-1]
    return values[order], scale @ vectors[:, order]


def _largest_twist(model: FEModel3D, shape: np.ndarray) -> tuple[float, str]:
    """Return the largest twist about a beam axis and the beam."""
    twists = []
    for beam in MODEL_DATA["beams"]:
        axis = model.members[beam["id"]].T()[0, :3]
        nodes = [node.ID for _, node in _nodes_along(model, beam["id"])]
        twists.append((float(np.abs(shape[nodes, 3:] @ axis).max()), beam["id"]))
    largest = max(twist for twist, _ in twists)
    return next(entry for entry in twists if entry[0] >= 0.999 * largest)


def _describe_mode(model: FEModel3D, shape: np.ndarray) -> str:
    names = {node.ID: node.name for node in model.nodes.values()}
    translations = np.abs(shape[:, :3])
    twist, beam_id = _largest_twist(model, shape)
    if not translations.any():
        return f"twist at beam {beam_id}"
    node_id, axis = np.unravel_index(
        np.argmax(translations > 0.999 * translations.max()), translations.shape
    )
    place = f"{GLOBAL_DOFS[axis]} at {_place(names[int(node_id)])}"
    section = model.members[beam_id].section
    if twist * np.sqrt((section.Iy + section.Iz) / section.A) > 0.02:
        place += ", with twist"
    return place


def _buckling_modes(model: FEModel3D, combination: dict, wanted: int) -> list[tuple]:
    """Return (load factor, nodal displacements) of the lowest buckling modes."""
    modes, _ = _lowest_modes(model, *_stability_matrices(model, combination), wanted)
    return modes[:wanted]


def _lowest_modes(
    model: FEModel3D, elastic, geometric, free: np.ndarray, wanted: int
) -> tuple[list[tuple], float]:
    """Return at least the wanted modes, and the factor up to which none is missing.

    (Ke + factor * Kg) * shape = 0 is solved for 1 / factor, because Ke is
    positive definite while Kg is not. Only positive factors are of interest:
    negative ones belong to reversed loads.
    """
    size = len(free)
    if not size or not np.abs(geometric.data).any():
        return [], np.inf
    stress, magnitude = -geometric, abs(geometric)
    longest = max(member.L() for member in model.members.values())
    count = min(size, wanted + 2)
    while True:
        values, vectors = _largest_eigenpairs(stress, elastic, count)
        modes = []
        complete = len(values) == size
        for value, vector in zip(values, vectors.T):
            # The work of the internal forces must exceed its rounding errors.
            noise = 1e-9 * (np.abs(vector) @ (magnitude @ np.abs(vector)))
            if value <= 0 or vector @ (stress @ vector) <= noise:
                complete = True
                break
            unknowns = np.zeros(max(int(free.max()) + 1, len(model.nodes) * 6))
            unknowns[free] = vector
            shape = _in_global_axes(
                model, unknowns[: len(model.nodes) * 6].reshape(-1, 6)
            )
            translation = np.linalg.norm(shape[:, :3], axis=1).max()
            if translation > 1e-6 * longest * np.abs(shape[:, 3:]).max():
                shape = shape / translation
                largest = np.abs(shape[:, :3]).max()
                peak = np.argmax(np.abs(shape[:, :3]).ravel() > 0.999 * largest)
                shape = shape * np.sign(shape[:, :3].ravel()[peak])
            else:
                twist, beam_id = _largest_twist(model, shape)
                if not _warping_constant(beam_id):
                    # Without warping stiffness, very many twist modes share one
                    # load factor, which is reported by _torsional_factor.
                    continue
                shape = shape / twist
                shape[:, :3] = 0.0
            modes.append((1.0 / value, shape))
        if len(modes) >= wanted or complete or count >= MAX_EIGENVALUES:
            return modes, np.inf if complete else 1.0 / values[-1]
        count = min(size, 2 * count)


def _separate_modes(
    model: FEModel3D, combination: dict
) -> tuple[list[tuple], list[tuple[set[int], float]]]:
    """Return the modes of all parts that buckle independently, lowest first.

    A flat structure buckles in its plane and out of it independently. Solved
    together, the modes of the weaker direction would hide those of the other one.
    The second result lists the nodes of each part and the factor up to which none
    of its modes is missing.
    """
    elastic, geometric, free = _stability_matrices(model, combination)
    if not len(free):
        return [], []
    scale = diags(1.0 / np.sqrt(elastic.diagonal()))
    links = 0
    for matrix in (elastic, geometric):
        size = abs(scale @ matrix @ scale).tocsr()
        # Smaller values are rounding errors of the directions.
        size.data[size.data <= 1e-9 * size.data.max(initial=0.0)] = 0.0
        size.eliminate_zeros()
        links = links + size
    modes, limits = [], []
    count, part_of = connected_components(links, directed=False)
    for number in range(count):
        chosen = np.flatnonzero(part_of == number)
        unknowns = free[chosen]
        moved = unknowns[(unknowns < len(model.nodes) * 6) & (unknowns % 6 < 3)]
        if not len(moved):
            continue  # Pure twist
        found, limit = _lowest_modes(
            model,
            elastic[chosen][:, chosen],
            geometric[chosen][:, chosen],
            unknowns,
            LENGTH_MODES,
        )
        modes += found
        limits.append(({int(unknown) // 6 for unknown in moved}, limit))
    return sorted(modes, key=lambda mode: mode[0]), limits


def _buckling_lengths(
    model: FEModel3D, combination: dict
) -> list[tuple[str, float, list[tuple]]]:
    """Return the compression of each beam and its buckling about local y and z.

    Each axis has (length, load factor, mode, with twist). The mode is the lowest
    one in which the beam bends or leans about this axis. That is never too short: a
    beam that only restrains others gets a longer length. Without such a mode, the
    factor is the one up to which no mode is missing, and the mode is 0.
    """
    combination_id = combination["id"]
    modes, limits = _separate_modes(model, combination)
    limit = 1e-9 * _force_scale(model, combination_id)["force"]
    compressed = {}
    for beam in MODEL_DATA["beams"]:
        member = model.members[beam["id"]]
        if not member.active[combination_id]:
            continue
        parts = member.sub_members.values()
        largest = max(
            _axial(part, beam["id"], position, combination_id)
            for part in parts
            for position in (0.0, part.L())
        )
        if largest > limit:
            stiffness = [
                min(part.material.E * getattr(part.section, name) for part in parts)
                for name in ("Iy", "Iz")
            ]
            compressed[beam["id"]] = largest, stiffness
    moving = []
    for _, shape in modes:
        slopes, bends = {}, {}
        for beam in MODEL_DATA["beams"]:
            nodes = _nodes_along(model, beam["id"])
            places = np.array([position for position, _ in nodes]) * beam["length"]
            axes = model.members[beam["id"]].T()[:3, :3]
            across = np.array([axes @ _moved_at(node, shape) for _, node in nodes])
            for axis, direction in enumerate((2, 1)):  # Bending about y moves along z.
                slope = np.diff(across[:, direction]) / np.diff(places)
                middle = (places[1:] + places[:-1]) / 2
                bend = np.diff(slope) / np.diff(middle)
                slopes[beam["id"], axis] = np.abs(slope).max()
                bends[beam["id"], axis] = np.abs(bend).max(initial=0.0)
        least = 1e-6 / max(beam["length"] for beam in MODEL_DATA["beams"])
        moving.append(
            {
                key
                for values in (slopes, bends)
                for key, value in values.items()
                if value > max(0.1 * max(values.values()), least)
            }
        )
    result = []
    for beam_id, (force, stiffness) in compressed.items():
        axes = []
        for axis, bending in enumerate(stiffness):
            number = next(
                (n for n, found in enumerate(moving, 1) if (beam_id, axis) in found), 0
            )
            twist = False
            if number:
                factor, shape = modes[number - 1]
                twist = "twist" in _describe_mode(model, shape)
            else:
                nodes = {node.ID for _, node in _nodes_along(model, beam_id)}
                factor = min(
                    (limit for moved, limit in limits if moved & nodes), default=np.inf
                )
            length = np.pi * np.sqrt(bending / (factor * force))
            axes.append((length, factor, number, twist))
        result.append((beam_id, force, axes))
    return result


def _print_buckling_lengths(lengths: list[tuple], printed: list[float]) -> None:
    """Print the buckling lengths in m and forces in kN of all compressed beams.

    ``printed`` holds the load factors of the modes that are already printed.
    """
    if not lengths:
        return
    print("Buckling lengths Lcr for bending about the local axes y and z:")
    for beam_id, force, axes in lengths:
        texts = []
        for name, (length, factor, number, twist) in zip("yz", axes):
            if not np.isfinite(factor):
                texts.append(f"{name}: no buckling")
                continue
            critical = factor * force
            below, above = ("=", "=") if number else ("<", ">")
            place = "higher mode" if number else "no mode found"
            if 0 < number <= len(printed) and np.isclose(
                factor, printed[number - 1], rtol=1e-4
            ):
                place = f"mode {number}"
            texts.append(
                f"{name}: Lcr {below} {length:.5g} m, Ncr {above} "
                f"{critical / 1000:.5g} kN, {place}{' with twist' if twist else ''}"
            )
        print(f"  length {beam_id}: N = {force / 1000:.5g} kN; {'; '.join(texts)}")


def solve_buckling(result_model: FEModel3D, combination: dict, wanted: int):
    """Return the subdivided first-order model and its buckling modes."""
    combination_id = combination["id"]
    # Slack beams stay one-sided, so that the solver removes them again.
    model = build_model(
        {
            beam["id"]
            for beam in MODEL_DATA["beams"]
            if result_model.members[beam["id"]].active[combination_id]
        }
    )
    with redirect_stdout(StringIO()):
        _analyze(model)
    return model, _buckling_modes(model, combination, wanted)


def print_buckling(result_model: FEModel3D) -> None:
    """Print critical load factors and buckling shapes of all combinations."""
    for combination in MODEL_DATA["load_combinations"]:
        combination_id = combination["id"]
        model, modes = solve_buckling(result_model, combination, BUCKLING_MODES)
        compression = _compression(model, combination_id)
        print(f"=== BUCKLING: {combination_id} ===")
        if not modes and not compression:
            print("No buckling: the loads cause no instability.")
        for number, (factor, shape) in enumerate(modes, 1):
            print(
                f"Mode {number}: critical load factor {factor:.5g}, "
                f"mainly {_describe_mode(model, shape)}"
            )
            _print_shapes(
                {
                    beam["id"]: [
                        (position, *_moved_at(node, shape))
                        for position, node in _nodes_along(model, beam["id"])
                    ]
                    for beam in MODEL_DATA["beams"]
                }
            )
        _print_buckling_lengths(
            _buckling_lengths(model, combination), [factor for factor, _ in modes]
        )
        if modes and modes[0][0] <= 1.0:
            print(
                f"WARNING: The loads of {combination_id} exceed the critical "
                "(buckling) load."
            )
        if compression:
            torsion, beam_id = _torsional_factor(model, compression)
            print(
                f"Torsional buckling without warping stiffness: "
                f"critical load factor {torsion:.5g} at beam {beam_id}"
            )
            if len(modes) < BUCKLING_MODES:
                print("Higher modes may exist; define I_w to calculate them.")
            if torsion <= 1.0:
                print(
                    f"WARNING: The loads of {combination_id} exceed the torsional "
                    f"buckling load of beam {beam_id} (without warping stiffness)."
                )
        print()


def _load_masses(combination: dict | None) -> list[tuple[dict, float]]:
    """Return the loads that count as mass, with the factor from load to mass.

    These are the downward loads of the combination. The self-weight is left out,
    because the mass of the beams always counts, with the factor 1.
    """
    if combination is None:
        return []
    direction, sign = ("FZ", 1.0) if MODEL_DATA["view_plane"] == "xz" else ("FY", -1.0)
    result = []
    for load in MODEL_DATA["loads"]:
        factor = sign * combination["cases"].get(load.get("case"), 0.0) / GRAVITY
        if load["type"] == "self_weight" or load.get("direction") != direction:
            continue
        size = load.get("value", load.get("value_start", 0.0) + load.get("value_end", 0.0))
        if factor * size > 0:
            result.append((load, factor))
    return result


def _element_mass(
    part, beam: dict, offset: float, masses: list[tuple[dict, float]]
) -> tuple[np.ndarray, float]:
    """Return the consistent mass matrix in local axes and the mass from loads."""
    section, length = part.section, part.L()
    density = part.material.rho / GRAVITY
    about_y, about_z = _shear_ratios(part)
    points, weights = np.polynomial.legendre.leggauss(4)
    # (place, mass, mass moment of inertia about the axis)
    amounts = [
        (
            (point + 1) * length / 2,
            density * section.A * weight * length / 2,
            density * (section.Iy + section.Iz) * weight * length / 2,
        )
        for point, weight in zip(points, weights)
    ]
    from_loads = 0.0
    for load, factor in masses:
        if load.get("beam") != beam["id"]:
            continue
        if load["type"] == "beam_point":
            place = load["position"] - offset
            last = offset + length >= beam["length"] * (1 - 1e-9)
            if 0 <= place < length or (last and place >= length):
                amounts.append((min(place, length), factor * load["value"], 0.0))
                from_loads += factor * load["value"]
            continue
        start, end = load["position_start"], load["position_end"]
        low, high = max(start, offset), min(end, offset + length)
        if high <= low:
            continue
        for point, weight in zip(points, weights):
            place = low + (point + 1) * (high - low) / 2
            share = (place - start) / (end - start)
            value = load["value_start"] + share * (load["value_end"] - load["value_start"])
            mass = factor * value * weight * (high - low) / 2
            amounts.append((place - offset, mass, 0.0))
            from_loads += mass
    matrix = np.zeros((14, 14))
    for place, mass, inertia in amounts:
        along = np.zeros(14)
        along[[0, 6]] = 1 - place / length, place / length
        for row, amount in (
            (along, mass),
            (_place_functions(_hermite(place, length, about_z)[0], *LATERAL_Y), mass),
            (_place_functions(_hermite(place, length, about_y)[0], *LATERAL_Z), mass),
            (_place_functions(_hermite(place, length)[0], *TWIST), inertia),
        ):
            matrix += amount * np.outer(row, row)
    return matrix, from_loads


class _Vibration:
    """Free vibration of the structure with the masses of beams and loads."""

    def __init__(self, result_model: FEModel3D | None) -> None:
        name = MODEL_DATA["analysis"].get("mass")
        combination = next(
            (item for item in MODEL_DATA["load_combinations"] if item["id"] == name), None
        )
        self.model, elements, count, free, stiffness = self._stiffness(
            result_model, combination
        )
        masses = _load_masses(combination)
        self.beam_mass = self.load_mass = 0.0
        # Forces per acceleration of the whole structure along x, y, and z
        self.inertia = np.zeros((count, 3))
        matrices = []
        for beam, part, offset, transformation, unknowns in elements:
            matrix, from_loads = _element_mass(part, beam, offset, masses)
            matrices.append(matrix)
            motion = np.zeros((14, 3))
            motion[:3] = motion[6:9] = part.T()[:3, :3]
            pushed = matrix @ motion
            np.add.at(self.inertia, unknowns, transformation.T @ pushed)
            self.beam_mass += float(motion[:, 0] @ pushed[:, 0]) - from_loads
            self.load_mass += from_loads
        at_nodes: dict[tuple[int, int], float] = {}
        for load, factor in masses:
            if load["type"] != "node":
                continue
            node = self.model.nodes[load["node"]]
            mass = factor * load["value"]
            axes = getattr(node, "support_axes", None)
            axes = np.eye(3) if axes is None else axes
            for row in range(3):
                unknown = node.ID * 6 + row
                at_nodes[unknown, unknown] = at_nodes.get((unknown, unknown), 0.0) + mass
                self.inertia[unknown] += mass * axes[row]
            self.load_mass += mass
        self.count = count
        self.masses = _assemble(elements, matrices, count, at_nodes)[free][:, free]
        self.stiffness, self.free = stiffness, free
        self.total = self.beam_mass + self.load_mass
        if self.total <= 0:
            raise RuntimeError("The structure has no mass. Set rho or mass=COMBINATION.")

    @staticmethod
    def _stiffness(result_model: FEModel3D | None, combination: dict | None):
        beams = [beam["id"] for beam in MODEL_DATA["beams"]]
        # Short waves need more elements, but large structures have enough of them.
        count = max(8, min(2 * VIBRATION_MODES, 1000 // max(len(beams), 1)))
        fractions = {
            beam["id"]: [index / count for index in range(1, count)]
            for beam in MODEL_DATA["beams"]
            if not _divided(beam)
        }
        if combination is None:
            model = build_model(set(beams), fractions)
            _number_nodes(model)
            elements, size, free = _elements(model)
        else:
            # Slack beams do not hold the structure.
            active = {
                name
                for name in beams
                if result_model.members[name].active[combination["id"]]
            }
            model = build_model(active, fractions)
            with redirect_stdout(StringIO()):
                _analyze(model)
            elements, size, free = _elements(model, combination["id"])
        if combination is not None and SECOND_ORDER:
            elastic, geometric, free = _stability_matrices(model, combination)
            return model, elements, size, free, elastic + geometric
        matrices = [_element_elastic(part) for _, part, *_ in elements]
        stiffness = _assemble(elements, matrices, size, _springs(model, elements))
        return model, elements, size, free, stiffness[free][:, free]

    def _in_plane(self) -> np.ndarray:
        """Return which free unknowns move only within the plane of a flat model."""
        plane = {"xz": (0, 2, 4), "xy": (0, 1, 5)}[MODEL_DATA["view_plane"]]
        links = 0
        for matrix in (self.stiffness, self.masses):
            size = np.sqrt(np.maximum(matrix.diagonal(), 1e-300))
            scale = diags(np.where(size > 1e-140, 1.0 / size, 0.0))
            linked = abs(scale @ matrix @ scale).tocsr()
            linked.data[linked.data <= 1e-9] = 0.0
            linked.eliminate_zeros()
            links = links + linked
        _, part_of = connected_components(links, directed=False)
        nodal = self.free < len(self.model.nodes) * 6
        inside = set(part_of[nodal & np.isin(self.free % 6, plane)])
        return np.isin(part_of, list(inside))

    def modes(self, wanted: int, chosen: np.ndarray) -> list[tuple]:
        """Return (frequency, shape, modal masses) of the lowest modes."""
        stiffness = self.stiffness[chosen][:, chosen]
        masses = self.masses[chosen][:, chosen]
        size = stiffness.shape[0]
        if not size or not masses.nnz:
            return []
        scale = diags(1.0 / np.sqrt(stiffness.diagonal()))
        stiffness, masses = scale @ stiffness @ scale, scale @ masses @ scale
        # Solved for 1 / (2 pi f)^2, because parts of the structure can have no mass.
        if size <= 600:
            try:
                values, vectors = eigh(masses.toarray(), stiffness.toarray())
            except np.linalg.LinAlgError:
                raise RuntimeError(
                    "The loads exceed the critical (buckling) load."
                ) from None
        else:
            solver = splu(stiffness.tocsc())
            values, vectors = eigsh(
                masses.tocsc(),
                k=min(wanted + 4, size - 1),
                M=stiffness.tocsc(),
                Minv=LinearOperator((size, size), matvec=solver.solve),
                which="LA",
                v0=np.ones(size),
            )
            if SECOND_ORDER and self._is_unstable(stiffness):
                raise RuntimeError("The loads exceed the critical (buckling) load.")
        result = []
        for index in np.argsort(-values)[:wanted]:
            if values[index] <= 1e-12 * values.max():
                break
            whole = np.zeros(self.count)
            whole[self.free[chosen]] = scale @ vectors[:, index]
            modal = float(vectors[:, index] @ (masses @ vectors[:, index]))
            shares = (whole @ self.inertia) ** 2 / modal / self.total
            shape = _in_global_axes(
                self.model, whole[: len(self.model.nodes) * 6].reshape(-1, 6)
            )
            result.append((1 / np.sqrt(values[index]) / (2 * np.pi), shape, shares))
        return result

    @staticmethod
    def _is_unstable(stiffness) -> bool:
        lowest = eigsh(
            stiffness.tocsc(),
            k=1,
            sigma=-1e-3,
            which="LM",
            v0=np.ones(stiffness.shape[0]),
            return_eigenvectors=False,
        )
        return bool(lowest[0] <= 0)


def print_vibration(result_model: FEModel3D | None) -> None:
    """Print natural frequencies, modal masses, and shapes."""
    vibration = _Vibration(result_model)
    name = MODEL_DATA["analysis"].get("mass")
    flat = MODEL_DATA.get("is_flat", False)
    print("=== VIBRATION ===")
    print(
        f"Mass: {vibration.total:.6g} kg "
        f"(beams {vibration.beam_mass:.6g} kg, loads {vibration.load_mass:.6g} kg)"
    )
    if name:
        print(f"Loads as mass: downward loads of load combination {name}, without self-weight")
        if SECOND_ORDER:
            print(f"The stiffness includes the forces of {name} (second order).")
    everything = np.ones(len(vibration.free), dtype=bool)
    inside = vibration._in_plane() if flat else everything
    modes = vibration.modes(VIBRATION_MODES, inside)
    sums = np.zeros(3)
    for number, (frequency, shape, shares) in enumerate(modes, 1):
        largest = np.abs(shape[:, :3]).max()
        if largest > 1e-9 * np.abs(shape).max():
            shape = shape / largest
        sums += shares
        masses = ", ".join(
            f"{axis} {100 * share:.1f} %" for axis, share in zip("XYZ", shares)
        )
        print(
            f"Vibration {number}: f = {frequency:.5g} Hz, T = {1 / frequency:.5g} s, "
            f"modal mass {masses}, mainly {_describe_mode(vibration.model, shape)}"
        )
        _print_shapes(
            {
                beam["id"]: [
                    (position, *_moved_at(node, shape))
                    for position, node in _nodes_along(vibration.model, beam["id"])
                ]
                for beam in MODEL_DATA["beams"]
            }
        )
    print(
        "Sum of the modal masses: "
        + ", ".join(f"{axis} {100 * share:.1f} %" for axis, share in zip("XYZ", sums))
    )
    if flat:
        others = vibration.modes(1, ~inside)
        if others:
            plane = MODEL_DATA["view_plane"]
            print(
                f"Only vibrations in the {plane[0]}-{plane[1]} plane are listed. The lowest "
                f"frequency out of this plane is {others[0][0]:.5g} Hz."
            )
    print()


def _initial_shape(
    model: FEModel3D, combination: dict, modes: list[tuple] | None
) -> dict[str, np.ndarray]:
    """Return the stress-free initial displacement of every node.

    The first column belongs to the node. The other ones, multiplied by the offset of a
    beam end from the node, add the displacement of the beam end.
    """
    initial = {name: np.zeros((3, 4)) for name in model.nodes}
    for imperfection in MODEL_DATA.get("imperfections", []):
        if imperfection.get("combination", combination["id"]) != combination["id"]:
            continue
        value = imperfection["value"]
        if imperfection["type"] == "mode":
            number = imperfection["number"]
            mode_model, shapes = modes
            if len(shapes) < number:
                raise RuntimeError(
                    f"Load combination {combination['id']} has no buckling mode "
                    f"{number} for the imperfection."
                )
            shape = shapes[number - 1][1]
            if not shape[:, :3].any():
                raise RuntimeError(
                    f"Buckling mode {number} of load combination "
                    f"{combination['id']} is pure twist and cannot be used as an "
                    "imperfection."
                )
            for name in initial:
                row = shape[mode_model.nodes[name].ID]
                initial[name][:, 0] += value * row[:3]
                initial[name][:, 1:] += value * np.cross(row[3:], np.eye(3)).T
            continue
        direction = np.eye(3)[GLOBAL_DOFS.index(imperfection["direction"])]
        if imperfection["type"] == "sway":
            up = [0, 0, -1] if MODEL_DATA["view_plane"] == "xz" else [0, 1, 0]
            for name, node in model.nodes.items():
                height = np.dot(up, [node.X, node.Y, node.Z])
                initial[name] += value * np.outer(direction, [height, *up])
        else:
            for position, node in _nodes_along(model, imperfection["beam"]):
                bow = 4 * value * position * (1 - position)
                initial[node.name][:, 0] += bow * direction
    return initial


def _imperfection_loads(
    model: FEModel3D, combination_id: str, initial: dict[str, np.ndarray]
) -> dict[str, np.ndarray]:
    """Return nodal loads that act like the axial forces in the initial shape."""
    loads = {name: np.zeros(6) for name in model.nodes}
    for beam_id, member in model.members.items():
        if not member.active[combination_id]:
            continue
        for part in member.sub_members.values():
            tension = -_axial(part, beam_id, part.L() / 2, combination_id)
            arms = [_offset_of(node) for node in (part.i_node, part.j_node)]
            start, end = (
                initial[node.name] @ [1.0, *arm]
                for node, arm in zip((part.i_node, part.j_node), arms)
            )
            axis = part.T()[0, :3]
            offset = end - start
            offset = offset - axis * np.dot(axis, offset)
            force = tension * offset / part.L()
            ends = np.zeros(12)
            if _has_offset(part):
                ends = np.kron(np.eye(4), part.T()[:3, :3]).T @ part.f(combination_id)[:, 0]
            for node, arm, value, pushed in (
                (part.i_node, arms[0], force, -ends[:3]),
                (part.j_node, arms[1], -force, -ends[6:9]),
            ):
                moment = np.cross(arm, value)
                moment += np.cross(initial[node.name][:, 1:] @ arm, pushed)
                loads[node.name] += np.concatenate([value, moment])
    for spring in model.springs.values():
        axial, other = spring.divided_force(combination_id)
        nodes = spring.i_node, spring.j_node
        offset = initial[nodes[1].name][:, 0] - initial[nodes[0].name][:, 0]
        along = spring.along[:3]
        force = axial * (offset - along * np.dot(along, offset)) / max(spring.L(), 1e-9)
        for node, sign in zip(nodes, (1, -1)):
            moved = initial[node.name][:, 1:] @ (sign * spring.arm)
            moment = np.cross(moved, sign * other)
            loads[node.name] += np.concatenate([sign * force, moment])
    return loads


def _solve(loads: dict[str, dict[str, np.ndarray]]) -> FEModel3D:
    """Analyze the model, with extra nodal loads per load combination."""
    model = build_model()
    for combination_id, nodal in loads.items():
        case = f"{INNER_NODE_PREFIX}imperfection_{combination_id}"
        model.load_combos[combination_id].factors[case] = 1.0
        for name, force in nodal.items():
            for direction, value in zip(("FX", "FY", "FZ", "MX", "MY", "MZ"), force):
                if value:
                    model.add_node_load(name, direction, float(value), case=case)
    if SECOND_ORDER:
        _analyze(model, second_order=True)
        _check_buckling(model)
    else:
        _analyze(model, check_statics=True)
    return model


def _solve_with_imperfections(perfect: FEModel3D) -> FEModel3D:
    """Repeat the analysis until loads and axial forces fit together."""
    combinations = MODEL_DATA["load_combinations"]
    wanted = max(
        (i["number"] for i in MODEL_DATA["imperfections"] if i["type"] == "mode"),
        default=0,
    )
    initial = {
        combination["id"]: _initial_shape(
            perfect,
            combination,
            solve_buckling(perfect, combination, wanted) if wanted else None,
        )
        for combination in combinations
    }
    model, previous = perfect, None
    for _ in range(MAX_IMPERFECTION_STEPS):
        loads = {
            combination["id"]: _imperfection_loads(
                model, combination["id"], initial[combination["id"]]
            )
            for combination in combinations
        }
        vector = np.array([f for nodal in loads.values() for f in nodal.values()])
        if previous is not None and np.abs(vector - previous).max() <= (
            1e-6 * np.abs(vector).max()
        ):
            return model
        previous = vector
        with redirect_stdout(StringIO()):
            model = _solve(loads)
    raise RuntimeError(
        "The analysis with imperfections did not converge; the loads are "
        "probably close to the critical load."
    )


def _result_scales(model: FEModel3D) -> dict[str, float]:
    force_values = []
    moment_values = []
    length_values = []
    for combination in MODEL_DATA["load_combinations"]:
        combination_id = combination["id"]
        for node in model.nodes.values():
            force_values.extend(
                getattr(node, field)[combination_id]
                for field in ("RxnFX", "RxnFY", "RxnFZ")
            )
            moment_values.extend(
                getattr(node, field)[combination_id]
                for field in ("RxnMX", "RxnMY", "RxnMZ")
            )
            length_values.extend(
                getattr(node, field)[combination_id] for field in ("DX", "DY", "DZ")
            )

        for beam_data in MODEL_DATA["beams"]:
            pynite_beam = model.members[beam_data["id"]]
            for name in ("N", "Vy", "Vz", "T", "My", "Mz"):
                (force_values if name[0] in "NV" else moment_values).extend(
                    _internal_extremes(
                        pynite_beam, beam_data["id"], name, combination_id
                    )
                )
            for direction in ("dx", "dy", "dz"):
                length_values.extend(
                    _deflection_extremes(
                        pynite_beam, beam_data["id"], direction, combination_id
                    )
                )

    return {
        "force": max((abs(value) for value in force_values), default=0.0),
        "moment": max((abs(value) for value in moment_values), default=0.0),
        "length": max((abs(value) for value in length_values), default=0.0),
    }


def _below_precision(value: float, scale: float) -> bool:
    precision = MODEL_DATA["precision"]
    threshold = max(
        precision["absolute"], precision["relative"] * scale
    )
    return abs(value) < threshold


def _format_result(value: float, scale: float, divisor: float = 1000.0) -> str:
    value = 0.0 if _below_precision(value, scale) else value
    displayed = value / divisor
    if abs(displayed) < 0.0005:
        displayed = 0.0
    return f"{displayed:.3f}"


def _normalize_statics_output(
    output: str, scales: dict[str, float]
) -> str:
    lines = output.splitlines(keepends=True)
    headers = None
    for index, line in enumerate(lines):
        if "Sum FX" in line and "|" in line:
            headers = [cell.strip() for cell in line.split("|")[1:-1]]
            continue
        if headers is None or not line.startswith("|"):
            continue

        ending = "\\n" if line.endswith("\\n") else ""
        cells = line.rstrip("\\r\\n").split("|")
        if len(cells) != len(headers) + 2:
            continue
        for cell_index, header in enumerate(headers, 1):
            if cell_index == 1:
                continue
            cell = cells[cell_index]
            try:
                value = float(cell.strip())
            except ValueError:
                continue
            result_type = (
                "moment"
                if header.startswith(("Sum M", "Sum RM"))
                else "force"
            )
            if _below_precision(value, scales[result_type]):
                cells[cell_index] = f"{'0':^{len(cell)}}"
        lines[index] = "|".join(cells) + ending
    return "".join(lines)


def _sample_positions(model: FEModel3D, beam: dict) -> list[float]:
    """Return 11 equal steps plus both sides of every place where forces jump."""
    jumps = {
        load["position"] / beam["length"]
        for load in MODEL_DATA["loads"]
        if load["type"] == "beam_point" and load["beam"] == beam["id"]
    }
    jumps |= {
        position
        for position, node in _nodes_along(model, beam["id"])
        if not node.name.startswith(INNER_NODE_PREFIX)
    }
    jumps = {jump for jump in jumps if 1e-6 < jump < 1 - 1e-6}
    positions = [
        index / 10
        for index in range(11)
        if all(abs(index / 10 - jump) > 1e-6 for jump in jumps)
    ]
    return sorted(
        [*positions, *(jump + side for jump in jumps for side in (-1e-7, 1e-7))]
    )


def print_results(model: FEModel3D, scales: dict[str, float]) -> None:
    auto_materials = {
        material["id"]
        for material in MODEL_DATA["materials"]
        if material.get("auto_generated", False)
    }
    auto_sections = {
        section["id"]
        for section in MODEL_DATA["sections"]
        if section.get("auto_generated", False)
    }
    for combination in MODEL_DATA["load_combinations"]:
        combination_id = combination["id"]
        print(f"=== RESULTS: {combination_id} ===")
        print("--- Support reactions ---")
        for support in MODEL_DATA["supports"]:
            node_id = support["node"]
            node = model.nodes[node_id]
            print(
                f"{node_id}: FX={_format_result(node.RxnFX[combination_id], scales['force'])} kN, "
                f"FZ={_format_result(node.RxnFZ[combination_id], scales['force'])} kN, "
                f"FY={_format_result(node.RxnFY[combination_id], scales['force'])} kN, "
                f"MX={_format_result(node.RxnMX[combination_id], scales['moment'])} kN·m, "
                f"MY={_format_result(node.RxnMY[combination_id], scales['moment'])} kN·m, "
                f"MZ={_format_result(node.RxnMZ[combination_id], scales['moment'])} kN·m"
            )

        for support in MODEL_DATA["supports"]:
            node = model.nodes[support["node"]]
            if node.support_axes is None:
                continue
            values = []
            for names, kind, unit in zip(
                NODE_RESULTS[2:], ("force", "moment"), ("kN", "kN·m")
            ):
                reaction = [getattr(node, name)[combination_id] for name in names]
                values += [
                    f"{name[3:].lower()}={_format_result(value, scales[kind])} {unit}"
                    for name, value in zip(names, node.support_axes @ reaction)
                ]
            print(f"{support['node']} along its inclined axes: " + ", ".join(values))

        if model.springs:
            print("--- Spring results ---")
            print("Forces on the first node by the second one, along the global axes")
        for spring in model.springs.values():
            texts = [
                f"{name}={_format_result(value, scales[kind])} {unit}"
                for name, value, kind, unit in zip(
                    ("FX", "FY", "FZ", "MX", "MY", "MZ"),
                    spring.forces(combination_id),
                    ("force",) * 3 + ("moment",) * 3,
                    ("kN",) * 3 + ("kN·m",) * 3,
                )
            ]
            ends = f"{spring.i_node.name} to {spring.j_node.name}"
            print(f"{spring.name} ({ends}): " + ", ".join(texts))

        print("--- Beam results ---")
        print(
            "Sign convention: positive on the face towards the beam end, along the "
            f"local axes; N is positive in {'compression' if COMPRESSION_IS_POSITIVE else 'tension'}"
        )
        for beam_data in MODEL_DATA["beams"]:
            beam_id = beam_data["id"]
            pynite_beam = model.members[beam_id]
            print(f"{beam_id}:")
            axes = pynite_beam.T()[:3, :3]
            print(
                "  Local axes: "
                + ", ".join(
                    f"{name}=" + " ".join(f"{value + 0.0:.6g}" for value in row.round(9))
                    for name, row in zip("xyz", axes)
                )
            )
            length = pynite_beam.L()
            positions = _sample_positions(model, beam_data)
            print("  Positions: " + ", ".join(f"{position:.6g}" for position in positions))
            for name in ("N", "Vy", "Vz", "T", "My", "Mz"):
                scale = scales["force" if name[0] in "NV" else "moment"]
                unit = "kN" if name[0] in "NV" else "kNm"
                values = [
                    _internal_force(
                        pynite_beam, beam_id, name, length * position, combination_id
                    )
                    for position in positions
                ]
                extremes = _internal_extremes(
                    pynite_beam, beam_id, name, combination_id
                )
                print(
                    f"  {name} diagram: "
                    + ", ".join(_format_result(value, scale) for value in values)
                    + f" {unit}"
                )
                print(
                    f"  {name} max/min: "
                    + " / ".join(_format_result(value, scale) for value in extremes)
                    + f" {unit}"
                )
            if (
                beam_data["material"] in auto_materials
                or beam_data["section"] in auto_sections
            ):
                print(
                    "  Deflections and rotations omitted because fallback "
                    "material or section properties were assumed."
                )
            else:
                texts = [
                    [
                        _format_result(value, scales["length"], 0.001)
                        for value in _deflection_extremes(
                            pynite_beam, beam_id, name, combination_id
                        )
                    ]
                    for name in ("dz", "dy")
                ]
                print(f"  dz max: {texts[0][0]} mm")
                print(f"  dy max/min: {texts[1][0]} / {texts[1][1]} mm")
                shape = []
                for position in (index / 20 for index in range(21)):
                    local = [
                        _deflection(
                            pynite_beam, beam_id, name, length * position, combination_id
                        )
                        for name in ("dx", "dy", "dz")
                    ]
                    moved = [
                        0.0 if _below_precision(value, scales["length"]) else 1000 * value
                        for value in (float(value) for value in axes.T @ local)
                    ]
                    shape.append(
                        " ".join(f"{value + 0.0:.6g}" for value in (position, *moved))
                    )
                print("  Deflection line: " + "; ".join(shape))
            for direction, stiffness in beam_data.get("bedding", {}).items():
                kind = "R" if direction[0] == "R" else "D"
                axis = np.eye(3)["xyz".index(direction[1].lower())]
                if direction[1].islower():
                    axis = axes.T @ axis
                pressures = []
                for _, node in _nodes_along(model, beam_id):
                    moved, turned = (
                        np.array(
                            [getattr(node, f"{name}{x}")[combination_id] for x in "XYZ"]
                        )
                        for name in "DR"
                    )
                    moved = moved + _lever(_offset_of(node)) @ turned
                    motion = turned if kind == "R" else moved
                    pressures.append(stiffness * float(axis @ motion))
                print(
                    f"  Bedding {'moment' if kind == 'R' else 'pressure'} {direction} "
                    f"max/min: {max(pressures) / 1000:.3f} / {min(pressures) / 1000:.3f} "
                    f"{'kNm/m' if kind == 'R' else 'kN/m'}"
                )
        print()


def main() -> None:
    with OUTPUT_LOG.open("w", encoding="utf-8") as log_file:
        analysis_output = StringIO()
        analysis_succeeded = False
        try:
            _reject_mechanisms(log_file)
            with redirect_stdout(analysis_output):
                # A model can have envelopes or construction stages only.
                model = _solve({}) if MODEL_DATA["load_combinations"] else None
            if MODEL_DATA.get("imperfections"):
                analysis_output = StringIO()
                with redirect_stdout(analysis_output):
                    model = _solve_with_imperfections(model)
                    print("Initial imperfections included as equivalent loads")
                    print("Displacements are measured from the imperfect shape")
            if SECOND_ORDER:
                analysis_output.write("Second-order theory\\n")
            analysis_succeeded = True
        except Exception as error:
            log_file.write(f"CALCULATION FAILED: {error}\\n")
            raise
        finally:
            if not analysis_succeeded:
                log_file.write(analysis_output.getvalue())

        if model is not None:
            scales = _result_scales(model)
            log_file.write(_normalize_statics_output(analysis_output.getvalue(), scales))
        if REFINEMENT > 1:
            log_file.write(
                f"NOTE: The beams have {REFINEMENT} times as many elements as usual.\\n"
            )
        for text in MODEL_WARNINGS:
            log_file.write(f"WARNING: {text}\\n")
        if model is not None:
            with redirect_stdout(log_file):
                print_results(model, scales)
        if MODEL_DATA.get("envelopes"):
            envelope_output = StringIO()
            try:
                with redirect_stdout(envelope_output):
                    print_envelopes()
            except Exception as error:
                log_file.write(f"CALCULATION FAILED: Envelope: {error}\\n")
                raise
            log_file.write(envelope_output.getvalue())
        if MODEL_DATA.get("stage_models"):
            stage_output = StringIO()
            try:
                with redirect_stdout(stage_output):
                    print_stages()
            except Exception as error:
                log_file.write(f"CALCULATION FAILED: {error}\\n")
                raise
            log_file.write(stage_output.getvalue())
        if BUCKLING_MODES:
            buckling_output = StringIO()
            try:
                with redirect_stdout(buckling_output):
                    print_buckling(model)
            except Exception as error:
                log_file.write(f"CALCULATION FAILED: Buckling analysis: {error}\\n")
                raise
            log_file.write(buckling_output.getvalue())
        if VIBRATION_MODES:
            vibration_output = StringIO()
            try:
                with redirect_stdout(vibration_output):
                    print_vibration(model)
            except Exception as error:
                log_file.write(f"CALCULATION FAILED: Natural frequencies: {error}\\n")
                raise
            log_file.write(vibration_output.getvalue())
        if PLASTIC:
            plastic_output = StringIO()
            try:
                with redirect_stdout(plastic_output):
                    print_plastic_analysis()
            except Exception as error:
                log_file.write(f"CALCULATION FAILED: Plastic analysis: {error}\\n")
                raise
            log_file.write(plastic_output.getvalue())
        influence_output = StringIO()
        try:
            with redirect_stdout(influence_output):
                print_influence_lines()
        except Exception as error:
            log_file.write(f"CALCULATION FAILED: Influence lines: {error}\\n")
            raise
        log_file.write(influence_output.getvalue())


if __name__ == "__main__":
    main()
''')


ANALYTIC_TEMPLATE = Template(
    """# AI created the file
# Author: MyFEM
# Created: $created_date

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# $created_time: MyFEM: Generated from a MyFEM JSON model

\"\"\"Analytical solution of a MyFEM model. It needs the MyFEM package.\"\"\"

from pathlib import Path

from myfem.analytic import run_json

MODEL_DATA = $model_data
MODEL_WARNINGS = $model_warnings
OUTPUT_LOG = $output_log

if __name__ == "__main__":
    run_json(MODEL_DATA, MODEL_WARNINGS, OUTPUT_LOG)
"""
)


class CalculationError(RuntimeError):
    """The solver could not produce a valid result for the model."""


def _normalize_model_data(data: dict[str, object]) -> dict[str, object]:
    model_version = data.get("format_version")
    if not is_compatible_format_version(model_version):
        raise ValueError(
            f"Unsupported model format version {model_version!r}; "
            "expected the compatible 0.3 version family"
        )
    if "members" in data:
        raise ValueError("Model format 0.3 uses 'beams', not 'members'")
    if data.get("dimension") != 3:
        raise ValueError("Model format 0.3 requires dimension 3")
    if data.get("view_plane") not in ("xz", "xy"):
        raise ValueError("Model format 0.3 requires view_plane 'xz' or 'xy'")
    if not isinstance(data.get("beams"), list):
        raise TypeError("Model beams must be a list")
    loads = data.get("loads", [])
    if not isinstance(loads, list):
        raise TypeError("Model loads must be a list")
    nodes = data.get("nodes", [])
    if not isinstance(nodes, list):
        raise TypeError("Model nodes must be a list")
    node_ids = {node.get("id") for node in nodes if isinstance(node, dict)}
    beams = data["beams"]
    beams_by_id = {beam.get("id"): beam for beam in beams if isinstance(beam, dict)}

    def finite_number(value: object) -> bool:
        return (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value)
        )

    for node in nodes:
        if isinstance(node, dict) and not isinstance(node.get("hinge", False), bool):
            raise TypeError(f"Node {node.get('id')!r} hinge must be true or false")
    for beam in beams_by_id.values():
        validate_beam_options(beam)
    supports = data.get("supports", [])
    if not isinstance(supports, list):
        raise TypeError("Model supports must be a list")
    for support in supports:
        if not isinstance(support, dict):
            raise TypeError("Each model support must be an object")
        validate_support_options(support)
    analysis_order(data)
    buckling_mode_count(data)

    for load in loads:
        if not isinstance(load, dict):
            raise TypeError("Each model load must be an object")
        validate_load_height(load)
        if "member" in load or load.get("type") == "member_distributed":
            raise ValueError("Model format 0.3 loads must reference beams")
        load_type = load.get("type")
        direction = load.get("direction")
        if load_type == "node":
            if (
                load.get("node") not in node_ids
                or direction not in ("FX", "FY", "FZ", "MX", "MY", "MZ")
                or not finite_number(load.get("value"))
                or not isinstance(load.get("case"), str)
            ):
                raise TypeError(
                    "Each nodal load must specify a valid node, direction, value, "
                    "and case"
                )
        elif load_type == "beam_point":
            beam = beams_by_id.get(load.get("beam"))
            position = load.get("position")
            if (
                beam is None
                or direction not in ("FX", "FY", "FZ", "MX", "MY", "MZ")
                or not finite_number(load.get("value"))
                or not finite_number(position)
                or not finite_number(beam.get("length"))
                or position < 0
                or position > beam["length"]
                or not isinstance(load.get("case"), str)
            ):
                raise TypeError(
                    "Each point load must specify a valid beam, direction, value, "
                    "position, and case"
                )
        elif load_type == "beam_distributed":
            if (
                load.get("beam") not in beams_by_id
                or not isinstance(load.get("case"), str)
                or any(
                    not finite_number(load.get(key))
                    for key in (
                        "value_start",
                        "value_end",
                        "position_start",
                        "position_end",
                    )
                )
            ):
                raise TypeError(
                    "Each distributed load must specify a valid beam, values, "
                    "positions, and case"
                )
            validate_distributed_load(load)
        elif load_type == "self_weight":
            validate_self_weight(load, beams, data.get("sections", []))
        elif load_type in IMPOSED_LOADS:
            pass  # validate_strain_loads checks these with their materials.
        else:
            raise ValueError(f"Unsupported load type: {load_type!r}")

    for section in data.get("sections", []):
        validate_profile(section)
        validate_warping_constant(section)
        validate_shear_areas(section)
        validate_section_shape(section)
        validate_strength(
            section, "Section", ("W_pl_y", "W_pl_z", "A_web", *ELASTIC_MODULI)
        )
    for material in data.get("materials", []):
        validate_thermal_expansion(material)
        validate_strength(material, "Material", ("f_y",))
        validate_timber(material)
    validate_imperfections(data)
    validate_beddings(data)
    validate_varying_sections(data)
    validate_strain_loads(data)
    validate_influence_lines(data)
    validate_envelopes(data)
    validate_stages(data)
    validate_conventions(data)
    validate_connections(data)
    validate_design(data)
    plastic_analysis(data)

    normalized = dict(data)
    if vibration_mode_count(data):
        normalized["is_flat"] = is_planar(data, str(data["view_plane"]))
    defaults = {
        "materials": {"auto_generated": False},
        "sections": {"auto_generated": False},
        "beams": {
            "material_was_default": False,
            "section_was_default": False,
        },
        "load_combinations": {"generated_default": False},
    }
    for collection, metadata in defaults.items():
        records = data.get(collection, [])
        if not isinstance(records, list):
            raise TypeError(f"Model {collection} must be a list")
        upgraded_records: list[dict[str, object]] = []
        for record in records:
            if not isinstance(record, dict):
                raise TypeError(f"Each model {collection} item must be an object")
            upgraded_records.append(
                {
                    **record,
                    **{key: record.get(key, value) for key, value in metadata.items()},
                }
            )
        normalized[collection] = upgraded_records
    return normalized


def _ensure_precision(data: dict[str, object]) -> dict[str, object]:
    if "precision" not in data:
        precision: dict[str, object] = {
            "absolute": 0.0,
            "relative": 1e-12,
            "defaulted": True,
        }
    else:
        precision_data = data["precision"]
        if not isinstance(precision_data, dict):
            raise TypeError("Model precision must be an object")
        precision = dict(precision_data)

    for key, default in (("absolute", 0.0), ("relative", 1e-12)):
        value = precision.get(key, default)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError(f"Model precision {key!r} must be a number")
        if not math.isfinite(value) or value < 0:
            raise ValueError(f"Model precision {key!r} must be finite and non-negative")
        precision[key] = float(value)

    defaulted = precision.get("defaulted", True)
    if not isinstance(defaulted, bool):
        raise TypeError("Model precision 'defaulted' must be a boolean")
    precision["defaulted"] = defaulted

    upgraded = dict(data)
    upgraded["precision"] = precision
    return upgraded


def _ensure_default_combination(data: dict[str, object]) -> dict[str, object]:
    combinations = data.get("load_combinations", [])
    if not isinstance(combinations, list):
        raise TypeError("Model load_combinations must be a list")
    if combinations or data.get("envelopes") or data.get("stages"):
        return data

    loads = data.get("loads", [])
    if not isinstance(loads, list):
        raise TypeError("Model loads must be a list")
    load_cases: set[str] = set()
    for load in loads:
        if not isinstance(load, dict) or not isinstance(load.get("case"), str):
            raise TypeError("Each model load must specify a string load case")
        load_cases.add(load["case"])
    other_cases = sorted(load_cases - {"default"})
    if other_cases:
        raise ValueError(
            "No load combination is defined. The default SLS combination can "
            "only be generated for load case 'default'; found: "
            f"{', '.join(other_cases)}"
        )

    upgraded = dict(data)
    upgraded["load_combinations"] = [
        {
            "id": "SLS",
            "cases": {"default": 1.0},
            "generated_default": True,
        }
    ]
    return upgraded


def _strip_combination_metadata(
    data: dict[str, object],
) -> tuple[dict[str, object], str]:
    combinations = data.get("load_combinations")
    if not isinstance(combinations, list):
        raise TypeError("Model load_combinations must be a list")
    python_combinations: list[dict[str, object]] = []
    generated_default = False
    for combination in combinations:
        if not isinstance(combination, dict):
            raise TypeError("Each load combination must be an object")
        generated_default |= combination.get("generated_default") is True
        python_combinations.append(
            {
                key: value
                for key, value in combination.items()
                if key != "generated_default"
            }
        )

    python_data = dict(data)
    python_data["load_combinations"] = python_combinations
    comment = (
        "# MyFEM generated the default SLS combination (default=1).\n"
        if generated_default
        else ""
    )
    return python_data, comment


def _output_log_expression(python_path: Path, log_path: Path) -> str:
    """Return the Python expression for the result path in a generated script.

    A result file next to the script is referenced relative to the script's own
    location, so the script and its result can be moved together to another
    folder or operating system. Other locations keep their absolute path.
    """
    python_directory = python_path.resolve().parent
    log_absolute = log_path.resolve()
    if log_absolute.parent == python_directory:
        return f"Path(__file__).resolve().parent / {log_absolute.name!r}"
    return f"Path({str(log_absolute)!r})"


def generate_python_script(
    model_path: Path,
    python_path: Path,
    log_path: Path,
    solver: str = "pynite",
    refinement: int = 1,
) -> None:
    """Write a standalone PyNite Python script for a MyFEM JSON model.

    ``solver`` is used if the model does not name one. ``refinement`` multiplies the
    number of elements of PyNite; the analytical solver has none.
    """
    if refinement not in REFINEMENTS:
        raise ValueError(f"The refinement must be one of {REFINEMENTS}")
    data = json.loads(model_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise TypeError("The model JSON must contain a top-level object")
    if solver != "pynite" and "solver" not in data.get("analysis", {}):
        data["analysis"] = {"order": 1, **data.get("analysis", {}), "solver": solver}
    data = _normalize_model_data(data)
    data = _ensure_precision(data)
    data = _ensure_default_combination(data)
    data, combination_comment = _strip_combination_metadata(data)
    warnings = section_warnings(data) + hinge_warnings(data) + envelope_warnings(data)
    warnings += stage_warnings(data)
    warnings += touching_node_warnings(data)
    data = with_stage_models(data)
    data = with_held_plane(with_node_hinges(with_true_lengths(data)))
    data = with_section_tables(data)
    data = with_train_positions(data)

    now = datetime.now().astimezone()
    model_data = json.dumps(data, allow_nan=False, separators=(",", ":"))
    if analysis_solver(data) == "analytic":
        source = ANALYTIC_TEMPLATE.substitute(
            created_date=now.strftime("%Y-%m-%d"),
            created_time=now.strftime("%Y-%m-%d %H:%M %Z"),
            output_log=_output_log_expression(python_path, log_path),
            model_data=repr(model_data),
            model_warnings=repr(warnings),
        )
        python_path.write_text(source, encoding="utf-8")
        return
    source = PYTHON_TEMPLATE.substitute(
        created_date=now.strftime("%Y-%m-%d"),
        created_time=now.strftime("%Y-%m-%d %H:%M %Z"),
        output_log=_output_log_expression(python_path, log_path),
        model_data=repr(model_data),
        model_warnings=repr(warnings),
        combination_comment=combination_comment,
        refinement=refinement,
    )
    python_path.write_text(source, encoding="utf-8")


def generate_and_run(
    model_path: Path,
    python_path: Path,
    log_path: Path,
    solver: str = "pynite",
    refinement: int = 1,
) -> None:
    """Generate a standalone PyNite script and run it to write the result log.

    ``solver`` and ``refinement`` are those of ``generate_python_script``.
    """
    generate_python_script(model_path, python_path, log_path, solver, refinement)
    result = subprocess.run([sys.executable, str(python_path)], check=False)
    if result.returncode != 0:
        prefix = "CALCULATION FAILED: "
        if log_path.is_file():
            for line in log_path.read_text(encoding="utf-8").splitlines():
                if line.startswith(prefix):
                    # A node that lies loosely on a beam is often the reason.
                    data = json.loads(model_path.read_text(encoding="utf-8"))
                    loose = touching_node_warnings(data)[:3]
                    message = "\n".join([line.removeprefix(prefix), *loose])
                    raise CalculationError(message)
        result.check_returncode()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path, help="MyFEM JSON model")
    parser.add_argument(
        "--python",
        type=Path,
        help="Generated Python path (defaults to the model path with a .py suffix)",
    )
    parser.add_argument(
        "--log",
        type=Path,
        help="Result path (defaults to the model path with a .out suffix)",
    )
    args = parser.parse_args()
    python_path = args.python or args.model.with_suffix(".py")
    log_path = args.log or args.model.with_suffix(".out")
    try:
        generate_and_run(args.model, python_path, log_path)
    except (
        OSError,
        TypeError,
        ValueError,
        CalculationError,
        subprocess.CalledProcessError,
    ) as error:
        parser.error(str(error))

    print(f"Generated PyNite script: {python_path}")
    print(f"Saved solver results: {log_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
