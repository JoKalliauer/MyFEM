# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-21

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-21 23:27 CET: Claude Opus 5.6: Validates releases, springs, axial behavior, self-weight,
#   and analysis order
# 2026-12-22 01:49 CET: Claude Opus 5.6: Validates buckling, imperfections, strains, bedding,
#   plastic hinges, and the sign convention
# 2026-12-23 22:24 CET: Claude Opus 5.6: Validates section shapes, and local and projected
#   distributed loads
# 2026-12-25 03:17 CET: Claude Opus 5.6: Contains is_planar, which script.py had before
# 2026-12-25 08:16 CET: Claude Opus 5.6: Adds bedding along and about local axes, and the analytical
#   solver
# 2026-12-25 22:00 CET: Claude Opus 5.6: Adds springs between nodes, offset beam ends, stress
#   checks, and natural frequencies
# 2026-12-26 20:03 CET: Claude Opus 5.6: Adds model IQ100, third-order theory, jumps, and kinks
# 2026-12-26 23:43 CET: Claude Opus 5.6: Names second- and third-order theory instead of P-Delta
# 2026-12-28 23:46 CET: Claude Opus 5.6: Adds rigid beams (EA, GA, EI, GI_T)
# 2026-12-29 01:10 CET: Claude Opus 5.6: Checks beams that are switched off

"""Shared validation of optional structural model fields.

The command compiler and the solver export both use these checks, so a JSON
model edited by hand is held to the same rules as an ``.mfs`` script.
"""

import math

from myfem.connections import ENDS, beam_ends, has_offset
from myfem.inactive import validate_active
from myfem.section_shapes import shape_properties

GLOBAL_DOFS = ("DX", "DY", "DZ", "RX", "RY", "RZ")
LOCAL_DOFS = ("Dx", "Dy", "Dz", "Rx", "Ry", "Rz")
# Bedding along global axes, and along and about local axes
BEDDING_DOFS = (*GLOBAL_DOFS[:3], *LOCAL_DOFS)
AXIAL_FLAGS = ("tension_only", "compression_only")
# Stiffnesses that can be infinite, with the local directions of the strains that they
# prevent: along x, y, z, and about x, y, z
RIGID_PARTS = {"EA": (0,), "GA": (1, 2), "EI": (4, 5), "GI_T": (3,)}
MAX_BUCKLING_MODES = 20
MAX_VIBRATION_MODES = 50
STRAIN_LOADS = {
    "beam_temperature": ("uniform", "gradient_y", "gradient_z"),
    "beam_prestress": ("value",),
}
JUMP_LOAD = "beam_jump"
# Loads that deform a beam without a force; they have no arrows on the canvas.
IMPOSED_LOADS = (*STRAIN_LOADS, JUMP_LOAD)
SECTION_COMPONENTS = ("N", "Vy", "Vz", "T", "My", "Mz")
REACTION_COMPONENTS = ("FX", "FY", "FZ", "MX", "MY", "MZ")
# Upper case: global axes; lower case: local beam axes.
DISTRIBUTED_DIRECTIONS = ("FX", "FY", "FZ", "Fy", "Fz")
# Distributed loads act per true beam length or per length seen along the load.
LOAD_REFERENCES = ("beam", "projected")
_IMPERFECTION_FIELDS = {
    "sway": ("direction",),
    "bow": ("beam", "direction"),
    "mode": ("number",),
}
RELEASE_KEYS = ("releases_start", "releases_end")
SHEAR_AREAS = ("A_Vy", "A_Vz")
ELASTIC_MODULI = ("W_el_y", "W_el_z")


