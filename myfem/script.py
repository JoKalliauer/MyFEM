# AI created the file
# Author: Copilot
# Copyright, License: GPLv3
# Created: 2026-11-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-11-23 21:33 CET: Copilot: Set model format version to 0.1
# 2026-11-23 21:53 CET: Copilot: Added precision defaults while retaining format 0.1
# 2026-11-24 22:02 CET: Copilot: Renamed model members to beams in format 0.2
# 2026-11-24 23:05 CET: Copilot: Added node-on-beam splitting with load preservation
# 2026-11-24 23:15 CET: Copilot: Added model declaration and concise GUI defaults
# 2026-11-24 23:39 CET: Copilot: Writes timestamped 0.2 format versions
# 2026-11-27 20:01 CET: Copilot: Makes default beams axially and shear rigid
# 2026-11-28 22:05 CET: Copilot: Adds nodal and point load commands
# 2026-12-02 15:07 CET: Copilot: Allows default options on distributed loads
# 2026-12-02 16:37 CET: Copilot: Preloads materials and sections for forward beam references
# 2026-12-02 23:40 CET: Copilot: Deduplicates identical support definitions
# 2026-12-02 23:55 CET: Copilot: Deduplicates identical nodes and beams
# 2026-12-02 23:59 CET: Copilot: Defaults distributed load direction and point-load case
# 2026-12-04 23:49 CET: Copilot: Imports JSON models as MyFEM command scripts
# 2026-12-05 19:45 CET: Copilot: Moves scripts to 3D planes and six load directions
# 2026-12-05 22:04 CET: Copilot: Accepts the legacy 2D x-z projection declaration
# 2026-12-21 23:27 CET: Claude Opus 5.6: Adds beam releases, tension/compression-only
#   beams, support springs, prescribed displacements, self-weight, and analysis order
# 2026-12-21 23:59 CET: Claude Opus 5.6: Adds buckling=<modes> to the analysis command
# 2026-12-22 00:06 CET: Claude Opus 5.6: Adds imperfections, warping constants, and load heights
# 2026-12-22 00:35 CET: Claude Opus 5.6: Adds temperature, prestress, bedding, and influence lines
# 2026-12-22 00:55 CET: Claude Opus 5.6: Adds the convention command and the 2D x-y model declaration
# 2026-12-22 00:59 CET: Claude Opus 5.6: Adds f_y, W_pl_y, W_pl_z, A_web, and analysis plastic=true
# 2026-12-22 01:49 CET: Claude Opus 5.6: Adds inclined supports and background images; splits beams at existing nodes
# 2026-12-22 02:11 CET: Claude Opus 5.6: Writes planar models as 2D
# 2026-12-22 02:21 CET: Claude Opus 5.6: Accepts formulas such as pi/2 for support angles
# 2026-12-22 02:26 CET: Claude Opus 5.6: Accepts formulas for all numbers
# 2026-12-22 09:37 CET: Claude Opus 5.6: Adds section shapes
# 2026-12-22 23:58 CET: Claude Opus 5.6: Reduces the area of the default section to 1e4 m²
# 2026-12-23 00:35 CET: Claude Opus 5.6: Adds bars in circular sections
# 2026-12-23 22:24 CET: Claude Opus 5.6: Adds distributed loads in local axes and per projected length
# 2026-12-23 22:41 CET: Claude Opus 5.6: Sets the material and section of several beams
# 2026-12-25 02:52 CET: Claude Opus 5.6: Adds model RuckZuck
# 2026-12-25 03:17 CET: Claude Opus 5.6: Adds hinge= of nodes
# 2026-12-25 05:16 CET: Claude Opus 5.6: Adds bedding along and about local axes
# 2026-12-25 05:25 CET: Claude Opus 5.6: Adds cross sections that vary along a beam
# 2026-12-25 05:38 CET: Claude Opus 5.6: Adds envelopes and trains of moving loads
# 2026-12-25 08:16 CET: Claude Opus 5.6: Adds the analytical solver
# 2026-12-25 18:19 CET: Claude Opus 5.6: Records solver=pynite too
# 2026-12-25 21:36 CET: Claude Opus 5.6: Checks normal stresses and deflections
# 2026-12-25 21:51 CET: Claude Opus 5.6: Adds springs between nodes and at beam ends, and offset beam ends
# 2026-12-25 22:00 CET: Claude Opus 5.6: Calculates natural frequencies
# 2026-12-25 22:23 CET: Claude Opus 5.6: Designs steel by EN 1993-1-1 and timber by EN 1995-1-1
# 2026-12-26 10:09 CET: Claude Opus 5.6: Moves the design by EN 1992 to EN 1995 to extensions, with National Annexes
# 2026-12-26 12:03 CET: Claude Opus 5.6: Adds construction stages
# 2026-12-26 15:48 CET: Claude Opus 5.6: Adds model IQ100
# 2026-12-26 16:06 CET: Claude Opus 5.6: Adds third-order theory (large deformations)
# 2026-12-26 20:03 CET: Claude Opus 5.6: Adds jumps and kinks in beams
# 2026-12-27 00:02 CET: Claude Opus 5.6: The axes of the model command are enough without xz or xy

"""Compile MyFEM command scripts into deterministic JSON model files."""

import argparse
import json
import math
import re
import shlex
from collections.abc import Iterable
from pathlib import Path
from typing import Literal

from myfem.catalogue import (
    PROFILE_NAMES,
    TIMBER_STRENGTHS,
    profile_values,
    validate_profile,
    validate_timber,
)
from myfem.connections import (
    COUPLING_KEYS,
    ENDS,
    beam_ends,
    validate_beam_connections,
    validate_connections,
)
from myfem.design_options import (
    MEMBER_OPTIONS,
    NUMBER_OPTIONS,
    option_tokens,
    parse_durations,
    validate_design,
)
from myfem.envelopes import (
    DEFAULT_STEPS,
    beam_chain,
    validate_envelopes,
    validate_trains,
)
from myfem.formula import evaluate_formula, pi_text
from myfem.node_hinges import with_node_hinges
from myfem.section_shapes import (
    BAR_FIELDS,
    SHAPE_FIELDS,
    shape_from_options,
    shape_options,
    shape_properties,
)
from myfem.stages import STAGE_LISTS, validate_stages
from myfem.structural_options import (
    AXIAL_FLAGS,
    BEDDING_DOFS,
    ELASTIC_MODULI,
    GLOBAL_DOFS,
    JUMP_LOAD,
    LOCAL_DOFS,
    SHEAR_AREAS,
    STRAIN_LOADS,
    analysis_order,
    analysis_solver,
    buckling_mode_count,
    is_planar,
    plastic_analysis,
    validate_background,
    validate_beam_options,
    validate_beddings,
    validate_conventions,
    validate_distributed_load,
    validate_imperfections,
    validate_influence_lines,
    validate_load_height,
    validate_self_weight,
    validate_shear_areas,
    validate_strain_loads,
    validate_strength,
    validate_support_options,
    validate_thermal_expansion,
    validate_warping_constant,
    vibration_mode_count,
)
from myfem.varying_sections import validate_varying_sections
from myfem.versioning import FORMAT_VERSION, is_compatible_format_version

_DEFAULT_MATERIAL = {
    "E": 210_000_000_000,
    "G": 80_770_000_000,
    "nu": 0.3,
    "rho": 78_500,
}
_DEFAULT_SECTION = {
    # Practically rigid for axial forces, while EI stays finite. A much larger area
    # makes sloping beams and inclined supports numerically singular.
    "A": 1.0e4,
    "I_yy": 0.0002517,
    "I_zz": 0.00008563,
    "I_T": 0.00000185,
}
_BEAM_SPLIT_TOLERANCE = 1e-6
_RELEASE_OPTIONS = {
    "release_start": "releases_start",
    "release_end": "releases_end",
}
_SECTION_VALUES = ("A", "I_yy", "I_zz", "I_T")
_MODULI_OPTIONS = ("W_pl_y", "W_pl_z", "A_web", *ELASTIC_MODULI)
_SHEAR_ALIASES = {"Fy": "Vy", "Fz": "Vz"}
_BEDDING_OPTIONS = tuple(f"bedding_{dof}" for dof in BEDDING_DOFS)
_VARYING_OPTIONS = ("section_end", "sections_between")
_HINGE_SPRING_OPTIONS = tuple(f"k_{end}_{dof}" for end in ENDS for dof in LOCAL_DOFS)
_OFFSET_OPTIONS = tuple(f"offset_{end}" for end in ENDS)
_COUPLING_OPTIONS = tuple(f"k_{key}" for key in COUPLING_KEYS)
_LOAD_SYNTAX = (
    "load syntax: load node NODE, load point BEAM, load distributed BEAM, "
    "load temperature BEAM, load prestress BEAM, load jump BEAM, or load self_weight"
)
_SUPPORT_VALUE_OPTIONS = {
    "k_": "springs",
    "u_": "displacements",
    "rotate_": "rotation",
}


def stage_tokens(stage: dict[str, object]) -> list[str]:
    """Return the words of the command for a construction stage."""
    return [
        *("stage", str(stage["id"])),
        *(f"{key}={','.join(stage[key])}" for key in STAGE_LISTS if stage.get(key)),
        *(f"{case}={factor}" for case, factor in stage["cases"].items()),
    ]


def _stage_with(
    tokens: list[str], beams: dict[str, tuple[str, ...]], node_id: str | None = None
) -> list[str]:
    """Return a stage command with other beams, and without the support of a node."""
    changes = {"beam": beams, "support": {node_id: ()}}
    result = []
    for token in tokens:
        key, separator, value = token.partition("=")
        if separator and key in STAGE_LISTS:
            new = changes[STAGE_LISTS[key]]
            names = [
                part for name in value.split(",") for part in new.get(name, (name,))
            ]
            if not names:
                continue
            token = f"{key}={','.join(names)}"
        result.append(token)
    return result


def _parse_value(value: str) -> float | bool | str:
    if value.lower() == "true":
        return True
    if value.lower() == "false":
        return False
    try:
        number = float(value)
    except ValueError:
        return value
    if not math.isfinite(number):
        raise ValueError(f"Expected a finite number, got {value!r}")
    return number


def _parse_options(tokens: list[str]) -> dict[str, float | bool | str]:
    options: dict[str, float | bool | str] = {}
    for token in tokens:
        key, separator, value = token.partition("=")
        if not separator or not key or not value:
            raise ValueError(f"Expected key=value, got {token!r}")
        if key in options:
            raise ValueError(f"Option {key!r} was specified more than once")
        options[key] = _parse_value(value)
    return options


