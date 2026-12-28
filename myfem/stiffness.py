# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 00:38 CET: Claude Opus 5.6: Returns beam stiffness matrices for teaching
# 2026-12-22 01:17 CET: Claude Opus 5.6: Includes shear deformation
# 2026-12-25 05:25 CET: Claude Opus 5.6: Handles beams with a varying cross section
# 2026-12-25 21:51 CET: Claude Opus 5.6: Adds springs between nodes and at beam ends, and offset beam ends
# 2026-12-28 23:47 CET: Claude Opus 5.6: Refuses rigid beams

"""Elastic 12x12 stiffness matrix of one beam, as used by the solver."""

from typing import TYPE_CHECKING, Literal

from myfem.connections import unsupported_connections
from myfem.structural_options import GLOBAL_DOFS, LOCAL_DOFS, RELEASE_KEYS

if TYPE_CHECKING:
    import numpy as np


def stiffness_labels(axes: Literal["local", "global"]) -> list[str]:
    """Return the 12 displacements to which the rows and columns belong."""
    dofs = LOCAL_DOFS if axes == "local" else GLOBAL_DOFS
    return [f"{dof} {end}" for end in ("start", "end") for dof in dofs]


def beam_stiffness(
    model: dict[str, object], beam_id: str, axes: Literal["local", "global"]
) -> np.ndarray:
    """Return the first-order stiffness matrix of a beam in SI units.

    End releases are condensed. Bedding, support springs, and the geometric
    stiffness of a second-order analysis are not part of this matrix.
    """
    # PyNite takes a moment to load and is only needed when a matrix is shown.
    from Pynite import FEModel3D

    def find(collection: str, identifier: object) -> dict[str, object]:
        for record in model[collection]:
            if record["id"] == identifier:
                return record
        raise ValueError(f"Unknown {collection.removesuffix('s')} {identifier!r}")

    beam = find("beams", beam_id)
    if "section_end" in beam:
        raise ValueError("Not available for beams with a varying cross section")
    if beam.get("rigid"):
        raise ValueError("Not available for rigid beams")
    if unsupported_connections({"beams": [beam]}):
        raise ValueError(
            "Not available for beams with springs or offsets at their ends"
        )
    material = find("materials", beam["material"])
    section = find("sections", beam["section"])
    solver = FEModel3D()
    for key in ("node_start", "node_end"):
        node = find("nodes", beam[key])
        solver.add_node(node["id"], node["x"], node["y"], node["z"])
    solver.add_material("m", *(material[key] for key in ("E", "G", "nu", "rho")))
    solver.add_section("s", *(section[key] for key in ("A", "I_yy", "I_zz", "I_T")))
    solver.add_member(beam_id, beam["node_start"], beam["node_end"], "m", "s")
    releases = {
        f"{dof}{end}": True
        for end, key in zip("ij", RELEASE_KEYS, strict=True)
        for dof in beam.get(key, [])
    }
    if releases:
        solver.def_releases(beam_id, **releases)
    member = solver.members[beam_id]

    rigid = member._ke_unc()
    ends = {
        8: 12 * material["E"] * section["I_yy"] / section.get("A_Vz", float("inf")),
        7: 12 * material["E"] * section["I_zz"] / section.get("A_Vy", float("inf")),
    }

    def with_shear() -> np.ndarray:
        """Put the shear flexibility L / (G * A_V) in series with the bending."""
        matrix = rigid.copy()
        for end, value in ends.items():
            ratio = value / (material["G"] * member.L() ** 2)
            column = rigid[:, [end]]
            matrix -= ratio / (1 + ratio) * (column @ column.T) / column[end]
        return matrix

    member._ke_unc = with_shear
    return member.ke() if axes == "local" else member.Ke()