def _is_finite_number(value: object) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def is_planar(data: dict[str, object], plane: str) -> bool:
    """Return whether nodes, supports, and loads all stay in the drawing plane."""
    axis = "y" if plane == "xz" else "z"
    turning = {f"R{other}" for other in "XYZ" if other != axis.upper()}
    outside = {f"D{axis.upper()}", *turning}
    # The local axis of the same name is normal to the plane as well.
    forces = {f"F{axis.upper()}", f"F{axis}", *(f"M{name[1]}" for name in turning)}

    def records(key: str) -> list[dict[str, object]]:
        value = data.get(key)
        return [item for item in value if isinstance(item, dict)] if value else []

    return (
        not any(node.get(axis) for node in records("nodes"))
        and not any(
            beam[key]["xyz".index(axis)]
            for beam in records("beams")
            for key in ("offset_start", "offset_end")
            if beam.get(key)
        )
        and all(
            support.get(dof, True) for support in records("supports") for dof in outside
        )
        and not any(
            support.get(key, {}).get(dof)
            for support in records("supports")
            for key in ("displacements", "rotation")
            for dof in outside
        )
        and not any(load.get("direction") in forces for load in records("loads"))
    )


def validate_beam_options(beam: dict[str, object]) -> None:
    """Check the optional end releases and axial behavior of one beam."""
    kind = f"Beam {beam.get('id')!r}"
    validate_active(beam, kind)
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

    rigid = beam.get("rigid", [])
    if not isinstance(rigid, list) or any(part not in RIGID_PARTS for part in rigid):
        raise ValueError(f"{kind} rigid must list values from {', '.join(RIGID_PARTS)}")
    if len(set(rigid)) != len(rigid):
        raise ValueError(f"{kind} rigid lists a value more than once")

    bedding = beam.get("bedding", {})
    if not isinstance(bedding, dict):
        raise TypeError(f"{kind} bedding must be an object")
    for dof, value in bedding.items():
        if dof not in BEDDING_DOFS:
            raise ValueError(
                f"{kind} bedding accepts {', '.join(BEDDING_DOFS)}, not {dof!r}"
            )
        if not _is_finite_number(value) or value <= 0:
            raise ValueError(f"{kind} bedding {dof} must be a positive number")
    if bedding and any(beam.get(flag, False) for flag in AXIAL_FLAGS):
        raise ValueError(
            f"{kind} acts in tension or compression only and cannot have a bedding"
        )


def validate_support_options(support: dict[str, object]) -> None:
    """Check the optional springs, displacements, and rotation of one support."""
    kind = f"Support at node {support.get('node')!r}"
    rotation = support.get("rotation", {})
    if not isinstance(rotation, dict):
        raise TypeError(f"{kind} rotation must be an object")
    for dof, value in rotation.items():
        if dof not in GLOBAL_DOFS[3:]:
            raise ValueError(f"{kind} can only be rotated about RX, RY, and RZ")
        if not _is_finite_number(value):
            raise TypeError(f"{kind} rotation {dof} must be a finite number")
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
    require_explicit_sections(beams, sections, "Self-weight")


def analysis_order(
    data: dict[str, object],
) -> int:
    """Return the order of a model: 1 linear, 2 second-order theory, 3 large deformations."""
    analysis = _analysis_options(data)
    order = analysis["order"]
    if isinstance(order, bool) or order not in (1, 2, 3):
        raise ValueError(
            "Analysis order must be 1 (first order), 2 (second order), or 3 (third "
            "order)"
        )
    if order != 1:
        name = "Second-order" if order == 2 else "Third-order"
        require_explicit_sections(
            data.get("beams", []), data.get("sections", []), f"{name} analysis"
        )
    return int(order)