def _required(
    options: dict[str, float | bool | str],
    required_keys: tuple[str, ...],
    optional_keys: tuple[str, ...] = (),
) -> dict[str, float | bool | str]:
    missing = set(required_keys) - options.keys()
    extra = options.keys() - set(required_keys + optional_keys)
    if missing:
        raise ValueError(f"Missing option(s): {', '.join(sorted(missing))}")
    if extra:
        raise ValueError(f"Unknown option(s): {', '.join(sorted(extra))}")
    return options


def _number(value: float | bool | str, key: str) -> float:
    """Return a number, which may be given as a formula such as ``sqrt(2)/2``."""
    if isinstance(value, bool):
        raise TypeError(f"Option {key!r} must be a number")
    if isinstance(value, str):
        try:
            return evaluate_formula(value)
        except ValueError as error:
            raise ValueError(f"Option {key!r} must be a number: {error}") from error
    return value


def option_number(text: str, key: str) -> float:
    """Return the value of a number or formula in a command."""
    return _number(_parse_value(text), key)


def set_beam_properties(
    text: str, beam_ids: Iterable[str], properties: dict[str, str]
) -> str:
    """Set the ``material`` or ``section`` of several beams.

    ``default`` removes the option. A new section applies to the whole length.
    Everything else in the script stays as it is.
    """
    wanted = set(beam_ids)
    replaced = {*properties, *(_VARYING_OPTIONS if "section" in properties else ())}
    lines = text.split("\n")
    for index, line in enumerate(lines):
        source, comment = _split_command_comment(line)
        tokens = shlex.split(source)
        if tokens[:1] != ["beam"] or len(tokens) < 4 or tokens[1] not in wanted:
            continue
        options = [
            token for token in tokens[4:] if token.partition("=")[0] not in replaced
        ]
        chosen = [
            f"{key}={value}" for key, value in properties.items() if value != "default"
        ]
        changed = [*tokens[:4], *chosen, *options]
        if sorted(changed) != sorted(tokens):
            indentation = source[: len(source) - len(source.lstrip())]
            lines[index] = _script_line(changed, indentation, comment)
    result = "\n".join(lines)
    compile_commands(result)
    return result


def set_node_hinges(text: str, node_ids: Iterable[str], hinged: bool) -> str:
    """Connect all beams at the nodes by a hinge, or rigidly again."""
    wanted = set(node_ids)
    lines = text.split("\n")
    for index, line in enumerate(lines):
        source, comment = _split_command_comment(line)
        tokens = shlex.split(source)
        if tokens[:1] != ["node"] or len(tokens) < 2 or tokens[1] not in wanted:
            continue
        changed = [token for token in tokens if token.partition("=")[0] != "hinge"]
        if hinged:
            changed.append("hinge=true")
        if changed != tokens:
            indentation = source[: len(source) - len(source.lstrip())]
            lines[index] = _script_line(changed, indentation, comment)
    result = "\n".join(lines)
    compile_commands(result)
    return result


def keep_formulas(tokens: list[str], command: str) -> str:
    """Return a new command with the formulas of the old one where they still hold.

    Dialogs show and return rounded numbers, so an unchanged value may differ slightly.
    """
    for token in tokens:
        key, _, formula = token.partition("=")
        written = re.search(rf"(?<=\s){re.escape(key)}=(\S+)", command)
        if written is None or isinstance(_parse_value(formula), (bool, float)):
            continue
        try:
            old, new = option_number(formula, key), option_number(written[1], key)
        except ValueError, TypeError:
            continue  # An identifier
        if math.isclose(old, new, rel_tol=1e-14, abs_tol=5.1e-7):
            text = f"{key}={''.join(formula.split())}"
            command = command[: written.start()] + text + command[written.end() :]
    return command


def _within_beam(position: float, length: float) -> float:
    """Return the beam end for a position that only exceeds it by rounding."""
    return length if 0 < position - length <= 1e-9 * length else position


def _identifier(value: float | bool | str, key: str) -> str:
    if not isinstance(value, str):
        raise TypeError(f"Option {key!r} must be an identifier")
    return value


def _split_command_comment(line: str) -> tuple[str, str]:
    quote: str | None = None
    escaped = False
    for index, character in enumerate(line):
        if escaped:
            escaped = False
        elif character == "\\" and quote != "'":
            escaped = True
        elif quote is not None:
            if character == quote:
                quote = None
        elif character in ("'", '"'):
            quote = character
        elif character == "#":
            return line[:index], line[index:]
    return line, ""


def _script_line(tokens: list[str], indentation: str, comment: str = "") -> str:
    # Formulas stay readable: x=3*sin(pi/4) needs no quotes.
    command = " ".join(
        token
        if re.fullmatch(r"[A-Za-z0-9_]+=[A-Za-z0-9_.,;+*/^()πτ-]+", token)
        else shlex.quote(token)
        for token in tokens
    )
    comment_suffix = f" {comment.lstrip()}" if comment else ""
    return f"{indentation}{command}{comment_suffix}"


def _node_position(
    model: dict[str, object], node_id: str
) -> tuple[float, float, float]:
    nodes = model.get("nodes")
    if not isinstance(nodes, list):
        raise TypeError("Model nodes must be a list")
    for node in nodes:
        if isinstance(node, dict) and node.get("id") == node_id:
            x = node.get("x")
            y = node.get("y")
            z = node.get("z")
            if (
                isinstance(x, bool)
                or not isinstance(x, (int, float))
                or isinstance(y, bool)
                or not isinstance(y, (int, float))
                or isinstance(z, bool)
                or not isinstance(z, (int, float))
            ):
                raise TypeError(f"Node {node_id!r} must have numeric x, y, and z")
            return float(x), float(y), float(z)
    raise ValueError(f"Unknown node {node_id!r}")


def _beam_split_position(
    model: dict[str, object], beam: dict[str, object], node_id: str
) -> tuple[float, float] | None:
    names = [beam.get("node_start"), beam.get("node_end")]
    if not all(isinstance(name, str) for name in names):
        raise TypeError(f"Beam {beam.get('id')!r} must define its endpoint nodes")
    places = {name: _node_position(model, name) for name in names}
    (start_x, start_y, start_z), (end_x, end_y, end_z) = beam_ends(places, beam)
    node_x, node_y, node_z = _node_position(model, node_id)
    delta_x = end_x - start_x
    delta_y = end_y - start_y
    delta_z = end_z - start_z
    length = math.sqrt(delta_x**2 + delta_y**2 + delta_z**2)
    projection = (
        (node_x - start_x) * delta_x
        + (node_y - start_y) * delta_y
        + (node_z - start_z) * delta_z
    ) / (length * length)
    distance_x = node_x - start_x - projection * delta_x
    distance_y = node_y - start_y - projection * delta_y
    distance_z = node_z - start_z - projection * delta_z
    if (
        not 0 < projection < 1
        or math.sqrt(distance_x**2 + distance_y**2 + distance_z**2)
        > _BEAM_SPLIT_TOLERANCE
    ):
        return None
    return projection * length, length


def beams_at_point(
    text: str,
    x: float,
    coordinate: float,
    plane: Literal["xz", "xy"] = "xz",
    off_plane_coordinate: float = 0.0,
) -> list[str]:
    """Return beam IDs whose interior contains the given point in a view plane."""
    if plane not in ("xz", "xy"):
        raise ValueError("View plane must be 'xz' or 'xy'")
    model = compile_commands(text)
    nodes = model.get("nodes")
    beams = model.get("beams")
    if not isinstance(nodes, list) or not isinstance(beams, list):
        raise TypeError("Model nodes and beams must be lists")
    probe_id = "__split_probe__"
    node_ids = {
        node["id"]
        for node in nodes
        if isinstance(node, dict) and isinstance(node.get("id"), str)
    }
    while probe_id in node_ids:
        probe_id = f"_{probe_id}"
    probe_node = (
        {"id": probe_id, "x": x, "y": off_plane_coordinate, "z": coordinate}
        if plane == "xz"
        else {"id": probe_id, "x": x, "y": coordinate, "z": off_plane_coordinate}
    )
    point_model = {**model, "nodes": [probe_node, *nodes]}
    matches: list[str] = []
    for beam in beams:
        if not isinstance(beam, dict) or not isinstance(beam.get("id"), str):
            raise TypeError("Each model beam must have a string id")
        if _beam_split_position(point_model, beam, probe_id) is not None:
            matches.append(beam["id"])
    return matches


def _alpha_suffix(number: int) -> str:
    suffix = ""
    while number:
        number, remainder = divmod(number - 1, 26)
        suffix = chr(ord("a") + remainder) + suffix
    return suffix


def _split_beam_ids(beam_id: str, existing_ids: set[str]) -> tuple[str, str]:
    if not beam_id:
        raise ValueError("Beam IDs must not be empty")
    if beam_id[-1].isdigit():
        pair = 0
        while True:
            left = f"{beam_id}{_alpha_suffix(pair + 1)}"
            right = f"{beam_id}{_alpha_suffix(pair + 2)}"
            if left not in existing_ids and right not in existing_ids:
                return left, right
            pair += 2
    else:
        pair = 0
        while True:
            left = f"{beam_id}{pair}"
            right = f"{beam_id}{pair + 1}"
            if left not in existing_ids and right not in existing_ids:
                return left, right
            pair += 2
    raise ValueError(f"Could not find unused beam IDs for splitting {beam_id!r}")


def _split_influence_line(
    tokens: list[str], splits: dict[str, tuple[str, str, float, float]]
) -> list[str]:
    """Move an influence line or train command from split beams to their parts."""
    result = tokens.copy()
    of_section = tokens[:2] == ["influence", "section"]
    measured = splits.get(tokens[2]) if of_section else None
    if measured is not None:
        result[2] = measured[0]
    for index, token in enumerate(tokens[2:], 2):
        key, _, value = token.partition("=")
        if key == "path":
            parts = [
                part
                for beam_id in value.split(",")
                for part in (splits[beam_id][:2] if beam_id in splits else [beam_id])
            ]
            result[index] = f"path={','.join(parts)}"
        elif key == "position" and measured is not None:
            _, right_id, split_position, _ = measured
            position = option_number(value, key)
            if position > split_position:
                result[2] = right_id
                result[index] = f"position={format(position - split_position, '.15g')}"
    return result


def _influence_line_without(
    tokens: list[str], node_id: str | None, beam_ids: set[str]
) -> list[str] | None:
    """Return an influence line command without deleted parts, or None."""
    if (tokens[1] == "section" and tokens[2] in beam_ids) or (
        tokens[1] == "reaction" and tokens[2] == node_id
    ):
        return None
    result = tokens.copy()
    for index, token in enumerate(tokens[3:], 3):
        if token.startswith("path="):
            path = token.removeprefix("path=").split(",")
            remaining = [beam_id for beam_id in path if beam_id not in beam_ids]
            if not remaining:
                return None
            result[index] = f"path={','.join(remaining)}"
    return result


