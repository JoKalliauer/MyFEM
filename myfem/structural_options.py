# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-21

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-21 23:27 CET: Claude Opus 5.6: Validates optional releases, springs,
#   prescribed displacements, axial behavior, self-weight, and analysis order
# 2026-12-21 23:59 CET: Claude Opus 5.6: Validates the number of buckling modes

"""Shared validation of optional structural model fields.

The command compiler and the solver export both use these checks, so a JSON
model edited by hand is held to the same rules as an ``.mfs`` script.
"""

import math

GLOBAL_DOFS = ("DX", "DY", "DZ", "RX", "RY", "RZ")
LOCAL_DOFS = ("Dx", "Dy", "Dz", "Rx", "Ry", "Rz")
AXIAL_FLAGS = ("tension_only", "compression_only")
MAX_BUCKLING_MODES = 20
RELEASE_KEYS = ("releases_start", "releases_end")


def _is_finite_number(value: object) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def validate_beam_options(beam: dict[str, object]) -> None:
    """Check the optional end releases and axial behavior of one beam."""
    kind = f"Beam {beam.get('id')!r}"
    releases: dict[str, list[object]] = {}
    for key in RELEASE_KEYS:
        value = beam.get(key, [])
        if not isinstance(value, list) or any(dof not in LOCAL_DOFS for dof in value):
            raise ValueError(
                f"{kind} {key} must list local directions from {', '.join(LOCAL_DOFS)}"
            )
        if len(set(value)) != len(value):
            raise ValueError(f"{kind} {key} lists a direction more than once")
        releases[key] = value
    for dof in ("Dx", "Rx"):
        if all(dof in value for value in releases.values()):
            motion = "slide along" if dof == "Dx" else "spin about"
            raise ValueError(
                f"{kind} is unstable: releasing {dof} at both ends lets it "
                f"{motion} its own axis"
            )

    for flag in AXIAL_FLAGS:
        if not isinstance(beam.get(flag, False), bool):
            raise TypeError(f"{kind} {flag} must be true or false")
    if all(beam.get(flag, False) for flag in AXIAL_FLAGS):
        raise ValueError(f"{kind} cannot be both tension_only and compression_only")


def validate_support_options(support: dict[str, object]) -> None:
    """Check the optional springs and prescribed displacements of one support."""
    kind = f"Support at node {support.get('node')!r}"
    for key in ("springs", "displacements"):
        values = support.get(key, {})
        if not isinstance(values, dict):
            raise TypeError(f"{kind} {key} must be an object")
        for dof, value in values.items():
            if dof not in GLOBAL_DOFS:
                raise ValueError(f"{kind} {key} has an unknown direction {dof!r}")
            if not _is_finite_number(value):
                raise TypeError(f"{kind} {key} value for {dof} must be a finite number")
            if key == "springs":
                if value <= 0:
                    raise ValueError(f"{kind} spring stiffness {dof} must be positive")
                if support.get(dof) is not False:
                    raise ValueError(
                        f"{kind} has a spring in {dof}, so {dof} must be false; "
                        "a rigid restraint would bypass the spring"
                    )
            elif support.get(dof) is not True:
                raise ValueError(
                    f"{kind} prescribes a displacement in {dof}, so {dof} must be true"
                )


def validate_self_weight(
    load: dict[str, object],
    beams: list[dict[str, object]],
    sections: list[dict[str, object]],
) -> None:
    """Check a self-weight load and that every beam has a real cross section."""
    if load.get("direction") not in ("FX", "FY", "FZ"):
        raise ValueError("Self-weight direction must be FX, FY, or FZ")
    if not _is_finite_number(load.get("factor")):
        raise TypeError("Self-weight factor must be a finite number")
    if not isinstance(load.get("case"), str):
        raise TypeError("Self-weight must specify a string load case")
    _require_explicit_sections(beams, sections, "Self-weight")


def analysis_order(
    data: dict[str, object],
) -> int:
    """Return the validated analysis order (1 linear, 2 P-Delta) of a model."""
    analysis = _analysis_options(data)
    order = analysis["order"]
    if isinstance(order, bool) or order not in (1, 2):
        raise ValueError("Analysis order must be 1 (first order) or 2 (second order)")
    if order == 2:
        _require_explicit_sections(
            data.get("beams", []), data.get("sections", []), "Second-order analysis"
        )
    return int(order)


def buckling_mode_count(data: dict[str, object]) -> int:
    """Return the validated number of requested buckling modes (0 for none)."""
    count = _analysis_options(data).get("buckling_modes", 0)
    if (
        isinstance(count, bool)
        or not isinstance(count, int)
        or not 0 <= count <= MAX_BUCKLING_MODES
    ):
        raise ValueError(
            f"The number of buckling modes must be 0 to {MAX_BUCKLING_MODES}"
        )
    if count:
        _require_explicit_sections(
            data.get("beams", []), data.get("sections", []), "Buckling analysis"
        )
    return count


def _analysis_options(data: dict[str, object]) -> dict[str, object]:
    analysis = data.get("analysis", {"order": 1})
    if (
        not isinstance(analysis, dict)
        or "order" not in analysis
        or not set(analysis) <= {"order", "buckling_modes"}
    ):
        raise TypeError(
            "Model analysis must be an object with the field 'order' and "
            "optionally 'buckling_modes'"
        )
    return analysis


def _require_explicit_sections(
    beams: list[dict[str, object]], sections: list[dict[str, object]], purpose: str
) -> None:
    """Reject the assumed fallback section, whose area is a rigid placeholder."""
    assumed = {
        section.get("id")
        for section in sections
        if section.get("auto_generated", False) is True
    }
    affected = [str(beam.get("id")) for beam in beams if beam.get("section") in assumed]
    if affected:
        raise ValueError(
            f"{purpose} needs a defined cross section, but beam(s) "
            f"{', '.join(affected)} use the assumed default section"
        )