def analysis_solver(data: dict[str, object]) -> str:
    """Return the validated solver of a model: ``pynite`` or ``analytic``."""
    large = analysis_order(data) == 3
    rigid = next((b.get("id") for b in data.get("beams", []) if b.get("rigid")), None)
    solver = _analysis_options(data).get(
        "solver", "analytic" if large or rigid is not None else "pynite"
    )
    if solver not in ("pynite", "analytic"):
        raise ValueError("The analysis solver must be pynite or analytic")
    if large and solver == "pynite":
        raise ValueError("PyNite has no third-order theory. Use solver=analytic")
    if rigid is not None and solver == "pynite":
        raise ValueError(
            f"Beam {rigid!r} is rigid, which PyNite does not support. Use solver=analytic"
        )
    if solver == "pynite" and analysis_order(data) == 2 and (loose := _sliding(data)):
        raise ValueError(
            f"Beam {loose!r} has a release or a spring in Dy or Dz. PyNite leaves out "
            "the moment of the axial force where the beam slides across its axis, "
            "which can be on the unsafe side in second-order theory. Use "
            "solver=analytic"
        )
    if solver == "analytic":
        beams = data.get("beams", [])
        require_explicit_sections(
            beams, data.get("sections", []), "The analytical solver"
        )
        options = data.get("analysis", {})
        for used, text in (
            (data.get("envelopes"), "envelopes"),
            (data.get("imperfections"), "imperfections"),
            (data.get("influence_lines"), "influence lines"),
            (options.get("buckling_modes"), "buckling modes"),
            (options.get("vibration_modes"), "natural frequencies"),
            (options.get("plastic"), "plastic hinges"),
            (
                any(beam.get(flag) for beam in beams for flag in AXIAL_FLAGS),
                "beams that act in tension or compression only",
            ),
            (any("section_end" in beam for beam in beams), "varying cross sections"),
            (data.get("springs"), "springs between nodes"),
            (any(map(has_offset, beams)), "offsets of beam ends"),
            (
                large
                and any(beam.get(f"springs_{end}") for beam in beams for end in ENDS),
                "springs at beam ends",
            ),
            (large and rigid is not None, "rigid beams"),
            (
                large
                and any(load["type"] == JUMP_LOAD for load in data.get("loads", [])),
                "jumps in beams",
            ),
        ):
            if used and large:
                raise ValueError(f"Third-order theory does not support {text}")
            if used:
                raise ValueError(
                    f"The analytical solver does not support {text}. Use solver=pynite"
                )
    return solver


def _sliding(data: dict[str, object]) -> str | None:
    """Return the first beam that can slide across its axis at an end."""
    for beam in data.get("beams", []):
        for end in ENDS:
            loose = {*beam.get(f"releases_{end}", []), *beam.get(f"springs_{end}", {})}
            if loose & {"Dy", "Dz"}:
                return beam["id"]
    return None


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
        require_explicit_sections(
            data.get("beams", []), data.get("sections", []), "Buckling analysis"
        )
        if loose := _sliding(data):
            raise ValueError(
                f"Beam {loose!r} has a release or a spring in Dy or Dz. The buckling "
                "analysis would leave out the moment of the axial force where the beam "
                "slides across its axis, and critical loads could be too large"
            )
    return count


def vibration_mode_count(data: dict[str, object]) -> int:
    """Return the validated number of requested natural frequencies (0 for none)."""
    options = _analysis_options(data)
    count = options.get("vibration_modes", 0)
    if (
        isinstance(count, bool)
        or not isinstance(count, int)
        or not 0 <= count <= MAX_VIBRATION_MODES
    ):
        raise ValueError(
            f"The number of natural frequencies must be 0 to {MAX_VIBRATION_MODES}"
        )
    if "mass" in options:
        known = [item.get("id") for item in data.get("load_combinations", [])]
        if not count:
            raise ValueError("The option mass needs vibration=<number of frequencies>")
        if options["mass"] not in known:
            raise ValueError(
                f"Unknown load combination {options['mass']!r} for the mass"
            )
    if count:
        require_explicit_sections(
            data.get("beams", []), data.get("sections", []), "Natural frequencies"
        )
    return count


def plastic_analysis(data: dict[str, object]) -> bool:
    """Return whether a valid plastic hinge analysis is requested."""
    requested = _analysis_options(data).get("plastic", False)
    if not isinstance(requested, bool):
        raise TypeError("The analysis option plastic must be true or false")
    if not requested:
        return False
    if analysis_order(data) != 1 or data.get("imperfections"):
        raise ValueError(
            "The plastic hinge analysis needs a first-order analysis (order=1) "
            "without imperfections"
        )
    beams = data.get("beams", [])
    if any(beam.get(flag) for beam in beams for flag in AXIAL_FLAGS):
        raise ValueError(
            "The plastic hinge analysis does not support beams that act in tension "
            "or compression only"
        )
    require_explicit_sections(
        beams, data.get("sections", []), "The plastic hinge analysis"
    )
    materials = {item.get("id"): item for item in data.get("materials", [])}
    sections = {item.get("id"): item for item in data.get("sections", [])}
    for beam in beams:
        if "f_y" not in materials.get(beam.get("material"), {}):
            raise ValueError(
                f"The plastic hinge analysis needs f_y= in material "
                f"{beam.get('material')!r}"
            )
        if not {"W_pl_y", "W_pl_z"} & set(sections.get(beam.get("section"), {})):
            raise ValueError(
                f"The plastic hinge analysis needs W_pl_y= or W_pl_z= in section "
                f"{beam.get('section')!r}"
            )
    return True