def _train_without(
    tokens: list[str], beams: list[dict[str, object]], beam_ids: set[str]
) -> list[str] | None:
    """Return a train command without deleted beams, or None if its path is broken."""
    result = tokens.copy()
    for index, token in enumerate(tokens[2:], 2):
        if token.startswith("path="):
            path = token.removeprefix("path=").split(",")
            path = [beam_id for beam_id in path if beam_id not in beam_ids]
            try:
                beam_chain({str(beam["id"]): beam for beam in beams}, path)
            except ValueError:
                return None
            result[index] = f"path={','.join(path)}"
    return result


def delete_beam_from_script(text: str, beam_id: str) -> str:
    """Remove a beam and its loads, imperfections, influence lines, and trains."""
    result = "\n".join(_lines_without(text, None, {beam_id}))
    compile_commands(result)
    return result


def _lines_without(text: str, node_id: str | None, beam_ids: set[str]) -> list[str]:
    """Return the script lines that do not refer to a deleted node or beam."""
    try:
        model = compile_commands(text)
    except TypeError, ValueError:
        model = {}  # An invalid script can still be repaired by deleting.
    paths = [set(item["path"]) for item in model.get("influence_lines", [])]
    influence_count = 0
    remaining: list[str] = []
    for line in text.split("\n"):
        source, comment = _split_command_comment(line)
        tokens = shlex.split(source)
        if len(tokens) >= 3 and tokens[0] == "influence":
            changed = _influence_line_without(tokens, node_id, beam_ids)
            # Without path=, all beams that carried the load may be gone.
            unloaded = influence_count < len(paths) and (
                paths[influence_count] <= beam_ids
            )
            influence_count += 1
            if changed is None or unloaded:
                continue
            if changed != tokens:
                line = _script_line(changed, "", comment)
        elif len(tokens) >= 2 and tokens[0] == "train":
            changed = _train_without(tokens, model.get("beams", []), beam_ids)
            if changed is None:
                continue
            if changed != tokens:
                line = _script_line(changed, "", comment)
        elif len(tokens) >= 2 and tokens[0] == "stage":
            changed = _stage_with(tokens, dict.fromkeys(beam_ids, ()), node_id)
            if changed != tokens:
                line = _script_line(changed, "", comment)
        elif tokens[:2] == ["design", "member"]:
            paths_of = [t.removeprefix("path=") for t in tokens if t[:5] == "path="]
            if any(beam_ids & set(path.split(",")) for path in paths_of):
                continue  # Its settings belong to the whole member.
        elif len(tokens) >= 2 and tokens[0] in ("node", "support"):
            if tokens[1] == node_id:
                continue
        elif len(tokens) >= 2 and tokens[0] == "beam":
            if tokens[1] in beam_ids:
                continue
        elif len(tokens) >= 3 and (
            (tokens[0] == "load" and tokens[1] not in ("node", "self_weight"))
            or tokens[:2] == ["imperfection", "bow"]
        ):
            if tokens[2] in beam_ids:
                continue
        elif (
            tokens[:3] == ["load", "node", node_id]
            or len(tokens) >= 4
            and tokens[0] == "spring"
            and node_id in tokens[2:4]
        ):
            continue
        remaining.append(line)
    return remaining


def split_beams_at_node(
    text: str,
    node_command: str,
    beam_ids: list[str],
    *,
    existing: bool = False,
    names: dict[str, tuple[str, str]] | None = None,
) -> str:
    """Insert a node and split selected beams, preserving their distributed loads.

    With ``existing``, the node named in ``node_command`` is in the script already.
    ``names`` sets the names of both parts of a beam.
    """
    if not beam_ids:
        raise ValueError("At least one beam must be selected for splitting")
    if len(set(beam_ids)) != len(beam_ids):
        raise ValueError("Beam IDs to split must be unique")

    separator = "" if not text or text.endswith("\n") else "\n"
    candidate_source = text if existing else f"{text}{separator}{node_command}"
    node_tokens = shlex.split(node_command)
    if len(node_tokens) < 2 or node_tokens[0] != "node":
        raise ValueError("The added command must define a node")
    node_id = node_tokens[1]
    model = compile_commands(candidate_source)
    beams = model.get("beams")
    if not isinstance(beams, list):
        raise TypeError("Model beams must be a list")
    beam_records = {
        beam["id"]: beam
        for beam in beams
        if isinstance(beam, dict) and isinstance(beam.get("id"), str)
    }
    if any(beam_id not in beam_records for beam_id in beam_ids):
        missing = next(beam_id for beam_id in beam_ids if beam_id not in beam_records)
        raise ValueError(f"Unknown beam {missing!r}")

    for beam_id in beam_ids:
        if any(beam_records[beam_id].get(flag) for flag in AXIAL_FLAGS):
            raise ValueError(
                f"Beam {beam_id!r} acts in tension or compression only and cannot "
                "be split: its inner node would be unsupported once it goes slack"
            )

    for beam_id in beam_ids:
        if "section_end" in beam_records[beam_id]:
            raise ValueError(
                f"Beam {beam_id!r} has a varying cross section and cannot be split; "
                "define the section at the new node and two beams instead"
            )

    for item in validate_imperfections(model):
        if item.get("beam") in beam_ids:
            raise ValueError(
                f"Beam {item['beam']!r} has a bow imperfection and cannot be split; "
                "remove the imperfection first"
            )

    beam_ids_in_use = set(beam_records)
    beam_ids_in_use.update(spring["id"] for spring in model.get("springs", []))
    splits: dict[str, tuple[str, str, float, float]] = {}
    for beam_id in beam_ids:
        beam = beam_records[beam_id]
        split_position = _beam_split_position(model, beam, node_id)
        if split_position is None:
            raise ValueError(f"Node {node_id!r} does not lie inside beam {beam_id!r}")
        distance, length = split_position
        if names and beam_id in names:
            left_id, right_id = names[beam_id]
        else:
            left_id, right_id = _split_beam_ids(beam_id, beam_ids_in_use)
        beam_ids_in_use.remove(beam_id)
        beam_ids_in_use.update((left_id, right_id))
        splits[beam_id] = (left_id, right_id, distance, length)

    transformed_lines: list[str] = []
    source_lines = text.split("\n")
    if existing:
        # The parts need the node, so it must be defined before the beam.
        starts = [tuple(shlex.split(line, comments=True)[:2]) for line in source_lines]
        place = starts.index(("node", node_id))
        if place > min(starts.index(("beam", beam_id)) for beam_id in beam_ids):
            node_command = source_lines.pop(place)
        else:
            node_command = ""
    node_inserted = not node_command
    found_beams: set[str] = set()
    for line in source_lines:
        source, comment = _split_command_comment(line)
        indentation = source[: len(source) - len(source.lstrip())]
        try:
            tokens = shlex.split(source)
        except ValueError as error:
            raise ValueError(
                f"Cannot split a script with invalid quoting: {error}"
            ) from error

        if len(tokens) >= 4 and tokens[0] == "beam" and tokens[1] in splits:
            beam_id = tokens[1]
            if not node_inserted:
                transformed_lines.append(node_command)
                node_inserted = True
            if beam_id in found_beams:
                raise ValueError(f"Beam command {beam_id!r} occurs more than once")
            found_beams.add(beam_id)
            left_id, right_id, _, _ = splits[beam_id]
            # Releases, springs, and offsets belong to one original beam end; the new
            # node stays rigid.
            left_options, right_options = (
                [
                    token
                    for token in tokens[4:]
                    if not token.startswith(
                        (f"release_{end}=", f"k_{end}_", f"offset_{end}=")
                    )
                ]
                for end in ("end", "start")
            )
            left_tokens = [tokens[0], left_id, tokens[2], node_id, *left_options]
            right_tokens = [tokens[0], right_id, node_id, tokens[3], *right_options]
            transformed_lines.append(_script_line(left_tokens, indentation, comment))
            transformed_lines.append(_script_line(right_tokens, indentation))
            continue

        if (
            len(tokens) >= 4
            and tokens[0] == "load"
            and tokens[1] in ("point", "distributed", "jump")
            and tokens[2] in splits
        ):
            # Write out the defaults, because the parts have other lengths.
            defaults = {"case": "default"}
            if tokens[1] == "distributed":
                defaults |= {
                    "direction": "FZ",
                    "position_start": "0",
                    "position_end": repr(splits[tokens[2]][3]),
                }
            given = {token.partition("=")[0] for token in tokens[3:]}
            tokens += [f"{k}={v}" for k, v in defaults.items() if k not in given]

        if (
            len(tokens) >= 4
            and tokens[0] == "load"
            and tokens[1] in ("point", "jump")
            and tokens[2] in splits
        ):
            beam_id = tokens[2]
            left_id, right_id, split_position, beam_length = splits[beam_id]
            options = _required(
                _parse_options(tokens[3:]),
                ("direction", "value", "position", "case"),
                ("height",),
            )
            position = _number(options["position"], "position")
            if position < -_BEAM_SPLIT_TOLERANCE or position > (
                beam_length + _BEAM_SPLIT_TOLERANCE
            ):
                raise ValueError(
                    f"Load {tokens[1]} on beam {beam_id!r} lies outside its length"
                )
            position = min(beam_length, max(0.0, position))
            load_tokens = tokens.copy()
            if position <= split_position:
                load_tokens[2] = left_id
                position_on_segment = position
            else:
                load_tokens[2] = right_id
                position_on_segment = position - split_position
            for index in range(3, len(load_tokens)):
                key, separator, _ = load_tokens[index].partition("=")
                if separator and key == "position":
                    load_tokens[index] = (
                        f"position={format(position_on_segment, '.15g')}"
                    )
            transformed_lines.append(_script_line(load_tokens, indentation, comment))
            continue

        if (
            len(tokens) >= 4
            and tokens[0] == "load"
            and tokens[1] == "distributed"
            and tokens[2] in splits
        ):
            beam_id = tokens[2]
            left_id, right_id, split_position, beam_length = splits[beam_id]
            options = _required(
                _parse_options(tokens[3:]),
                (
                    "direction",
                    "value_start",
                    "value_end",
                    "position_start",
                    "position_end",
                    "case",
                ),
                ("height", "reference"),
            )
            value_start = _number(options["value_start"], "value_start")
            value_end = _number(options["value_end"], "value_end")
            position_start = _number(options["position_start"], "position_start")
            position_end = _number(options["position_end"], "position_end")
            if position_start > position_end:
                raise ValueError(
                    f"Distributed load on beam {beam_id!r} has reversed positions"
                )
            if position_start < 0 or position_end > beam_length:
                if (
                    position_start < -_BEAM_SPLIT_TOLERANCE
                    or position_end > beam_length + _BEAM_SPLIT_TOLERANCE
                ):
                    raise ValueError(
                        f"Distributed load on beam {beam_id!r} extends beyond its length"
                    )
                original_start = position_start
                original_end = position_end
                position_start = max(0.0, position_start)
                position_end = min(beam_length, position_end)
                if original_end > original_start:
                    value_start, value_end = (
                        value_start
                        + (value_end - value_start)
                        * (position_start - original_start)
                        / (original_end - original_start),
                        value_start
                        + (value_end - value_start)
                        * (position_end - original_start)
                        / (original_end - original_start),
                    )

            def updated_load(
                source_tokens: list[str],
                target_id: str,
                start_position: float,
                end_position: float,
                start_value: float = value_start,
                end_value: float = value_end,
            ) -> list[str]:
                load_tokens = source_tokens.copy()
                load_tokens[2] = target_id
                replacements = {
                    "position_start": format(start_position, ".15g"),
                    "position_end": format(end_position, ".15g"),
                    "value_start": format(start_value, ".15g"),
                    "value_end": format(end_value, ".15g"),
                }
                for index in range(3, len(load_tokens)):
                    key, separator, _ = load_tokens[index].partition("=")
                    if separator and key in replacements:
                        load_tokens[index] = f"{key}={replacements[key]}"
                return load_tokens

            if position_end <= split_position:
                transformed_lines.append(
                    _script_line(
                        updated_load(tokens, left_id, position_start, position_end),
                        indentation,
                        comment,
                    )
                )
            elif position_start >= split_position:
                transformed_lines.append(
                    _script_line(
                        updated_load(
                            tokens,
                            right_id,
                            max(0.0, position_start - split_position),
                            max(0.0, position_end - split_position),
                        ),
                        indentation,
                        comment,
                    )
                )
            else:
                value_at_split = value_start + (value_end - value_start) * (
                    (split_position - position_start) / (position_end - position_start)
                )
                transformed_lines.append(
                    _script_line(
                        updated_load(
                            tokens,
                            left_id,
                            position_start,
                            split_position,
                            value_start,
                            value_at_split,
                        ),
                        indentation,
                        comment,
                    )
                )
                transformed_lines.append(
                    _script_line(
                        updated_load(
                            tokens,
                            right_id,
                            0.0,
                            position_end - split_position,
                            value_at_split,
                            value_end,
                        ),
                        indentation,
                    )
                )
            continue

        if (
            len(tokens) >= 4
            and tokens[0] == "load"
            and f"beam_{tokens[1]}" in STRAIN_LOADS
            and tokens[2] in splits
        ):
            for part_id, note in zip(splits[tokens[2]][:2], (comment, "")):
                part_tokens = [*tokens[:2], part_id, *tokens[3:]]
                transformed_lines.append(_script_line(part_tokens, indentation, note))
            continue

        if len(tokens) >= 3 and tokens[0] in ("influence", "train", "design"):
            changed = _split_influence_line(tokens, splits)
            if changed != tokens:
                transformed_lines.append(_script_line(changed, indentation, comment))
                continue

        if len(tokens) >= 2 and tokens[0] == "stage":
            parts = {name: split[:2] for name, split in splits.items()}
            changed = _stage_with(tokens, parts)
            if changed != tokens:
                transformed_lines.append(_script_line(changed, indentation, comment))
                continue

        transformed_lines.append(line)

    if found_beams != set(beam_ids):
        missing = sorted(set(beam_ids) - found_beams)
        raise ValueError(f"No command found for beam(s): {', '.join(missing)}")
    transformed = "\n".join(transformed_lines)
    compile_commands(transformed)
    return transformed


def delete_support_from_script(text: str, node_id: str) -> str:
    """Remove the support command attached to a node."""
    model = compile_commands(text)
    supports = model.get("supports")
    if not isinstance(supports, list) or not any(
        isinstance(support, dict) and support.get("node") == node_id
        for support in supports
    ):
        raise ValueError(f"No support found at node {node_id!r}")

    remaining_lines: list[str] = []
    for line in text.split("\n"):
        source, comment = _split_command_comment(line)
        tokens = shlex.split(source)
        if len(tokens) >= 2 and tokens[0] == "support" and tokens[1] == node_id:
            continue
        if tokens[:3] == ["influence", "reaction", node_id]:
            continue
        if len(tokens) >= 2 and tokens[0] == "stage":
            changed = _stage_with(tokens, {}, node_id)
            if changed != tokens:
                line = _script_line(changed, "", comment)
        remaining_lines.append(line)
    result = "\n".join(remaining_lines)
    compile_commands(result)
    return result


def delete_node_from_script(text: str, node_id: str) -> str:
    """Remove a node, its connected beams, their loads, and attached support."""
    model = compile_commands(text)
    nodes = model.get("nodes")
    beams = model.get("beams")
    if not isinstance(nodes, list) or not isinstance(beams, list):
        raise TypeError("Model nodes and beams must be lists")
    if not any(isinstance(node, dict) and node.get("id") == node_id for node in nodes):
        raise ValueError(f"Node {node_id!r} not found")

    deleted_beam_ids = {
        beam["id"]
        for beam in beams
        if isinstance(beam, dict)
        and isinstance(beam.get("id"), str)
        and node_id in (beam.get("node_start"), beam.get("node_end"))
    }
    result = "\n".join(_lines_without(text, node_id, deleted_beam_ids))
    compile_commands(result)
    return result


def _record(
    records: list[dict[str, object]], record: dict[str, object], id_key: str = "id"
) -> None:
    if any(item.get(id_key) == record.get(id_key) for item in records):
        raise ValueError(f"Duplicate identifier {record[id_key]!r}")
    records.append(record)