def validate_strength(
    record: dict[str, object], kind: str, keys: tuple[str, ...]
) -> None:
    """Check optional yield strengths and plastic section moduli."""
    for key in keys:
        if key in record and (not _is_finite_number(record[key]) or record[key] <= 0):
            raise ValueError(f"{kind} {record.get('id')!r}: {key} must be positive")
    if "A_web" in keys and "A_web" in record:
        share = record["A_web"] / record["A"]
        if share > 0.8 and share != 1:
            raise ValueError(
                f"{kind} {record.get('id')!r}: A_web must be at most 0.8 * A for an "
                "I-section, or equal to A for a solid rectangle"
            )


def validate_section_shape(section: dict[str, object]) -> None:
    """Check the optional shape of one section."""
    if "shape" not in section:
        return
    try:
        shape_properties(section["shape"])
    except ValueError as error:
        raise ValueError(f"Section {section.get('id')!r}: {error}") from error


def validate_shear_areas(section: dict[str, object]) -> None:
    """Check the optional effective shear areas of one section."""
    for key in SHEAR_AREAS:
        value = section.get(key)
        if key in section and (
            not _is_finite_number(value) or not 0 < value <= section["A"]
        ):
            raise ValueError(
                f"Section {section.get('id')!r}: {key} must be positive and at most A"
            )


def validate_warping_constant(section: dict[str, object]) -> None:
    """Check the optional warping constant I_w of one section."""
    value = section.get("I_w", 0.0)
    if not _is_finite_number(value) or value < 0:
        raise ValueError(
            f"Section {section.get('id')!r}: I_w must be a number of at least 0"
        )


def validate_thermal_expansion(material: dict[str, object]) -> None:
    """Check the optional thermal expansion coefficient alpha of one material."""
    value = material.get("alpha", 0.0)
    if not _is_finite_number(value) or value < 0:
        raise ValueError(
            f"Material {material.get('id')!r}: alpha must be a number of at least 0"
        )


def validate_conventions(data: dict[str, object]) -> None:
    """Check the optional sign and drawing conventions of a model."""
    conventions = data.get("conventions", {"axial": "tension"})
    if not isinstance(conventions, dict) or set(conventions) not in (
        {"axial"},
        {"axial", "shear_drawing"},
        {"axial", "signs"},
    ):
        raise TypeError(
            "Model conventions must be an object with the field 'axial' and "
            "optionally 'shear_drawing' or 'signs'"
        )
    if conventions.get("signs", "IQ100") != "IQ100":
        raise ValueError("The convention signs must be 'IQ100' if it is given")
    if "signs" in conventions and data.get("view_plane", "xz") != "xy":
        raise ValueError("The convention signs needs the x-y plane")
    if conventions.get("shear_drawing", "axes") != "axes":
        raise ValueError("The convention shear_drawing must be 'axes' if it is given")
    if "shear_drawing" in conventions and data.get("view_plane", "xz") != "xz":
        raise ValueError("The convention shear_drawing needs the x-z plane")
    if conventions["axial"] not in ("tension", "compression"):
        raise ValueError(
            "convention axial= must name the positive axial force: tension or "
            "compression"
        )


def validate_background(data: dict[str, object]) -> dict[str, object] | None:
    """Return the checked background image of the canvas, or None."""
    background = data.get("background")
    if background is None:
        return None
    if not isinstance(background, dict):
        raise TypeError("Model background must be an object")
    vertical = "z" if data.get("view_plane") == "xz" else "y"
    required = {"file", "x", vertical, "width"}
    if not required <= set(background) <= required | {"opacity"}:
        raise ValueError(
            f"A background needs the fields {', '.join(sorted(required))} and "
            "optionally opacity"
        )
    if not isinstance(background["file"], str) or not background["file"]:
        raise TypeError("The background file must be a path")
    for key in set(background) - {"file"}:
        if not _is_finite_number(background[key]):
            raise TypeError(f"The background {key} must be a finite number")
    if background["width"] <= 0:
        raise ValueError("The background width must be positive")
    if not 0 < background.get("opacity", 1) <= 1:
        raise ValueError("The background opacity must be above 0 and at most 1")
    return background