class CommandScript:
    """Build a model by replaying the commands in a MyFEM script."""

    def __init__(self) -> None:
        self._data: dict[str, object] = {
            "format_version": FORMAT_VERSION,
            "units": "SI",
            "dimension": 3,
            "view_plane": "xz",
        }
        self._view_plane: Literal["xz", "xy"] = "xz"
        self._materials: list[dict[str, object]] = []
        self._sections: list[dict[str, object]] = []
        self._nodes: list[dict[str, object]] = []
        self._beams: list[dict[str, object]] = []
        self._supports: list[dict[str, object]] = []
        self._loads: list[dict[str, object]] = []
        self._load_combinations: list[dict[str, object]] = []
        self._precision: dict[str, object] | None = None
        self._precision_options: set[str] = set()
        self._model_declared = False
        self._convention_declared = False
        self._analysis: dict[str, object] | None = None
        self._imperfections: list[dict[str, object]] = []
        self._influence_lines: list[dict[str, object]] = []
        self._trains: list[dict[str, object]] = []
        self._envelopes: list[dict[str, object]] = []
        self._stages: list[dict[str, object]] = []
        self._background: dict[str, object] | None = None
        self._design: dict[str, object] = {}
        self._profile_commands: dict[str, list[str]] = {}
        self._springs: list[dict[str, object]] = []

    def execute(self, line: str) -> None:
        """Execute one command line."""
        tokens = shlex.split(line, comments=True)
        if not tokens:
            return

        command, *args = tokens
        if command == "model":
            self._model(args)
        elif command == "material":
            self._material(args)
        elif command == "section":
            self._section(args)
        elif command == "node":
            self._node(args)
        elif command == "beam":
            self._beam(args)
        elif command == "spring":
            self._spring(args)
        elif command == "support":
            self._support(args)
        elif command == "load":
            self._load(args)
        elif command == "combination":
            self._combination(args)
        elif command == "precision":
            self._set_precision(args)
        elif command == "imperfection":
            self._imperfection(args)
        elif command == "convention":
            self._convention(args)
        elif command == "influence":
            self._influence(args)
        elif command == "train":
            self._train(args)
        elif command == "envelope":
            self._envelope(args)
        elif command == "stage":
            self._stage(args)
        elif command == "analysis":
            self._set_analysis(args)
        elif command == "design":
            self._set_design(args)
        elif command == "background":
            self._set_background(args)
        else:
            raise ValueError(f"Unknown command {command!r}")

    def _model(self, args: list[str]) -> None:
        if self._model_declared:
            raise ValueError("The model declaration may only appear once")
        if self._nodes or self._beams:
            raise ValueError(
                "The model declaration must precede node and beam commands"
            )
        if len(args) == 1 and args[0].lower() == "ruckzuck":
            # The settings of the program RuckZuck: tension is positive, and positive
            # shear forces are drawn on the side of the reference fiber.
            conventions = self._data.setdefault("conventions", {"axial": "tension"})
            conventions["shear_drawing"] = "axes"
            self._view_plane = "xz"
        elif len(args) == 1 and args[0].lower() == "iq100":
            # The settings of the program IQ 100: the diagrams have its signs and sides.
            conventions = self._data.setdefault("conventions", {"axial": "tension"})
            conventions["signs"] = "IQ100"
            self._view_plane = "xy"
        elif args[:1] in (["2D"], ["3D"]) and args[1:] in (
            ["xz", "x=right", "z=down"],
            ["x=right", "z=down"],
        ):
            self._view_plane = "xz"
        elif args[:1] in (["2D"], ["3D"]) and args[1:] in (
            ["xy", "x=right", "y=up"],
            ["x=right", "y=up"],
        ):
            self._view_plane = "xy"
        else:
            raise ValueError(
                "model syntax: model 2D x=right z=down, "
                "model 2D x=right y=up, model 3D x=right z=down, "
                "model 3D x=right y=up, model RuckZuck, or model IQ100"
            )
        self._data["view_plane"] = self._view_plane
        self._model_declared = True
        # The web of a profile lies in the plane of the view, which was not yet known.
        for index, section in enumerate(self._sections):
            if "profile" in section:
                commands = self._profile_commands[str(section["id"])]
                self._sections[index] = self._read_section(commands)

    def _material(self, args: list[str]) -> None:
        if not args:
            raise ValueError("material requires an identifier")
        options = _required(
            _parse_options(args[1:]),
            ("E", "G", "nu", "rho"),
            ("alpha", "f_y", "timber", *TIMBER_STRENGTHS),
        )
        material: dict[str, object] = {"id": args[0]}
        material.update(
            {key: _number(options[key], key) for key in ("E", "G", "nu", "rho")}
        )
        for key in ("alpha", "f_y", *TIMBER_STRENGTHS):
            if key in options:
                material[key] = _number(options[key], key)
        if "timber" in options:
            material["timber"] = options["timber"]
        validate_timber(material)
        validate_thermal_expansion(material)
        validate_strength(material, "Material", ("f_y",))
        _record(self._materials, material)

    def _section(self, args: list[str]) -> None:
        if not args:
            raise ValueError("section requires an identifier")
        section = self._read_section(args)
        _record(self._sections, section)
        if "profile" in section:
            self._profile_commands[args[0]] = args

    def _read_section(self, args: list[str]) -> dict[str, object]:
        options = _parse_options(args[1:])
        section: dict[str, object] = {"id": args[0]}
        optional = ("I_w", *SHEAR_AREAS, *_MODULI_OPTIONS)
        if "shape" in options:
            kind = options["shape"]
            shape = shape_from_options(kind, options)
            bars = BAR_FIELDS if kind == "circle" else ()
            _required(
                options,
                ("shape", *SHAPE_FIELDS[kind]),
                _SECTION_VALUES + optional + bars,
            )
            section.update(shape=shape, **shape_properties(shape))
        elif "profile" in options:
            _required(options, ("profile",), _SECTION_VALUES + optional)
            name = str(options["profile"])
            if name not in PROFILE_NAMES:
                validate_profile({**section, "profile": name})
            section.update(profile=name, **profile_values(name, self._view_plane))
        else:
            _required(options, _SECTION_VALUES, optional)
        # Given values replace those of the shape.
        for key in _SECTION_VALUES + optional:
            if key in options:
                section[key] = _number(options[key], key)
        if "shape" in options and "A" in options and "A_web" not in options:
            section.pop("A_web", None)
        validate_profile(section)
        validate_warping_constant(section)
        validate_shear_areas(section)
        validate_strength(section, "Section", _MODULI_OPTIONS)
        return section

    def _node(self, args: list[str]) -> None:
        if not args:
            raise ValueError("node requires an identifier")
        required_axes = ("x", "z") if self._view_plane == "xz" else ("x", "y")
        optional_axes = ("y",) if self._view_plane == "xz" else ("z",)
        options = _required(
            _parse_options(args[1:]), required_axes, (*optional_axes, "hinge")
        )
        hinge = options.get("hinge", False)
        if not isinstance(hinge, bool):
            raise TypeError("Option 'hinge' must be true or false")
        node: dict[str, object] = {"id": args[0]}
        node["x"] = _number(options["x"], "x")
        node["y"] = _number(options.get("y", 0.0), "y")
        node["z"] = _number(options.get("z", 0.0), "z")
        if hinge:
            node["hinge"] = True
        existing = next(
            (item for item in self._nodes if item.get("id") == args[0]), None
        )
        if existing is not None:
            if existing == node:
                return
            raise ValueError(
                f"Node {args[0]!r} is already defined with different coordinates or hinge"
            )
        _record(self._nodes, node)

    def _beam(self, args: list[str]) -> None:
        if len(args) < 3:
            raise ValueError("beam syntax: beam ID NODE_START NODE_END key=value...")
        options = _required(
            _parse_options(args[3:]),
            (),
            (
                "material",
                "section",
                *_VARYING_OPTIONS,
                *_RELEASE_OPTIONS,
                *AXIAL_FLAGS,
                *_BEDDING_OPTIONS,
                *_HINGE_SPRING_OPTIONS,
                *_OFFSET_OPTIONS,
            ),
        )
        offsets = {
            key: [option_number(part, key) for part in value.split(",")]
            for key, _, value in (token.partition("=") for token in args[3:])
            if key in _OFFSET_OPTIONS
        }
        if any(len(offset) != 3 for offset in offsets.values()):
            raise ValueError("An offset needs three numbers x,y,z, such as 0,0,0.2")
        ends = {"node_start": args[1], "node_end": args[2], **offsets}
        places = {
            name: tuple(
                _number(self._find(self._nodes, name, "node")[axis], axis)
                for axis in ("x", "y", "z")
            )
            for name in args[1:3]
        }
        length = math.dist(*beam_ends(places, ends))
        if length == 0:
            raise ValueError("Beam endpoints must be different")
        material = _identifier(options.get("material", "default"), "material")
        section = _identifier(options.get("section", "default"), "section")
        material_is_default = material == "default"
        section_is_default = section == "default"
        material = self._resolve_property(
            self._materials, material, "material", _DEFAULT_MATERIAL
        )
        section = self._resolve_property(
            self._sections, section, "section", _DEFAULT_SECTION
        )
        beam = {
            "id": args[0],
            "node_start": args[1],
            "node_end": args[2],
            "length": length,
            "material": material,
            "section": section,
        }
        if material_is_default:
            beam["material_was_default"] = True
        if section_is_default:
            beam["section_was_default"] = True
        if "section_end" in options:
            beam["section_end"] = _identifier(options["section_end"], "section_end")
        if "sections_between" in options:
            names = _identifier(options["sections_between"], "sections_between")
            beam["sections_between"] = names.split(",")
        for option_name, field in _RELEASE_OPTIONS.items():
            if option_name in options:
                requested = _identifier(options[option_name], option_name).split(",")
                unknown = [dof for dof in requested if dof not in LOCAL_DOFS]
                if unknown:
                    raise ValueError(
                        f"Option {option_name!r} accepts the local directions "
                        f"{', '.join(LOCAL_DOFS)}; got {unknown[0]!r}"
                    )
                if len(set(requested)) != len(requested):
                    raise ValueError(f"Option {option_name!r} repeats a direction")
                beam[field] = [dof for dof in LOCAL_DOFS if dof in requested]
        for flag in AXIAL_FLAGS:
            value = options.get(flag, False)
            if not isinstance(value, bool):
                raise TypeError(f"Option {flag!r} must be true or false")
            if value:
                beam[flag] = True
        bedding = {
            key.removeprefix("bedding_"): _number(options[key], key)
            for key in _BEDDING_OPTIONS
            if key in options
        }
        if bedding:
            beam["bedding"] = bedding
        for end in ENDS:
            springs = {
                dof: _number(options[f"k_{end}_{dof}"], f"k_{end}_{dof}")
                for dof in LOCAL_DOFS
                if f"k_{end}_{dof}" in options
            }
            if springs:
                beam[f"springs_{end}"] = springs
        beam.update({key: offset for key, offset in offsets.items() if any(offset)})
        validate_beam_options(beam)
        validate_beam_connections(beam)
        existing = next(
            (item for item in self._beams if item.get("id") == args[0]), None
        )
        if existing is not None:
            if existing == beam:
                return
            raise ValueError(
                f"Beam {args[0]!r} is already defined with different endpoints or properties"
            )
        _record(self._beams, beam)

    def _spring(self, args: list[str]) -> None:
        if len(args) < 4 or any("=" in name for name in args[:3]):
            raise ValueError("spring syntax: spring ID NODE_START NODE_END k_DZ=5E6")
        options = _required(_parse_options(args[3:]), (), _COUPLING_OPTIONS)
        for node in args[1:3]:
            self._find(self._nodes, node, "node")
        spring = {
            "id": args[0],
            "node_start": args[1],
            "node_end": args[2],
            "springs": {
                key: _number(options[f"k_{key}"], f"k_{key}")
                for key in COUPLING_KEYS
                if f"k_{key}" in options
            },
        }
        _record(self._springs, spring)

    def _support(self, args: list[str]) -> None:
        if not args:
            raise ValueError("support requires a node identifier")
        required_dofs = (
            ("DX", "DZ", "RY") if self._view_plane == "xz" else ("DX", "DY", "RZ")
        )
        options = _required(
            _parse_options(args[1:]),
            required_dofs,
            tuple(
                dof
                for dof in ("DX", "DY", "DZ", "RX", "RY", "RZ")
                if dof not in required_dofs
            )
            + tuple(
                f"{prefix}{dof}"
                for prefix in _SUPPORT_VALUE_OPTIONS
                for dof in GLOBAL_DOFS
            ),
        )
        self._find(self._nodes, args[0], "node")
        dofs = {
            key: options.get(key, True) for key in ("DX", "DY", "DZ", "RX", "RY", "RZ")
        }
        if any(not isinstance(value, bool) for value in dofs.values()):
            raise ValueError("Support options must be true or false")
        support: dict[str, object] = {"node": args[0], **dofs}
        for prefix, field in _SUPPORT_VALUE_OPTIONS.items():
            values = {
                dof: _number(options[f"{prefix}{dof}"], f"{prefix}{dof}")
                for dof in GLOBAL_DOFS
                if f"{prefix}{dof}" in options
            }
            if values:
                support[field] = values
        validate_support_options(support)
        existing = next(
            (item for item in self._supports if item.get("node") == args[0]),
            None,
        )
        if existing is not None:
            if existing == support:
                return
            raise ValueError(
                f"Support at node {args[0]!r} is already defined with different restraints"
            )
        _record(self._supports, support, "node")

    def _self_weight(self, args: list[str]) -> None:
        options = _required(_parse_options(args), (), ("direction", "factor", "case"))
        # Gravity acts along +z in the x-z view (z down) and -y in the x-y view.
        downward = ("FZ", 1.0) if self._view_plane == "xz" else ("FY", -1.0)
        direction = _identifier(options.get("direction", downward[0]), "direction")
        default_factor = downward[1] if direction == downward[0] else 1.0
        self._loads.append(
            {
                "type": "self_weight",
                "direction": direction,
                "factor": _number(options.get("factor", default_factor), "factor"),
                "case": _identifier(options.get("case", "default"), "case"),
            }
        )

    def _strain_load(self, kind: str, beam_id: str, args: list[str]) -> None:
        keys = STRAIN_LOADS[f"beam_{kind}"]
        options = _required(
            _parse_options(args),
            ("value",) if kind == "prestress" else (),
            ("case",) if kind == "prestress" else (*keys, "case"),
        )
        if not set(keys) & set(options):
            raise ValueError(
                "A temperature load needs uniform=, gradient_y=, or gradient_z="
            )
        self._find(self._beams, beam_id, "beam")
        load: dict[str, object] = {"type": f"beam_{kind}", "beam": beam_id}
        load.update({key: _number(options.get(key, 0.0), key) for key in keys})
        load["case"] = _identifier(options.get("case", "default"), "case")
        self._loads.append(load)

    def _convention(self, args: list[str]) -> None:
        if self._convention_declared:
            raise ValueError("The convention command may only appear once")
        options = _required(_parse_options(args), ("axial",))
        self._data.setdefault("conventions", {})["axial"] = options["axial"]
        validate_conventions(self._data)
        self._convention_declared = True

    def _influence(self, args: list[str]) -> None:
        kind = args[0] if args else ""
        if kind not in ("section", "reaction") or len(args) < 2:
            raise ValueError(
                "influence syntax: influence section BEAM component=My position=... "
                "or influence reaction NODE component=FZ"
            )
        required = ("component", "position") if kind == "section" else ("component",)
        options = _required(
            _parse_options(args[2:]), required, ("direction", "factor", "path")
        )
        downward = ("FZ", 1.0) if self._view_plane == "xz" else ("FY", -1.0)
        direction = _identifier(options.get("direction", downward[0]), "direction")
        default_factor = downward[1] if direction == downward[0] else 1.0
        line: dict[str, object] = {
            "type": kind,
            "beam" if kind == "section" else "node": args[1],
            "component": _SHEAR_ALIASES.get(options["component"], options["component"])
            if kind == "section"
            else _identifier(options["component"], "component"),
            "direction": direction,
            "factor": _number(options.get("factor", default_factor), "factor"),
        }
        if kind == "section":
            line["position"] = _number(options["position"], "position")
        if "path" in options:
            # Beam names may look like numbers, so use the text and not the value.
            text = next(token for token in args[2:] if token.startswith("path="))
            line["path"] = text.removeprefix("path=").split(",")
        self._influence_lines.append(line)

    def _train(self, args: list[str]) -> None:
        if not args or "=" in args[0]:
            raise ValueError(
                "train syntax: train ID path=B1,B2 axles=100E3,100E3 spacing=1.2"
            )
        options = _required(
            _parse_options(args[1:]),
            ("path", "axles"),
            ("spacing", "steps", "direction"),
        )
        # Beam names may look like numbers, so use the text and not the value.
        texts = dict(token.split("=", 1) for token in args[1:])
        downward = "FZ" if self._view_plane == "xz" else "FY"
        axles, spacing = (
            [option_number(text, key) for text in texts[key].split(",")]
            if key in texts
            else []
            for key in ("axles", "spacing")
        )
        if len(spacing) == 1:
            spacing *= len(axles) - 1
        steps = _number(options.get("steps", DEFAULT_STEPS), "steps")
        if steps != int(steps):
            raise ValueError("The number of steps must be an integer")
        train = {
            "id": args[0],
            "path": texts["path"].split(","),
            "axles": axles,
            "spacing": spacing,
            "steps": int(steps),
            "direction": _identifier(options.get("direction", downward), "direction"),
        }
        _record(self._trains, train)

    def _envelope(self, args: list[str]) -> None:
        if len(args) < 2 or "=" in args[0]:
            raise ValueError("envelope syntax: envelope ID CASE=FACTOR CASE=MIN..MAX")
        _parse_options(args[1:])  # Rejects missing values and repeated names.
        terms = []
        for token in args[1:]:
            names, value = token.split("=", 1)
            smallest, separator, largest = value.partition("..")
            low = option_number(smallest, names)
            high = option_number(largest, names) if separator else low
            terms.append({"cases": names.split("|"), "min": low, "max": high})
        _record(self._envelopes, {"id": args[0], "terms": terms})

    def _stage(self, args: list[str]) -> None:
        if not args or "=" in args[0]:
            raise ValueError(
                "stage syntax: stage ID [beams=B1,B2] [supports=N1] "
                "[removed_beams=B3] [removed_supports=N2] [CASE=FACTOR]"
            )
        _parse_options(args[1:])  # Rejects missing values and repeated names.
        stage: dict[str, object] = {"id": args[0], "cases": {}}
        for token in args[1:]:
            name, text = token.split("=", 1)
            if name in STAGE_LISTS:
                stage[name] = text.split(",")
            else:
                stage["cases"][name] = option_number(text, name)
        _record(self._stages, stage)

    def _influence_path(self, direction: object) -> list[str]:
        """Return all beams perpendicular to the moving load."""
        axis = {"FX": "x", "FY": "y", "FZ": "z"}.get(str(direction))
        if axis is None:
            raise ValueError("The moving load direction must be FX, FY, or FZ")
        nodes = {n["id"]: (n["x"], n["y"], n["z"]) for n in self._nodes}
        ends = {str(beam["id"]): beam_ends(nodes, beam) for beam in self._beams}
        index = "xyz".index(axis)
        path = [
            str(beam["id"])
            for beam in self._beams
            for start, end in [ends[str(beam["id"])]]
            if abs(end[index] - start[index]) <= 1e-6 * beam["length"]
        ]
        if not path:
            raise ValueError(
                "No beam is perpendicular to the moving load; name the loaded beams "
                "with path=BEAM,BEAM"
            )
        return path

    def _load(self, args: list[str]) -> None:
        if args and args[0] == "self_weight":
            self._self_weight(args[1:])
            return
        if len(args) < 2:
            raise ValueError(_LOAD_SYNTAX)
        load_type = args[0]
        if f"beam_{load_type}" in STRAIN_LOADS:
            self._strain_load(load_type, args[1], args[2:])
            return
        if load_type == "jump":
            options = _required(
                _parse_options(args[2:]), ("direction", "value", "position"), ("case",)
            )
            beam = self._find(self._beams, args[1], "beam")
            position = _number(options["position"], "position")
            self._loads.append(
                {
                    "type": JUMP_LOAD,
                    "beam": args[1],
                    "direction": _identifier(options["direction"], "direction"),
                    "value": _number(options["value"], "value"),
                    "position": _within_beam(position, float(beam["length"])),
                    "case": _identifier(options.get("case", "default"), "case"),
                }
            )
            return
        if load_type == "node":
            options = _required(
                _parse_options(args[2:]), ("direction", "value", "case")
            )
            self._find(self._nodes, args[1], "node")
            direction = _identifier(options["direction"], "direction")
            if direction not in ("FX", "FY", "FZ", "MX", "MY", "MZ"):
                raise ValueError("Nodal load direction must be a force or moment axis")
            load = {
                "type": "node",
                "node": args[1],
                "direction": direction,
                "value": _number(options["value"], "value"),
                "case": _identifier(options["case"], "case"),
            }
            self._loads.append(load)
            return

        if load_type == "point":
            options = _required(
                _parse_options(args[2:]),
                ("direction", "value", "position"),
                ("case", "height"),
            )
            beam = self._find(self._beams, args[1], "beam")
            direction = _identifier(options["direction"], "direction")
            if direction not in ("FX", "FY", "FZ", "MX", "MY", "MZ"):
                raise ValueError("Point load direction must be a force or moment axis")
            length = float(beam["length"])
            position = _within_beam(_number(options["position"], "position"), length)
            if position < 0 or position > length:
                raise ValueError(
                    f"Point load position on beam {args[1]!r} must be between "
                    f"0 and {beam['length']} m"
                )
            load = {
                "type": "beam_point",
                "beam": args[1],
                "direction": direction,
                "value": _number(options["value"], "value"),
                "position": position,
                "case": _identifier(options.get("case", "default"), "case"),
            }
            if "height" in options:
                load["height"] = _number(options["height"], "height")
            validate_load_height(load)
            self._loads.append(load)
            return

        if load_type != "distributed":
            raise ValueError(_LOAD_SYNTAX)
        options = _required(
            _parse_options(args[2:]),
            ("value_start", "value_end"),
            (
                *("direction", "reference", "position_start", "position_end"),
                *("case", "height"),
            ),
        )
        beam = self._find(self._beams, args[1], "beam")
        direction = _identifier(options.get("direction", "FZ"), "direction")
        case = _identifier(options.get("case", "default"), "case")
        load: dict[str, object] = {
            "type": "beam_distributed",
            "beam": args[1],
            "direction": direction,
        }
        reference = options.get("reference", "beam")
        if reference != "beam":
            load["reference"] = reference
        validate_distributed_load(load)
        for key in ("value_start", "value_end"):
            load[key] = _number(options[key], key)
        load["position_start"] = _number(
            options.get("position_start", 0.0), "position_start"
        )
        length = float(beam["length"])
        load["position_end"] = _within_beam(
            _number(options.get("position_end", length), "position_end"), length
        )
        load["case"] = case
        if "height" in options:
            load["height"] = _number(options["height"], "height")
        validate_load_height(load)
        self._loads.append(load)

    def _imperfection(self, args: list[str]) -> None:
        kinds = {"sway": ("direction",), "bow": ("direction",), "mode": ("number",)}
        kind = args[0] if args else ""
        if kind not in kinds or (kind == "bow" and len(args) < 2):
            raise ValueError(
                "imperfection syntax: imperfection sway, imperfection bow BEAM, "
                "or imperfection mode"
            )
        options = _required(
            _parse_options(args[2 if kind == "bow" else 1 :]),
            ("value", *kinds[kind]),
            ("combination",),
        )
        item: dict[str, object] = {"type": kind}
        if kind == "bow":
            item["beam"] = args[1]
        if kind == "mode":
            number = _number(options["number"], "number")
            if not number.is_integer():
                raise ValueError("The buckling mode number must be an integer")
            item["number"] = int(number)
        else:
            item["direction"] = _identifier(options["direction"], "direction")
        item["value"] = _number(options["value"], "value")
        if "combination" in options:
            item["combination"] = _identifier(options["combination"], "combination")
        self._imperfections.append(item)

    def _combination(self, args: list[str]) -> None:
        if not args:
            raise ValueError("combination requires an identifier")
        cases = _parse_options(args[1:])
        if not cases:
            raise ValueError("combination requires at least one load case factor")
        factors = {case: _number(value, case) for case, value in cases.items()}
        combination = {"id": args[0], "cases": factors}
        _record(self._load_combinations, combination)

    def _set_precision(self, args: list[str]) -> None:
        options = _required(_parse_options(args), (), ("absolute", "relative"))
        if not options:
            raise ValueError("precision requires absolute= and/or relative=")
        duplicates = self._precision_options.intersection(options)
        if duplicates:
            raise ValueError(
                f"Precision option(s) specified more than once: "
                f"{', '.join(sorted(duplicates))}"
            )

        if self._precision is None:
            self._precision = {
                "absolute": 0.0,
                "relative": 1e-12,
                "defaulted": False,
            }
        for key, value in options.items():
            number = _number(value, key)
            if number < 0:
                raise ValueError(f"Precision option {key!r} must not be negative")
            self._precision[key] = number
        self._precision_options.update(options)

    def _set_background(self, args: list[str]) -> None:
        if self._background is not None:
            raise ValueError("Only one background image is possible")
        if not args or "=" in args[0]:
            raise ValueError("background requires an image file")
        vertical = "z" if self._view_plane == "xz" else "y"
        options = _required(
            _parse_options(args[1:]), ("x", vertical, "width"), ("opacity",)
        )
        self._background = {
            "file": args[0],
            **{key: _number(value, key) for key, value in options.items()},
        }

    def _set_design(self, args: list[str]) -> None:
        kind = args[0] if args else ""
        if kind == "member":
            options = _required(_parse_options(args[1:]), ("path",), MEMBER_OPTIONS)
            path = next(token for token in args[1:] if token.startswith("path="))
            member: dict[str, object] = {"path": path.removeprefix("path=").split(",")}
            member |= {
                key: _number(options[key], key)
                for key in MEMBER_OPTIONS
                if key in options
            }
            self._design.setdefault("members", []).append(member)
            return
        if kind != "options":
            raise ValueError(
                "design syntax: design options key=value... or design member path=B1,B2 "
                "key=value..."
            )
        if set(self._design) - {"members"}:
            raise ValueError("The command design options may only appear once")
        options = _required(
            _parse_options(args[1:]),
            (),
            (*NUMBER_OPTIONS, "annex", "service", "durations"),
        )
        if not options:
            raise ValueError("design options needs at least one option")
        for key in NUMBER_OPTIONS:
            if key in options:
                self._design[key] = _number(options[key], key)
        if "annex" in options:
            self._design["annex"] = str(options["annex"])
        if "service" in options:
            text = next(token for token in args[1:] if token.startswith("service="))
            self._design["service"] = text.removeprefix("service=").split(",")
        if "durations" in options:
            text = next(token for token in args[1:] if token.startswith("durations="))
            self._design["durations"] = parse_durations(text.removeprefix("durations="))

    def _set_analysis(self, args: list[str]) -> None:
        if self._analysis is not None:
            raise ValueError("The analysis command may only appear once")
        options = _required(
            _parse_options(args),
            (),
            ("order", "buckling", "vibration", "mass", "plastic", "solver"),
        )
        if not options:
            raise ValueError(
                "The analysis command needs order=1|2|3, buckling=<modes>, "
                "vibration=<modes>, plastic=true, or solver=pynite|analytic"
            )
        order = _number(options.get("order", 1.0), "order")
        modes = _number(options.get("buckling", 0.0), "buckling")
        if order not in (1, 2, 3):
            raise ValueError("Analysis order must be 1, 2, or 3")
        if not modes.is_integer():
            raise ValueError("The number of buckling modes must be an integer")
        self._analysis = {"order": int(order)}
        if modes:
            self._analysis["buckling_modes"] = int(modes)
        frequencies = _number(options.get("vibration", 0.0), "vibration")
        if not frequencies.is_integer():
            raise ValueError("The number of natural frequencies must be an integer")
        if frequencies:
            self._analysis["vibration_modes"] = int(frequencies)
        if "mass" in options:
            # Names of combinations may look like numbers, so use the text.
            text = next(token for token in args if token.startswith("mass="))
            self._analysis["mass"] = text.removeprefix("mass=")
        plastic = options.get("plastic", False)
        if not isinstance(plastic, bool):
            raise TypeError("Option 'plastic' must be true or false")
        if plastic:
            self._analysis["plastic"] = True
        # Without this option, the GUI may use the solver of its preferences.
        if "solver" in options:
            self._analysis["solver"] = _identifier(options["solver"], "solver")

    @classmethod
    def _resolve_property(
        cls,
        records: list[dict[str, object]],
        identifier: str,
        kind: str,
        fallback: dict[str, float],
    ) -> str:
        if identifier != "default":
            cls._find(records, identifier, kind)
            return identifier

        if any(record.get("id") == "default" for record in records):
            return "default"
        if not records:
            _record(
                records,
                {"id": "default", **fallback, "auto_generated": True},
            )
            return "default"
        if len(records) == 1:
            return _identifier(records[0]["id"], kind)
        return _identifier(records[0]["id"], kind)

    @staticmethod
    def _find(
        records: list[dict[str, object]], identifier: str, kind: str
    ) -> dict[str, object]:
        for record in records:
            if record.get("id") == identifier:
                return record
        raise ValueError(f"Unknown {kind} {identifier!r}")

    def to_dict(self) -> dict[str, object]:
        """Return the model data generated by the commands."""
        combinations = self._load_combinations
        if not combinations and not self._envelopes and not self._stages:
            load_cases = {str(load["case"]) for load in self._loads}
            other_cases = sorted(load_cases - {"default"})
            if other_cases:
                raise ValueError(
                    "No load combination is defined. The default SLS "
                    "combination can only be generated for load case 'default'; "
                    f"found: {', '.join(other_cases)}"
                )
            combinations = [
                {
                    "id": "SLS",
                    "cases": {"default": 1.0},
                    "generated_default": True,
                }
            ]
        for load in self._loads:
            if load["type"] == "self_weight":
                validate_self_weight(load, self._beams, self._sections)
        model = {
            **self._data,
            "materials": self._materials,
            "sections": self._sections,
            "nodes": self._nodes,
            "beams": self._beams,
            "supports": self._supports,
            "loads": self._loads,
            "load_combinations": combinations,
            "precision": self._precision
            or {"absolute": 0.0, "relative": 1e-12, "defaulted": True},
        }
        # First order is the default and stays implicit in the JSON file.
        if self._analysis not in (None, {"order": 1}):
            model["analysis"] = self._analysis
        if self._springs:
            model["springs"] = self._springs
        validate_connections(model)
        analysis_order(model)
        analysis_solver(model)
        buckling_mode_count(model)
        vibration_mode_count(model)
        if self._imperfections:
            model["imperfections"] = self._imperfections
        validate_imperfections(model)
        validate_beddings(model)
        validate_varying_sections(model)
        validate_strain_loads(model)
        if self._influence_lines:
            model["influence_lines"] = [
                line
                if "path" in line
                else {**line, "path": self._influence_path(line["direction"])}
                for line in self._influence_lines
            ]
        validate_influence_lines(model)
        if self._trains:
            model["trains"] = self._trains
        if self._envelopes:
            model["envelopes"] = self._envelopes
        validate_envelopes(model)
        if self._stages:
            model["stages"] = self._stages
        validate_stages(model)
        if self._design:
            model["design"] = self._design
        validate_design(model)
        plastic_analysis(model)
        # Again, because it does not support everything that was added since.
        analysis_solver(model)
        if self._background is not None:
            model["background"] = self._background
        validate_background(model)
        with_node_hinges(model)  # Rejects moments that no beam can take.
        return model