def validate_beddings(data: dict[str, object]) -> None:
    """Check that bedded beams have a real cross section."""
    bedded = [beam for beam in data.get("beams", []) if beam.get("bedding")]
    require_explicit_sections(bedded, data.get("sections", []), "Bedding")


def validate_strain_loads(data: dict[str, object]) -> None:
    """Check temperature, prestress, and jump loads together with their beams."""
    beams = {beam.get("id"): beam for beam in data.get("beams", [])}
    materials = {item.get("id"): item for item in data.get("materials", [])}
    for load in data.get("loads", []):
        kind = load.get("type")
        if kind not in IMPOSED_LOADS:
            continue
        name = {"beam_temperature": "Temperature", "beam_prestress": "Prestress"}.get(
            kind, "Jump"
        )
        keys = STRAIN_LOADS.get(kind, ("value", "position"))
        beam = beams.get(load.get("beam"))
        if beam is None:
            raise ValueError(f"{name} load on unknown beam {load.get('beam')!r}")
        if any(not _is_finite_number(load.get(key)) for key in keys):
            raise TypeError(f"{name} load needs finite numbers for {', '.join(keys)}")
        if not isinstance(load.get("case"), str):
            raise TypeError(f"{name} load must specify a string load case")
        if any(beam.get(flag, False) for flag in AXIAL_FLAGS):
            raise ValueError(
                f"Beam {load['beam']!r} acts in tension or compression only and "
                f"cannot have a {name.lower()} load"
            )
        if kind == "beam_temperature" and "alpha" not in materials.get(
            beam.get("material"), {}
        ):
            raise ValueError(
                f"The temperature load on beam {load['beam']!r} needs alpha= in "
                f"material {beam['material']!r}"
            )
        if kind == JUMP_LOAD:
            _check_jump(load, beam, data)
        require_explicit_sections([beam], data.get("sections", []), f"{name} load")
        if analysis_order(data) == 2 and analysis_solver(data) == "pynite":
            raise ValueError(
                f"{name} loads need a first-order analysis (order=1): PyNite's "
                "second-order theory would use a wrong axial force. solver=analytic "
                "supports them"
            )


def _check_jump(
    load: dict[str, object], beam: dict[str, object], data: dict[str, object]
) -> None:
    name = f"The jump in beam {load['beam']!r}"
    if load.get("direction") not in LOCAL_DOFS:
        raise ValueError(f"{name} needs a direction from {', '.join(LOCAL_DOFS)}")
    if not 0 <= load["position"] <= beam["length"]:
        raise ValueError(
            f"{name} needs a position between 0 and {beam['length']:.6g} m"
        )
    if _analysis_options(data).get("plastic"):
        raise ValueError("The plastic hinge analysis does not support jumps in beams")
    if "section_end" in beam:
        raise ValueError(f"{name} is not possible with a varying cross section")
    if beam.get("bedding") and analysis_solver(data) == "pynite":
        raise ValueError(
            f"{name} is not possible with bedding in PyNite. solver=analytic "
            "supports it"
        )