def compile_commands(text: str, source_name: str = "<commands>") -> dict[str, object]:
    """Compile command text into a MyFEM model dictionary."""
    script = CommandScript()
    for line_number, line in enumerate(text.splitlines(), 1):
        tokens = shlex.split(line, comments=True)
        if tokens and tokens[0] in ("material", "section"):
            try:
                script.execute(line)
            except (TypeError, ValueError) as error:
                raise ValueError(f"{source_name}:{line_number}: {error}") from error

    for line_number, line in enumerate(text.splitlines(), 1):
        tokens = shlex.split(line, comments=True)
        if tokens and tokens[0] in ("material", "section"):
            continue
        try:
            script.execute(line)
        except (TypeError, ValueError) as error:
            raise ValueError(f"{source_name}:{line_number}: {error}") from error
    try:
        return script.to_dict()
    except (TypeError, ValueError) as error:
        raise ValueError(f"{source_name}: {error}") from error


def compile_script(source: Path) -> dict[str, object]:
    """Compile a command script file into a MyFEM model dictionary."""
    return compile_commands(source.read_text(encoding="utf-8"), source_name=str(source))


def model_to_commands(data: object) -> str:
    """Convert a compatible 3D MyFEM model dictionary to command text."""
    if not isinstance(data, dict):
        raise TypeError("MyFEM model JSON must contain a top-level object")
    if not is_compatible_format_version(data.get("format_version")):
        raise ValueError("The JSON file has an unsupported MyFEM format version")
    if data.get("units") != "SI":
        raise ValueError("The JSON file must use SI units")
    if data.get("dimension") != 3:
        raise ValueError("Only 3D MyFEM JSON models can be opened as scripts")
    plane = data.get("view_plane")
    if plane not in ("xz", "xy"):
        raise ValueError("MyFEM model view_plane must be 'xz' or 'xy'")

    def records(key: str) -> list[dict[str, object]]:
        value = data.get(key)
        if not isinstance(value, list) or any(
            not isinstance(item, dict) for item in value
        ):
            raise ValueError(f"MyFEM model field {key!r} must be a list of objects")
        return value

    def required(record: dict[str, object], key: str, kind: str) -> object:
        if key not in record:
            raise ValueError(f"{kind} is missing required field {key!r}")
        return record[key]

    def option(record: dict[str, object], key: str, kind: str) -> str:
        value = required(record, key, kind)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError(f"{kind} field {key!r} must be numeric")
        if not math.isfinite(value):
            raise ValueError(f"{kind} field {key!r} must be finite")
        return f"{key}={value}"

    def identifier(record: dict[str, object], key: str, kind: str) -> str:
        value = required(record, key, kind)
        if not isinstance(value, str) or not value:
            raise ValueError(f"{kind} field {key!r} must be a non-empty string")
        return value

    dimension = "2D" if is_planar(data, plane) else "3D"
    lines = [
        f"model {dimension} xz x=right z=down"
        if plane == "xz"
        else f"model {dimension} xy x=right y=up"
    ]
    validate_conventions(data)
    conventions = data.get("conventions", {})
    if "shear_drawing" in conventions:
        lines = ["model RuckZuck"]
    elif "signs" in conventions:
        lines = ["model IQ100"]
    for material in records("materials"):
        if material.get("auto_generated"):
            continue
        kind = f"Material {material.get('id', '')!r}"
        tokens = ["material", identifier(material, "id", kind)]
        tokens.extend(option(material, key, kind) for key in ("E", "G", "nu", "rho"))
        tokens.extend(
            option(material, key, kind)
            for key in ("alpha", "f_y", *TIMBER_STRENGTHS)
            if key in material
        )
        validate_timber(material)
        if "timber" in material:
            tokens.append(f"timber={material['timber']}")
        lines.append(_script_line(tokens, ""))
    for section in records("sections"):
        if section.get("auto_generated"):
            continue
        kind = f"Section {section.get('id', '')!r}"
        tokens = ["section", identifier(section, "id", kind)]
        known: dict[str, float] = {}
        if "shape" in section:
            known = shape_properties(section["shape"])
            tokens.extend(
                f"{key}={value}"
                for key, value in shape_options(section["shape"]).items()
            )
        elif "profile" in section:
            validate_profile(section)
            known = profile_values(section["profile"], plane)
            tokens.append(f"profile={section['profile']}")
        for key in (*_SECTION_VALUES, "I_w", *SHEAR_AREAS, *_MODULI_OPTIONS):
            if key not in section and key not in _SECTION_VALUES:
                continue
            text = option(section, key, kind)
            if key not in known or not math.isclose(
                section[key], known[key], rel_tol=1e-9
            ):
                tokens.append(text)
        lines.append(_script_line(tokens, ""))
    for node in records("nodes"):
        kind = f"Node {node.get('id', '')!r}"
        tokens = [
            "node",
            identifier(node, "id", kind),
            option(node, "x", kind),
            option(node, "y", kind),
            option(node, "z", kind),
        ]
        if node.get("hinge"):
            tokens.append("hinge=true")
        lines.append(_script_line(tokens, ""))
    for beam in records("beams"):
        kind = f"Beam {beam.get('id', '')!r}"
        tokens = [
            "beam",
            identifier(beam, "id", kind),
            identifier(beam, "node_start", kind),
            identifier(beam, "node_end", kind),
        ]
        if not beam.get("material_was_default"):
            tokens.append(f"material={identifier(beam, 'material', kind)}")
        if not beam.get("section_was_default"):
            tokens.append(f"section={identifier(beam, 'section', kind)}")
        if "section_end" in beam:
            tokens.append(f"section_end={identifier(beam, 'section_end', kind)}")
        if beam.get("sections_between"):
            tokens.append(f"sections_between={','.join(beam['sections_between'])}")
        validate_beam_options(beam)
        for option_name, field in _RELEASE_OPTIONS.items():
            if beam.get(field):
                tokens.append(f"{option_name}={','.join(beam[field])}")
        tokens.extend(f"{flag}=true" for flag in AXIAL_FLAGS if beam.get(flag))
        tokens.extend(
            f"bedding_{dof}={value}" for dof, value in beam.get("bedding", {}).items()
        )
        validate_beam_connections(beam)
        for end in ENDS:
            springs = beam.get(f"springs_{end}", {})
            tokens.extend(f"k_{end}_{dof}={value}" for dof, value in springs.items())
            if any(beam.get(f"offset_{end}", ())):
                offset = ",".join(map(str, beam[f"offset_{end}"]))
                tokens.append(f"offset_{end}={offset}")
        lines.append(_script_line(tokens, ""))
    for spring in validate_connections(data):
        tokens = ["spring", spring["id"], spring["node_start"], spring["node_end"]]
        tokens += [f"k_{key}={value}" for key, value in spring["springs"].items()]
        lines.append(_script_line(tokens, ""))
    for support in records("supports"):
        kind = f"Support at node {support.get('node', '')!r}"
        tokens = ["support", identifier(support, "node", kind)]
        for key in ("DX", "DY", "DZ", "RX", "RY", "RZ"):
            value = support.get(key, True)
            if not isinstance(value, bool):
                raise TypeError(f"{kind} restraint {key!r} must be true or false")
            tokens.append(f"{key}={str(value).lower()}")
        validate_support_options(support)
        for prefix, field in _SUPPORT_VALUE_OPTIONS.items():
            values = support.get(field, {})
            tokens.extend(
                f"{prefix}{dof}="
                f"{(prefix == 'rotate_' and pi_text(values[dof], 1e-12)) or values[dof]}"
                for dof in GLOBAL_DOFS
                if dof in values
            )
        lines.append(_script_line(tokens, ""))
    for load in records("loads"):
        kind = f"Load {load.get('type', '')!r}"
        load_type = required(load, "type", kind)
        if load_type == "node":
            tokens = [
                "load",
                "node",
                identifier(load, "node", kind),
                f"direction={identifier(load, 'direction', kind)}",
                option(load, "value", kind),
                f"case={identifier(load, 'case', kind)}",
            ]
        elif load_type in ("beam_point", JUMP_LOAD):
            tokens = [
                "load",
                str(load_type).removeprefix("beam_"),
                identifier(load, "beam", kind),
                f"direction={identifier(load, 'direction', kind)}",
                option(load, "value", kind),
                option(load, "position", kind),
                f"case={identifier(load, 'case', kind)}",
            ]
        elif load_type == "beam_distributed":
            validate_distributed_load(load)
            projected = load.get("reference") == "projected"
            tokens = [
                "load",
                "distributed",
                identifier(load, "beam", kind),
                f"direction={identifier(load, 'direction', kind)}",
                *(["reference=projected"] if projected else []),
                option(load, "value_start", kind),
                option(load, "value_end", kind),
                option(load, "position_start", kind),
                option(load, "position_end", kind),
                f"case={identifier(load, 'case', kind)}",
            ]
        elif load_type in STRAIN_LOADS:
            tokens = [
                "load",
                str(load_type).removeprefix("beam_"),
                identifier(load, "beam", kind),
                *(option(load, key, kind) for key in STRAIN_LOADS[load_type]),
                f"case={identifier(load, 'case', kind)}",
            ]
        elif load_type == "self_weight":
            tokens = [
                "load",
                "self_weight",
                f"direction={identifier(load, 'direction', kind)}",
                option(load, "factor", kind),
                f"case={identifier(load, 'case', kind)}",
            ]
        else:
            raise ValueError(f"{kind} has an unsupported load type")
        validate_load_height(load)
        if "height" in load:
            tokens.append(option(load, "height", kind))
        lines.append(_script_line(tokens, ""))
    for combination in records("load_combinations"):
        kind = f"Load combination {combination.get('id', '')!r}"
        cases = required(combination, "cases", kind)
        if not isinstance(cases, dict) or not cases:
            raise ValueError(f"{kind} field 'cases' must be a non-empty object")
        tokens = ["combination", identifier(combination, "id", kind)]
        for case, factor in cases.items():
            if not isinstance(case, str) or not case:
                raise ValueError(f"{kind} case names must be non-empty strings")
            if isinstance(factor, bool) or not isinstance(factor, (int, float)):
                raise TypeError(f"{kind} factor for {case!r} must be numeric")
            if not math.isfinite(factor):
                raise ValueError(f"{kind} factor for {case!r} must be finite")
            tokens.append(f"{case}={factor}")
        lines.append(_script_line(tokens, ""))

    precision = data.get("precision")
    if isinstance(precision, dict) and not precision.get("defaulted", False):
        tokens = ["precision"]
        for key in ("absolute", "relative"):
            if key in precision:
                tokens.append(option(precision, key, "Precision"))
        if len(tokens) > 1:
            lines.append(_script_line(tokens, ""))

    for item in validate_imperfections(data):
        tokens = ["imperfection", str(item["type"])]
        if "beam" in item:
            tokens.append(str(item["beam"]))
        tokens.extend(
            f"{key}={item[key]}"
            for key in ("direction", "number", "value", "combination")
            if key in item
        )
        lines.append(_script_line(tokens, ""))
    if conventions and (
        set(conventions) == {"axial"} or conventions["axial"] != "tension"
    ):
        lines.append(f"convention axial={conventions['axial']}")
    for item in validate_influence_lines(data):
        tokens = [
            "influence",
            str(item["type"]),
            str(item.get("beam", item.get("node"))),
        ]
        tokens.extend(
            f"{key}={item[key]}"
            for key in ("component", "position", "direction", "factor")
            if key in item
        )
        tokens.append(f"path={','.join(item['path'])}")
        lines.append(_script_line(tokens, ""))
    for train in validate_trains(data):
        tokens = ["train", str(train["id"])]
        for key in ("path", "axles", "spacing"):
            if train[key]:
                tokens.append(f"{key}={','.join(map(str, train[key]))}")
        tokens += [f"{key}={train[key]}" for key in ("steps", "direction")]
        lines.append(_script_line(tokens, ""))
    for envelope in validate_envelopes(data):
        tokens = ["envelope", str(envelope["id"])]
        for term in envelope["terms"]:
            low, high = term["min"], term["max"]
            factor = f"{low}" if low == high else f"{low}..{high}"
            tokens.append(f"{'|'.join(term['cases'])}={factor}")
        lines.append(_script_line(tokens, ""))
    lines += [_script_line(stage_tokens(stage), "") for stage in validate_stages(data)]
    order, modes = analysis_order(data), buckling_mode_count(data)
    plastic = plastic_analysis(data)
    analysis_solver(data)
    solver = data.get("analysis", {}).get("solver")
    vibration, mass = vibration_mode_count(data), data.get("analysis", {}).get("mass")
    if order != 1 or modes or vibration or plastic or solver:
        tokens = ["analysis", f"order={order}"]
        tokens += [f"buckling={modes}"] if modes else []
        tokens += [f"vibration={vibration}"] if vibration else []
        tokens += [f"mass={mass}"] if mass else []
        tokens += ["plastic=true"] if plastic else []
        tokens += [f"solver={solver}"] if solver else []
        lines.append(_script_line(tokens, ""))

    design = validate_design(data)
    tokens = option_tokens(design)
    if tokens:
        lines.append(_script_line(["design", "options", *tokens], ""))
    for member in design.get("members", []):
        tokens = ["design", "member", f"path={','.join(member['path'])}"]
        tokens += [f"{key}={member[key]}" for key in MEMBER_OPTIONS if key in member]
        lines.append(_script_line(tokens, ""))

    background = validate_background(data)
    if background is not None:
        tokens = ["background", str(background["file"])]
        tokens.extend(
            f"{key}={background[key]}"
            for key in ("x", "y", "z", "width", "opacity")
            if key in background
        )
        lines.append(_script_line(tokens, ""))

    commands = "\n".join(lines) + "\n"
    compile_commands(commands, source_name="<imported JSON>")
    return commands


def write_commands(text: str, destination: Path) -> None:
    """Compile command text and write its model as UTF-8 JSON."""
    _write_model_data(compile_commands(text), destination)


def _write_model_data(data: dict[str, object], destination: Path) -> None:
    destination.write_text(
        json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


def write_model(source: Path, destination: Path) -> None:
    """Compile a command script and write its model as UTF-8 JSON."""
    _write_model_data(compile_script(source), destination)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("script", type=Path, help="MyFEM command script to compile")
    parser.add_argument(
        "output",
        nargs="?",
        type=Path,
        help="Output JSON path (defaults to the script path with a .json suffix)",
    )
    args = parser.parse_args()
    output = args.output or args.script.with_suffix(".json")
    try:
        write_model(args.script, output)
    except (OSError, TypeError, ValueError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