def validate_influence_lines(data: dict[str, object]) -> list[dict[str, object]]:
    """Return the checked influence lines of a model."""
    lines = data.get("influence_lines", [])
    if not isinstance(lines, list):
        raise TypeError("Model influence_lines must be a list")
    if not lines:
        return lines
    beams = {beam.get("id"): beam for beam in data.get("beams", [])}
    supports = {item.get("node"): item for item in data.get("supports", [])}
    for line in lines:
        if not isinstance(line, dict):
            raise TypeError("Each influence line must be an object")
        kind = line.get("type")
        if kind not in ("section", "reaction"):
            raise ValueError("Influence line type must be section or reaction")
        fields = {"type", "component", "direction", "factor", "path"} | (
            {"beam", "position"} if kind == "section" else {"node"}
        )
        if set(line) != fields:
            raise ValueError(
                f"A {kind} influence line needs exactly the fields "
                f"{', '.join(sorted(fields))}"
            )
        if line["direction"] not in REACTION_COMPONENTS[:3]:
            raise ValueError("The moving load direction must be FX, FY, or FZ")
        if not _is_finite_number(line["factor"]) or line["factor"] == 0:
            raise ValueError("The moving load factor must be a number other than 0")
        path = line["path"]
        if not isinstance(path, list) or not path:
            raise ValueError("An influence line needs a path of at least one beam")
        for beam_id in path:
            if beam_id not in beams:
                raise ValueError(f"Unknown beam {beam_id!r} in influence line path")
        if len(set(path)) != len(path):
            raise ValueError("An influence line path lists a beam more than once")
        if kind == "section":
            _check_influence_section(line, beams)
        else:
            _check_influence_reaction(line, supports)
    if any(beam.get(flag) for beam in beams.values() for flag in AXIAL_FLAGS):
        raise ValueError(
            "Influence lines need a linear structure, without beams that act in "
            "tension or compression only"
        )
    if analysis_order(data) != 1:
        raise ValueError("Influence lines need a first-order analysis (order=1)")
    require_explicit_sections(
        list(beams.values()), data.get("sections", []), "An influence line"
    )
    return lines


def _check_influence_section(
    line: dict[str, object], beams: dict[object, dict[str, object]]
) -> None:
    if line["component"] not in SECTION_COMPONENTS:
        raise ValueError(
            f"The component must be one of {', '.join(SECTION_COMPONENTS)}"
        )
    beam = beams.get(line["beam"])
    if beam is None:
        raise ValueError(f"Unknown beam {line['beam']!r} in influence line")
    position = line["position"]
    if not _is_finite_number(beam.get("length")):
        raise TypeError(f"Beam {line['beam']!r} must have a numeric length")
    if not _is_finite_number(position) or not 0 <= position <= beam["length"]:
        raise ValueError(
            f"The influence line position on beam {line['beam']!r} must be between "
            f"0 and {beam['length']} m"
        )


def _check_influence_reaction(
    line: dict[str, object], supports: dict[object, dict[str, object]]
) -> None:
    component = line["component"]
    if component not in REACTION_COMPONENTS:
        raise ValueError(
            f"The component must be one of {', '.join(REACTION_COMPONENTS)}"
        )
    dof = GLOBAL_DOFS[REACTION_COMPONENTS.index(component)]
    support = supports.get(line["node"])
    if support is None or not (support.get(dof) or dof in support.get("springs", {})):
        raise ValueError(f"Node {line['node']!r} has no support reaction {component}")


def validate_distributed_load(load: dict[str, object]) -> None:
    """Check the direction and the reference length of a distributed load."""
    if load.get("direction") not in DISTRIBUTED_DIRECTIONS:
        raise ValueError(
            "Distributed load direction must be FX, FY, or FZ (global), or Fy or Fz "
            "(local beam axes)"
        )
    if load.get("reference", "beam") not in LOAD_REFERENCES:
        raise ValueError("Distributed load reference must be beam or projected")
    if load.get("reference") == "projected" and load["direction"][1].islower():
        raise ValueError(
            "reference=projected needs a global direction (FX, FY, or FZ); local loads "
            "are perpendicular to the beam and refer to its true length"
        )


def validate_load_height(load: dict[str, object]) -> None:
    """Check the optional height of a load above the shear centre."""
    if "height" not in load:
        return
    allowed = {
        "beam_point": ("FX", "FY", "FZ"),
        "beam_distributed": DISTRIBUTED_DIRECTIONS,
    }
    if load.get("direction") not in allowed.get(load.get("type"), ()):
        raise ValueError("Only point and distributed forces on beams accept a height")
    if not _is_finite_number(load["height"]):
        raise ValueError("The load height must be a finite number")


def validate_imperfections(data: dict[str, object]) -> list[dict[str, object]]:
    """Return the checked initial imperfections of a model."""
    imperfections = data.get("imperfections", [])
    if not isinstance(imperfections, list):
        raise TypeError("Model imperfections must be a list")
    beams = {beam.get("id"): beam for beam in data.get("beams", [])}
    combinations = {item.get("id") for item in data.get("load_combinations", [])}
    vertical = "DZ" if data.get("view_plane") == "xz" else "DY"
    for item in imperfections:
        if not isinstance(item, dict):
            raise TypeError("Each model imperfection must be an object")
        kind = item.get("type")
        if kind not in _IMPERFECTION_FIELDS:
            raise ValueError("Imperfection type must be sway, bow, or mode")
        required = {"type", "value", *_IMPERFECTION_FIELDS[kind]}
        if not required <= set(item) <= required | {"combination"}:
            raise ValueError(
                f"A {kind} imperfection needs exactly the fields "
                f"{', '.join(sorted(required))} and optionally combination"
            )
        if not _is_finite_number(item["value"]) or item["value"] == 0:
            raise ValueError("The imperfection value must be a number other than 0")
        if "combination" in item and item["combination"] not in combinations:
            raise ValueError(
                f"Unknown load combination {item['combination']!r} in imperfection"
            )
        if kind == "mode":
            number = item["number"]
            if (
                isinstance(number, bool)
                or not isinstance(number, int)
                or not 1 <= number <= MAX_BUCKLING_MODES
            ):
                raise ValueError(
                    f"The buckling mode number must be 1 to {MAX_BUCKLING_MODES}"
                )
            continue
        if item["direction"] not in GLOBAL_DOFS[:3]:
            raise ValueError("Imperfection direction must be DX, DY, or DZ")
        if kind == "sway":
            if abs(item["value"]) > 0.1:
                raise ValueError("The sway angle must not exceed 0.1 rad")
            if item["direction"] == vertical:
                raise ValueError(
                    f"A sway imperfection needs a horizontal direction, not {vertical}"
                )
            continue
        beam = beams.get(item["beam"])
        if beam is None:
            raise ValueError(f"Unknown beam {item['beam']!r} in imperfection")
        if any(beam.get(flag) for flag in AXIAL_FLAGS):
            raise ValueError(
                f"Beam {item['beam']!r} acts in tension or compression only and "
                "cannot have a bow imperfection"
            )
        _require_transverse_bow(data, beam, item)
    sheared = [
        str(beam["id"])
        for beam in data.get("beams", [])
        for end in ("start", "end")
        if {"Dy", "Dz"}
        & {*beam.get(f"releases_{end}", []), *beam.get(f"springs_{end}", {})}
    ]
    if imperfections and sheared:
        raise ValueError(
            "Imperfections do not support beam ends that can move sideways (Dy, Dz): "
            f"{', '.join(dict.fromkeys(sheared))}. Use a spring between two nodes instead"
        )
    if imperfections:
        require_explicit_sections(
            data.get("beams", []), data.get("sections", []), "An imperfection"
        )
    return imperfections


def _require_transverse_bow(
    data: dict[str, object], beam: dict[str, object], item: dict[str, object]
) -> None:
    nodes = {n.get("id"): (n["x"], n["y"], n["z"]) for n in data.get("nodes", [])}
    start, end = beam_ends(nodes, beam)
    axis = [b - a for a, b in zip(start, end, strict=True)]
    length = math.hypot(*axis)
    if abs(axis[GLOBAL_DOFS.index(item["direction"])]) > 1e-6 * length:
        raise ValueError(
            f"The bow direction {item['direction']} must be perpendicular to beam "
            f"{item['beam']!r}"
        )
    if abs(item["value"]) > length / 10:
        raise ValueError(
            f"The bow of beam {item['beam']!r} must not exceed a tenth of its length"
        )


def _analysis_options(data: dict[str, object]) -> dict[str, object]:
    analysis = data.get("analysis", {"order": 1})
    if (
        not isinstance(analysis, dict)
        or "order" not in analysis
        or not set(analysis)
        <= {
            *("order", "buckling_modes", "plastic", "solver"),
            *("vibration_modes", "mass"),
        }
    ):
        raise TypeError(
            "Model analysis must be an object with the field 'order' and "
            "optionally 'buckling_modes', 'vibration_modes', 'mass', 'plastic', and "
            "'solver'"
        )
    return analysis


def require_explicit_sections(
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
