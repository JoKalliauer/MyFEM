# AI created the file
# Author: Copilot
# Copyright, License: GPLv3
# Created: 2026-11-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-11-28 22:03 CET: Copilot: Adds recent files, user settings, .mfs help, and nodal and point
#   loads
# 2026-12-02 23:59 CET: Copilot: Edits loads, materials, and sections, and resolves duplicate
#   definitions
# 2026-12-05 19:45 CET: Copilot: Exposes 3D coordinates, restraints, and load axes; opens JSON
#   models
# 2026-12-16 10:30 CET: Claude: Exports to SOFiSTiK TEDDY and updates MyFEM from the Help menu
# 2026-12-22 02:26 CET: Claude Opus 5.6: Adds the Analysis menu, buckling, imperfections, plastic
#   hinges, and six internal forces; 2D by default
# 2026-12-23 22:41 CET: Claude Opus 5.6: Exports to ConDim, INCA2, and IQ 100; adds redo, F1 help,
#   profiles, generated structures, and printing
# 2026-12-25 08:16 CET: Claude Opus 5.6: Adds model RuckZuck, the IQ 100 import, envelopes, moving
#   loads, and the analytical solver
# 2026-12-25 22:00 CET: Claude Opus 5.6: Adds extensions, EN 1990 combinations, buckling lengths,
#   springs, and natural frequencies
# 2026-12-26 20:03 CET: Claude Opus 5.6: Adds construction stages, STIFF files, model IQ100,
#   third-order theory, jumps, and kinks
# 2026-12-27 00:19 CET: Claude Opus 5.6: Calculates live like IQ 100 only in the plane, and holds
#   model IQ100 out of its plane with every solver
# 2026-12-27 10:15 CET: Claude Opus 5.6: Draws beams one after the other until a right-click
# 2026-12-27 11:20 CET: Claude Opus 5.6: Chooses the nodes of supports on the canvas, restores
#   unsaved scripts after a crash, zooms to a window, and opens a calculator
# 2026-12-27 14:50 CET: Claude Opus 5.6: Exports to Abaqus, plane models with plane elements, and
#   imports its input files
# 2026-12-27 16:15 CET: Claude Opus 5.6: Can calculate only the last load combination, and shows the whole
#   model after opening a file
# 2026-12-28 23:47 CET: Claude Opus 5.6: Adds rigid beams to the beam dialogs
# 2026-12-29 01:12 CET: Claude Opus 5.6: Switches beams and loads off and on in their context menus
# 2026-12-29 01:15 CET: Claude Opus 5.6: Imports nodes and beams from tables (.csv, .txt)

"""Command-oriented MyFEM window for recording replayable model scripts."""

import contextlib
import dataclasses
import itertools
import json
import math
import re
import shlex
import subprocess
import sys
import tempfile
from collections.abc import Callable, Iterable
from datetime import datetime
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Literal

from PySide6.QtCore import (
    QEvent,
    QObject,
    QPoint,
    QProcess,
    QSize,
    QStandardPaths,
    Qt,
    QTimer,
    QUrl,
)
from PySide6.QtGui import (
    QCloseEvent,
    QDesktopServices,
    QFont,
    QFontInfo,
    QIcon,
    QImageReader,
    QKeyEvent,
    QKeySequence,
    QMouseEvent,
    QPixmap,
    QShortcut,
    QStandardItem,
    QStandardItemModel,
    QTextCursor,
    QTransform,
)
from PySide6.QtPrintSupport import QPrinter, QPrintPreviewDialog
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QSplitter,
    QStyleFactory,
    QTableView,
    QTextBrowser,
    QToolBar,
    QVBoxLayout,
    QWidget,
)
from sofistik_converter import write_dat

from myfem.abaqus_export import abaqus_text
from myfem.abaqus_import import abaqus_commands
from myfem.beam_results import CombinationResult, envelope, read_beam_results
from myfem.buckling_results import (
    BucklingResult,
    InfluenceLine,
    Motion,
    PlasticResult,
    VibrationResult,
    read_buckling_results,
    read_influence_lines,
    read_motions,
    read_plastic_results,
    read_vibrations,
)
from myfem.calculator import find_calculator
from myfem.catalogue import (
    MATERIALS,
    PROFILE_NAMES,
    TIMBER_STRENGTHS,
    profile_values,
)
from myfem.checks import (
    Check,
    deflection_checks,
    is_unfactored,
    read_checks,
    service_combinations,
    stress_checks,
)
from myfem.condim_export import (
    CONCRETES,
    STEELS,
    ConcreteDesign,
    concrete_grade,
    condim_text,
    default_load_factor,
    is_concrete,
    prepare_export,
)
from myfem.config import (
    load_user_config,
    save_user_config,
)
from myfem.connections import COUPLING_KEYS, ENDS
from myfem.design_options import ANNEXES, with_design_options
from myfem.en1990 import count_combinations, cover_case, without_combinations
from myfem.envelopes import envelope_warnings
from myfem.extensions import IQ100, Extension, default_folder, find_extensions
from myfem.fonts import SCRIPT_FONTS, installed_files
from myfem.formula import angle_text
from myfem.gui.angle_field import ANGLE_UNITS, AngleSpinBox, angle_unit_box
from myfem.gui.checks_dialog import ChecksDialog
from myfem.gui.combinations_dialog import CombinationsDialog
from myfem.gui.command_help import CommandHelp, help_page
from myfem.gui.editor_2d import VIEW_PARTS, ModelCanvas2D
from myfem.gui.extension_run import ExtensionError, run_extension
from myfem.gui.extensions_dialog import (
    ExtensionsDialog,
    load_fonts,
    script_font_family,
)
from myfem.gui.generator_dialog import GeneratorDialog
from myfem.gui.icons import (
    ICON_SIZE,
    calculator_icon,
    material_icon,
    pointer_icon,
    section_icon,
)
from myfem.gui.number_field import FormulaSpinBox
from myfem.gui.printing import print_model
from myfem.gui.recovery import (
    RecoveryFile,
    UnsavedScript,
    delete_copy,
    read_copy,
)
from myfem.gui.reinforcement_dialog import CrackBox, ReinforcementDialog
from myfem.gui.section_shape import SectionShapeEditor
from myfem.inactive import active_model, inactive_notes, is_active
from myfem.inca2_export import (
    Inca2Section,
    file_names,
    inca2_file,
    prepare_sections,
)
from myfem.intersect import intersect_beams
from myfem.iq100_export import file_names as combination_file_names
from myfem.iq100_export import held_in_plane, iq100_file
from myfem.iq100_import import iq100_commands
from myfem.node_hinges import has_held_plane, hinge_warnings
from myfem.pynite_export import (
    REFINEMENTS,
    CalculationError,
    generate_and_run,
    generate_python_script,
    last_combination_note,
    with_last_combination,
)
from myfem.reinforcement import CrackInput, read_design
from myfem.relevant import MAX_VARIABLE_LOADS, relevant_script
from myfem.ruckzuck_export import ruckzuck_text
from myfem.script import (
    _script_line,
    beams_at_point,
    compile_commands,
    delete_beam_from_script,
    delete_node_from_script,
    delete_support_from_script,
    is_planar,
    keep_formulas,
    model_to_commands,
    option_number,
    set_active,
    set_beam_properties,
    set_node_hinges,
    split_beams_at_node,
    write_model,
)
from myfem.section_shapes import section_warnings
from myfem.stages import STAGE_LISTS, stage_warnings
from myfem.stiff_export import stiff_file
from myfem.stiff_import import stiff_commands
from myfem.stiffness import beam_stiffness, stiffness_labels
from myfem.structural_options import (
    AXIAL_FLAGS,
    ELASTIC_MODULI,
    GLOBAL_DOFS,
    LOCAL_DOFS,
    MAX_BUCKLING_MODES,
    MAX_VIBRATION_MODES,
    SHEAR_AREAS,
    analysis_order,
    analysis_solver,
    buckling_mode_count,
    plastic_analysis,
    validate_distributed_load,
    vibration_mode_count,
)
from myfem.table_import import table_commands
from myfem.transform import (
    Transformation,
    TransformResult,
    copy_objects,
    move_objects,
    scale_objects,
)
from myfem.updater import (
    RELEASE_PAGE,
    ForceableUpdateError,
    UpdateError,
    check_installation_root,
    choose_update_method,
    describe_update_method,
    find_git,
    installation_root,
    is_newer,
    is_packed,
    latest_release,
    matching_file,
    run_update,
)
from myfem.versioning import (
    FORMAT_VERSION,
)

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_ALPHA_CC = (
    "Factor of the concrete strength for long-term effects: 1.0 in EN 1992-1-1 "
    "and Austria, 0.85 in Germany"
)
_DEFAULT_BUCKLING_MODES = 3
_DEFAULT_VIBRATION_MODES = 3
_VIBRATION = "Vibration"
# More buckling lengths would cover the drawing.
_CAPTION_LENGTHS = 4
_RESULT_BUTTONS = {
    "N": "Axial force",
    "V": "Shear force in the displayed plane",
    "M": "Bending moment in the displayed plane",
    "Vy": "Shear force along local y",
    "Vz": "Shear force along local z",
    "T": "Torsional moment",
    "My": "Bending moment about local y",
    "Mz": "Bending moment about local z",
    "u": "Deflection line in mm",
}
_ENVELOPE = "\0envelope"  # No load combination can have this name.
_COLLAPSE = "\0collapse "
_MOTION = "\0motion"  # Shape list key that no load combination can have.
_SCRIPT_PART = "script"
_AXES = ("DX", "DY", "DZ")
_PROJECT_URL = "https://github.com/JoKalliauer/MyFEM"
_GUI_INSTRUCTIONS = (
    "Enter 3D nodes and beams through the selected x-z or x-y canvas plane. "
    "Canvas clicks snap to the grid; all three node coordinates remain editable. "
    "The grid has at least 0.5 m and grows when you zoom out; Settings > "
    "Preferences sets a fixed grid.\n\n"
    "Left-click the Node or Beam toolbar icon, then click the canvas to create "
    "objects graphically. The Beam tool connects node after node, and a thin line shows "
    "the next beam; right-click on the canvas to start at another place. "
    "The Support tool asks for the support after you click a node or an empty place; "
    "Ctrl+click or drag a frame for several nodes. Right-click an icon to enter coordinates or "
    "beam endpoints in a dialog.\n\n"
    "Three gray dashes indicate the reference fiber (+local z). Click a node, "
    "beam, or support to select it; double-click to edit. Right-click a node "
    "for its context menu. Ctrl+click or drag a frame to select several nodes and "
    "beams: from left to right, it takes what lies inside; from right to left, also "
    "beams that it crosses. The Edit menu copies, moves, rotates, mirrors, and scales them, "
    "and connects crossing beams. Edit > Background image shows a plan to draw "
    "over.\n\n"
    "Number fields accept formulas such as 5*2.5^2/8. Angles are in rad unless "
    "another unit is chosen; 1.57 becomes pi/2.\n\n"
    "N, V, M show internal forces and u the deflection line. With several load "
    "combinations, choose one or the envelope in the toolbar. Point at a beam to "
    "read values. The View menu hides parts of the drawing, such as load values or "
    "node names, and zooms to the model (Ctrl+0).\n\n"
    "Turn the mouse wheel to zoom, drag with the middle button to move the drawing, "
    "and double-click the middle button to show the whole model.\n\n"
    "Supports expose all six translational and rotational restraints, or only the "
    "three in the drawing plane unless the script declares 'model 3D', plus a "
    "spring stiffness for free and a prescribed displacement for restrained "
    "directions, and can be inclined. A node can be a hinge for all its beams (right-click it; also for several selected nodes). Beams accept end releases (hinges) in local directions and can "
    "act in tension or compression only. Analysis > Second-order theory uses "
    "the equilibrium of the deformed structure, Analysis > Third-order theory also large deformations. Analysis > Buckling analysis calculates critical load factors; "
    "choose the displayed buckling shape in the toolbar. Analysis > Imperfections adds "
    "sway, bow, or buckling-shape imperfections. Analysis > Plastic hinge analysis "
    "calculates the collapse load. Analysis > Natural frequencies calculates free "
    "vibrations. Analysis > Stresses and deflections "
    "compares both with their limits. Analysis > Influence lines shows the "
    "effect of a moving load. Analysis > Stiffness matrix shows the matrix of a beam. "
    "If the structure is a mechanism, Calculate draws how it can move. Changes "
    "are recorded in the .mfs script; press F1 there for help on the command in the "
    "current line. Press Esc, or click the mouse pointer icon, to "
    "return to Select mode."
)
_ICON_DIRECTORY = (
    _PROJECT_ROOT / "not_GPLv3" / "CC-BY-SA4.0" / "RFEM-6-Scaled-Sums-Envelope"
)
_RFEM5_ICONS = _PROJECT_ROOT / "not_GPLv3" / "CC-BY-SA3.0" / "Screenshot_von_RFEM"


def _distribution_version(distribution_name: str, fallback: str) -> str:
    try:
        return version(distribution_name)
    except PackageNotFoundError:
        return fallback


def _update_instructions() -> str:
    return (
        f"MyFEM version {FORMAT_VERSION}\n\n"
        "Click 'Update now' to install the newest MyFEM from GitHub. A Git "
        "checkout is updated with 'git pull --ff-only'. A copied folder is "
        "turned into a Git checkout if Git is installed; otherwise the files "
        "are downloaded. Files that would be overwritten are backed up first, "
        "and your model files are not touched. Restart MyFEM afterwards.\n\n"
        "To update a Git checkout manually, save or commit your work, then run "
        "these commands from the repository root:\n\n"
        "    git status\n"
        "    git pull --ff-only\n"
        "    uv sync\n"
        "    uv run myfem\n\n"
        "Check the MyFEM GitHub page for available releases and updates:\n"
        f"{_PROJECT_URL}"
    )


def _about_html() -> str:
    return (
        f"<h3>MyFEM {FORMAT_VERSION}</h3>"
        "<p>Maintainer and principal author: "
        '<a href="https://github.com/JoKalliauer">Johannes Kalliauer</a>.</p>'
        "<p>License: GNU GPLv3 "
        f'(<a href="{_PROJECT_URL}/blob/main/LICENSE">license</a>).</p>'
        "<h4>Solver</h4>"
        f"<p>PyNiteFEA {_distribution_version('PyNiteFEA', 'not installed')} "
        "was created by D. Craig Brinck, PE, SE. The upstream project is "
        'maintained by <a href="https://github.com/JWock82">Craig '
        "(@JWock82)</a>. It is licensed under MIT "
        '(<a href="https://github.com/JWock82/Pynite/blob/main/LICENSE">'
        "license</a>). See the "
        '<a href="https://github.com/JWock82/Pynite/graphs/contributors">'
        "contributor list</a>.</p>"
        "<h4>Artwork and toolbar icons</h4>"
        "<p><i>Screenshot von RFEM</i> plus its adapted load icon by @ndre@s, "
        "Wikimedia Commons (CC BY-SA 3.0); and <i>RFEM-6-Scaled-Sums-Envelope</i> plus its "
        "adapted toolbar icons by @ndre@s, Wikimedia Commons (CC BY-SA 4.0). "
        "See the "
        '<a href="https://commons.wikimedia.org/wiki/File:Screenshot_von_RFEM.png">'
        "screenshot</a>, "
        '<a href="https://commons.wikimedia.org/wiki/File:RFEM-6-Scaled-Sums-Envelope.png">'
        "RFEM-6 illustration</a>, and the "
        '<a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a>'
        " and "
        '<a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>'
        " license terms.</p>"
        "<h4>AI disclosure</h4>"
        "<p>The majority of MyFEM's source code and documentation was generated "
        "by LLM-based AI, under human direction. Individual files declare their "
        "AI involvement in their headers.</p>"
        "<h4>Safety and liability</h4>"
        "<p>Structural analysis results must be independently checked by a "
        "qualified engineer. The software is provided without warranty, to "
        "the extent permitted by law.</p>"
    )


def _load_icon(filename: str, directory: Path = _ICON_DIRECTORY) -> QIcon:
    icon_path = directory / filename
    if not icon_path.is_file():
        raise FileNotFoundError(f"Required GUI icon not found: {icon_path}")
    return QIcon(str(icon_path))


_ToolMode = Literal["select", "node", "beam", "support"]
_FACTORED = " (with a factor above 1)"


def _checks_note(model: dict[str, object], service: tuple[str, ...]) -> str:
    """Return what the user has to know about the design checks."""
    notes = [f"Deflections of {', '.join(service) or 'no combination'}."]
    if is_unfactored(model):
        notes.append(
            "No load combination has a factor above 1, so the stresses contain no "
            "load safety factors."
        )
    notes.append(
        "Stresses are elastic, at the edge of the section, from N, My, and Mz only: "
        "without shear, torsion, and buckling. Creep is not included in the deflections. "
        "Results must be verified by a qualified person."
    )
    return " ".join(notes)


def _crack_choices(
    model: dict[str, object],
) -> list[tuple[str, tuple[str, ...]]]:
    """Return the combinations for crack widths, those of service loads first."""
    combinations = model.get("load_combinations") or [{"id": "SLS", "cases": {}}]
    names = [str(item["id"]) for item in combinations]
    service = tuple(
        name
        for name, item in zip(names, combinations, strict=True)
        if max(map(abs, item["cases"].values()), default=0) <= 1
    )
    choices = [(name, (name,)) for name in names if name in service]
    permanent = tuple(name for name in service if re.fullmatch(r"QP\d*", name))
    if len(permanent) > 1:
        choices.insert(0, ("Quasi-permanent, all QP", permanent))
    elif permanent:
        choices.sort(key=lambda choice: choice[0] != permanent[0])
    if len(service) > 1 and not permanent:
        choices.insert(0, ("All without a factor above 1", service))
    return choices + [
        (name + _FACTORED, (name,)) for name in names if name not in service
    ]


def _number_field(
    value: float = 0.0,
    minimum: float = -1_000_000_000_000,
    maximum: float = 1_000_000_000_000,
    decimals: int = 6,
) -> QDoubleSpinBox:
    field = FormulaSpinBox()
    field.setDecimals(decimals)
    field.setRange(minimum, maximum)
    field.setValue(value)
    return field


def _add_distributed_directions(
    box: QComboBox, model: dict[str, object], two_dimensional: bool, current: str = ""
) -> None:
    """Offer global directions and the local axes; in 2D only the one in the plane."""
    for name in ("FZ", "FX", "FY"):
        box.addItem(name, name)
    in_plane = "Fz" if model["view_plane"] == "xz" else "Fy"
    for name in ("Fz", "Fy"):
        if not two_dimensional or name in (in_plane, current):
            box.addItem(f"{name} (perpendicular to beam)", name)


def _hinge_box(checked: bool) -> QCheckBox:
    box = QCheckBox("Hinge: connect all beams without moments")
    box.setObjectName("node_hinge")
    box.setChecked(checked)
    box.setToolTip(
        "Also holds for beams that are added later. A moment on the node then acts in "
        "equal parts on the ends of its beams."
    )
    return box


def _projected_box(checked: bool) -> QCheckBox:
    box = QCheckBox("Per projected length (snow)")
    box.setObjectName("load_projected")
    box.setChecked(checked)
    box.setToolTip(
        "The values refer to the length seen in the direction of the load, such as "
        "the horizontal length for FZ, instead of the length of the beam."
    )
    return box


def _catalogue_box(name: str, entries: tuple[str, ...]) -> QComboBox:
    """Return a box that fills the other fields when an entry is chosen."""
    box = QComboBox()
    box.setObjectName(name)
    box.addItem("Choose...", "")
    for entry in entries:
        box.addItem(entry, entry)
    box.setMaxVisibleItems(20)
    return box


def _is_replaceable(
    identifier: str, entries: Iterable[str], records: list[dict[str, object]]
) -> bool:
    """Return whether a catalogue entry may also replace the identifier.

    A single ``default`` may be renamed, because the first definition stays the default.
    """
    name = identifier.strip()
    return name in ("", *entries) or (name == "default" and len(records) == 1)


def _load_height_field(value: float) -> QDoubleSpinBox:
    field = _number_field(float(value))
    field.setObjectName("load_height")
    field.setToolTip(
        "Positive: the load presses from outside, such as on the top flange "
        "(destabilizing). Negative: it hangs below the shear centre. "
        "Only used by the buckling analysis."
    )
    return field


def _format_number(value: float) -> str:
    return format(value, ".15g")


def _format_modulus(value: float) -> str:
    if not value.is_integer():
        return _format_number(value)
    scaled = int(value)
    exponent = 0
    while scaled and scaled % 1000 == 0:
        scaled //= 1000
        exponent += 3
    return f"{scaled}E{exponent}" if exponent else _format_number(value)


def _distributed_load_command(
    beam_id: str,
    direction: str,
    value_start: float,
    value_end: float,
    position_start: float,
    position_end: float,
    beam_length: float,
    include_default_direction: bool = False,
    projected: bool = False,
) -> str:
    options = []
    if direction != "FZ" or include_default_direction:
        options.append(f"direction={direction}")
    if projected:
        options.append("reference=projected")
    options.extend(
        (
            f"value_start={_format_number(value_start)}",
            f"value_end={_format_number(value_end)}",
        )
    )
    if position_start != 0:
        options.append(f"position_start={_format_number(position_start)}")
    if not math.isclose(position_end, beam_length, rel_tol=1e-12, abs_tol=5e-7):
        options.append(f"position_end={_format_number(position_end)}")
    return f"load distributed {_script_token(beam_id)} {' '.join(options)}"


def _load_case_box(model: dict[str, object], current: str) -> QComboBox:
    """Return a field for the load case; the user can also write a new name."""
    box = QComboBox()
    box.setObjectName("load_case")
    box.setEditable(True)
    cases = [str(load["case"]) for load in model["loads"]]
    box.addItems([*dict.fromkeys(["default", *cases])])
    box.setCurrentText(current)
    box.setToolTip(
        "Loads that always act together, such as G, Q, S, or W. Analysis > Load "
        "combinations combines the load cases."
    )
    return box


def _chosen_case(box: QComboBox) -> str:
    return box.currentText().strip() or "default"


def _case_option(box: QComboBox, written: bool) -> str:
    """Return the option for the load case; ``default`` only if it is ``written``."""
    case = _chosen_case(box)
    return f" case={_script_token(case)}" if written or case != "default" else ""


def _script_token(value: str) -> str:
    identifier = value.strip()
    if len(identifier) >= 2 and (
        (identifier.startswith('"') and identifier.endswith('"'))
        or (identifier.startswith("'") and identifier.endswith("'"))
    ):
        identifier = identifier[1:-1].strip()
    return shlex.quote(identifier)


def _split_script_comment(line: str) -> tuple[str, str]:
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


def _first_combination(model: dict[str, object]) -> str:
    """Return the name of the first load combination; a model can have envelopes only."""
    return next(iter(_record_ids(model, "load_combinations")), "")


def _record_ids(model: dict[str, object], collection: str) -> list[str]:
    records = model.get(collection)
    if not isinstance(records, list):
        raise TypeError(f"Model {collection} must be a list")
    identifiers = []
    for record in records:
        if not isinstance(record, dict) or not isinstance(record.get("id"), str):
            raise TypeError(f"Each model {collection} item must have a string id")
        identifiers.append(record["id"])
    return identifiers


def _renamed_section(token: str, old_id: str, new_id: str) -> str:
    """Return an option of a beam command with a new name for a section."""
    key, _, names = token.partition("=")
    if key not in ("section", "section_end", "sections_between"):
        return token
    parts = names.split(",") if key == "sections_between" else [names]
    return f"{key}={','.join(new_id if name == old_id else name for name in parts)}"


def _next_identifier(prefix: str, identifiers: list[str]) -> str:
    existing = set(identifiers)
    number = 1
    while f"{prefix}{number}" in existing:
        number += 1
    return f"{prefix}{number}"


def _node_command(node_id: str, x: float, coordinate: float, plane: str) -> str:
    """Return the command of a node in the view plane."""
    y, z = (0.0, coordinate) if plane == "xz" else (coordinate, 0.0)
    return (
        f"node {_script_token(node_id)} x={_format_number(x)} "
        f"y={_format_number(y)} z={_format_number(z)}"
    )


def _split_question(node_id: str, beams: list[str]) -> str:
    label = "beam" if len(beams) == 1 else "beams"
    return (
        f"Node {node_id} lies on {label} {', '.join(beams)}. "
        f"Split {label} at this node?"
    )


def _counted(nodes: int, beams: int) -> str:
    """Return a text such as ``2 nodes and 1 beam``."""
    return (
        f"{nodes} node{'' if nodes == 1 else 's'} and "
        f"{beams} beam{'' if beams == 1 else 's'}"
    )


class _BeamOptionFields:
    """Dialog rows for the end releases and axial behavior of a beam."""

    def __init__(
        self,
        form: QFormLayout,
        prefix: str,
        beam: dict[str, object] | None = None,
        plane: str | None = None,
    ) -> None:
        """Create the rows; with the ``plane`` of a 2D model, only beddings in it."""
        beam = beam or {}
        self._releases: dict[str, dict[str, QCheckBox]] = {}
        for end in ("start", "end"):
            active = beam.get(f"releases_{end}", [])
            row = QHBoxLayout()
            self._releases[end] = {}
            for dof in LOCAL_DOFS:
                checkbox = QCheckBox(dof)
                checkbox.setObjectName(f"{prefix}_release_{end}_{dof.lower()}")
                checkbox.setChecked(dof in active)
                checkbox.setToolTip(
                    f"Release local {dof}; Ry is the usual hinge in the x-z plane"
                )
                row.addWidget(checkbox)
                self._releases[end][dof] = checkbox
            form.addRow(f"Released at {end}", row)
        self._axial = QComboBox()
        self._axial.setObjectName(f"{prefix}_axial")
        self._axial.addItem("Tension and compression", "")
        self._axial.addItem("Tension only", "tension_only")
        self._axial.addItem("Compression only", "compression_only")
        current = next((flag for flag in AXIAL_FLAGS if beam.get(flag)), "")
        self._axial.setCurrentIndex(self._axial.findData(current))
        form.addRow("Axial behavior", self._axial)
        self._rigid: dict[str, QCheckBox] = {}
        row = QHBoxLayout()
        for part, effect in (
            ("EA", "change of length"),
            ("GA", "shear deformation"),
            ("EI", "bending"),
            ("GI_T", "twist"),
        ):
            checkbox = QCheckBox(f"{part} = ∞")
            checkbox.setChecked(part in beam.get("rigid", []))
            self._rigid[part] = checkbox
            # A 2D model has no torsion.
            if part == "GI_T" and plane is not None and not checkbox.isChecked():
                continue
            checkbox.setObjectName(f"{prefix}_rigid_{part.lower()}")
            checkbox.setToolTip(f"No {effect}; needs the analytical solver")
            row.addWidget(checkbox)
        form.addRow("Rigid", row)
        self._bedding: dict[str, QDoubleSpinBox] = {}
        bedding = beam.get("bedding", {})
        in_plane = {"xz": ("DX", "DZ", "Dz", "Ry"), "xy": ("DX", "DY", "Dy", "Rz")}
        for title, dofs, tip in (
            (
                "Bedding (N/m²)",
                GLOBAL_DOFS[:3],
                (
                    "Elastic bedding along a global axis; 0 means none. For soil, "
                    "multiply the subgrade modulus (N/m³) by the beam width."
                ),
            ),
            (
                "Bedding, local axes (N/m²)",
                LOCAL_DOFS[:3],
                "Elastic bedding along a local axis, such as across a sloping beam",
            ),
            (
                "Bedding against rotation (N)",
                LOCAL_DOFS[3:],
                "Moment per length and rotation about a local axis",
            ),
        ):
            row = QHBoxLayout()
            for dof in dofs:
                value = float(bedding.get(dof, 0))
                field = _number_field(value, minimum=0)
                self._bedding[dof] = field
                # Never hide a value, even if it does nothing in the plane.
                if plane is not None and dof not in in_plane[plane] and not value:
                    continue
                # Object names do not distinguish DX from Dx otherwise.
                axis = f"local_{dof}" if dof in LOCAL_DOFS else dof
                field.setObjectName(f"{prefix}_bedding_{axis.lower()}")
                field.setPrefix(f"{dof}: ")
                field.setToolTip(tip)
                row.addWidget(field)
            form.addRow(title, row)
        self._add_connections(form, prefix, beam, plane)

    def _add_connections(
        self,
        form: QFormLayout,
        prefix: str,
        beam: dict[str, object],
        plane: str | None,
    ) -> None:
        """Add rows for springs and offsets, which only show on demand."""
        self._springs: dict[str, QDoubleSpinBox] = {}
        self._offsets: dict[str, list[QDoubleSpinBox]] = {}
        self._connected = QCheckBox("Springs or offsets at the beam ends")
        self._connected.setObjectName(f"{prefix}_connections")
        form.addRow(self._connected)
        in_plane = {"xz": ("Dx", "Dz", "Ry"), "xy": ("Dx", "Dy", "Rz")}
        rows = []
        for end in ENDS:
            row = QGridLayout()
            values = beam.get(f"springs_{end}", {})
            for dof in LOCAL_DOFS:
                field = _number_field(float(values.get(dof, 0)), minimum=0)
                self._springs[f"k_{end}_{dof}"] = field
                if (
                    plane is not None
                    and dof not in in_plane[plane]
                    and dof not in values
                ):
                    continue
                field.setObjectName(f"{prefix}_spring_{end}_{dof.lower()}")
                field.setPrefix(f"{dof}: ")
                field.setToolTip(
                    f"Spring between beam and node along or about local {dof[1]}, in "
                    "N/m or Nm/rad; 0 means rigid"
                )
                row.addWidget(field, *divmod(row.count(), 3))
            rows.append((f"Springs at {end}", row))
        for end in ENDS:
            row = QHBoxLayout()
            values = beam.get(f"offset_{end}", (0.0, 0.0, 0.0))
            self._offsets[end] = []
            for axis, value in zip("xyz", values, strict=True):
                field = _number_field(float(value))
                self._offsets[end].append(field)
                if plane is not None and axis not in plane and not value:
                    continue
                field.setObjectName(f"{prefix}_offset_{end}_{axis}")
                field.setPrefix(f"{axis}: ")
                field.setToolTip("Rigid distance of the beam end from its node")
                row.addWidget(field)
            rows.append((f"Offset at {end} (m)", row))
        for title, row in rows:
            form.addRow(title, row)

        def show_rows(shown: bool) -> None:
            for _, row in rows:
                form.setRowVisible(row, shown)

        given = any(
            field.value()
            for field in (
                *self._springs.values(),
                *itertools.chain(*self._offsets.values()),
            )
        )
        self._connected.setChecked(given)
        self._connected.toggled.connect(show_rows)
        show_rows(given)

    def command_options(self) -> str:
        """Return the options to append to a ``beam`` command."""
        options = ""
        for end, checkboxes in self._releases.items():
            released = [dof for dof, box in checkboxes.items() if box.isChecked()]
            if released:
                options += f" release_{end}={','.join(released)}"
        if self._axial.currentData():
            options += f" {self._axial.currentData()}=true"
        rigid = [part for part, box in self._rigid.items() if box.isChecked()]
        if rigid:
            options += f" rigid={','.join(rigid)}"
        for dof, field in self._bedding.items():
            if field.value():
                options += f" bedding_{dof}={_format_number(field.value())}"
        if not self._connected.isChecked():
            return options
        for key, field in self._springs.items():
            if field.value():
                options += f" {key}={_format_number(field.value())}"
        for end, fields in self._offsets.items():
            if any(field.value() for field in fields):
                values = ",".join(_format_number(field.value()) for field in fields)
                options += f" offset_{end}={values}"
        return options


class _SupportFields:
    """Dialog rows with restraint, spring, and displacement per direction."""

    def __init__(
        self,
        form: QFormLayout,
        prefix: str,
        support: dict[str, object],
        plane: str | None = None,
        angle_unit: str = "rad",
    ) -> None:
        """Create the rows; with the ``plane`` of a 2D model, only those in it."""
        springs = support.get("springs", {})
        displacements = support.get("displacements", {})
        self._given = support.get("rotation", {})
        dofs = GLOBAL_DOFS
        if plane is not None:
            in_plane = ("DX", "DZ", "RY") if plane == "xz" else ("DX", "DY", "RZ")
            values = {**springs, **displacements, **self._given}
            # Never hide a value that differs from the default "fixed".
            if all(
                support[dof] and not values.get(dof)
                for dof in GLOBAL_DOFS
                if dof not in in_plane
            ):
                dofs = in_plane
        self._rows: dict[str, tuple[QCheckBox, QDoubleSpinBox, QDoubleSpinBox]] = {}
        for dof in dofs:
            name = f"{prefix}_{dof.lower()}"
            translation = dof.startswith("D")
            restraint = QCheckBox("fixed")
            restraint.setObjectName(name)
            spring = _number_field(float(springs.get(dof, 0.0)), minimum=0)
            spring.setObjectName(f"{name}_spring")
            spring.setPrefix("spring ")
            spring.setSuffix(" N/m" if translation else " N·m/rad")
            displacement = _number_field(float(displacements.get(dof, 0.0)))
            displacement.setDecimals(9)
            displacement.setValue(float(displacements.get(dof, 0.0)))
            displacement.setObjectName(f"{name}_displacement")
            displacement.setPrefix("moved by ")
            displacement.setSuffix(" m" if translation else " rad")
            # A spring needs a free direction, a prescribed value a fixed one.
            restraint.toggled.connect(spring.setDisabled)
            restraint.toggled.connect(displacement.setEnabled)
            restraint.setChecked(bool(support[dof]))
            spring.setDisabled(restraint.isChecked())
            displacement.setEnabled(restraint.isChecked())
            row = QHBoxLayout()
            for widget in (restraint, spring, displacement):
                row.addWidget(widget)
            form.addRow(dof, row)
            self._rows[dof] = (restraint, spring, displacement)
        self._turns: dict[str, AngleSpinBox] = {}
        row = QHBoxLayout()
        for dof in (dof for dof in dofs if dof.startswith("R")):
            turn = AngleSpinBox(float(self._given.get(dof, 0.0)), angle_unit)
            turn.setObjectName(f"{prefix}_rotate_{dof.lower()}")
            if len(dofs) > 3:
                turn.setPrefix(f"about {dof[1].lower()}: ")
            turn.setToolTip(
                "Turns the directions of an inclined support. Positive angles about "
                "the axis normal to the drawing plane turn counterclockwise."
            )
            row.addWidget(turn)
            self._turns[dof] = turn
        unit_box = angle_unit_box(list(self._turns.values()), angle_unit)
        unit_box.setObjectName(f"{prefix}_rotate_unit")
        row.addWidget(unit_box)
        form.addRow("Inclined by", row)

    def is_free(self) -> bool:
        """Return whether no direction is restrained or elastically supported."""
        return not any(
            restraint.isChecked() or spring.value() > 0
            for restraint, spring, _ in self._rows.values()
        )

    def command_options(self) -> str:
        """Return the options of a ``support`` command."""
        options = [
            f"{dof}={str(restraint.isChecked()).lower()}"
            for dof, (restraint, _, _) in self._rows.items()
        ]
        for dof, (restraint, spring, displacement) in self._rows.items():
            if not restraint.isChecked() and spring.value() > 0:
                options.append(f"k_{dof}={_format_number(spring.value())}")
            elif restraint.isChecked() and displacement.value() != 0:
                options.append(f"u_{dof}={_format_number(displacement.value())}")
        for dof, turn in self._turns.items():
            if turn.radians():
                options.append(f"rotate_{dof}={angle_text(turn.radians())}")
        return " ".join(options)


_SELECT_NODES = 2  # Result of a dialog, besides Accepted and Rejected


class _AddSupportDialog(QDialog):
    """Ask for the restraints of supports, and offer to choose their nodes again."""

    def __init__(
        self,
        parent: QWidget,
        model: dict[str, object],
        nodes: list[str],
        plane: str | None,
        angle_unit: str,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("add_support_dialog")
        self.setWindowTitle("Add support")
        self._supports = {support["node"]: support for support in model["supports"]}
        self._all_nodes = _record_ids(model, "nodes")
        self._node = QComboBox()
        self._node.setObjectName("support_node")
        self._node.currentIndexChanged.connect(self._show_replaced)
        select = QPushButton("Select")
        select.setObjectName("support_select")
        select.setAutoDefault(False)
        select.setToolTip("Choose one or more nodes on the canvas")
        select.clicked.connect(lambda: self.done(_SELECT_NODES))
        row = QHBoxLayout()
        row.addWidget(self._node, 1)
        row.addWidget(select)
        form = QFormLayout(self)
        form.addRow("Node", row)
        self._replaced = QLabel()
        self._replaced.setObjectName("support_replaced")
        self._replaced.setWordWrap(True)
        form.addRow(self._replaced)
        free = "RY" if model.get("view_plane", "xz") == "xz" else "RZ"
        usual = {dof: dof != free for dof in GLOBAL_DOFS}
        existing = (self._supports[name] for name in nodes if name in self._supports)
        self.fields = _SupportFields(
            form, "support", next(existing, usual), plane, angle_unit
        )
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            self,
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def set_nodes(self, nodes: list[str], new_nodes: set[str]) -> None:
        """Choose nodes; the list also offers every single node of the model."""
        self._node.clear()
        if len(nodes) != 1 or nodes[0] in new_nodes:
            names = (f"{name} (new)" if name in new_nodes else name for name in nodes)
            self._node.addItem(", ".join(names), nodes)
        for name in self._all_nodes:
            self._node.addItem(name, [name])
            if nodes == [name]:
                self._node.setCurrentIndex(self._node.count() - 1)

    def nodes(self) -> list[str]:
        """Return the chosen nodes."""
        return list(self._node.currentData() or [])

    def _show_replaced(self) -> None:
        names = [name for name in self.nodes() if name in self._supports]
        self._replaced.setText(f"Replaces the support at {', '.join(names)}.")
        self._replaced.setVisible(bool(names))


class MainWindow(QMainWindow):
    """Edit a MyFEM command log and generate its model JSON."""

    def __init__(self, config_path: Path | None = None) -> None:
        super().__init__()
        self.current_script: Path | None = None
        # The program whose way to show results the model has chosen
        self._shown_like: str | None = None
        self._new_model = True
        self._beam_start_node: str | None = None
        self._calculated_script_signature: str | None = None
        # Script of the result file; live calculations do not change that file.
        # Whether the results lack load combinations, because of the preferences
        self._only_last = False
        self._left_out: list[str] = []  # Notes for the messages of exports
        self._output_signature: tuple[Path | None, str] | None = None
        self._active_result_diagram: str | None = None
        self._has_influence_lines = False
        self._background_image: tuple[tuple[Path, int | None], QPixmap] | None = None
        self._command_help: CommandHelp | None = None
        self._measured_points: list[tuple[float, float]] = []
        self._beam_lengths: dict[str, float] = {}
        # Load combination and mode, or "" and the number of an influence line.
        self._buckling_choice: tuple[str, int] | None = None
        self._live_calculation_timer = QTimer(self)
        self._live_calculation_timer.setSingleShot(True)
        self._live_calculation_timer.setInterval(600)
        self._live_calculation_timer.timeout.connect(
            lambda: self._start_live_calculation()
        )
        self._live_process: QProcess | None = None
        self._live_in_plane = False
        self._live_temp_directory: tempfile.TemporaryDirectory[str] | None = None
        self._live_signature_pending: str | None = None
        config_location = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.AppConfigLocation
        )
        self._config_path = config_path or (
            Path(config_location) / "MyFEM" / "config.toml"
            if config_location
            else Path.home() / ".config" / "MyFEM" / "config.toml"
        )
        self._user_config = load_user_config(self._config_path)
        # Places of the supports that are being added, by node; some nodes are new.
        self._support_places: dict[str, tuple[float, float]] = {}
        self._new_support_nodes: set[str] = set()
        self._collecting_supports = False
        # Dialog that waits for the choice of its nodes, and the tool after it
        self._waiting_support_dialog: _AddSupportDialog | None = None
        self._mode_after_support: _ToolMode = "support"
        self._recovery = RecoveryFile(self._config_path.parent / "recovery")
        self._recovery_timer = QTimer(self)
        self._recovery_timer.setSingleShot(True)
        self._recovery_timer.setInterval(500)
        self._recovery_timer.timeout.connect(self._write_recovery)
        self.resize(900, 600)

        self.script_editor = QPlainTextEdit()
        self.script_editor.setPlaceholderText(
            "Recorded model commands will appear here."
        )
        self._program_font = QFont(self.script_editor.font())
        self._font_folder = self._config_path.parent / "fonts"
        load_fonts(installed_files(self._font_folder))
        self._apply_script_font()
        self.script_editor.document().modificationChanged.connect(
            self.setWindowModified
        )
        self.script_editor.textChanged.connect(self._refresh_model_canvas)
        self.script_editor.textChanged.connect(self._note_unsaved_script)
        self.script_editor.document().modificationChanged.connect(
            self._note_unsaved_script
        )

        self.canvas_2d = ModelCanvas2D()
        self.canvas_2d.node_position_clicked.connect(self._add_canvas_node)
        self.canvas_2d.node_selected.connect(self._canvas_node_selected)
        self.canvas_2d.beam_chain_ended.connect(self._end_beam_chain)
        self.canvas_2d.support_place_clicked.connect(self._choose_support_place)
        self.canvas_2d.support_nodes_framed.connect(self._choose_support_nodes)
        self.canvas_2d.support_places_chosen.connect(self._finish_support_choice)
        self.canvas_2d.object_selected.connect(self._canvas_object_selected)
        self.canvas_2d.point_measured.connect(self._measure_point)
        self.canvas_2d.several_selected.connect(
            lambda nodes, beams: self.statusBar().showMessage(
                f"Selected {_counted(nodes, beams)}.", 3000
            )
        )
        self.canvas_2d.object_double_clicked.connect(self._edit_canvas_object)
        self.canvas_2d.node_context_requested.connect(self._show_node_context_menu)
        self.canvas_2d.beam_context_requested.connect(self._show_beam_context_menu)
        self.canvas_2d.load_context_requested.connect(self._show_load_context_menu)
        self.canvas_2d.message_requested.connect(
            lambda message: self.statusBar().showMessage(message, 5000)
        )
        self._right_click_dialog_modes: dict[QObject, _ToolMode] = {}

        self.command_input = QLineEdit()
        self.command_input.setPlaceholderText("Enter a command, e.g. node N1 x=0 z=0")
        self.add_button = QPushButton("Add command")
        self.add_button.clicked.connect(self._add_command)
        self.command_input.returnPressed.connect(self._add_command)

        command_row = QHBoxLayout()
        command_row.addWidget(self.command_input)
        command_row.addWidget(self.add_button)

        self.result_buttons: dict[str, QPushButton] = {}
        for name, text in _RESULT_BUTTONS.items():
            button = QPushButton(name)
            button.setObjectName(f"result_{name}_button")
            button.setToolTip(text)
            button.setCheckable(True)
            button.setFixedSize(32, 32)
            button.clicked.connect(
                lambda _checked=False, name=name: self._set_result_diagram(name)
            )
            self.result_buttons[name] = button
        self.result_n_button = self.result_buttons["N"]
        self.result_v_button = self.result_buttons["V"]
        self.result_m_button = self.result_buttons["M"]

        self.combination_box = QComboBox()
        self.combination_box.setObjectName("combination_box")
        self.combination_box.setToolTip("Load combination of the displayed results")
        self.combination_box.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToContents
        )
        self.combination_box.activated.connect(self._choose_combination)
        self._results: dict[str, CombinationResult] = {}
        self._combination_choice: str | None = None

        self.buckling_box = QComboBox()
        self.buckling_box.setObjectName("buckling_box")
        self.buckling_box.setToolTip(
            "Buckling shapes, influence lines, and motions of a mechanism"
        )
        self.buckling_box.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToContents
        )
        self.buckling_box.setMinimumContentsLength(28)
        self.buckling_box.activated.connect(self._choose_buckling_mode)

        layout = QVBoxLayout()
        model_splitter = QSplitter(Qt.Orientation.Horizontal)
        model_splitter.addWidget(self.canvas_2d)
        model_splitter.addWidget(self.script_editor)
        model_splitter.setStretchFactor(0, 3)
        model_splitter.setStretchFactor(1, 2)
        layout.addWidget(model_splitter, 1)
        self.command_row = QWidget()
        self.command_row.setLayout(command_row)
        command_row.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.command_row)

        central_widget = QWidget()
        central_widget.setLayout(layout)
        self.setCentralWidget(central_widget)
        self._set_canvas_mode("select")
        self._create_menu()
        self._create_toolbar()
        self.script_editor.setPlainText(self._initial_script())
        self.script_editor.document().setModified(False)
        self._refresh_model_canvas()
        self.select_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Escape), self)
        self.select_shortcut.setContext(Qt.ShortcutContext.WindowShortcut)
        self.select_shortcut.activated.connect(self._cancel_tool)

    @property
    def current_script(self) -> Path | None:
        """The opened .mfs file, whose name the window title shows."""
        return self._current_script

    @current_script.setter
    def current_script(self, path: Path | None) -> None:
        self._current_script = path
        self.setWindowTitle(f"{path.name if path else 'New model'}[*] - MyFEM")

    def _install_right_click_dialog(
        self, widget: QWidget | None, mode: _ToolMode
    ) -> None:
        if widget is None:
            raise RuntimeError(f"Could not find the {mode} input control")
        self._right_click_dialog_modes[widget] = mode
        widget.installEventFilter(self)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        mode = self._right_click_dialog_modes.get(watched)
        if (
            mode is not None
            and event.type() == QEvent.Type.MouseButtonPress
            and isinstance(event, QMouseEvent)
            and event.button() == Qt.MouseButton.RightButton
        ):
            {
                "node": self.add_node,
                "beam": self.add_beam,
                "support": self.add_support,
            }[mode]()
            event.accept()
            return True
        return super().eventFilter(watched, event)

    def _show_active_tool(self) -> None:
        for name, action in getattr(self, "_tool_actions", {}).items():
            action.setChecked(name == self.canvas_2d.mode)

    def _cancel_tool(self) -> None:
        """End zooming to a window, or else the active tool."""
        if self.canvas_2d.zooming:
            self.canvas_2d.set_zooming(False)
            self.statusBar().clearMessage()
        else:
            self._set_canvas_mode("select")

    def _set_canvas_mode(self, mode: _ToolMode) -> None:
        self._beam_start_node = None
        self.canvas_2d.set_pending_node(None)
        self._clear_support_choice()
        self.canvas_2d.set_zooming(False)
        self.canvas_2d.set_mode(mode)
        self._show_active_tool()
        messages = {
            "select": "Select mode: click a node, beam, or support; double-click to edit.",
            "node": (
                "Node mode: click the canvas to add a node on the grid. "
                "Esc or the mouse pointer icon ends it."
            ),
            "beam": (
                "Beam mode: click node after node to draw connected beams; empty "
                "canvas endpoints are created automatically. Right-click to start "
                "at another place. "
                "Esc or the mouse pointer icon ends it."
            ),
            "support": (
                "Support mode: click a node, or an empty place for a new node. "
                "Ctrl+click or drag a frame for several nodes. "
                "Esc or the mouse pointer icon ends it."
            ),
        }
        self.statusBar().showMessage(messages[mode])

    def _toggle_canvas_mode(self, mode: _ToolMode) -> None:
        """Start a tool, or end it if it is already active."""
        self._set_canvas_mode("select" if self.canvas_2d.mode == mode else mode)

    def _refresh_model_canvas(self) -> None:
        self._clear_support_choice()  # Its nodes may be gone.
        self._calculated_script_signature = None
        self._active_result_diagram = None
        for button in getattr(self, "result_buttons", {}).values():
            button.setChecked(False)
        try:
            model = compile_commands(self.script_editor.toPlainText())
        except (TypeError, ValueError) as error:
            self._beam_start_node = None
            self.canvas_2d.set_pending_node(None)
            self.canvas_2d.set_model(None)
            self._inactive_note.clear()
            self._live_calculation_timer.stop()
            if self.script_editor.toPlainText().strip():
                self.statusBar().showMessage(f"Model view unavailable: {error}", 5000)
            return

        node_ids = _record_ids(model, "nodes")
        if self._beam_start_node not in node_ids:
            self._beam_start_node = None
            self.canvas_2d.set_pending_node(None)
        self.canvas_2d.set_model(model)
        self._show_inactive(model)
        conventions = model.get("conventions", {})
        shown_like = "RuckZuck" if "shear_drawing" in conventions else None
        shown_like = conventions.get("signs", shown_like)
        if shown_like != self._shown_like:
            self._shown_like = shown_like
            self._apply_result_preferences()
        self._show_background(model)
        self._show_order(analysis_order(model))
        self.buckling_action.setChecked(buckling_mode_count(model) > 0)
        self.plastic_action.setChecked(plastic_analysis(model))
        self._has_influence_lines = bool(model.get("influence_lines"))
        self._beam_lengths = {
            str(beam["id"]): float(beam["length"]) for beam in model["beams"]
        }
        self._set_buckling_results([])
        self._results = {}
        self._combination_box_action.setVisible(False)
        if self.isVisible():
            self._live_signature_pending = self.script_editor.toPlainText()
            self._live_calculation_timer.start()

    def _start_live_calculation(self, solver: str | None = None) -> None:
        """Calculate the current model in the background, by default like Calculate.

        IQ 100 would take too long after each change, so the analytical solver takes
        its place, and PyNite does if that solver cannot calculate the model.
        """
        signature = self._live_signature_pending
        if signature is None:
            return
        if signature != self.script_editor.toPlainText():
            self._live_signature_pending = self.script_editor.toPlainText()
            self._live_calculation_timer.start()
            return

        try:
            model = compile_commands(signature)
        except TypeError, ValueError:
            return
        if not model.get("nodes") or not model.get("beams"):
            return

        if self._live_process is not None:
            if self._live_process.state() != QProcess.ProcessState.NotRunning:
                self._live_process.kill()
                self._live_process.waitForFinished(1000)
            self._live_process.deleteLater()
            self._live_process = None

        if self._live_temp_directory is not None:
            self._live_temp_directory.cleanup()
        # A killed calculation can keep its files open for a moment on Windows.
        self._live_temp_directory = tempfile.TemporaryDirectory(
            prefix="myfem-live-", ignore_cleanup_errors=True
        )
        temp_path = Path(self._live_temp_directory.name)
        script_path = temp_path / "live.mfs"
        model_path = temp_path / "live.json"
        python_path = temp_path / "live.py"
        output_path = temp_path / "live.out"
        script_path.write_text(signature + "\n", encoding="utf-8")
        try:
            write_model(script_path, model_path)
        except OSError, TypeError, ValueError:
            return
        self._live_in_plane = False
        if self._solver_of(model) == "iq100" and not (
            model.get("analysis", {}).keys() - {"order", "solver"}
        ):
            with contextlib.suppress(KeyError, TypeError, ValueError):
                text = json.dumps(held_in_plane(active_model(model)))
                model_path.write_text(text, encoding="utf-8")
                self._live_in_plane = True
        replaces_iq100 = solver is None and self._user_config.solver == "iq100"
        if solver is None:
            solver = "analytic" if replaces_iq100 else self._user_config.solver
        try:
            generate_python_script(
                model_path,
                python_path,
                output_path,
                solver,
                self._user_config.refinement,
                self._user_config.last_combination_only,
            )
        except OSError, TypeError, ValueError:
            if replaces_iq100:
                self._start_live_calculation("pynite")
            return

        process = QProcess(self)
        process.setProperty("signature", signature)
        process.setProperty("last_only", self._user_config.last_combination_only)
        process.setProperty("output_path", str(output_path))
        process.setProperty("replaces_iq100", replaces_iq100)
        process.finished.connect(self._live_calculation_finished)
        process.errorOccurred.connect(self._live_calculation_failed)
        self._live_process = process
        self.statusBar().showMessage("Calculating live...")
        process.start(sys.executable, [str(python_path)])

    def _live_calculation_failed(self, _error: object) -> None:
        if self._live_process is not None:
            self.statusBar().showMessage("Live calculation could not start.", 5000)

    def _live_calculation_finished(
        self,
        exit_code: int,
        _exit_status: object,
    ) -> None:
        process = self.sender()
        if not isinstance(process, QProcess):
            return
        if process is not self._live_process:
            return
        if exit_code != 0:
            if process.property("replaces_iq100"):
                # PyNite can calculate more, and shows how unstable structures move.
                self._start_live_calculation("pynite")
                return
            text = "Live calculation failed."
            with contextlib.suppress(OSError, ValueError):
                motions = read_motions(Path(str(process.property("output_path"))))
                if (
                    motions
                    and process.property("signature")
                    == self.script_editor.toPlainText()
                ):
                    # Unfinished models often move; draw this only on request.
                    self._set_buckling_results([], motions=motions)
                    text = (
                        "The structure can move freely: "
                        + "; ".join(motion.place for motion in motions)
                        + ". Calculate or the shape list shows the motion."
                    )
            self.statusBar().showMessage(text, 5000)
            return
        signature = process.property("signature")
        if signature != self.script_editor.toPlainText():
            return
        output_path = Path(str(process.property("output_path")))
        try:
            model = compile_commands(signature)
            plane = model.get("view_plane", "xz")
            results = read_beam_results(output_path, plane)
            buckling = read_buckling_results(output_path)
            influence = read_influence_lines(output_path)
            plastic = read_plastic_results(output_path)
            vibration = read_vibrations(output_path)
        except OSError, ValueError:
            self.statusBar().showMessage(
                "Live calculation output was incomplete.", 5000
            )
            return
        partial = last_combination_note(model) if process.property("last_only") else []
        self._only_last = bool(partial)
        self._set_combination_results(results)
        self._calculated_script_signature = signature
        self._set_buckling_results(
            buckling, influence, plastic=plastic, vibration=vibration
        )
        active = active_model(model)
        warnings = [
            *section_warnings(active),
            *hinge_warnings(active),
            *envelope_warnings(model),
            *stage_warnings(model),
            *(text for result in (*buckling, *plastic) for text in result.warnings),
        ]
        if warnings:
            self.statusBar().showMessage("Warning: " + " ".join(warnings))
        else:
            note = " ".join([*partial, self._hidden_forces_note()])
            if self._live_in_plane:
                note += " Like IQ 100, without buckling out of the plane."
            elif has_held_plane(model):
                note += " Like in IQ 100, all nodes are held out of the plane."
            self.statusBar().showMessage(f"Live calculation complete. {note}", 5000)

    def _add_canvas_node(self, x: float, coordinate: float) -> None:
        try:
            model = compile_commands(self.script_editor.toPlainText())
        except (TypeError, ValueError) as error:
            self.statusBar().showMessage(f"Cannot add node: {error}", 5000)
            return

        node_id = _next_identifier("N", _record_ids(model, "nodes"))
        command = _node_command(node_id, x, coordinate, model["view_plane"])
        if self.canvas_2d.mode == "beam":
            if self._append_model_command(command, "Could not add beam endpoint"):
                self._canvas_node_selected(node_id)
            return
        self._record_new_node(node_id, x, coordinate, command)

    def _record_new_node(
        self, node_id: str, x: float, coordinate: float, command: str
    ) -> None:
        source = self.script_editor.toPlainText()
        separator = "" if not source or source.endswith("\n") else "\n"
        raw_candidate = f"{source}{separator}{command}"
        candidate = self._resolve_duplicate_model_definitions(raw_candidate)
        if candidate is None:
            return
        try:
            candidate_model = compile_commands(candidate)
            if candidate != raw_candidate:
                if candidate != source:
                    self._replace_script_text(candidate)
                self.statusBar().showMessage(
                    f"Node {node_id} definition resolved.", 3000
                )
                return
            candidate_nodes = candidate_model.get("nodes")
            if not isinstance(candidate_nodes, list):
                raise TypeError("Model nodes must be a list")
            new_node = next(
                node
                for node in candidate_nodes
                if isinstance(node, dict) and node.get("id") == node_id
            )
            plane = candidate_model.get("view_plane", "xz")
            if plane not in ("xz", "xy"):
                raise TypeError("Model view_plane must be 'xz' or 'xy'")
            off_plane_coordinate = (
                float(new_node["y"]) if plane == "xz" else float(new_node["z"])
            )
            beam_ids = beams_at_point(
                source, x, coordinate, plane, off_plane_coordinate
            )
        except (TypeError, ValueError) as error:
            QMessageBox.warning(self, "Could not add node", str(error))
            return

        if not beam_ids:
            self._append_model_command(command, "Could not add node")
            return

        beam_label = "beam" if len(beam_ids) == 1 else "beams"
        beam_list = ", ".join(beam_ids)
        if not self._confirm_beam_split(_split_question(node_id, beam_ids)):
            self._append_model_command(command, "Could not add node")
            return

        try:
            candidate = split_beams_at_node(source, command, beam_ids)
        except (TypeError, ValueError) as error:
            QMessageBox.warning(self, "Could not split beam", str(error))
            return
        self._replace_script_text(candidate)
        self.statusBar().showMessage(
            f"Node {node_id} added; split {beam_label} {beam_list}.", 5000
        )

    def _confirm_beam_split(self, question: str) -> bool:
        dialog = QDialog(self)
        dialog.setObjectName("split_beam_dialog")
        dialog.setWindowTitle("Split beam?")
        layout = QVBoxLayout(dialog)
        message = QLabel(question, dialog)
        message.setObjectName("split_beam_question")
        layout.addWidget(message)

        buttons = QHBoxLayout()
        buttons.setObjectName("split_beam_button_row")
        buttons.addStretch()
        yes_button = QPushButton("Yes", dialog)
        yes_button.setObjectName("split_beam_yes")
        yes_button.setDefault(True)
        no_button = QPushButton("No", dialog)
        no_button.setObjectName("split_beam_no")
        buttons.addWidget(yes_button)
        buttons.addWidget(no_button)
        layout.addLayout(buttons)
        yes_button.clicked.connect(dialog.accept)
        no_button.clicked.connect(dialog.reject)
        return dialog.exec() == QDialog.DialogCode.Accepted

    def _replace_script_text(self, text: str) -> None:
        cursor = QTextCursor(self.script_editor.document())
        cursor.select(QTextCursor.SelectionType.Document)
        cursor.beginEditBlock()
        cursor.insertText(text)
        cursor.endEditBlock()
        self.script_editor.setTextCursor(cursor)

    def _canvas_node_selected(self, node_id: str) -> None:
        if self.canvas_2d.mode != "beam":
            return

        if self._beam_start_node is None:
            self._beam_start_node = node_id
            self.canvas_2d.set_pending_node(node_id)
            self.statusBar().showMessage(
                f"Beam start node {node_id} selected; click the end node."
            )
            return

        start_node = self._beam_start_node
        if start_node == node_id:
            self.statusBar().showMessage(
                "Choose a different node for the beam end.", 5000
            )
            return

        try:
            model = compile_commands(self.script_editor.toPlainText())
        except (TypeError, ValueError) as error:
            self.statusBar().showMessage(f"Cannot add beam: {error}", 5000)
            return

        beam_id = _next_identifier("B", _record_ids(model, "beams"))
        command = f"beam {beam_id} {start_node} {node_id}"
        if self._append_model_command(command, "Could not add beam"):
            self._beam_start_node = node_id
            self.canvas_2d.set_pending_node(node_id)
            self.statusBar().showMessage(
                f"Beam {beam_id} added; click the next node, or right-click to start "
                "at another place."
            )

    def _end_beam_chain(self) -> None:
        """Let the next click of the beam tool start at another place."""
        self._beam_start_node = None
        self.canvas_2d.set_pending_node(None)
        self.statusBar().showMessage("Click the start node of the next beam.")

    def _canvas_object_selected(self, kind: str, identifier: str) -> None:
        if not kind:
            self.statusBar().showMessage("Selection cleared.", 3000)
        elif kind == "support":
            self.statusBar().showMessage(
                f"Selected support at node {identifier}.", 3000
            )
        else:
            self.statusBar().showMessage(f"Selected {kind} {identifier}.", 3000)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Delete:
            nodes, beams = self.canvas_2d.selected_nodes_and_beams()
            if len(nodes) + len(beams) > 1:
                self.delete_nodes_and_beams(nodes, beams)
                event.accept()
                return
            selected = self.canvas_2d.selected_object()
            if selected is not None:
                kind, identifier = selected
                if kind == "node":
                    self.delete_node(identifier)
                elif kind == "beam":
                    self.delete_beam(identifier)
                elif kind == "support":
                    self.delete_support(identifier)
                elif kind == "load":
                    self.delete_distributed_load(int(identifier))
                else:
                    super().keyPressEvent(event)
                    return
                self.canvas_2d.clear_selection()
                event.accept()
                return
        super().keyPressEvent(event)

    def delete_nodes_and_beams(self, nodes: list[str], beams: list[str]) -> None:
        """Delete several objects in one undo step."""
        text = self.script_editor.toPlainText()
        try:
            for beam_id in beams:
                text = delete_beam_from_script(text, beam_id)
            for node_id in nodes:
                text = delete_node_from_script(text, node_id)
        except (TypeError, ValueError) as error:
            QMessageBox.warning(self, "Could not delete objects", str(error))
            return
        self._replace_script_text(text)
        self.canvas_2d.clear_selection()
        self.statusBar().showMessage(
            f"Deleted {_counted(len(nodes), len(beams))}.", 5000
        )

    def delete_beam(self, beam_id: str) -> None:
        try:
            candidate = delete_beam_from_script(
                self.script_editor.toPlainText(), beam_id
            )
        except (TypeError, ValueError) as error:
            QMessageBox.warning(self, "Could not delete beam", str(error))
            return
        self._replace_script_text(candidate)
        self.statusBar().showMessage(f"Beam {beam_id} deleted.", 3000)

    def delete_support(self, node_id: str) -> None:
        try:
            updated_script = delete_support_from_script(
                self.script_editor.toPlainText(),
                node_id,
            )
        except (TypeError, ValueError) as error:
            QMessageBox.warning(self, "Could not delete support", str(error))
            return
        self._replace_script_text(updated_script)
        self.statusBar().showMessage(
            f"Support at node {node_id} deleted.",
            3000,
        )

    def _diagram_component(self, diagram: str) -> str:
        """Return the internal force behind a button; V and M act in the plane."""
        in_xz = self.canvas_2d.view_plane == "xz"
        return {"V": "Vz" if in_xz else "Vy", "M": "My" if in_xz else "Mz"}.get(
            diagram, diagram
        )

    def _apply_result_preferences(self) -> None:
        """Show the buttons and draw the shear forces as chosen in the settings."""
        dimension = "2D" if self._shown_like else self._user_config.result_dimension
        self.result_buttons["V"].setText("Q" if self._shown_like == "IQ100" else "V")
        for name, action in self._result_actions.items():
            action.setVisible(
                name in ("N", "u") or (name in ("V", "M")) == (dimension == "2D")
            )
        active = self._active_result_diagram
        if active is not None and not self._result_actions[active].isVisible():
            self._set_result_diagram(active)
        drawing = {"RuckZuck": "axes", "IQ100": "forces"}.get(
            self._shown_like, self._user_config.shear_drawing
        )
        self.canvas_2d.set_shear_drawing(drawing, self._shown_like == "IQ100")

    def _lacks_results(self) -> bool:
        """Return whether results of some load combinations are missing or old."""
        text = self.script_editor.toPlainText()
        return self._only_last or self._calculated_script_signature != text

    def _set_combination_results(self, results: dict[str, CombinationResult]) -> None:
        """List all load combinations and show the previously chosen one again."""
        self._results = dict(results)
        box = self.combination_box
        chosen = self._combination_choice
        box.clear()
        for name in results:
            box.addItem(name, name)
        if len(results) > 1:
            self._results[_ENVELOPE] = envelope(results)
            box.addItem("Envelope (max/min)", _ENVELOPE)
        self._combination_box_action.setVisible(len(results) > 1 or self._only_last)
        self._combination_choice = chosen
        self._show_combination(max(box.findData(chosen), 0))

    def _choose_combination(self, index: int) -> None:
        self._combination_choice = self.combination_box.itemData(index)
        self._show_combination(index)

    def _show_combination(self, index: int) -> None:
        self.combination_box.setCurrentIndex(index)
        name = self.combination_box.itemData(index)
        result = self._results.get(name, CombinationResult())
        self.canvas_2d.set_support_reactions(result.reactions)
        self.canvas_2d.set_beam_diagrams(
            result.diagrams, result.axes, result.extremes, result.lower
        )
        self.canvas_2d.set_deflections(result.deflections)
        if self._active_result_diagram == "u":
            self._note_missing_deflections()

    def _note_missing_deflections(self) -> None:
        result = self._results.get(self.combination_box.currentData())
        if result is not None and result.lower is not None:
            text = "An envelope has no deflection line. Choose a load combination."
        elif result is not None and not result.deflections:
            text = "Deflections need a defined material and cross section."
        else:
            return
        self.statusBar().showMessage(text, 8000)

    def _hidden_forces_note(self) -> str:
        """Name internal forces that the 2D buttons do not show."""
        if self._user_config.result_dimension == "3D" and not self._shown_like:
            return ""
        shown = {self._diagram_component(name) for name in ("N", "V", "M")}
        hidden = sorted(
            {
                name
                for result in self._results.values()
                for diagram in result.diagrams.values()
                for name, samples in diagram.items()
                if name not in shown
                and any(abs(value) > 0.0005 for _, value in samples)
            }
        )
        if not hidden:
            return ""
        return (
            f"Not shown in 2D: {', '.join(hidden)}. Choose 3D results in "
            "Settings > Preferences."
        )

    def _set_result_diagram(self, diagram: str) -> None:
        buttons = self.result_buttons
        if self._active_result_diagram == diagram:
            for button in buttons.values():
                button.setChecked(False)
            self._active_result_diagram = None
            self.canvas_2d.set_result_diagram(None)
            return

        if (
            self._calculated_script_signature != self.script_editor.toPlainText()
            and not self.calculate()
        ):
            for button in buttons.values():
                button.setChecked(False)
            return

        for name, button in buttons.items():
            button.setChecked(name == diagram)
        self._active_result_diagram = diagram
        self._show_buckling_mode(None)
        self.canvas_2d.set_result_diagram(self._diagram_component(diagram))
        if diagram == "u":
            self._note_missing_deflections()

    def _set_buckling_results(
        self,
        results: list[BucklingResult],
        influence_lines: list[InfluenceLine] | None = None,
        motions: list[Motion] | None = None,
        plastic: list[PlasticResult] | None = None,
        vibration: VibrationResult | None = None,
    ) -> None:
        """List all calculated shapes and show the previously chosen one again.

        Each entry holds its key and the arguments for drawing it.
        """
        box = self.buckling_box
        box.clear()
        self._buckling_box_action.setVisible(
            self.buckling_action.isChecked()
            or self.plastic_action.isChecked()
            or self._has_influence_lines
            or bool(motions)
            or vibration is not None
        )
        if not (results or influence_lines or motions or plastic or vibration):
            box.addItem("Shapes: not calculated")
            self.canvas_2d.set_buckling_shape(None)
            return
        box.addItem("Shapes: hidden")
        for result in results:
            if not result.modes:
                box.addItem(f"{result.combination}: no buckling mode")
            for mode in result.modes:
                caption = (
                    f"{result.combination}, buckling mode {mode.number}: "
                    f"critical load factor {mode.factor:.4g}, mainly {mode.place}"
                )
                lengths = [
                    f"{entry.beam} (about {entry.axis}) {entry.length:.4g} m"
                    for entry in result.lengths
                    if entry.mode == mode.number
                ]
                if lengths:
                    caption += "\nBuckling lengths: " + ", ".join(
                        lengths[:_CAPTION_LENGTHS]
                    )
                    if len(lengths) > _CAPTION_LENGTHS:
                        caption += ", ..."
                if result.lengths:
                    caption += "\nAll buckling lengths are in the .out file."
                box.addItem(
                    f"{result.combination} mode {mode.number}: "
                    f"factor {mode.factor:.4g}",
                    ((result.combination, mode.number), mode.shape, caption, False),
                )
        for mode in vibration.modes if vibration else []:
            masses = ", ".join(
                f"{axis} {mass:.3g} %"
                for axis, mass in zip("XYZ", mode.masses, strict=True)
            )
            caption = (
                f"Vibration {mode.number}: {mode.frequency:.4g} Hz, mainly {mode.place}\n"
                f"Modal mass: {masses}"
            )
            caption += "".join(f"\n{note}" for note in vibration.notes)
            box.addItem(
                f"Vibration {mode.number}: {mode.frequency:.4g} Hz",
                ((_VIBRATION, mode.number), mode.shape, caption, False),
            )
        for result in plastic or []:
            key = (f"{_COLLAPSE}{result.combination}", 1)
            if result.factor is None:
                box.addItem(f"{result.combination}: no plastic collapse")
                continue
            steps = "\n".join(
                f"Hinge {number}: load factor {factor:.4g}, {place}"
                for number, (factor, place) in enumerate(result.history, 1)
            )
            caption = (
                f"{result.combination}, plastic collapse: load factor "
                f"{result.factor:.4g}\n{steps}"
            )
            lengths = self._beam_lengths
            hinges = [(beam, place / lengths[beam]) for beam, place in result.hinges]
            box.addItem(
                f"{result.combination} collapse: factor {result.factor:.4g}",
                (key, result.shape, caption, False, hinges),
            )
        for number, line in enumerate(influence_lines or [], 1):
            caption = (
                f"Influence line, {line.title}: "
                f"max {line.maximum:.4g}, min {line.minimum:.4g} per unit load"
            )
            box.addItem(
                f"Influence {line.title}", (("", number), line.shape(), caption, True)
            )
        for motion in motions or []:
            caption = (
                f"The structure is not stable. Motion {motion.number}: "
                f"mainly {motion.place}"
            )
            box.addItem(
                f"Motion {motion.number}: {motion.place}",
                ((_MOTION, motion.number), motion.shape, caption, False),
            )
        self._show_buckling_mode(self._buckling_choice)

    def _choose_buckling_mode(self, index: int) -> None:
        data = self.buckling_box.itemData(index)
        self._show_buckling_mode(data[0] if data else None)

    def _show_buckling_mode(self, choice: tuple[str, int] | None) -> None:
        """Draw the shape with this key, or hide the shape."""
        self._buckling_choice = choice
        for index in range(self.buckling_box.count()):
            data = self.buckling_box.itemData(index)
            if data and data[0] == choice:
                break
        else:
            self.buckling_box.setCurrentIndex(0)
            self.canvas_2d.set_buckling_shape(None)
            return
        self.buckling_box.setCurrentIndex(index)
        for button in self.result_buttons.values():
            button.setChecked(False)
        self._active_result_diagram = None
        self.canvas_2d.set_result_diagram(None)
        self.canvas_2d.set_buckling_shape(*data[1:])

    def _active_model(self) -> dict[str, object]:
        """Return the model without what is switched off, and remember notes on it."""
        model = compile_commands(self.script_editor.toPlainText())
        self._left_out = inactive_notes(model)
        return active_model(model)

    def _show_inactive(self, model: dict[str, object]) -> None:
        """Say permanently that parts of the model are switched off."""
        parts = [
            f"{count} {name}{'s' * (count > 1)}"
            for name in ("beam", "load")
            if (count := sum(not is_active(item) for item in model[f"{name}s"]))
        ]
        self._inactive_note.setText(f"Switched off: {', '.join(parts)}" * bool(parts))
        self._inactive_note.setToolTip("\n".join(inactive_notes(model)))

    def set_active(self, beams: list[str], loads: list[int], active: bool) -> None:
        """Switch beams and loads on or off in one undo step."""
        try:
            text = set_active(self.script_editor.toPlainText(), beams, loads, active)
        except (TypeError, ValueError) as error:
            QMessageBox.warning(self, "Could not change the script", str(error))
            return
        self._replace_script_text(text)
        self.canvas_2d.select_nodes_and_beams([], beams)

    def _show_beam_context_menu(self, beam_id: str, position: QPoint) -> None:
        model = self._model_for_dialog()
        if model is None:
            return
        _, selected = self.canvas_2d.selected_nodes_and_beams()
        beams = selected if beam_id in selected else [beam_id]
        off = all(not is_active(b) for b in model["beams"] if b["id"] in beams)
        count = f" {len(beams)} beams" if len(beams) > 1 else ""
        menu = QMenu(self)
        edit_action = menu.addAction("Edit beam")
        edit_action.setObjectName("edit_beam_context_action")
        edit_action.triggered.connect(lambda _checked=False: self.edit_beam(beam_id))
        delete_action = menu.addAction("Delete beam")
        delete_action.setObjectName("delete_beam_context_action")
        delete_action.triggered.connect(
            lambda _checked=False: self.delete_beam(beam_id)
        )
        menu.addSeparator()
        active_action = menu.addAction(f"Switch{count} {'on' if off else 'off'}")
        active_action.setObjectName("active_beam_context_action")
        active_action.triggered.connect(
            lambda _checked=False: self.set_active(beams, [], off)
        )
        self._execute_context_menu(menu, position)

    def _edit_canvas_object(self, kind: str, identifier: str) -> None:
        if kind == "node":
            self.edit_node(identifier)
        elif kind == "beam":
            self.edit_beam(identifier)
        elif kind == "support":
            self.edit_support(identifier)
        elif kind == "load":
            load_index = int(identifier)
            self.edit_load(load_index)
        else:
            raise ValueError(f"Unknown canvas object type {kind!r}")

    def _show_load_context_menu(self, load_id: str, position: QPoint) -> None:
        menu = QMenu(self)
        edit_action = menu.addAction("Edit load")
        edit_action.setObjectName("edit_load_context_action")
        delete_action = menu.addAction("Delete load")
        delete_action.setObjectName("delete_load_context_action")
        model = self._model_for_dialog()
        loads = model.get("loads") if model is not None else None
        load_index = int(load_id)
        edit_action.setEnabled(
            isinstance(loads, list)
            and 0 <= load_index < len(loads)
            and isinstance(loads[load_index], dict)
        )
        edit_action.triggered.connect(
            lambda _checked=False: self.edit_load(int(load_id))
        )
        delete_action.triggered.connect(
            lambda _checked=False: self.delete_distributed_load(int(load_id))
        )
        if edit_action.isEnabled():
            off = not is_active(loads[load_index])
            menu.addSeparator()
            active_action = menu.addAction("Switch on" if off else "Switch off")
            active_action.setObjectName("active_load_context_action")
            active_action.triggered.connect(
                lambda _checked=False: self.set_active([], [load_index], off)
            )
        self._execute_context_menu(menu, position)

    def _show_node_context_menu(self, node_id: str, position: QPoint) -> None:
        model = self._model_for_dialog()
        if model is None:
            return
        supports = model.get("supports")
        if not isinstance(supports, list):
            raise TypeError("Model supports must be a list")
        has_support = any(
            isinstance(support, dict) and support.get("node") == node_id
            for support in supports
        )

        menu = QMenu(self)
        delete_action = menu.addAction("Delete node")
        delete_action.setObjectName("delete_node_context_action")
        edit_action = menu.addAction("Edit node")
        edit_action.setObjectName("edit_node_context_action")
        selected, _ = self.canvas_2d.selected_nodes_and_beams()
        nodes = selected if node_id in selected else [node_id]
        hinge_action = menu.addAction(
            "Hinge" if len(nodes) == 1 else f"Hinge at {len(nodes)} nodes"
        )
        hinge_action.setObjectName("hinge_node_context_action")
        hinge_action.setCheckable(True)
        hinge_action.setChecked(
            all(node.get("hinge") for node in model["nodes"] if node["id"] in nodes)
        )
        hinge_action.triggered.connect(
            lambda checked: self.set_node_hinges(nodes, checked)
        )
        menu.setStyle(self._menu_style)
        menu.addSeparator()
        support_action = menu.addAction(
            "Edit support" if has_support else "Add support"
        )
        support_action.setObjectName("support_context_action")
        delete_action.triggered.connect(
            lambda _checked=False: self.delete_node(node_id)
        )
        edit_action.triggered.connect(lambda _checked=False: self.edit_node(node_id))
        if has_support:
            support_action.triggered.connect(
                lambda _checked=False: self.edit_support(node_id)
            )
        else:
            support_action.triggered.connect(
                lambda _checked=False: self.add_support(node_id)
            )
        if len(nodes) > 1:
            supports_action = menu.addAction(f"Support at {len(nodes)} nodes")
            supports_action.setObjectName("supports_context_action")
            supports_action.triggered.connect(
                lambda _checked=False: self.add_support(nodes)
            )
        self._execute_context_menu(menu, position)

    def _execute_context_menu(self, menu: QMenu, position: QPoint) -> None:
        menu.exec(position)

    def set_node_hinges(self, nodes: list[str], hinged: bool) -> None:
        """Connect all beams at the nodes by a hinge, or rigidly again."""
        try:
            text = set_node_hinges(self.script_editor.toPlainText(), nodes, hinged)
        except (TypeError, ValueError) as error:
            QMessageBox.warning(self, "Could not change the nodes", str(error))
            return
        self._replace_script_text(text)
        self.canvas_2d.select_nodes_and_beams(nodes, [])

    def delete_node(self, node_id: str) -> None:
        try:
            model = compile_commands(self.script_editor.toPlainText())
            beams = model.get("beams")
            loads = model.get("loads")
            supports = model.get("supports")
            if not isinstance(beams, list) or not isinstance(loads, list):
                raise TypeError("Model beams and loads must be lists")
            if not isinstance(supports, list):
                raise TypeError("Model supports must be a list")
            deleted_beams = {
                beam["id"]
                for beam in beams
                if isinstance(beam, dict)
                and isinstance(beam.get("id"), str)
                and node_id in (beam.get("node_start"), beam.get("node_end"))
            }
            deleted_load_count = sum(
                1
                for load in loads
                if isinstance(load, dict) and load.get("beam") in deleted_beams
            )
            has_support = any(
                isinstance(support, dict) and support.get("node") == node_id
                for support in supports
            )
            updated_script = delete_node_from_script(
                self.script_editor.toPlainText(), node_id
            )
        except (TypeError, ValueError) as error:
            QMessageBox.warning(self, "Could not delete node", str(error))
            return

        self._replace_script_text(updated_script)
        deleted_objects = [f"Deleted node {node_id}"]
        if deleted_beams:
            deleted_objects.append(
                f"{len(deleted_beams)} connected beam"
                f"{'s' if len(deleted_beams) != 1 else ''}"
            )
        if has_support:
            deleted_objects.append("its support")
        if deleted_load_count:
            deleted_objects.append(
                f"{deleted_load_count} associated distributed load"
                f"{'s' if deleted_load_count != 1 else ''}"
            )
        self.statusBar().showMessage(", ".join(deleted_objects) + ".", 5000)

    def _create_menu(self) -> None:
        file_menu = self.menuBar().addMenu("&File")
        new_action = file_menu.addAction("&New model")
        new_action.triggered.connect(self.new_script)
        open_action = file_menu.addAction("&Open script...")
        open_action.triggered.connect(lambda: self.open_script())
        file_menu.addSeparator()
        self.recent_menu = file_menu.addMenu("Recent &files")
        self._refresh_recent_menu()
        save_action = file_menu.addAction("&Save script")
        save_action.triggered.connect(lambda: self.save_script())
        save_as_action = file_menu.addAction("Save script &as...")
        save_as_action.triggered.connect(lambda: self.save_script_as())
        self.print_action = file_menu.addAction("&Print...")
        self.print_action.setShortcut(QKeySequence("Ctrl+P"))
        self.print_action.triggered.connect(self.print_preview)
        self.import_menu = file_menu.addMenu("&Import")
        import_iq100_action = self.import_menu.addAction("I&Q 100, frame (.esw)...")
        import_iq100_action.triggered.connect(lambda: self.import_iq100())
        import_stiff_action = self.import_menu.addAction("&STIFF, frame (.xlsx)...")
        import_stiff_action.triggered.connect(lambda: self.import_stiff())
        import_abaqus_action = self.import_menu.addAction("&Abaqus, frame (.inp)...")
        import_abaqus_action.triggered.connect(lambda: self.import_abaqus())
        import_table_action = self.import_menu.addAction(
            "&Table of nodes and beams (.csv, .txt)..."
        )
        import_table_action.triggered.connect(lambda: self.import_table())
        self.export_menu = file_menu.addMenu("&Export")
        export_teddy_action = self.export_menu.addAction("SOFiSTiK &TEDDY (.dat)...")
        export_teddy_action.triggered.connect(self.export_teddy_dat)
        export_condim_action = self.export_menu.addAction(
            "&ConDim, concrete sections (.txt)..."
        )
        export_condim_action.triggered.connect(self.export_condim)
        export_inca2_action = self.export_menu.addAction(
            "&INCA2, cross sections (.inc)..."
        )
        export_inca2_action.triggered.connect(self.export_inca2)
        export_iq100_action = self.export_menu.addAction("I&Q 100, frame (.esw)...")
        export_iq100_action.triggered.connect(self.export_iq100)
        export_stiff_action = self.export_menu.addAction("&STIFF, frame (.xlsx)...")
        export_stiff_action.triggered.connect(self.export_stiff)
        export_abaqus_action = self.export_menu.addAction("&Abaqus, frame (.inp)...")
        export_abaqus_action.triggered.connect(self.export_abaqus)
        export_ruckzuck_action = self.export_menu.addAction(
            "&RuckZuck, nodes and beams (.csv)..."
        )
        export_ruckzuck_action.triggered.connect(self.export_ruckzuck)
        self.export_menu.addSeparator()
        export_nonlinear_action = self.export_menu.addAction(
            "&Nonlinear MyFEM, relevant combinations (.mfs)..."
        )
        export_nonlinear_action.triggered.connect(self.export_nonlinear)
        file_menu.addSeparator()
        exit_action = file_menu.addAction("E&xit")
        exit_action.triggered.connect(self.close)

        self.edit_menu = self.menuBar().addMenu("&Edit")
        self.select_all_action = self.edit_menu.addAction("Select &all")
        self.select_all_action.triggered.connect(self.canvas_2d.select_all)
        self.beams_action = self.edit_menu.addAction("Material and section...")
        self.beams_action.setToolTip("Change the selected beams, or all beams")
        self.beams_action.triggered.connect(self.edit_beam_properties)
        self.springs_action = self.edit_menu.addAction("Springs between &nodes...")
        self.springs_action.triggered.connect(self.manage_springs)
        self.generate_action = self.edit_menu.addAction("&Generate structure...")
        self.generate_action.triggered.connect(self.generate_structure)
        self.edit_menu.addSeparator()
        self.transform_actions = {
            kind: self.edit_menu.addAction(text)
            for kind, text in (
                ("shift", "&Copy or move..."),
                ("rotate", "&Rotate..."),
                ("mirror", "&Mirror..."),
            )
        }
        for kind, action in self.transform_actions.items():
            action.triggered.connect(
                lambda _checked=False, kind=kind: self.transform_selection(kind)
            )

        self.scale_action = self.edit_menu.addAction("&Scale...")
        self.scale_action.triggered.connect(self.scale_selection)
        self.intersect_action = self.edit_menu.addAction("&Intersect beams")
        self.intersect_action.setToolTip(
            "Connect crossing beams by common nodes: the selected or all beams"
        )
        self.intersect_action.triggered.connect(self.intersect_selection)
        self.edit_menu.addSeparator()
        self.background_action = self.edit_menu.addAction("&Background image...")
        self.background_action.triggered.connect(self.edit_background)

        self.view_menu = self.menuBar().addMenu("&View")
        self.zoom_action = self.view_menu.addAction("&Zoom to model")
        self.zoom_action.setShortcut(QKeySequence("Ctrl+0"))
        self.zoom_action.triggered.connect(self.canvas_2d.zoom_to_model)
        self.zoom_window_action = self.view_menu.addAction(
            _load_icon("zoomWindow_icon_RFEM5.png", _RFEM5_ICONS), "Zoom &window"
        )
        self.zoom_window_action.setIconVisibleInMenu(False)
        self.zoom_window_action.setToolTip("Drag a frame around the part to enlarge")
        self.zoom_window_action.triggered.connect(self._zoom_to_window)
        self.show_all_action = self.view_menu.addAction("Show &everything")
        self.show_all_action.triggered.connect(self._show_all_parts)
        self.view_menu.addSeparator()
        self.view_actions = {}
        for part, text in (*VIEW_PARTS.items(), (_SCRIPT_PART, "S&cript and commands")):
            if part == _SCRIPT_PART:
                self.view_menu.addSeparator()
            action = self.view_menu.addAction(text)
            action.setCheckable(True)
            action.setChecked(part not in self._user_config.hidden_parts)
            action.toggled.connect(self._change_view)
            self.view_actions[part] = action
        self._hidden_note = QLabel(self)
        self._hidden_note.setObjectName("hidden_note")
        self.statusBar().addPermanentWidget(self._hidden_note)
        self._inactive_note = QLabel(self)
        self._inactive_note.setObjectName("inactive_note")
        self._inactive_note.setStyleSheet("color: #b45309; font-weight: bold")
        self.statusBar().addPermanentWidget(self._inactive_note)
        self._apply_view()

        self.analysis_menu = self.menuBar().addMenu("&Analysis")
        calculate_action = self.analysis_menu.addAction("&Calculate")
        calculate_action.triggered.connect(self.calculate)
        self.analysis_menu.addSeparator()
        self.second_order_action = self.analysis_menu.addAction("Second-order theory")
        self.second_order_action.setCheckable(True)
        self.second_order_action.triggered.connect(self._set_second_order)
        self.third_order_action = self.analysis_menu.addAction(
            "Third-order theory (large deformations)"
        )
        self.third_order_action.setCheckable(True)
        self.third_order_action.triggered.connect(self._set_third_order)
        self.buckling_action = self.analysis_menu.addAction("Buckling analysis")
        self.buckling_action.setCheckable(True)
        self.buckling_action.triggered.connect(self._set_buckling)
        self.plastic_action = self.analysis_menu.addAction("Plastic hinge analysis")
        self.plastic_action.setCheckable(True)
        self.plastic_action.triggered.connect(self._set_plastic)
        self.vibration_action = self.analysis_menu.addAction("&Natural frequencies...")
        self.vibration_action.triggered.connect(self.set_natural_frequencies)
        self.analysis_menu.addSeparator()
        self.combinations_action = self.analysis_menu.addAction(
            "&Load combinations (EN 1990)..."
        )
        self.combinations_action.triggered.connect(self.make_load_combinations)
        self.imperfections_action = self.analysis_menu.addAction("Imperfections...")
        self.imperfections_action.triggered.connect(self.manage_imperfections)
        self.stages_action = self.analysis_menu.addAction("Construction &stages...")
        self.stages_action.triggered.connect(self.manage_stages)
        self.influence_action = self.analysis_menu.addAction("Influence lines...")
        self.influence_action.triggered.connect(self.manage_influence_lines)
        self.checks_action = self.analysis_menu.addAction(
            "Stresses and &deflections..."
        )
        self.checks_action.triggered.connect(self.show_checks)
        self.stiffness_action = self.analysis_menu.addAction("Stiffness matrix...")
        self.stiffness_action.triggered.connect(self.show_stiffness_matrix)

        # The Windows styles draw no box for an unchecked menu entry; Fusion does.
        self._menu_style = QStyleFactory.create("Fusion")
        self._menu_style.setParent(self)
        for menu in (self.view_menu, self.analysis_menu):
            menu.setStyle(self._menu_style)

        self.settings_menu = self.menuBar().addMenu("&Settings")
        self.settings_action = self.settings_menu.addAction("&Preferences...")
        self.settings_action.triggered.connect(self.show_preferences)
        self.extensions_action = self.settings_menu.addAction("&Extensions...")
        self.extensions_action.triggered.connect(self.show_extensions)

        self.programs_menu = self.menuBar().addMenu("E&xtensions")
        self._fill_programs_menu()

        self.help_menu = self.menuBar().addMenu("&Help")
        self.instructions_action = self.help_menu.addAction("&GUI instructions...")
        self.instructions_action.triggered.connect(self.show_gui_instructions)
        self.command_help_action = self.help_menu.addAction("Help on the &command")
        self.command_help_action.setShortcut(QKeySequence("F1"))
        self.command_help_action.triggered.connect(self.show_command_help)
        self.mfs_documentation_action = self.help_menu.addAction(
            "&MyFEM .mfs documentation..."
        )
        self.mfs_documentation_action.triggered.connect(self.open_mfs_documentation)
        if is_packed():
            self.update_action = self.help_menu.addAction("Check for &updates...")
            self.update_action.triggered.connect(self.check_for_release)
        else:
            self.update_action = self.help_menu.addAction("&Update instructions...")
            self.update_action.triggered.connect(self.show_update_information)
        self.about_action = self.help_menu.addAction("&About MyFEM")
        self.about_action.triggered.connect(self.show_about)
        self.help_menu.addSeparator()
        self.project_action = self.help_menu.addAction("MyFEM on &GitHub")
        self.project_action.triggered.connect(self.open_project_page)

    def _extensions(self) -> list[Extension]:
        folder = self._user_config.extensions_folder
        return find_extensions(
            Path(folder) if folder else default_folder(_PROJECT_ROOT)
        )

    def _program(self, extension: Extension) -> str:
        """Return the program that an extension uses."""
        return self._user_config.programs.get(extension.id) or extension.program

    def _fill_programs_menu(self) -> None:
        """Offer the installed extensions that design or check beams."""
        self.programs_menu.clear()
        for extension in self._extensions():
            if extension.kind == "reinforcement":
                menu = self.programs_menu.addMenu(extension.name)
                action = menu.addAction("Determine &reinforcement...")
                action.triggered.connect(
                    lambda _=False, item=extension: self.determine_reinforcement(item)
                )
                if extension.website and not Path(self._program(extension)).is_file():
                    get = menu.addAction(f"&Get {extension.name}...")
                    get.triggered.connect(
                        lambda _=False, address=extension.website: (
                            QDesktopServices.openUrl(QUrl(address))
                        )
                    )
            elif extension.kind == "checks":
                menu = self.programs_menu.addMenu(extension.name)
                action = menu.addAction("Design &checks...")
                action.triggered.connect(
                    lambda _=False, item=extension: self.show_design_checks(item)
                )
        if self.programs_menu.isEmpty():
            missing = self.programs_menu.addAction("No design extension is installed")
            missing.setEnabled(False)
        self.programs_menu.addSeparator()
        manage = self.programs_menu.addAction("&Manage extensions...")
        manage.triggered.connect(self.show_extensions)

    def _solver_of(self, model: dict[str, object]) -> str:
        """Return the solver that Calculate uses: that of the script comes first."""
        chosen = analysis_solver(model)
        if (
            "solver" in model.get("analysis", {})
            or analysis_order(model) == 3
            or any(beam.get("rigid") for beam in model["beams"])
        ):
            return chosen
        return self._user_config.solver

    def _show_all_parts(self) -> None:
        for action in self.view_actions.values():
            action.setChecked(True)

    def _change_view(self) -> None:
        """Apply and remember the choice in the View menu."""
        self._user_config.hidden_parts = [
            part for part, action in self.view_actions.items() if not action.isChecked()
        ]
        self._apply_view()
        if not save_user_config(self._config_path, self._user_config):
            self.statusBar().showMessage(f"Could not write {self._config_path}", 5000)

    def _apply_view(self) -> None:
        hidden = self._user_config.hidden_parts
        self.canvas_2d.set_hidden_parts(hidden)
        self.canvas_2d.set_grid_step(self._user_config.grid_step)
        for widget in (self.script_editor, self.command_row):
            widget.setVisible(_SCRIPT_PART not in hidden)
        # Hidden loads and supports still act, so this must stay visible.
        acting = [part for part in ("supports", "loads") if part in hidden]
        self._hidden_note.setText(f"Hidden: {', '.join(acting)}" if acting else "")

    def _create_toolbar(self) -> None:
        self.file_toolbar = QToolBar("File actions", self)
        self.file_toolbar.setObjectName("file_toolbar")
        self.file_toolbar.setMovable(False)
        self.file_toolbar.setFloatable(False)
        self.file_toolbar.setIconSize(QSize(ICON_SIZE, ICON_SIZE))
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, self.file_toolbar)

        self.new_action = self.file_toolbar.addAction(
            _load_icon("newFile_icon_RFEM6.png"), "New"
        )
        self.new_action.setToolTip("New model; Save creates .mfs and .json files")
        self.new_action.triggered.connect(self.new_script)

        self.open_action = self.file_toolbar.addAction(
            _load_icon("open_icon_RFEM6.png"), "Open script"
        )
        self.open_action.setToolTip("Open a MyFEM .mfs script")
        self.open_action.triggered.connect(self.open_script)

        self.save_action = self.file_toolbar.addAction(
            _load_icon("save_icon_RFEM6.png"), "Save script"
        )
        self.save_action.setToolTip("Save the .mfs script and matching .json model")
        self.save_action.triggered.connect(self.save_script)

        self.undo_action = self.file_toolbar.addAction(
            _load_icon("undo_icon_RFEM6.png"), "Undo"
        )
        self.undo_action.setToolTip("Undo the last script edit (Ctrl+Z)")
        self.undo_action.setShortcuts(QKeySequence.StandardKey.Undo)
        self.undo_action.triggered.connect(self.script_editor.undo)
        self.script_editor.undoAvailable.connect(self.undo_action.setEnabled)
        self.undo_action.setEnabled(self.script_editor.document().isUndoAvailable())

        undo_image = _load_icon("undo_icon_RFEM6.png").pixmap(64)
        self.redo_action = self.file_toolbar.addAction(
            QIcon(undo_image.transformed(QTransform().scale(-1, 1))), "Redo"
        )
        self.redo_action.setToolTip("Redo the last undone script edit (Ctrl+Shift+Z)")
        self.redo_action.setShortcuts(
            [QKeySequence("Ctrl+Shift+Z"), QKeySequence("Ctrl+Y")]
        )
        self.redo_action.triggered.connect(self.script_editor.redo)
        self.script_editor.redoAvailable.connect(self.redo_action.setEnabled)
        self.redo_action.setEnabled(self.script_editor.document().isRedoAvailable())

        self.select_action = self.file_toolbar.addAction(pointer_icon(), "Select")
        self.select_action.setToolTip(
            "Select and edit objects; ends the current command (Esc)"
        )
        self.select_action.triggered.connect(lambda: self._set_canvas_mode("select"))

        self.add_node_action = self.file_toolbar.addAction(
            _load_icon("newNode_icon_RFEM6.png"), "Add node"
        )
        self.add_node_action.setToolTip(
            "Left-click: create nodes graphically, click again or press Esc to end; "
            "right-click: enter coordinates"
        )
        self.add_node_action.triggered.connect(lambda: self._toggle_canvas_mode("node"))
        self._install_right_click_dialog(
            self.file_toolbar.widgetForAction(self.add_node_action), "node"
        )

        self.add_beam_action = self.file_toolbar.addAction(
            _load_icon("newBeam_icon_RFEM6.png"), "Add beam"
        )
        self.add_beam_action.setToolTip(
            "Left-click: draw connected beams, right-click on the canvas starts at "
            "another place, click again or press Esc to end; "
            "right-click: enter endpoints"
        )
        self.add_beam_action.triggered.connect(lambda: self._toggle_canvas_mode("beam"))
        self._install_right_click_dialog(
            self.file_toolbar.widgetForAction(self.add_beam_action), "beam"
        )

        self.add_support_action = self.file_toolbar.addAction(
            _load_icon("Support_icon_RFEM6.png"), "Add support"
        )
        self.add_support_action.setToolTip(
            "Left-click: choose nodes or empty places for supports on the canvas; "
            "right-click: choose the node in a dialog"
        )
        self.add_support_action.triggered.connect(self._start_support_tool)
        self._install_right_click_dialog(
            self.file_toolbar.widgetForAction(self.add_support_action), "support"
        )
        self._tool_actions = {
            "select": self.select_action,
            "node": self.add_node_action,
            "beam": self.add_beam_action,
            "support": self.add_support_action,
        }
        for action in self._tool_actions.values():
            action.setCheckable(True)
        self.select_action.setChecked(True)

        self.add_load_action = self.file_toolbar.addAction(
            _load_icon("nodeLoad_icon_RFEM5.png", _RFEM5_ICONS), "Add load"
        )
        self.add_load_action.setToolTip("Add a nodal, point, or distributed load")
        self.add_load_action.triggered.connect(self.add_load)

        self.manage_materials_action = self.file_toolbar.addAction(
            material_icon(),
            "Materials",
        )
        self.manage_materials_action.setObjectName("manage_materials_action")
        self.manage_materials_action.setToolTip(
            "Create, edit, or delete material definitions"
        )
        self.manage_materials_action.triggered.connect(self.manage_materials)

        self.manage_sections_action = self.file_toolbar.addAction(
            section_icon(),
            "Sections",
        )
        self.manage_sections_action.setObjectName("manage_sections_action")
        self.manage_sections_action.setToolTip(
            "Create, edit, or delete cross-section definitions"
        )
        self.manage_sections_action.triggered.connect(self.manage_sections)

        self.calculate_action = self.file_toolbar.addAction(
            _load_icon("calculate_icon_RFEM6.png"), "Calculate"
        )
        self.calculate_action.setToolTip(
            "Save .mfs and .json, generate .py, run PyNite, and write .out"
        )
        self.calculate_action.triggered.connect(self.calculate)

        self.file_toolbar.addAction(self.zoom_window_action)
        self.calculator_action = self.file_toolbar.addAction(
            calculator_icon(), "Calculator"
        )
        self.calculator_action.triggered.connect(self.open_calculator)
        self._find_calculator()

        self.file_toolbar.addSeparator()
        self._result_actions = {
            name: self.file_toolbar.addWidget(button)
            for name, button in self.result_buttons.items()
        }
        self._apply_result_preferences()
        self.values_button = QPushButton("1.2")
        self.values_button.setObjectName("result_values_button")
        self.values_button.setToolTip(
            "Write values at the diagrams. Pointing at a beam also shows its values."
        )
        self.values_button.setCheckable(True)
        values_action = self.view_actions["result_values"]
        self.values_button.setChecked(values_action.isChecked())
        self.values_button.setFixedSize(32, 32)
        self.values_button.toggled.connect(values_action.setChecked)
        values_action.toggled.connect(self.values_button.setChecked)
        self.file_toolbar.addWidget(self.values_button)
        self._combination_box_action = self.file_toolbar.addWidget(self.combination_box)
        self._combination_box_action.setVisible(False)
        self._buckling_box_action = self.file_toolbar.addWidget(self.buckling_box)

    def show_about(self) -> None:
        dialog = QDialog(self)
        dialog.setWindowTitle("About MyFEM")
        dialog.resize(700, 500)
        layout = QVBoxLayout(dialog)
        browser = QTextBrowser(dialog)
        browser.setOpenExternalLinks(True)
        browser.setHtml(_about_html())
        layout.addWidget(browser)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, dialog)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        dialog.exec()

    def show_command_help(self) -> None:
        """Show the manual page of the command being edited, or the overview."""
        line = ""
        if self.script_editor.hasFocus():
            line = self.script_editor.textCursor().block().text()
        elif self.command_input.hasFocus():
            line = self.command_input.text()
        if self._command_help is None:
            self._command_help = CommandHelp(self)
        self._command_help.show_page(help_page(line))
        self._command_help.show()
        self._command_help.raise_()

    def show_gui_instructions(self) -> None:
        QMessageBox.information(self, "GUI instructions", _GUI_INSTRUCTIONS)

    def show_extensions(self) -> None:
        """Install free fonts, and choose the programs that extensions use."""
        config = self._user_config
        dialog = ExtensionsDialog(
            self,
            self._font_folder,
            config.extensions_folder or str(default_folder(_PROJECT_ROOT)),
            config.programs,
            self._config_path.parent,
        )
        accepted = dialog.exec() == QDialog.DialogCode.Accepted
        self._apply_script_font()
        self._find_calculator()
        if not accepted:
            return
        folder = dialog.extensions_folder()
        usual = str(default_folder(_PROJECT_ROOT))
        config.extensions_folder = "" if folder == usual else folder
        config.programs = dialog.programs()
        self._fill_programs_menu()
        self._save_preferences()

    def _find_calculator(self) -> None:
        """Offer the best calculator of this computer, if there is one."""
        self._calculator = find_calculator(self._config_path.parent)
        self.calculator_action.setEnabled(self._calculator is not None)
        self.calculator_action.setToolTip(
            f"Open the calculator {self._calculator.name}"
            if self._calculator
            else "No calculator found; Settings > Extensions installs Qalculate!"
        )

    def open_calculator(self) -> None:
        """Start the calculator, which goes on without MyFEM."""
        if self._calculator is None:
            return
        program, *arguments = self._calculator.command
        started = QProcess.startDetached(program, arguments, str(Path.home()))
        if not started[0]:
            QMessageBox.warning(
                self, "Could not open the calculator", f"Could not start {program}."
            )

    def _zoom_to_window(self) -> None:
        self.canvas_2d.set_zooming(not self.canvas_2d.zooming)
        if self.canvas_2d.zooming:
            self.statusBar().showMessage(
                "Drag a frame around the part to enlarge. Esc or a right-click cancels."
            )
        else:
            self.statusBar().clearMessage()

    def _save_preferences(self) -> None:
        if not save_user_config(self._config_path, self._user_config):
            QMessageBox.warning(
                self,
                "Could not save MyFEM settings",
                f"Could not write {self._config_path}",
            )

    def _apply_script_font(self) -> None:
        """Show the script in the chosen font, or in the best existing one."""
        font = QFont(self._program_font)
        if self._user_config.script_font:
            font.setFamily(script_font_family(self._user_config.script_font))
        if self._user_config.script_font_size:
            font.setPointSize(self._user_config.script_font_size)
        self.script_editor.setFont(font)

    def show_preferences(self) -> None:
        dialog = QDialog(self)
        dialog.setWindowTitle("MyFEM settings")
        dialog.resize(560, 180)
        form = QFormLayout(dialog)

        location = QLineEdit(str(self._config_path), dialog)
        location.setObjectName("settings_path")
        location.setReadOnly(True)
        location.setToolTip("MyFEM stores these settings and the recent files here")
        location.setCursorPosition(0)
        open_folder = QPushButton("Open folder", dialog)
        open_folder.setObjectName("open_settings_folder")
        open_folder.setEnabled(self._config_path.parent.is_dir())
        open_folder.clicked.connect(
            lambda: QDesktopServices.openUrl(
                QUrl.fromLocalFile(str(self._config_path.parent))
            )
        )
        location_row = QHBoxLayout()
        location_row.addWidget(location, 1)
        location_row.addWidget(open_folder)
        form.addRow("Settings file:", location_row)

        dimension = QComboBox(dialog)
        dimension.setObjectName("result_dimension")
        dimension.addItem("2D: N, V, M in the displayed plane", "2D")
        dimension.addItem("3D: N, Vy, Vz, T, My, Mz", "3D")
        dimension.setCurrentIndex(
            dimension.findData(self._user_config.result_dimension)
        )
        axial = QComboBox(dialog)
        axial.setObjectName("axial_convention")
        axial.addItem("Tension is positive (right-handed)", False)
        axial.addItem("Compression is positive", True)
        axial.setCurrentIndex(int(self._user_config.compression_positive))
        axial.setToolTip(
            "New models record this as a convention command. Edit the command to "
            "change an existing model."
        )
        shear = QComboBox(dialog)
        shear.setObjectName("shear_drawing")
        shear.addItem("Following the forces from start to end (TU Wien)", "forces")
        shear.addItem("Along the local axis (TU Graz)", "axes")
        shear.setCurrentIndex(shear.findData(self._user_config.shear_drawing))
        angle_unit = QComboBox(dialog)
        angle_unit.setObjectName("angle_unit")
        for key, (name, _, _) in ANGLE_UNITS.items():
            angle_unit.addItem(name, key)
        angle_unit.setCurrentIndex(angle_unit.findData(self._user_config.angle_unit))
        angle_unit.setToolTip("Dialogs start with this unit; scripts always use rad")
        grid_step = QDoubleSpinBox(dialog)
        grid_step.setObjectName("grid_step")
        grid_step.setRange(0.0, 1000.0)
        grid_step.setDecimals(3)
        grid_step.setSingleStep(0.1)
        grid_step.setSuffix(" m")
        grid_step.setSpecialValueText("Automatic")
        grid_step.setValue(self._user_config.grid_step)
        grid_step.setToolTip(
            "0 fits the grid to the zoom. Clicks snap to the grid. A fixed grid is "
            "hidden while its lines are too close together, but clicks still snap."
        )
        script_font = QComboBox(dialog)
        script_font.setObjectName("script_font")
        script_font.addItem(f"Program font: {self._program_font.family()}", "")
        for family in SCRIPT_FONTS:
            existing = script_font_family(family)
            missing = "" if existing == family else f" (missing, shows {existing})"
            script_font.addItem(f"{family}{missing}", family)
        script_font.setCurrentIndex(script_font.findData(self._user_config.script_font))
        script_font.setToolTip(
            "Settings > Extensions > Fonts installs Liberation Mono and DejaVu Sans "
            "Mono. Courier New is not free, so it is only used if the computer has it."
        )
        font_size = QSpinBox(dialog)
        font_size.setObjectName("script_font_size")
        font_size.setRange(6, 48)
        font_size.setSuffix(" pt")
        program_size = QFontInfo(self._program_font).pointSize()
        font_size.setValue(self._user_config.script_font_size or program_size)
        font_row = QHBoxLayout()
        font_row.addWidget(script_font, 1)
        font_row.addWidget(font_size)
        solver = QComboBox(dialog)
        solver.setObjectName("solver")
        installed = any(item.id == IQ100 for item in self._extensions())
        solver.addItem("PyNiteFEA", "pynite")
        solver.addItem("Analytical MyFEM", "analytic")
        needed = "IQ100 required" if installed else "Addon-required"
        solver.addItem(f"IQ100 ({needed})", "iq100")
        solver.setCurrentIndex(solver.findData(self._user_config.solver))
        solver.setToolTip(
            "Used by Calculate for all models without analysis solver=... in the "
            "script. IQ100 needs its extension and the program itself on Windows; "
            "Settings > Extensions shows both. The live calculation then uses PyNite."
        )
        refinement = QComboBox(dialog)
        refinement.setObjectName("refinement")
        for factor, name in zip(
            REFINEMENTS, ("Normal", "Fine", "Very fine"), strict=True
        ):
            refinement.addItem(f"{name} ({factor} x elements)", factor)
        refinement.setCurrentIndex(refinement.findData(self._user_config.refinement))
        refinement.setToolTip(
            "Number of elements per beam in PyNite. More elements matter for beams with "
            "a varying cross section or bedding, second-order theory, and buckling, but "
            "take longer. The analytical solver has no elements."
        )
        combinations = QComboBox(dialog)
        combinations.setObjectName("last_combination_only")
        combinations.addItem("Calculate all", False)
        combinations.addItem("Calculate only the last one", True)
        combinations.setCurrentIndex(int(self._user_config.last_combination_only))
        combinations.setToolTip(
            "The last combination of the script alone is faster, for example if a file "
            "has many load steps. Others can be more unfavourable. Design checks, and "
            "exports that need results, still calculate all."
        )
        form.addRow("Solver:", solver)
        form.addRow("Load combinations:", combinations)
        form.addRow("Elements of PyNite:", refinement)
        form.addRow("Script font:", font_row)
        form.addRow("Grid:", grid_step)
        form.addRow("Angles in dialogs:", angle_unit)
        form.addRow("Result diagrams:", dimension)
        form.addRow("N in new models:", axial)
        form.addRow("Draw positive shear:", shear)
        variable = QSpinBox(dialog)
        variable.setObjectName("second_order_loads")
        variable.setRange(1, MAX_VARIABLE_LOADS)
        variable.setValue(self._user_config.second_order_loads)
        variable.setToolTip(
            "Each load that can act or be absent doubles the number of combinations "
            "for second-order theory: 4 loads give 16, 8 loads give 256. Imports with "
            "more such loads use first-order theory and an envelope."
        )
        form.addRow("Variable loads, second order:", variable)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel,
            dialog,
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        self._user_config.grid_step = grid_step.value()
        self.canvas_2d.set_grid_step(self._user_config.grid_step)
        self._user_config.script_font = script_font.currentData()
        size = font_size.value()
        self._user_config.script_font_size = 0 if size == program_size else size
        self._apply_script_font()
        self._user_config.second_order_loads = variable.value()
        solver_changed = (
            solver.currentData(),
            refinement.currentData(),
            combinations.currentData(),
        ) != (
            self._user_config.solver,
            self._user_config.refinement,
            self._user_config.last_combination_only,
        )
        self._user_config.last_combination_only = combinations.currentData()
        self._user_config.solver = solver.currentData()
        self._user_config.refinement = refinement.currentData()
        self._user_config.angle_unit = angle_unit.currentData()
        self._user_config.result_dimension = dimension.currentData()
        self._user_config.compression_positive = axial.currentData()
        self._user_config.shear_drawing = shear.currentData()
        self._apply_result_preferences()
        if self._new_model and not self.script_editor.document().isModified():
            self.script_editor.setPlainText(self._initial_script())
            self.script_editor.document().setModified(False)
        if solver_changed:
            self._output_signature = None
            self._refresh_model_canvas()
        self._save_preferences()

    def open_mfs_documentation(self) -> None:
        documentation = _PROJECT_ROOT / "docs" / "mfs" / "README.md"
        if not documentation.is_file():
            QMessageBox.warning(
                self,
                "Could not open .mfs documentation",
                f"Documentation file not found:\n{documentation}",
            )
            return
        url = QUrl.fromLocalFile(str(documentation))
        if not QDesktopServices.openUrl(url):
            QMessageBox.warning(
                self,
                "Could not open .mfs documentation",
                f"Open this file in a local Markdown viewer:\n{documentation}",
            )

    def show_update_information(self) -> None:
        dialog = QMessageBox(self)
        dialog.setIcon(QMessageBox.Icon.Information)
        dialog.setWindowTitle("MyFEM update instructions")
        dialog.setText(_update_instructions())
        update_button = dialog.addButton(
            "Update now", QMessageBox.ButtonRole.AcceptRole
        )
        dialog.addButton(QMessageBox.StandardButton.Close)
        dialog.exec()
        if dialog.clickedButton() is update_button:
            self.install_update()

    def check_for_release(self) -> None:
        """Look for a newer packed MyFEM and offer its download page."""
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            release = latest_release()
        except UpdateError as error:
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(self, "Could not check for updates", str(error))
            return
        QApplication.restoreOverrideCursor()
        if release is None or not is_newer(release.version, FORMAT_VERSION):
            text = (
                "No version has been published yet."
                if release is None
                else "MyFEM is up to date."
            )
            QMessageBox.information(
                self, "MyFEM update", f"{text}\n\nInstalled: {FORMAT_VERSION}"
            )
            return
        file = matching_file(release)
        dialog = QMessageBox(self)
        dialog.setIcon(QMessageBox.Icon.Information)
        dialog.setWindowTitle("MyFEM update")
        dialog.setText(
            f"A new version is available: {release.version}\n"
            f"Installed: {FORMAT_VERSION}\n\n"
            + (f"Download {file}, " if file else "Download the file for your system, ")
            + "close MyFEM, and install it in the same way as this version."
        )
        button = dialog.addButton(
            "Open download page", QMessageBox.ButtonRole.AcceptRole
        )
        dialog.addButton(QMessageBox.StandardButton.Close)
        dialog.exec()
        if dialog.clickedButton() is button and not QDesktopServices.openUrl(
            QUrl(RELEASE_PAGE)
        ):
            QMessageBox.warning(
                self,
                "Could not open the download page",
                f"Open this URL in a browser:\n{RELEASE_PAGE}",
            )

    def install_update(self) -> None:
        """Update this MyFEM folder from GitHub after asking for confirmation."""
        root = installation_root()
        git = find_git()
        try:
            check_installation_root(root)
            method = choose_update_method(root, git)
        except UpdateError as error:
            QMessageBox.warning(self, "MyFEM update not possible", str(error))
            return
        answer = QMessageBox.question(
            self,
            "Install MyFEM update",
            f"{describe_update_method(method, root)}\n\nContinue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        backup_name = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        force = False
        while True:
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            try:
                result = run_update(root, method, git, backup_name, force=force)
                break
            except ForceableUpdateError as error:
                QApplication.restoreOverrideCursor()
                answer = QMessageBox.question(
                    self,
                    "Force MyFEM update?",
                    f"{error}\n\nForce the update? Changed files are copied to "
                    f"'update_backup' and local commits are kept on a backup "
                    "branch; then the folder is set to the GitHub version.",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No,
                )
                if answer != QMessageBox.StandardButton.Yes:
                    return
                force = True
                continue
            except (UpdateError, OSError) as error:
                QApplication.restoreOverrideCursor()
                QMessageBox.warning(self, "MyFEM update failed", str(error))
                return
        QApplication.restoreOverrideCursor()
        if not result.changed_files:
            QMessageBox.information(
                self,
                "MyFEM update",
                f"MyFEM is already up to date.\n\n{result.details}",
            )
            return
        backup = (
            f"\n\nReplaced files were backed up to:\n{result.backup_folder}"
            if result.backup_folder is not None
            else ""
        )
        QMessageBox.information(
            self,
            "MyFEM update installed",
            f"{result.details}\n{len(result.changed_files)} file(s) updated."
            f"{backup}\n\nRestart MyFEM (run_myfem.sh, run_myfem.bat or "
            "'uv run myfem'); uv installs new dependencies on start.",
        )

    def open_project_page(self) -> None:
        if not QDesktopServices.openUrl(QUrl(_PROJECT_URL)):
            QMessageBox.warning(
                self,
                "Could not open MyFEM on GitHub",
                f"Open this URL in a browser:\n{_PROJECT_URL}",
            )

    def _model_for_dialog(self) -> dict[str, object] | None:
        try:
            return compile_commands(self.script_editor.toPlainText())
        except (TypeError, ValueError) as error:
            QMessageBox.warning(self, "Cannot add model object", str(error))
            return None

    def _plane_if_2d(self, model: dict[str, object]) -> str | None:
        """Return the view plane of a 2D model, else None.

        The solver treats 2D and 3D declarations alike, so only the script tells.
        Without a declaration, a model is 2D unless something leaves the plane.
        """
        plane = str(model["view_plane"])
        for line in self.script_editor.toPlainText().splitlines():
            tokens = shlex.split(line, comments=True)
            if tokens[:1] == ["model"]:
                planar = [token.lower() for token in tokens[1:2]]
                return plane if planar in (["2d"], ["ruckzuck"], ["iq100"]) else None
        return plane if is_planar(model, plane) else None

    def _resolve_duplicate_model_definitions(self, text: str) -> str | None:
        lines = text.splitlines()
        existing: dict[tuple[str, str], tuple[tuple[object, ...], int]] = {}
        removed: set[int] = set()
        restraint_names = ("DX", "DY", "DZ", "RX", "RY", "RZ")
        changed = False

        def parse_options(
            tokens: list[str], allowed: set[str]
        ) -> dict[str, str] | None:
            options: dict[str, str] = {}
            for token in tokens:
                key, separator, value = token.partition("=")
                if not separator or key not in allowed or key in options or not value:
                    return None
                options[key] = value
            return options

        def definition_signature(
            tokens: list[str],
        ) -> tuple[str, str, tuple[object, ...]] | None:
            command, identifier = tokens[:2]
            if command == "node":
                options = parse_options(tokens[2:], {"x", "y", "z", "hinge"})
                if options is None or not {"x", "z"}.issubset(options):
                    return None
                try:
                    coordinates = tuple(
                        option_number(options.get(axis, "0"), axis)
                        for axis in ("x", "y", "z")
                    )
                except TypeError, ValueError:
                    return None
                if not all(math.isfinite(value) for value in coordinates):
                    return None
                hinge = options.get("hinge", "false").lower()
                return command, identifier, (*coordinates, hinge)

            if command == "beam":
                if len(tokens) < 4:
                    return None
                options = parse_options(
                    tokens[4:],
                    {
                        "material",
                        "section",
                        "release_start",
                        "release_end",
                        *AXIAL_FLAGS,
                    },
                )
                if options is None:
                    return None
                return (
                    command,
                    identifier,
                    (
                        tokens[2],
                        tokens[3],
                        options.get("material", "default"),
                        options.get("section", "default"),
                        tuple(
                            frozenset(filter(None, options.get(key, "").split(",")))
                            for key in ("release_start", "release_end")
                        ),
                        tuple(
                            options.get(flag, "false").lower() for flag in AXIAL_FLAGS
                        ),
                    ),
                )

            if command == "support":
                value_names = tuple(
                    f"{prefix}{dof}" for prefix in ("k_", "u_") for dof in GLOBAL_DOFS
                )
                options = parse_options(tokens[2:], {*restraint_names, *value_names})
                required = {"DX", "DZ", "RY"}
                if options is None or not required.issubset(options):
                    return None
                if any(
                    options[key].lower() not in ("true", "false")
                    for key in restraint_names
                    if key in options
                ):
                    return None
                try:
                    values = tuple(
                        float(options[key]) if key in options else None
                        for key in value_names
                    )
                except ValueError:
                    return None
                return (
                    command,
                    identifier,
                    (
                        *(options.get(key, "true").lower() for key in restraint_names),
                        *values,
                    ),
                )
            return None

        def discard_command(index: int) -> None:
            nonlocal changed
            source, comment = _split_script_comment(lines[index])
            if comment:
                indentation = source[: len(source) - len(source.lstrip())]
                lines[index] = f"{indentation}{comment}"
            else:
                removed.add(index)
            changed = True

        for index, line in enumerate(lines):
            try:
                tokens = shlex.split(line, comments=True)
            except ValueError:
                continue
            if len(tokens) < 2:
                continue
            signature_result = definition_signature(tokens)
            if signature_result is None:
                continue
            command, identifier, signature = signature_result
            key = (command, identifier)
            previous = existing.get(key)
            if previous is None:
                existing[key] = (signature, index)
                continue

            previous_signature, previous_index = previous
            if signature == previous_signature:
                discard_command(index)
                continue

            answer = QMessageBox.question(
                self,
                f"Duplicate {command}",
                f"A {command} {identifier!r} already has a different definition. "
                "Replace the existing definition with this one? Select No to keep "
                "the existing definition.",
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No
                | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Cancel,
            )
            if answer == QMessageBox.StandardButton.Yes:
                previous_source, previous_comment = _split_script_comment(
                    lines[previous_index]
                )
                indentation = previous_source[
                    : len(previous_source) - len(previous_source.lstrip())
                ]
                new_source, _new_comment = _split_script_comment(line)
                lines[previous_index] = f"{indentation}{new_source.strip()}"
                if previous_comment:
                    lines[previous_index] += f" {previous_comment}"
                changed = True
                discard_command(index)
                existing[key] = (signature, previous_index)
            elif answer == QMessageBox.StandardButton.No:
                discard_command(index)
            else:
                return None

        if not changed:
            return text
        return "\n".join(
            line for index, line in enumerate(lines) if index not in removed
        )

    def _append_model_command(self, command: str, title: str) -> bool:
        existing = self.script_editor.toPlainText()
        trimmed = existing.rstrip()
        insertion = f"\n{command}" if trimmed else command
        raw_candidate = f"{trimmed}{insertion}"
        candidate = self._resolve_duplicate_model_definitions(raw_candidate)
        if candidate is None:
            return False
        try:
            compile_commands(candidate)
        except (TypeError, ValueError) as error:
            QMessageBox.warning(self, title, str(error))
            return False

        if candidate != raw_candidate:
            if candidate != existing:
                self._replace_script_text(candidate)
            self.statusBar().showMessage("Duplicate model definition resolved.", 3000)
            return True

        cursor = QTextCursor(self.script_editor.document())
        cursor.setPosition(len(trimmed))
        cursor.movePosition(
            QTextCursor.MoveOperation.End, QTextCursor.MoveMode.KeepAnchor
        )
        cursor.beginEditBlock()
        cursor.insertText(insertion)
        cursor.endEditBlock()
        self.script_editor.setTextCursor(cursor)
        self.statusBar().showMessage("Command recorded in the script.", 3000)
        return True

    def edit_node(self, node_id: str) -> None:
        model = self._model_for_dialog()
        if model is None:
            return
        nodes = model.get("nodes")
        if not isinstance(nodes, list):
            raise TypeError("Model nodes must be a list")
        node = next(
            (
                record
                for record in nodes
                if isinstance(record, dict) and record.get("id") == node_id
            ),
            None,
        )
        if node is None:
            QMessageBox.warning(self, "Cannot edit node", f"Node {node_id!r} not found")
            return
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
            raise TypeError(
                f"Node {node_id!r} must have numeric x, y, and z coordinates"
            )

        x_field = _number_field(float(x))
        x_field.setObjectName("edit_node_x")
        y_field = _number_field(float(y))
        y_field.setObjectName("edit_node_y")
        z_field = _number_field(float(z))
        z_field.setObjectName("edit_node_z")
        displayed_x = x_field.value()
        displayed_y = y_field.value()
        displayed_z = z_field.value()

        dialog = QDialog(self)
        dialog.setObjectName("edit_node_dialog")
        dialog.setWindowTitle(f"Edit node {node_id}")
        form = QFormLayout(dialog)
        form.addRow("Node", QLabel(node_id))
        form.addRow("X", x_field)
        form.addRow("Y", y_field)
        form.addRow("Z", z_field)
        hinge = _hinge_box(node.get("hinge", False))
        form.addRow("", hinge)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            dialog,
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        updated_x = float(x) if x_field.value() == displayed_x else x_field.value()
        updated_y = float(y) if y_field.value() == displayed_y else y_field.value()
        updated_z = float(z) if z_field.value() == displayed_z else z_field.value()
        self._replace_node_command(
            node_id, updated_x, updated_y, updated_z, hinge.isChecked()
        )

    def _replace_node_command(
        self, node_id: str, x: float, y: float, z: float, hinge: bool
    ) -> None:
        command = (
            f"node {_script_token(node_id)} x={_format_number(x)} "
            f"y={_format_number(y)} z={_format_number(z)}"
            f"{' hinge=true' if hinge else ''}"
        )
        self._replace_model_command("node", node_id, command, "node")

    def _replace_model_command(
        self,
        command_name: str,
        identifier: str,
        replacement: str,
        label: str,
        properties_before: tuple[tuple[str, str], ...] = (),
    ) -> None:
        lines = self.script_editor.toPlainText().split("\n")
        matched_line: int | None = None
        for index, line in enumerate(lines):
            source, comment = _split_script_comment(line)
            try:
                tokens = shlex.split(source)
            except ValueError as error:
                QMessageBox.warning(self, f"Could not edit {label}", str(error))
                return
            if (
                len(tokens) >= 2
                and tokens[0] == command_name
                and tokens[1] == identifier
            ):
                indentation = source[: len(source) - len(source.lstrip())]
                comment_suffix = f" {comment.lstrip()}" if comment else ""
                kept = keep_formulas(tokens, replacement)
                if "active=false" in tokens:
                    kept += " active=false"
                lines[index] = f"{indentation}{kept}{comment_suffix}"
                matched_line = index
                break
        if matched_line is None:
            QMessageBox.warning(
                self,
                f"Could not edit {label}",
                f"No command found for {label} {identifier!r}",
            )
            return

        definitions_to_move: list[tuple[int, str]] = []
        for property_name, property_id in properties_before:
            if property_id == "default":
                continue
            for index, line in enumerate(lines):
                try:
                    tokens = shlex.split(line, comments=True)
                except ValueError as error:
                    QMessageBox.warning(self, f"Could not edit {label}", str(error))
                    return
                if (
                    len(tokens) >= 2
                    and tokens[0] == property_name
                    and tokens[1] == property_id
                ):
                    if index > matched_line:
                        definitions_to_move.append((index, line))
                    break

        if definitions_to_move:
            definitions_to_move.sort(key=lambda definition: definition[0])
            for index, _line in reversed(definitions_to_move):
                del lines[index]
            moved_lines = [line for _index, line in definitions_to_move]
            lines[matched_line:matched_line] = moved_lines
            matched_line += len(moved_lines)

        candidate = "\n".join(lines)
        if candidate == self.script_editor.toPlainText():
            self.statusBar().showMessage(
                f"{label.title()} {identifier} unchanged.", 3000
            )
            return
        try:
            compile_commands(candidate)
        except (TypeError, ValueError) as error:
            QMessageBox.warning(self, f"Could not edit {label}", str(error))
            return

        if definitions_to_move:
            self._replace_script_text(candidate)
            self.statusBar().showMessage(
                f"{label.title()} {identifier} updated; property definitions moved before it.",
                3000,
            )
            return

        block = self.script_editor.document().findBlockByNumber(matched_line)
        if not block.isValid():
            raise RuntimeError(
                f"Could not locate the script command for {label} {identifier!r}"
            )
        cursor = QTextCursor(self.script_editor.document())
        cursor.setPosition(block.position())
        cursor.movePosition(
            QTextCursor.MoveOperation.EndOfBlock, QTextCursor.MoveMode.KeepAnchor
        )
        cursor.beginEditBlock()
        cursor.insertText(lines[matched_line])
        cursor.endEditBlock()
        self.script_editor.setTextCursor(cursor)
        self.statusBar().showMessage(f"{label.title()} {identifier} updated.", 3000)

    def _set_second_order(self, enabled: bool) -> None:
        """Record or remove ``order=2`` in the ``analysis`` command."""
        self._set_analysis(2 if enabled else 1, None)

    def _set_third_order(self, enabled: bool) -> None:
        """Record or remove ``order=3`` in the ``analysis`` command."""
        self._set_analysis(3 if enabled else 1, None)

    def _show_order(self, order: int) -> None:
        """Check the menu entry of the analysis order."""
        self.second_order_action.setChecked(order == 2)
        self.third_order_action.setChecked(order == 3)

    def _set_buckling(self, enabled: bool) -> None:
        """Record or remove ``buckling=N`` in the ``analysis`` command."""
        first_combination = None
        if enabled:
            model = self._model_for_dialog()
            if model is None:
                self.buckling_action.setChecked(False)
                return
            first_combination = (_first_combination(model), 1)
        if self._set_analysis(None, _DEFAULT_BUCKLING_MODES if enabled else 0):
            self._buckling_choice = first_combination

    def _set_plastic(self, enabled: bool) -> None:
        """Record or remove ``plastic=true`` in the ``analysis`` command."""
        first_combination = None
        if enabled:
            model = self._model_for_dialog()
            if model is None:
                self.plastic_action.setChecked(False)
                return
            first_combination = (f"{_COLLAPSE}{_first_combination(model)}", 1)
        if self._set_analysis(None, None, enabled):
            self._buckling_choice = first_combination

    def _set_analysis(
        self,
        order: int | None,
        modes: int | None,
        plastic: bool | None = None,
        vibration: tuple[int, str | None] | None = None,
    ) -> bool:
        """Rewrite the ``analysis`` command; None keeps the current value."""
        try:
            model = compile_commands(self.script_editor.toPlainText())
            order = analysis_order(model) if order is None else order
            modes = buckling_mode_count(model) if modes is None else modes
            plastic = plastic_analysis(model) if plastic is None else plastic
            solver = model.get("analysis", {}).get("solver")
            if vibration is None:
                mass = model.get("analysis", {}).get("mass")
                vibration = vibration_mode_count(model), mass
        except (TypeError, ValueError) as error:
            self._show_order(1)
            self.buckling_action.setChecked(False)
            self.plastic_action.setChecked(False)
            QMessageBox.warning(self, "Could not change the analysis", str(error))
            return False
        if order == 3 and solver == "pynite":
            solver = None  # PyNite has no third-order theory.
        options = [f"order={order}"] if order != 1 else []
        options += [f"buckling={modes}"] if modes else []
        frequencies, mass = vibration
        options += [f"vibration={frequencies}"] if frequencies else []
        options += [_script_token(f"mass={mass}")] if frequencies and mass else []
        options += ["plastic=true"] if plastic else []
        if solver:
            options.append(f"solver={solver}")
        kept = []
        for line in self.script_editor.toPlainText().split("\n"):
            source, _ = _split_script_comment(line)
            if source.split()[:1] != ["analysis"]:
                kept.append(line)
        candidate = "\n".join(kept)
        if options:
            candidate = f"{candidate.rstrip()}\nanalysis {' '.join(options)}".lstrip()
        try:
            compile_commands(candidate)
        except (TypeError, ValueError) as error:
            self._show_order(analysis_order(model))
            self.buckling_action.setChecked(buckling_mode_count(model) > 0)
            self.plastic_action.setChecked(plastic_analysis(model))
            QMessageBox.warning(self, "Could not change the analysis", str(error))
            return False
        self._replace_script_text(candidate)
        return True

    def set_natural_frequencies(self) -> None:
        """Choose the number of natural frequencies and the loads that count as mass."""
        model = self._model_for_dialog()
        if model is None:
            return
        dialog = QDialog(self)
        dialog.setObjectName("vibration_dialog")
        dialog.setWindowTitle("Natural frequencies")
        form = QFormLayout(dialog)
        given = vibration_mode_count(model)
        count = QSpinBox()
        count.setObjectName("vibration_count")
        count.setRange(0, MAX_VIBRATION_MODES)
        count.setValue(given or _DEFAULT_VIBRATION_MODES)
        count.setSpecialValueText("None")
        mass = QComboBox()
        mass.setObjectName("vibration_mass")
        mass.addItem("Only the beams", None)
        for name in _record_ids(model, "load_combinations"):
            mass.addItem(f"Beams and downward loads of {name}", name)
        mass.setCurrentIndex(
            max(0, mass.findData(model.get("analysis", {}).get("mass")))
        )
        mass.setToolTip(
            "Choose a combination with the loads that are usually present, such as "
            "1.0 G + 0.3 Q. The self-weight of the beams counts once in any case."
        )
        form.addRow("Number of frequencies", count)
        form.addRow("Mass", mass)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            dialog,
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        chosen = (count.value(), mass.currentData())
        if self._set_analysis(None, None, None, chosen) and count.value():
            self._buckling_choice = (_VIBRATION, 1)

    def make_load_combinations(self) -> None:
        """Write the load combinations of EN 1990 into the script."""
        title = "Load combinations (EN 1990)"
        text = self.script_editor.toPlainText()
        try:
            try:
                model = compile_commands(text)
            except TypeError, ValueError:
                # Load cases can still wait for their first combination.
                model = compile_commands(
                    f"{without_combinations(text)}\ncombination SLS default=1"
                )
        except (TypeError, ValueError) as error:
            QMessageBox.warning(self, title, str(error))
            return
        loads = model["loads"]
        cases = list(dict.fromkeys(str(load["case"]) for load in loads))
        trains = [str(train["id"]) for train in model.get("trains", [])]
        if not cases and not trains:
            QMessageBox.information(self, title, "The model has no loads yet.")
            return
        linear = (
            analysis_order(model) == 1
            and not model.get("imperfections")
            and not any(b.get(flag) for b in model["beams"] for flag in AXIAL_FLAGS)
            and self._solver_of(model) == "pynite"
        )
        displaced = any(support.get("displacements") for support in model["supports"])
        dialog = CombinationsDialog(
            *(self, text, cases, loads, trains),
            *(count_combinations(text), linear, displaced),
        )
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        candidate = dialog.script()
        try:
            compile_commands(candidate)
        except (TypeError, ValueError) as error:
            QMessageBox.warning(self, title, str(error))
            return
        self._replace_script_text(candidate)
        self.statusBar().showMessage("Load combinations written to the script.", 5000)

    def manage_imperfections(self) -> None:
        """List, add, and delete initial imperfections."""
        model = self._model_for_dialog()
        if model is None:
            return
        dialog = QDialog(self)
        dialog.setObjectName("imperfections_dialog")
        dialog.setWindowTitle("Imperfections")
        layout = QVBoxLayout(dialog)
        list_widget = QListWidget(dialog)
        list_widget.setObjectName("imperfections_list")
        layout.addWidget(list_widget)

        kind = QComboBox()
        kind.setObjectName("imperfection_type")
        kind.addItem("Sway of the whole structure", "sway")
        beam_ids = _record_ids(model, "beams")
        if beam_ids:
            kind.addItem("Bow of a beam", "bow")
            kind.addItem("Shape of a buckling mode", "mode")
        beam = QComboBox()
        beam.setObjectName("imperfection_beam")
        beam.addItems(beam_ids)
        direction = QComboBox()
        direction.setObjectName("imperfection_direction")
        number = QSpinBox()
        number.setObjectName("imperfection_number")
        number.setRange(1, MAX_BUCKLING_MODES)
        value = _number_field(0.005)
        value.setObjectName("imperfection_value")
        combination = QComboBox()
        combination.setObjectName("imperfection_combination")
        combination.addItem("All", None)
        for identifier in _record_ids(model, "load_combinations"):
            combination.addItem(identifier, identifier)
        form = QFormLayout()
        form.addRow("Type", kind)
        form.addRow("Beam", beam)
        form.addRow("Direction", direction)
        form.addRow("Buckling mode", number)
        form.addRow("Value", value)
        form.addRow("Load combination", combination)
        layout.addLayout(form)

        def update_fields() -> None:
            chosen = kind.currentData()
            form.setRowVisible(beam, chosen == "bow")
            form.setRowVisible(direction, chosen != "mode")
            form.setRowVisible(number, chosen == "mode")
            vertical = "DZ" if model.get("view_plane") == "xz" else "DY"
            direction.clear()
            if chosen == "bow":
                direction.addItems((vertical, *(d for d in _AXES if d != vertical)))
            else:
                direction.addItems([d for d in _AXES if d != vertical])
            label = form.labelForField(value)
            label.setText("Angle (rad)" if chosen == "sway" else "Amplitude (m)")
            value.setValue(0.005 if chosen == "sway" else 0.01)

        def add_imperfection() -> None:
            chosen = kind.currentData()
            command = f"imperfection {chosen}"
            if chosen == "bow":
                command += f" {_script_token(beam.currentText())}"
            if chosen == "mode":
                command += f" number={number.value()}"
            else:
                command += f" direction={direction.currentText()}"
            command += f" value={_format_number(value.value())}"
            if combination.currentData() is not None:
                command += f" combination={_script_token(combination.currentData())}"
            self._append_model_command(command, "Could not add imperfection")

        kind.currentIndexChanged.connect(update_fields)
        update_fields()
        self._run_command_list(dialog, list_widget, "imperfection", add_imperfection)

    def _run_command_list(
        self,
        dialog: QDialog,
        list_widget: QListWidget,
        keyword: str,
        add_command: Callable[[], None],
    ) -> None:
        """Show a dialog that lists, adds, and deletes commands of one kind."""

        def command_lines() -> list[int]:
            lines = self.script_editor.toPlainText().split("\n")
            return [
                index
                for index, line in enumerate(lines)
                if _split_script_comment(line)[0].split()[:1] == [keyword]
            ]

        def refresh_list() -> None:
            lines = self.script_editor.toPlainText().split("\n")
            list_widget.clear()
            for index in command_lines():
                source = _split_script_comment(lines[index])[0].split()
                list_widget.addItem(" ".join(source[1:]))

        def add() -> None:
            add_command()
            refresh_list()

        def delete() -> None:
            row = list_widget.currentRow()
            if row < 0:
                return
            lines = self.script_editor.toPlainText().split("\n")
            del lines[command_lines()[row]]
            self._replace_script_text("\n".join(lines))
            refresh_list()

        buttons = QDialogButtonBox(dialog)
        add_button = buttons.addButton("Add", QDialogButtonBox.ButtonRole.ActionRole)
        add_button.setObjectName(f"add_{keyword}_button")
        delete_button = buttons.addButton(
            "Delete", QDialogButtonBox.ButtonRole.DestructiveRole
        )
        delete_button.setObjectName(f"delete_{keyword}_button")
        close_button = buttons.addButton(
            "Close", QDialogButtonBox.ButtonRole.RejectRole
        )
        add_button.clicked.connect(add)
        delete_button.clicked.connect(delete)
        close_button.clicked.connect(dialog.reject)
        dialog.layout().addWidget(buttons)
        refresh_list()
        dialog.exec()

    def manage_stages(self) -> None:
        """List, add, and delete construction stages."""
        text = self.script_editor.toPlainText()
        try:
            try:
                model = compile_commands(text)
            except TypeError, ValueError:
                # Load cases can still wait for the first stage that contains them.
                model = compile_commands(
                    f"{without_combinations(text)}\ncombination SLS default=1"
                )
        except (TypeError, ValueError) as error:
            QMessageBox.warning(self, "Construction stages", str(error))
            return
        dialog = QDialog(self)
        dialog.setObjectName("stages_dialog")
        dialog.setWindowTitle("Construction stages")
        layout = QVBoxLayout(dialog)
        note = QLabel(
            "Beams and supports that no stage builds exist from the first stage on. "
            "Loads keep their factor in later stages until it changes; 0 removes them."
        )
        note.setWordWrap(True)
        layout.addWidget(note)
        list_widget = QListWidget(dialog)
        list_widget.setObjectName("stages_list")
        layout.addWidget(list_widget)

        # What is selected in the drawing is what the new stage builds.
        nodes, beams = self.canvas_2d.selected_nodes_and_beams()
        supported = {str(support["node"]) for support in model["supports"]}
        chosen = {
            "beams": beams,
            "supports": [node for node in nodes if node in supported],
        }
        form = QFormLayout()
        fields: dict[str, QLineEdit] = {}
        for key, label, example in (
            ("beams", "New beams", "B2,B3"),
            ("supports", "New supports", "N3"),
            ("removed_beams", "Removed beams", "B9"),
            ("removed_supports", "Removed supports", "N9"),
            ("cases", "Load factors", "G=1.35 Q=0.5"),
        ):
            fields[key] = QLineEdit(",".join(chosen.get(key, [])))
            fields[key].setObjectName(f"stage_{key}")
            fields[key].setPlaceholderText(example)
            form.addRow(label, fields[key])
        layout.addLayout(form)

        def add_stage() -> None:
            lines = self.script_editor.toPlainText().split("\n")
            used = [
                words[1]
                for words in (_split_script_comment(line)[0].split() for line in lines)
                if len(words) > 1 and words[0] in ("stage", "combination", "envelope")
            ]
            tokens = ["stage", _next_identifier("Stage", used)]
            for key in STAGE_LISTS:
                names = [name.strip() for name in fields[key].text().split(",")]
                if any(names):
                    tokens.append(_script_token(f"{key}={','.join(names)}"))
            tokens += fields["cases"].text().split()
            if self._append_model_command(" ".join(tokens), "Could not add stage"):
                for field in fields.values():
                    field.clear()

        self._run_command_list(dialog, list_widget, "stage", add_stage)

    def manage_springs(self) -> None:
        """List, add, and delete springs between two nodes."""
        model = self._model_for_dialog()
        if model is None:
            return
        node_ids = _record_ids(model, "nodes")
        if len(node_ids) < 2:
            QMessageBox.information(
                self, "Springs between nodes", "Create two nodes first."
            )
            return
        dialog = QDialog(self)
        dialog.setObjectName("springs_dialog")
        dialog.setWindowTitle("Springs between nodes")
        layout = QVBoxLayout(dialog)
        list_widget = QListWidget(dialog)
        list_widget.setObjectName("springs_list")
        layout.addWidget(list_widget)

        selected, _ = self.canvas_2d.selected_nodes_and_beams()
        form = QFormLayout()
        nodes = []
        for index, end in enumerate(ENDS):
            box = QComboBox()
            box.setObjectName(f"spring_node_{end}")
            box.addItems(node_ids)
            chosen = selected[index] if len(selected) == 2 else node_ids[index]
            box.setCurrentText(chosen)
            nodes.append(box)
            form.addRow(f"{end.capitalize()} node", box)
        plane = self._plane_if_2d(model)
        in_plane = {"xz": ("DX", "DZ", "RY"), "xy": ("DX", "DY", "RZ")}
        fields: dict[str, QDoubleSpinBox] = {}
        for key in COUPLING_KEYS:
            if plane is not None and key != "axial" and key not in in_plane[plane]:
                continue
            fields[key] = _number_field(minimum=0)
            fields[key].setObjectName(f"spring_{key.lower()}")
            unit = "Nm/rad" if key[0] == "R" else "N/m"
            name = "Along the line" if key == "axial" else key
            form.addRow(f"{name} ({unit})", fields[key])
        layout.addLayout(form)

        def add_spring() -> None:
            current = self._model_for_dialog()
            if current is None:
                return
            used = [str(item["id"]) for item in current.get("springs", [])]
            name = _next_identifier("S", used + _record_ids(current, "beams"))
            ends = " ".join(_script_token(box.currentText()) for box in nodes)
            values = "".join(
                f" k_{key}={_format_number(field.value())}"
                for key, field in fields.items()
                if field.value()
            )
            self._append_model_command(
                f"spring {name} {ends}{values}", "Could not add spring"
            )

        self._run_command_list(dialog, list_widget, "spring", add_spring)

    def manage_influence_lines(self) -> None:
        """List, add, and delete influence lines."""
        model = self._model_for_dialog()
        if model is None:
            return
        beam_ids = _record_ids(model, "beams")
        if not beam_ids:
            QMessageBox.information(self, "Influence lines", "Create a beam first.")
            return
        in_xz = model.get("view_plane") == "xz"
        lengths = {beam["id"]: float(beam["length"]) for beam in model["beams"]}
        dialog = QDialog(self)
        dialog.setObjectName("influence_dialog")
        dialog.setWindowTitle("Influence lines")
        layout = QVBoxLayout(dialog)
        list_widget = QListWidget(dialog)
        list_widget.setObjectName("influence_list")
        layout.addWidget(list_widget)

        kind = QComboBox()
        kind.setObjectName("influence_type")
        kind.addItem("Internal force of a beam", "section")
        support_ids = [str(support["node"]) for support in model["supports"]]
        if support_ids:
            kind.addItem("Support reaction", "reaction")
        target = QComboBox()
        target.setObjectName("influence_target")
        component = QComboBox()
        component.setObjectName("influence_component")
        position = _number_field(0, minimum=0)
        position.setObjectName("influence_position")
        direction = QComboBox()
        direction.setObjectName("influence_direction")
        direction.addItem("Downward", "")
        for axis in ("FX", "FY", "FZ"):
            direction.addItem(f"+{axis}", axis)
        path = QLineEdit()
        path.setObjectName("influence_path")
        path.setPlaceholderText("All beams perpendicular to the load")
        path.setToolTip("Beams that carry the moving load, such as B1,B2")
        form = QFormLayout()
        form.addRow("Quantity", kind)
        form.addRow("Beam or node", target)
        form.addRow("Component", component)
        form.addRow("Position (m)", position)
        form.addRow("Moving unit load", direction)
        form.addRow("Loaded beams", path)
        layout.addLayout(form)

        def update_fields() -> None:
            of_beam = kind.currentData() == "section"
            form.setRowVisible(position, of_beam)
            target.clear()
            target.addItems(beam_ids if of_beam else support_ids)
            component.clear()
            if of_beam:
                component.addItems(
                    ("My", "Vz", "N", "Mz", "Vy", "T")
                    if in_xz
                    else ("Mz", "Vy", "N", "My", "Vz", "T")
                )
            else:
                component.addItems(
                    ("FZ", "FX", "MY", "FY", "MX", "MZ")
                    if in_xz
                    else ("FY", "FX", "MZ", "FZ", "MX", "MY")
                )

        def update_length() -> None:
            length = lengths.get(target.currentText())
            if kind.currentData() == "section" and length is not None:
                position.setMaximum(length)
                position.setValue(length / 2)

        def add_influence() -> None:
            of_beam = kind.currentData() == "section"
            command = (
                f"influence {kind.currentData()} {_script_token(target.currentText())} "
                f"component={component.currentText()}"
            )
            if of_beam:
                command += f" position={_format_number(position.value())}"
            if direction.currentData():
                command += f" direction={direction.currentData()}"
            beams = [name.strip() for name in path.text().split(",") if name.strip()]
            if beams:
                command += " " + _script_token(f"path={','.join(beams)}")
            if self._append_model_command(command, "Could not add influence line"):
                count = len(self._model_for_dialog()["influence_lines"])
                self._buckling_choice = ("", count)

        kind.currentIndexChanged.connect(update_fields)
        target.currentTextChanged.connect(update_length)
        update_fields()
        self._run_command_list(dialog, list_widget, "influence", add_influence)

    def _selection_or_model(
        self, model: dict[str, object]
    ) -> tuple[list[str], list[str], list[tuple[float, ...]], str]:
        """Return the selected or else all nodes and beams, their places, and a label."""
        nodes, beams = self.canvas_2d.selected_nodes_and_beams()
        whole = not nodes and not beams
        if whole:
            nodes, beams = _record_ids(model, "nodes"), _record_ids(model, "beams")
        ends = {
            beam[key]
            for beam in model["beams"]
            if beam["id"] in beams
            for key in ("node_start", "node_end")
        }
        places = [
            tuple(float(node[axis]) for axis in "xyz")
            for node in model["nodes"]
            if node["id"] in ends | set(nodes)
        ]
        if not places:
            self.statusBar().showMessage("The model has no nodes yet.", 5000)
        count = _counted(len(places), len(beams))
        return nodes, beams, places, f"{count}{' (whole model)' if whole else ''}"

    def generate_structure(self) -> None:
        """Add a continuous beam, frame, or truss to the model."""
        if self._model_for_dialog() is None:
            return

        def use(text: str, nodes: list[str], beams: list[str]) -> None:
            self._replace_script_text(text)
            self.canvas_2d.select_nodes_and_beams(nodes, beams)
            self.canvas_2d.zoom_to_model()
            count = _counted(len(nodes), len(beams))
            self.statusBar().showMessage(f"Generated {count}.", 5000)

        GeneratorDialog(self, self.script_editor.toPlainText(), use).exec()

    def edit_beam_properties(self) -> None:
        """Set the material and section of the selected beams, or of all beams."""
        model = self._model_for_dialog()
        if model is None:
            return
        _, selected = self.canvas_2d.selected_nodes_and_beams()
        beams = selected or _record_ids(model, "beams")
        if not beams:
            self.statusBar().showMessage("The model has no beams yet.", 5000)
            return
        dialog = QDialog(self)
        dialog.setObjectName("beam_properties_dialog")
        dialog.setWindowTitle("Material and section")
        form = QFormLayout(dialog)
        count = f"{len(beams)} beam{'' if len(beams) == 1 else 's'}"
        form.addRow("Objects", QLabel(count if selected else f"{count} (whole model)"))
        boxes = {}
        for key in ("material", "section"):
            box = QComboBox(dialog)
            box.setObjectName(f"beams_{key}")
            box.addItem("(unchanged)", "")
            names = _record_ids(model, f"{key}s")
            for name in ("default", *(name for name in names if name != "default")):
                box.addItem(name, name)
            boxes[key] = box
            form.addRow(key.capitalize(), box)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            dialog,
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        properties = {
            key: box.currentData() for key, box in boxes.items() if box.currentData()
        }
        try:
            text = set_beam_properties(
                self.script_editor.toPlainText(), beams, properties
            )
        except (TypeError, ValueError) as error:
            QMessageBox.warning(self, "Could not change beams", str(error))
            return
        if text == self.script_editor.toPlainText():
            self.statusBar().showMessage("Beams unchanged.", 3000)
            return
        self._replace_script_text(text)
        self.canvas_2d.select_nodes_and_beams([], selected)
        self.statusBar().showMessage(f"{count} updated.", 3000)

    def print_preview(self) -> None:
        """Preview and print the drawing as shown, followed by the script."""
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setDocName(self._print_title())
        preview = QPrintPreviewDialog(printer, self)
        preview.setObjectName("print_preview")
        preview.resize(900, 900)
        preview.paintRequested.connect(self._print_to)
        preview.exec()

    def _print_title(self) -> str:
        return self.current_script.name if self.current_script else "Unsaved model"

    def _print_to(self, printer: QPrinter) -> None:
        results = ""
        box = self.combination_box
        if self.canvas_2d.has_results() and box.count():
            shown = self._active_result_diagram
            results = f"Results: {box.currentText()}{f', {shown}' if shown else ''}"
        try:
            print_model(
                printer,
                self.canvas_2d,
                self._print_title(),
                ". ".join(filter(None, (results, self._inactive_note.text()))),
                self.script_editor.toPlainText(),
            )
        except RuntimeError as error:
            QMessageBox.warning(self, "Could not print", str(error))

    def scale_selection(self) -> None:
        """Change the size of the selected objects or the whole model."""
        model = self._model_for_dialog()
        if model is None:
            return
        nodes, beams, places, label = self._selection_or_model(model)
        if not places:
            return
        dialog = QDialog(self)
        dialog.setObjectName("scale_dialog")
        dialog.setWindowTitle("Scale")
        form = QFormLayout(dialog)
        form.addRow("Objects", QLabel(label))
        rows: dict[str, list[QDoubleSpinBox]] = {}
        for name, title, values in (
            ("factor", "Factor", (1.0, 1.0, 1.0)),
            ("centre", "Fixed point (m)", places[0]),
        ):
            row = QHBoxLayout()
            rows[name] = []
            for axis, value in zip("xyz", values, strict=True):
                field = _number_field(value, decimals=9)
                field.setObjectName(f"scale_{name}_{axis}")
                field.setPrefix(f"{axis}: ")
                row.addWidget(field)
                rows[name].append(field)
            form.addRow(title, row)
        first, *others = rows["factor"]
        same = QCheckBox("Same factor in all directions")
        same.setObjectName("scale_same")

        def follow() -> None:
            for field in others:
                field.setDisabled(same.isChecked())
                if same.isChecked():
                    field.setValue(first.value())

        same.toggled.connect(follow)
        first.valueChanged.connect(follow)
        same.setChecked(True)
        form.addRow("", same)
        note = QLabel(
            "Load values, cross sections, and springs do not change. Loads keep "
            "their relative position on the beams."
        )
        note.setWordWrap(True)
        form.addRow(note)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            dialog,
        )
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)

        def apply() -> None:
            factors, centre = (
                tuple(field.value() for field in rows[name])
                for name in ("factor", "centre")
            )
            try:
                result = scale_objects(
                    self.script_editor.toPlainText(), nodes, beams, factors, centre
                )
            except (TypeError, ValueError) as error:
                QMessageBox.warning(dialog, "Scale", str(error))
                return
            self._use_result(result, "Scaled")
            dialog.accept()

        buttons.accepted.connect(apply)
        dialog.exec()

    def _use_result(self, result: TransformResult, verb: str) -> None:
        """Show a changed script, select its new objects, and report warnings."""
        self._replace_script_text(result.text)
        self.canvas_2d.select_nodes_and_beams(result.nodes, result.beams)
        count = _counted(len(result.nodes), len(result.beams))
        self.statusBar().showMessage(f"{verb} {count}.", 5000)
        if result.warnings:
            QMessageBox.information(self, "Please check", "\n\n".join(result.warnings))

    def intersect_selection(self) -> None:
        """Connect the selected beams, or all beams, where they cross."""
        model = self._model_for_dialog()
        if model is None:
            return
        _, beams = self.canvas_2d.selected_nodes_and_beams()
        try:
            result = intersect_beams(self.script_editor.toPlainText(), beams)
        except (TypeError, ValueError) as error:
            QMessageBox.warning(self, "Could not intersect beams", str(error))
            return
        if result.beams:
            self._use_result(result, "Intersection created")
            return
        self.statusBar().showMessage("No beams cross without a common node.", 5000)
        if result.warnings:
            QMessageBox.information(self, "Please check", "\n\n".join(result.warnings))

    def _background_path(self, file: str) -> Path:
        """Return the image path; relative paths start at the script's folder."""
        folder = self.current_script.parent if self.current_script else Path()
        return folder / file

    def _show_background(self, model: dict[str, object]) -> None:
        background = model.get("background")
        if background is None:
            self.canvas_2d.set_background_image(None)
            return
        path = self._background_path(str(background["file"]))
        try:
            key = (path, path.stat().st_mtime_ns)
        except OSError:
            key = (path, None)
        if self._background_image is None or self._background_image[0] != key:
            self._background_image = (key, QPixmap(str(path)))
        image = self._background_image[1]
        if image.isNull():
            self.statusBar().showMessage(f"Cannot read background image {path}", 8000)
        vertical = "z" if model["view_plane"] == "xz" else "y"
        self.canvas_2d.set_background_image(
            image,
            float(background["x"]),
            float(background[vertical]),
            float(background["width"]),
            float(background.get("opacity", 1.0)),
        )

    def _set_background_command(self, command: str | None) -> bool:
        """Replace, add, or (with None) remove the ``background`` command."""
        lines = [
            line
            for line in self.script_editor.toPlainText().split("\n")
            if shlex.split(line, comments=True)[:1] != ["background"]
        ]
        text = "\n".join(lines)
        if command is not None:
            text = f"{text.rstrip()}\n{command}".lstrip("\n")
        try:
            compile_commands(text)
        except (TypeError, ValueError) as error:
            QMessageBox.warning(self, "Background image", str(error))
            return False
        self._replace_script_text(text)
        return True

    def edit_background(self) -> None:
        """Choose an image behind the model, for example a plan to draw over."""
        model = self._model_for_dialog()
        if model is None:
            return
        vertical = "z" if model["view_plane"] == "xz" else "y"
        given = model.get("background", {})
        dialog = QDialog(self)
        dialog.setObjectName("background_dialog")
        dialog.setWindowTitle("Background image")
        form = QFormLayout(dialog)
        file = QLineEdit(str(given.get("file", "")))
        file.setObjectName("background_file")
        browse = QPushButton("Browse...")
        browse.setObjectName("background_browse")
        row = QHBoxLayout()
        row.addWidget(file)
        row.addWidget(browse)
        form.addRow("Image", row)
        numbers: dict[str, QDoubleSpinBox] = {}
        for key, title, value, minimum in (
            ("x", "Left edge x (m)", given.get("x", 0.0), -1e6),
            (vertical, f"Top edge {vertical} (m)", given.get(vertical, 0.0), -1e6),
            ("width", "Width (m)", given.get("width", 10.0), 1e-6),
        ):
            numbers[key] = _number_field(float(value), minimum=minimum, maximum=1e6)
            numbers[key].setObjectName(f"background_{key}")
            form.addRow(title, numbers[key])
        opacity = QSpinBox()
        opacity.setObjectName("background_opacity")
        opacity.setRange(1, 100)
        opacity.setSuffix(" %")
        opacity.setValue(round(100 * float(given.get("opacity", 0.5))))
        form.addRow("Opacity", opacity)
        measure = QCheckBox("Then set the scale by clicking two points of the image")
        measure.setObjectName("background_measure")
        measure.setChecked(not given)
        form.addRow("", measure)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            dialog,
        )
        remove = buttons.addButton(
            "Remove image", QDialogButtonBox.ButtonRole.DestructiveRole
        )
        remove.setObjectName("background_remove")
        remove.setEnabled(bool(given))
        form.addRow(buttons)

        def choose_file() -> None:
            formats = " ".join(
                f"*.{bytes(name.data()).decode()}"
                for name in QImageReader.supportedImageFormats()
            )
            name, _ = QFileDialog.getOpenFileName(
                dialog,
                "Background image",
                str(self._open_start_directory()),
                f"Images ({formats});;All files (*)",
            )
            if name:
                file.setText(self._portable_path(Path(name), self.current_script))

        def apply() -> None:
            name = file.text().strip()
            if QPixmap(str(self._background_path(name))).isNull():
                QMessageBox.warning(
                    dialog, "Background image", f"Cannot read an image from {name!r}"
                )
                return
            values = " ".join(
                f"{key}={_format_number(field.value())}"
                for key, field in numbers.items()
            )
            command = (
                f"background {shlex.quote(name)} {values} "
                f"opacity={_format_number(opacity.value() / 100)}"
            )
            if self._set_background_command(command):
                dialog.accept()
                if measure.isChecked():
                    self._start_measuring()

        def remove_image() -> None:
            if self._set_background_command(None):
                dialog.accept()

        browse.clicked.connect(choose_file)
        buttons.accepted.connect(apply)
        buttons.rejected.connect(dialog.reject)
        remove.clicked.connect(remove_image)
        dialog.exec()

    @staticmethod
    def _portable_path(path: Path, script: Path | None) -> str:
        """Return a path relative to the script if the image lies below its folder."""
        path = path.resolve()
        if script is not None and path.is_relative_to(script.parent.resolve()):
            path = path.relative_to(script.parent.resolve())
        return path.as_posix()

    def _with_moved_background(self, text: str, script: Path) -> str:
        """Keep the background image when a script is saved in another folder."""
        old = self.current_script
        if old is not None and old.parent.resolve() == script.parent.resolve():
            return text
        lines = text.split("\n")
        for index, line in enumerate(lines):
            source, comment = _split_script_comment(line)
            tokens = shlex.split(source)
            if len(tokens) > 1 and tokens[0] == "background":
                image = self._background_path(tokens[1])
                if image.is_file():
                    tokens[1] = self._portable_path(image, script)
                    lines[index] = f"{_script_line(tokens, '')} {comment}".rstrip()
        return "\n".join(lines)

    def _start_measuring(self) -> None:
        self._measured_points = []
        self._set_canvas_mode("select")
        self.canvas_2d.set_mode("measure")
        self.select_action.setChecked(False)
        self.statusBar().showMessage(
            "Click the first of two points with a known distance in the image. "
            "Press Esc or click the mouse pointer icon to cancel."
        )

    def _measure_point(self, x: float, coordinate: float) -> None:
        """Collect two points of the image, then ask for their true distance."""
        self._measured_points.append((x, coordinate))
        if len(self._measured_points) == 1:
            self.statusBar().showMessage("Click the second point.")
            return
        first, second = self._measured_points
        self._set_canvas_mode("select")
        distance = math.dist(first, second)
        model = self._model_for_dialog()
        if model is None or "background" not in model:
            return
        if not distance:
            self.statusBar().showMessage("Both points are the same.", 5000)
            return
        vertical = "z" if model["view_plane"] == "xz" else "y"
        dialog = QDialog(self)
        dialog.setObjectName("measure_dialog")
        dialog.setWindowTitle("Scale of the image")
        form = QFormLayout(dialog)
        fields = {}
        for name, title, value, minimum in (
            ("distance", "True distance (m)", distance, 1e-6),
            ("x", "First point x (m)", round(first[0], 2), -1e6),
            (vertical, f"First point {vertical} (m)", round(first[1], 2), -1e6),
        ):
            fields[name] = _number_field(value, minimum=minimum, maximum=1e6)
            fields[name].setObjectName(f"measure_{name}")
            form.addRow(title, fields[name])
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            dialog,
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        background = model["background"]
        factor = fields["distance"].value() / distance
        # The first point of the image moves to the given place.
        values = {
            key: fields[key].value() - factor * (point - float(background[key]))
            for key, point in zip(("x", vertical), first, strict=True)
        }
        values["width"] = factor * float(background["width"])
        options = " ".join(f"{k}={format(v, '.9g')}" for k, v in values.items())
        self._set_background_command(
            f"background {shlex.quote(str(background['file']))} {options} "
            f"opacity={_format_number(float(background.get('opacity', 1.0)))}"
        )

    def transform_selection(self, kind: Literal["shift", "rotate", "mirror"]) -> None:
        """Copy, move, rotate, or mirror the selected objects or the whole model."""
        model = self._model_for_dialog()
        if model is None:
            return
        nodes, beams, places, label = self._selection_or_model(model)
        if not places:
            return
        in_xz = model["view_plane"] == "xz"

        dialog = QDialog(self)
        dialog.setObjectName("transform_dialog")
        dialog.setWindowTitle(
            {"shift": "Copy or move", "rotate": "Rotate", "mirror": "Mirror"}[kind]
        )
        form = QFormLayout(dialog)
        form.addRow("Objects", QLabel(label))

        def number_row(names: str, values: tuple[float, ...]) -> list[QDoubleSpinBox]:
            row, fields = QHBoxLayout(), []
            for axis, value in zip("xyz", values, strict=True):
                field = _number_field(value, decimals=9)
                field.setObjectName(f"transform_{names}_{axis}")
                field.setPrefix(f"{axis}: ")
                row.addWidget(field)
                fields.append(field)
            form.addRow({"by": "Distance (m)", "centre": "Centre (m)"}[names], row)
            return fields

        axis = QComboBox()
        axis.setObjectName("transform_axis")
        position = _number_field(decimals=9)
        position.setObjectName("transform_position")
        angle = AngleSpinBox(math.pi / 2, self._user_config.angle_unit)
        angle.setObjectName("transform_angle")
        fields: list[QDoubleSpinBox] = []
        if kind == "shift":
            width = max(p[0] for p in places) - min(p[0] for p in places)
            fields = number_row("by", (width or 1.0, 0.0, 0.0))
        elif kind == "rotate":
            normal = "y" if in_xz else "z"
            for name in (normal, *("xyz".replace(normal, ""))):
                plane = " (in the drawing plane)" if name == normal else ""
                axis.addItem(f"{name}{plane}", name)
            form.addRow("About axis", axis)
            fields = number_row("centre", places[0])
            angle.setToolTip(
                "Positive angles turn counterclockwise in the drawing plane"
            )
            unit_box = angle_unit_box([angle], self._user_config.angle_unit)
            unit_box.setObjectName("transform_angle_unit")
            row = QHBoxLayout()
            row.addWidget(angle, 1)
            row.addWidget(unit_box)
            form.addRow("Angle", row)
        else:
            for name in "xzy" if in_xz else "xyz":
                axis.addItem(f"{name} = constant", name)
            form.addRow("Mirror plane", axis)
            form.addRow("Position (m)", position)

            def suggest_position() -> None:
                index = "xyz".index(axis.currentData())
                position.setValue(max(place[index] for place in places))

            axis.currentIndexChanged.connect(suggest_position)
            suggest_position()

        keep = QCheckBox("Keep the original and create a copy")
        keep.setObjectName("transform_copy")
        keep.setChecked(True)
        form.addRow("", keep)
        copies = QSpinBox()
        copies.setObjectName("transform_copies")
        copies.setRange(1, 1000)
        copies.setToolTip("Each copy repeats the distance or angle once more")
        if kind != "mirror":
            form.addRow("Number of copies", copies)

        attached = {}
        for name, label in (("supports", "Supports, bedding"), ("loads", "Loads")):
            attached[name] = QComboBox()
            attached[name].setObjectName(f"transform_{name}")
            form.addRow(label, attached[name])

        def update_choices() -> None:
            copies.setEnabled(keep.isChecked())
            for box in attached.values():
                chosen = box.currentData()
                box.clear()
                if kind == "shift":
                    box.addItem("Take along", "turn")
                else:
                    verb = "Rotate" if kind == "rotate" else "Mirror"
                    box.addItem(f"{verb} with the objects", "turn")
                    box.addItem("Take along, keep global directions", "keep")
                if keep.isChecked():
                    box.addItem("Do not copy", "none")
                box.setCurrentIndex(max(box.findData(chosen), 0))

        keep.toggled.connect(update_choices)
        update_choices()
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            dialog,
        )
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)

        def apply() -> None:
            if kind == "shift":
                motion = Transformation.translation(
                    *(field.value() for field in fields)
                )
            elif kind == "rotate":
                centre = tuple(field.value() for field in fields)
                motion = Transformation.rotation(
                    axis.currentData(),
                    round(math.degrees(angle.radians()), 10),
                    centre,
                )
            else:
                motion = Transformation.reflection(axis.currentData(), position.value())
            choices = {name: box.currentData() for name, box in attached.items()}
            text = self.script_editor.toPlainText()
            try:
                if keep.isChecked():
                    result = copy_objects(
                        text, nodes, beams, motion, copies=copies.value(), **choices
                    )
                else:
                    result = move_objects(text, nodes, beams, motion, **choices)
            except (TypeError, ValueError) as error:
                QMessageBox.warning(dialog, dialog.windowTitle(), str(error))
                return
            if result.warnings:
                answer = QMessageBox.question(
                    dialog,
                    dialog.windowTitle(),
                    "\n\n".join(result.warnings) + "\n\nContinue anyway?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No,
                )
                if answer != QMessageBox.StandardButton.Yes:
                    return
            self._replace_script_text(result.text)
            self.canvas_2d.select_nodes_and_beams(result.nodes, result.beams)
            verb = "Created" if keep.isChecked() else "Changed"
            self.statusBar().showMessage(
                f"{verb} {_counted(len(result.nodes), len(result.beams))}.", 5000
            )
            dialog.accept()

        buttons.accepted.connect(apply)
        dialog.exec()

    def show_stiffness_matrix(self) -> None:
        """Show the 12x12 stiffness matrix of a beam."""
        model = self._model_for_dialog()
        if model is None:
            return
        beam_ids = _record_ids(model, "beams")
        if not beam_ids:
            QMessageBox.information(self, "Stiffness matrix", "Create a beam first.")
            return
        dialog = QDialog(self)
        dialog.setObjectName("stiffness_dialog")
        dialog.setWindowTitle("Stiffness matrix of a beam")
        beam = QComboBox()
        beam.setObjectName("stiffness_beam")
        beam.addItems(beam_ids)
        axes = QComboBox()
        axes.setObjectName("stiffness_axes")
        axes.addItem("Local axes", "local")
        axes.addItem("Global axes", "global")
        table = QTableView()
        table.setObjectName("stiffness_table")
        table.setEditTriggers(QTableView.EditTrigger.NoEditTriggers)
        items = QStandardItemModel(12, 12, dialog)
        table.setModel(items)
        note = QLabel(
            "Units: N/m, N, and N·m (per rad). Released directions are condensed "
            "and therefore zero. Bedding and second-order effects are not included."
        )
        note.setWordWrap(True)
        layout = QVBoxLayout(dialog)
        form = QFormLayout()
        form.addRow("Beam", beam)
        form.addRow("Axes", axes)
        layout.addLayout(form)
        layout.addWidget(table)
        layout.addWidget(note)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, dialog)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)

        def fill_table() -> None:
            chosen = axes.currentData()
            try:
                matrix = beam_stiffness(model, beam.currentText(), chosen)
            except ValueError as error:
                items.clear()
                self.statusBar().showMessage(str(error), 5000)
                return
            labels = stiffness_labels(chosen)
            items.setHorizontalHeaderLabels(labels)
            items.setVerticalHeaderLabels(labels)
            # Rounding noise of the rotation to global axes is not a stiffness.
            noise = 1e-12 * abs(matrix).max()
            for row in range(12):
                for column in range(12):
                    value = float(matrix[row, column])
                    item = QStandardItem("0" if abs(value) <= noise else f"{value:.4g}")
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                    )
                    items.setItem(row, column, item)
            table.resizeColumnsToContents()

        beam.currentIndexChanged.connect(fill_table)
        axes.currentIndexChanged.connect(fill_table)
        fill_table()
        dialog.resize(1050, 560)
        dialog.exec()

    def edit_beam(self, beam_id: str) -> None:
        model = self._model_for_dialog()
        if model is None:
            return
        beams = model.get("beams")
        if not isinstance(beams, list):
            raise TypeError("Model beams must be a list")
        beam = next(
            (
                record
                for record in beams
                if isinstance(record, dict) and record.get("id") == beam_id
            ),
            None,
        )
        if beam is None:
            QMessageBox.warning(self, "Cannot edit beam", f"Beam {beam_id!r} not found")
            return

        node_ids = _record_ids(model, "nodes")
        node_start = beam.get("node_start")
        node_end = beam.get("node_end")
        material_id = beam.get("material")
        section_id = beam.get("section")
        if not (
            isinstance(node_start, str)
            and isinstance(node_end, str)
            and isinstance(material_id, str)
            and isinstance(section_id, str)
        ):
            raise TypeError(
                f"Beam {beam_id!r} must define endpoints, material, and section"
            )

        start_node = QComboBox()
        start_node.setObjectName("edit_beam_start_node")
        start_node.addItems(node_ids)
        start_node.setCurrentText(node_start)
        end_node = QComboBox()
        end_node.setObjectName("edit_beam_end_node")
        end_node.addItems(node_ids)
        end_node.setCurrentText(node_end)

        material_options = [
            "default",
            *(
                identifier
                for identifier in _record_ids(model, "materials")
                if identifier != "default"
            ),
        ]
        material = QComboBox()
        material.setObjectName("edit_beam_material")
        material.addItems(material_options)
        current_material = (
            "default" if beam.get("material_was_default") is True else material_id
        )
        if current_material not in material_options:
            raise ValueError(
                f"Unknown material {current_material!r} on beam {beam_id!r}"
            )
        material.setCurrentText(current_material)

        section_options = [
            "default",
            *(
                identifier
                for identifier in _record_ids(model, "sections")
                if identifier != "default"
            ),
        ]
        section = QComboBox()
        section.setObjectName("edit_beam_section")
        section.addItems(section_options)
        current_section = (
            "default" if beam.get("section_was_default") is True else section_id
        )
        if current_section not in section_options:
            raise ValueError(f"Unknown section {current_section!r} on beam {beam_id!r}")
        section.setCurrentText(current_section)
        section_end = QComboBox()
        section_end.setObjectName("edit_beam_section_end")
        section_end.addItem("(constant)", None)
        for name in section_options[1:]:
            section_end.addItem(name, name)
        section_end.setCurrentIndex(
            max(section_end.findData(beam.get("section_end")), 0)
        )
        section_end.setToolTip(
            "The cross section changes from the start to the end of the beam."
        )
        between = ",".join(beam.get("sections_between", []))

        dialog = QDialog(self)
        dialog.setObjectName("edit_beam_dialog")
        dialog.setWindowTitle(f"Edit beam {beam_id}")
        form = QFormLayout(dialog)
        form.addRow("Beam", QLabel(beam_id))
        form.addRow("Start node", start_node)
        form.addRow("End node", end_node)
        form.addRow("Material", material)
        form.addRow("Section", section)
        form.addRow("Section at end", section_end)
        if between:
            form.addRow("Sections between", QLabel(between))
        beam_options = _BeamOptionFields(
            form, "edit_beam", beam, self._plane_if_2d(model)
        )
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            dialog,
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        command = (
            f"beam {_script_token(beam_id)} "
            f"{_script_token(start_node.currentText())} "
            f"{_script_token(end_node.currentText())}"
        )
        if material.currentText() != "default":
            command += f" material={_script_token(material.currentText())}"
        if section.currentText() != "default":
            command += f" section={_script_token(section.currentText())}"
        if section_end.currentData() is not None:
            command += f" section_end={_script_token(section_end.currentData())}"
            if between:
                command += f" sections_between={_script_token(between)}"
        command += beam_options.command_options()
        self._replace_model_command(
            "beam",
            beam_id,
            command,
            "beam",
            properties_before=(
                ("material", material.currentText()),
                ("section", section.currentText()),
            ),
        )

    def edit_support(self, node_id: str) -> None:
        model = self._model_for_dialog()
        if model is None:
            return
        supports = model.get("supports")
        if not isinstance(supports, list):
            raise TypeError("Model supports must be a list")
        support = next(
            (
                record
                for record in supports
                if isinstance(record, dict) and record.get("node") == node_id
            ),
            None,
        )
        if support is None:
            QMessageBox.warning(
                self, "Cannot edit support", f"No support found at node {node_id!r}"
            )
            return

        dx_state = support.get("DX")
        dy_state = support.get("DY")
        dz_state = support.get("DZ")
        rx_state = support.get("RX")
        ry_state = support.get("RY")
        rz_state = support.get("RZ")
        if not (
            isinstance(dx_state, bool)
            and isinstance(dy_state, bool)
            and isinstance(dz_state, bool)
            and isinstance(rx_state, bool)
            and isinstance(ry_state, bool)
            and isinstance(rz_state, bool)
        ):
            raise TypeError(f"Support at node {node_id!r} must define six Boolean DOFs")
        dialog = QDialog(self)
        dialog.setObjectName("edit_support_dialog")
        dialog.setWindowTitle(f"Edit support at {node_id}")
        form = QFormLayout(dialog)
        form.addRow("Node", QLabel(node_id))
        fields = _SupportFields(
            form,
            "edit_support",
            support,
            self._plane_if_2d(model),
            self._user_config.angle_unit,
        )
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            dialog,
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        if fields.is_free():
            try:
                updated_script = delete_support_from_script(
                    self.script_editor.toPlainText(), node_id
                )
            except (TypeError, ValueError) as error:
                QMessageBox.warning(self, "Could not remove support", str(error))
                return
            self._replace_script_text(updated_script)
            self.statusBar().showMessage(
                f"Support at node {node_id} removed; all restraints are free.",
                5000,
            )
            return

        command = f"support {_script_token(node_id)} {fields.command_options()}"
        self._replace_model_command("support", node_id, command, "support")

    def add_node(self) -> None:
        model = self._model_for_dialog()
        if model is None:
            return

        node_name = QLineEdit(_next_identifier("N", _record_ids(model, "nodes")))
        node_name.setObjectName("node_name")
        x_field = _number_field()
        x_field.setObjectName("node_x")
        y_field = _number_field()
        y_field.setObjectName("node_y")
        z_field = _number_field()
        z_field.setObjectName("node_z")

        dialog = QDialog(self)
        dialog.setObjectName("add_node_dialog")
        dialog.setWindowTitle("Add node")
        form = QFormLayout(dialog)
        form.addRow("Node name", node_name)
        form.addRow("X", x_field)
        form.addRow("Y", y_field)
        form.addRow("Z", z_field)
        hinge = _hinge_box(False)
        form.addRow("", hinge)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            dialog,
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        node_id = node_name.text().strip()
        command = (
            f"node {_script_token(node_id)} "
            f"x={_format_number(x_field.value())} "
            f"y={_format_number(y_field.value())} "
            f"z={_format_number(z_field.value())}"
            f"{' hinge=true' if hinge.isChecked() else ''}"
        )
        plane = model.get("view_plane", "xz")
        coordinate = z_field.value() if plane == "xz" else y_field.value()
        self._record_new_node(node_id, x_field.value(), coordinate, command)

    def add_beam(self) -> None:
        model = self._model_for_dialog()
        if model is None:
            return
        node_ids = _record_ids(model, "nodes")
        if len(node_ids) < 2:
            QMessageBox.information(
                self, "Add beam", "Create at least two nodes first."
            )
            return

        beam_name = QLineEdit(_next_identifier("B", _record_ids(model, "beams")))
        beam_name.setObjectName("beam_name")
        start_node = QComboBox()
        start_node.setObjectName("beam_start_node")
        start_node.addItems(node_ids)
        end_node = QComboBox()
        end_node.setObjectName("beam_end_node")
        end_node.addItems(node_ids)
        end_node.setCurrentIndex(1)

        dialog = QDialog(self)
        dialog.setObjectName("add_beam_dialog")
        dialog.setWindowTitle("Add beam")
        form = QFormLayout(dialog)
        form.addRow("Beam name", beam_name)
        form.addRow("Start node", start_node)
        form.addRow("End node", end_node)
        form.addRow(QLabel("Material and section: default"))
        beam_options = _BeamOptionFields(form, "beam", plane=self._plane_if_2d(model))
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            dialog,
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        command = (
            f"beam {_script_token(beam_name.text())} "
            f"{_script_token(start_node.currentText())} "
            f"{_script_token(end_node.currentText())}"
        ) + beam_options.command_options()
        self._append_model_command(command, "Could not add beam")

    def _start_support_tool(self) -> None:
        """Add supports at the selected nodes, or let the user choose places."""
        nodes, _ = self.canvas_2d.selected_nodes_and_beams()
        if self.canvas_2d.mode == "select" and nodes:
            self._show_active_tool()  # The click has checked the icon.
            self.add_support(nodes)
        else:
            self._toggle_canvas_mode("support")

    def add_support(self, nodes: str | list[str] | None = None) -> None:
        """Open the dialog for supports at nodes, by default the selected ones."""
        model = self._model_for_dialog()
        if model is None:
            return
        if isinstance(nodes, str):
            nodes = [nodes]
        nodes = (
            nodes
            or self.canvas_2d.selected_nodes_and_beams()[0]
            or _record_ids(model, "nodes")[:1]
        )
        if not nodes:
            self._set_canvas_mode("support")  # A click creates the first node.
            return
        mode = self.canvas_2d.mode
        self._mode_after_support = "support" if mode == "support" else "select"
        self._support_places = self.canvas_2d.places_of(nodes)
        self._new_support_nodes = set()
        self._show_support_dialog(self._new_support_dialog(model, nodes))

    def _new_support_dialog(
        self, model: dict[str, object], nodes: list[str]
    ) -> _AddSupportDialog:
        return _AddSupportDialog(
            self, model, nodes, self._plane_if_2d(model), self._user_config.angle_unit
        )

    def _show_support_dialog(self, dialog: _AddSupportDialog) -> None:
        """Ask for the restraints; the dialog can send the user back to the canvas."""
        places, new_nodes = dict(self._support_places), set(self._new_support_nodes)
        after = self._mode_after_support
        dialog.set_nodes(list(places), new_nodes)
        result = dialog.exec()
        if result == _SELECT_NODES:
            self._set_canvas_mode("support")
            self._mode_after_support = after
            self._waiting_support_dialog = dialog
            self._support_places, self._new_support_nodes = places, new_nodes
            self._show_support_places()
            return
        if result == QDialog.DialogCode.Accepted:
            nodes = dialog.nodes()
            new_places = {name: places[name] for name in nodes if name in new_nodes}
            options = (
                None if dialog.fields.is_free() else dialog.fields.command_options()
            )
            self._write_supports(nodes, new_places, options)
        dialog.deleteLater()
        if after == self.canvas_2d.mode:
            self._clear_support_choice()
        else:
            self._set_canvas_mode(after)

    def _write_supports(
        self,
        nodes: list[str],
        new_places: dict[str, tuple[float, float]],
        options: str | None,
    ) -> None:
        """Write supports and their new nodes in one undo step, replacing old supports.

        Without ``options``, all restraints are free, so there is no support.
        """
        source = text = self.script_editor.toPlainText().rstrip()
        try:
            model = compile_commands(text)
            supported = {support["node"] for support in model["supports"]}
            if options is None and not supported.intersection(nodes):
                self.statusBar().showMessage(
                    "No support added because all restraints are free.", 5000
                )
                return
            for node_id, (x, coordinate) in new_places.items():
                command = _node_command(node_id, x, coordinate, model["view_plane"])
                beams = beams_at_point(text, x, coordinate, model["view_plane"])
                if beams and self._confirm_beam_split(_split_question(node_id, beams)):
                    text = split_beams_at_node(text, command, beams)
                else:
                    text = f"{text}\n{command}".lstrip("\n")
            for node_id in nodes:
                if node_id in supported:
                    text = delete_support_from_script(text, node_id).rstrip()
                if options is not None:
                    text += f"\nsupport {_script_token(node_id)} {options}"
            compile_commands(text)
        except (TypeError, ValueError) as error:
            QMessageBox.warning(self, "Could not add support", str(error))
            return
        if text != source:
            self._replace_script_text(text)
        self.statusBar().showMessage(
            f"Support at {', '.join(nodes)} "
            f"{'removed; all restraints are free' if options is None else 'recorded'}.",
            5000,
        )

    def _clear_support_choice(self) -> None:
        self._support_places = {}
        self._new_support_nodes = set()
        self._collecting_supports = False
        self._mode_after_support = "support"
        if self._waiting_support_dialog is not None:
            self._waiting_support_dialog.deleteLater()
            self._waiting_support_dialog = None
        self.canvas_2d.set_support_places([])

    def _show_support_places(self) -> None:
        places = self._support_places
        self.canvas_2d.set_support_places(list(places.values()))
        chosen = f"Chosen: {', '.join(places)}. " if places else ""
        self.statusBar().showMessage(
            f"{chosen}Click a node or an empty place, Ctrl+click for several; "
            "right-click or Enter continues with the chosen ones."
        )

    def _choose_support_place(
        self, node_id: str, x: float, coordinate: float, more: bool
    ) -> None:
        """Take a clicked node, or a new node at an empty place."""
        if not node_id:
            same = (
                name
                for name in self._new_support_nodes
                if self._support_places[name] == (x, coordinate)
            )
            node_id = next(same, "")
        if not node_id:
            try:
                model = compile_commands(self.script_editor.toPlainText())
            except (TypeError, ValueError) as error:
                self.statusBar().showMessage(f"Cannot add support: {error}", 5000)
                return
            node_id = _next_identifier(
                "N", [*_record_ids(model, "nodes"), *self._support_places]
            )
            self._new_support_nodes.add(node_id)
        if more and node_id in self._support_places:
            del self._support_places[node_id]
            self._new_support_nodes.discard(node_id)
            self._collecting_supports = True
            self._show_support_places()
            return
        self._take_support_places({node_id: (x, coordinate)}, more)

    def _choose_support_nodes(self, nodes: list[str], more: bool) -> None:
        """Take the nodes in a frame."""
        if nodes:
            self._take_support_places(self.canvas_2d.places_of(nodes), more)
        else:
            self.statusBar().showMessage("There is no node in the frame.", 5000)

    def _take_support_places(
        self, places: dict[str, tuple[float, float]], more: bool
    ) -> None:
        if not more and not self._collecting_supports:
            self._support_places = {}
        self._support_places.update(places)
        self._new_support_nodes.intersection_update(self._support_places)
        if more:
            self._collecting_supports = True
            self._show_support_places()
        else:
            self._finish_support_choice()

    def _finish_support_choice(self) -> None:
        """Open the dialog for the chosen nodes."""
        model = self._model_for_dialog()
        if model is None or not self._support_places:
            return
        self._collecting_supports = False
        self.canvas_2d.set_support_places(list(self._support_places.values()))
        nodes = list(self._support_places)
        dialog, self._waiting_support_dialog = self._waiting_support_dialog, None
        supported = {support["node"] for support in model["supports"]}
        if dialog is None and len(nodes) == 1 and nodes[0] in supported:
            self.edit_support(nodes[0])
            self._clear_support_choice()
            return
        self._show_support_dialog(dialog or self._new_support_dialog(model, nodes))

    def manage_materials(self) -> None:
        model = self._model_for_dialog()
        if model is None:
            return
        records = model.get("materials")
        if not isinstance(records, list):
            raise TypeError("Model materials must be a list")

        dialog = QDialog(self)
        dialog.setObjectName("manage_materials_dialog")
        dialog.setWindowTitle("Materials")
        layout = QVBoxLayout(dialog)
        list_widget = QListWidget(dialog)
        list_widget.setObjectName("materials_list")
        for record in records:
            if isinstance(record, dict) and isinstance(record.get("id"), str):
                list_widget.addItem(record["id"])
        layout.addWidget(list_widget)

        form = QFormLayout()
        identifier = QLineEdit(dialog)
        identifier.setObjectName("material_id")
        elastic_modulus = _number_field(210_000_000_000)
        elastic_modulus.setObjectName("material_E")
        shear_modulus = _number_field(80_770_000_000)
        shear_modulus.setObjectName("material_G")
        poisson_ratio = _number_field(0.3, minimum=0, maximum=0.5)
        poisson_ratio.setObjectName("material_nu")
        density = _number_field(78_500)
        density.setObjectName("material_rho")
        catalogue = _catalogue_box("material_catalogue", tuple(MATERIALS))
        form.addRow("Catalogue", catalogue)
        form.addRow("Identifier", identifier)
        form.addRow("E (Pa)", elastic_modulus)
        form.addRow("G (Pa)", shear_modulus)
        form.addRow("Poisson ratio", poisson_ratio)
        form.addRow("Weight density (N/m³)", density)
        expansion = _number_field(0, minimum=0, decimals=12)
        expansion.setObjectName("material_alpha")
        expansion.setToolTip("Needed for temperature loads; 0 means not defined")
        form.addRow("Thermal expansion (1/K)", expansion)
        strength = _number_field(0, minimum=0)
        strength.setObjectName("material_f_y")
        strength.setToolTip(
            "Needed for the plastic hinge analysis and stresses; 0: not defined"
        )
        form.addRow("Yield strength (Pa)", strength)
        timber = QLabel("", dialog)
        timber.setObjectName("material_timber")
        timber.setWordWrap(True)
        timber.setToolTip(
            "Strengths of the timber grades in the catalogue, for the checks by EN "
            "1995-1-1. Other values can be written in the script."
        )
        form.addRow("Timber", timber)
        layout.addLayout(form)

        def show_timber(record: dict[str, object]) -> None:
            timber.setText(
                " ".join(
                    f"{key}={value if key == 'timber' else _format_modulus(value)}"
                    for key in ("timber", *TIMBER_STRENGTHS)
                    if (value := record.get(key))
                )
            )

        def use_catalogue() -> None:
            name = catalogue.currentData()
            if not name:
                return
            if _is_replaceable(identifier.text(), MATERIALS, records):
                identifier.setText(name)
            for key, field in (
                ("E", elastic_modulus),
                ("G", shear_modulus),
                ("nu", poisson_ratio),
                ("rho", density),
                ("alpha", expansion),
                ("f_y", strength),
            ):
                field.setValue(MATERIALS[name].get(key, 0.0))
            show_timber(MATERIALS[name])

        catalogue.activated.connect(use_catalogue)

        def load_selected() -> None:
            item = list_widget.currentItem()
            if item is None:
                return
            record = next(
                (
                    record
                    for record in records
                    if isinstance(record, dict) and record.get("id") == item.text()
                ),
                None,
            )
            if record is None:
                return
            identifier.setText(item.text())
            elastic_modulus.setValue(float(record["E"]))
            shear_modulus.setValue(float(record["G"]))
            poisson_ratio.setValue(float(record["nu"]))
            density.setValue(float(record["rho"]))
            expansion.setValue(float(record.get("alpha", 0)))
            strength.setValue(float(record.get("f_y", 0)))
            show_timber(record)

        list_widget.currentItemChanged.connect(
            lambda _current, _previous: load_selected()
        )
        if list_widget.count():
            list_widget.setCurrentRow(0)

        def save_material() -> None:
            item = list_widget.currentItem()
            old_id = item.text() if item is not None else None
            new_id = identifier.text().strip()
            if not new_id:
                QMessageBox.warning(
                    self,
                    "Could not save material",
                    "The material identifier must not be empty.",
                )
                return
            command = (
                f"material {_script_token(new_id)} "
                f"E={_format_modulus(elastic_modulus.value())} "
                f"G={_format_modulus(shear_modulus.value())} "
                f"nu={_format_number(poisson_ratio.value())} "
                f"rho={_format_number(density.value())}"
            )
            if expansion.value():
                command += f" alpha={_format_number(expansion.value())}"
            if strength.value():
                command += f" f_y={_format_modulus(strength.value())}"
            elif timber.text():
                command += f" {timber.text()}"
            lines = self.script_editor.toPlainText().splitlines()
            if old_id is not None:
                lines = [
                    line
                    for line in lines
                    if not (
                        len(tokens := shlex.split(line, comments=True)) >= 2
                        and tokens[0] == "material"
                        and tokens[1] == old_id
                    )
                ]
                for index, line in enumerate(lines):
                    tokens = shlex.split(line, comments=True)
                    if len(tokens) >= 4 and tokens[0] == "beam":
                        for option_index, token in enumerate(tokens):
                            if token.startswith("material="):
                                if token == f"material={old_id}":
                                    tokens[option_index] = (
                                        f"material={_script_token(new_id)}"
                                    )
                                    lines[index] = _script_line(tokens, "")
                                break
            lines.append(command)
            candidate = "\n".join(lines)
            try:
                compile_commands(candidate)
            except (TypeError, ValueError) as error:
                QMessageBox.warning(self, "Could not save material", str(error))
                return
            self._replace_script_text(candidate)
            dialog.accept()

        def delete_material() -> None:
            item = list_widget.currentItem()
            if item is None:
                return
            material_id = item.text()
            lines = self.script_editor.toPlainText().splitlines()
            lines = [
                line
                for line in lines
                if not (
                    len(tokens := shlex.split(line, comments=True)) >= 2
                    and tokens[0] == "material"
                    and tokens[1] == material_id
                )
            ]
            candidate = "\n".join(lines)
            try:
                compile_commands(candidate)
            except (TypeError, ValueError) as error:
                QMessageBox.warning(self, "Could not delete material", str(error))
                return
            self._replace_script_text(candidate)
            dialog.accept()

        buttons = QDialogButtonBox(dialog)
        new_button = buttons.addButton("New", QDialogButtonBox.ButtonRole.ActionRole)
        new_button.setObjectName("new_material_button")
        save_button = buttons.addButton("Save", QDialogButtonBox.ButtonRole.AcceptRole)
        delete_button = buttons.addButton(
            "Delete",
            QDialogButtonBox.ButtonRole.DestructiveRole,
        )
        close_button = buttons.addButton(
            "Close",
            QDialogButtonBox.ButtonRole.RejectRole,
        )

        def create_new_material() -> None:
            list_widget.setCurrentRow(-1)
            list_widget.clearSelection()
            identifier.clear()
            elastic_modulus.setValue(210_000_000_000)
            shear_modulus.setValue(80_770_000_000)
            poisson_ratio.setValue(0.3)
            density.setValue(78_500)
            expansion.setValue(0)
            strength.setValue(0)
            show_timber({})

        new_button.clicked.connect(create_new_material)
        save_button.clicked.connect(save_material)
        delete_button.clicked.connect(delete_material)
        close_button.clicked.connect(dialog.reject)
        layout.addWidget(buttons)
        dialog.exec()

    def manage_sections(self) -> None:
        model = self._model_for_dialog()
        if model is None:
            return
        records = model.get("sections")
        if not isinstance(records, list):
            raise TypeError("Model sections must be a list")

        dialog = QDialog(self)
        dialog.setObjectName("manage_sections_dialog")
        dialog.setWindowTitle("Cross sections")
        dialog.resize(780, 680)
        layout = QVBoxLayout(dialog)
        list_widget = QListWidget(dialog)
        list_widget.setObjectName("sections_list")
        list_widget.setMaximumHeight(110)
        for record in records:
            if isinstance(record, dict) and isinstance(record.get("id"), str):
                list_widget.addItem(record["id"])
        layout.addWidget(list_widget)

        form = QFormLayout()
        identifier = QLineEdit(dialog)
        identifier.setObjectName("section_id")
        area = _number_field(0.01491, minimum=0, decimals=12)
        area.setObjectName("section_A")
        i_yy = _number_field(0.0002517, minimum=0, decimals=12)
        i_yy.setObjectName("section_I_yy")
        i_zz = _number_field(0.00008563, minimum=0, decimals=12)
        i_zz.setObjectName("section_I_zz")
        i_t = _number_field(0.00000185, minimum=0, decimals=12)
        i_t.setObjectName("section_I_T")
        i_w = _number_field(0, minimum=0, decimals=12)
        i_w.setObjectName("section_I_w")
        i_w.setToolTip("Only used for buckling; 0 ignores the warping stiffness")
        catalogue = _catalogue_box("section_catalogue", PROFILE_NAMES)
        catalogue.setToolTip(
            "Rolled profile (EN 10365) with its web in the drawing plane"
        )
        form.addRow("Rolled profile", catalogue)
        form.addRow("Identifier", identifier)
        form.addRow("A (m²)", area)
        form.addRow("I_yy (m⁴)", i_yy)
        form.addRow("I_zz (m⁴)", i_zz)
        form.addRow("I_T (m⁴)", i_t)
        form.addRow("Warping constant I_w (m⁶)", i_w)
        moduli = {}
        for key, label in (
            ("W_pl_y", "Plastic modulus W_pl_y (m³)"),
            ("W_pl_z", "Plastic modulus W_pl_z (m³)"),
            ("W_el_y", "Elastic modulus W_el_y (m³)"),
            ("W_el_z", "Elastic modulus W_el_z (m³)"),
            ("A_web", "Web area A_web (m²)"),
            ("A_Vy", "Shear area A_Vy (m²)"),
            ("A_Vz", "Shear area A_Vz (m²)"),
        ):
            moduli[key] = _number_field(0, minimum=0, decimals=12)
            moduli[key].setObjectName(f"section_{key}")
            moduli[key].setToolTip(
                "Web area for a precise reduction by axial forces; equal to A for a "
                "solid rectangle; 0: safe linear reduction"
                if key == "A_web"
                else f"Effective area for the shear force {key[2:]}; 0: rigid in shear"
                if key in SHEAR_AREAS
                else "Needed for stresses if there is no shape; 0: not defined"
                if key in ELASTIC_MODULI
                else "Needed for the plastic hinge analysis; 0: not defined"
            )
            form.addRow(label, moduli[key])
        columns = QHBoxLayout()
        columns.addLayout(form)
        shape_editor = SectionShapeEditor(str(model.get("view_plane", "xz")), dialog)
        columns.addWidget(shape_editor, 1)
        layout.addLayout(columns)
        calculated = {
            "A": area,
            "I_yy": i_yy,
            "I_zz": i_zz,
            "I_T": i_t,
            **{key: moduli[key] for key in ("W_pl_y", "W_pl_z", "A_web")},
        }

        chosen_profile = ""

        def profile_options() -> dict[str, float]:
            """Return the values of the chosen profile, or none if they were changed."""
            if not chosen_profile or shape_editor.options():
                return {}
            values = profile_values(chosen_profile, str(model.get("view_plane", "xz")))
            return (
                values
                if all(
                    math.isclose(calculated[key].value(), values[key], rel_tol=1e-6)
                    for key in ("A", "I_yy", "I_zz", "I_T")
                )
                else {}
            )

        def use_profile() -> None:
            nonlocal chosen_profile
            name = catalogue.currentData()
            if not name:
                return
            chosen_profile = name
            if _is_replaceable(identifier.text(), PROFILE_NAMES, records):
                identifier.setText(name)
            replaced.clear()
            shape_editor.set_shape(None)
            values = profile_values(name, str(model.get("view_plane", "xz")))
            for key, field in ({**calculated, "I_w": i_w, **moduli}).items():
                field.setValue(values.get(key, 0.0))

        catalogue.activated.connect(use_profile)
        # Values in the script that replace those of the shape.
        replaced: dict[str, str] = {}

        def written_options(section_id: str) -> dict[str, str]:
            """Return the options of a section as they are written in the script."""
            for line in self.script_editor.toPlainText().splitlines():
                tokens = shlex.split(line, comments=True)
                if tokens[:2] == ["section", section_id]:
                    pairs = (token.partition("=") for token in tokens[2:])
                    return {key: value for key, _, value in pairs}
            return {}

        def show_calculated() -> None:
            has_shape = bool(shape_editor.options())
            for field in calculated.values():
                field.setEnabled(not has_shape)
            if has_shape and not shape_editor.error():
                values = shape_editor.properties()
                for key, field in calculated.items():
                    field.setValue(
                        option_number(replaced[key], key)
                        if key in replaced
                        else values.get(key, 0.0)
                    )

        shape_editor.changed.connect(show_calculated)

        def load_selected() -> None:
            item = list_widget.currentItem()
            if item is None:
                return
            record = next(
                (
                    record
                    for record in records
                    if isinstance(record, dict) and record.get("id") == item.text()
                ),
                None,
            )
            if record is None:
                return
            identifier.setText(item.text())
            area.setValue(float(record["A"]))
            i_yy.setValue(float(record["I_yy"]))
            i_zz.setValue(float(record["I_zz"]))
            i_t.setValue(float(record["I_T"]))
            i_w.setValue(float(record.get("I_w", 0.0)))
            for key, field in moduli.items():
                field.setValue(float(record.get(key, 0.0)))
            nonlocal chosen_profile
            chosen_profile = str(record.get("profile", ""))
            written = written_options(item.text())
            replaced.clear()
            if "shape" in record:
                replaced.update({k: v for k, v in written.items() if k in calculated})
            shape_editor.set_shape(record.get("shape"), written)

        list_widget.currentItemChanged.connect(
            lambda _current, _previous: load_selected()
        )
        if list_widget.count():
            list_widget.setCurrentRow(0)

        def save_section() -> None:
            item = list_widget.currentItem()
            old_id = item.text() if item is not None else None
            new_id = identifier.text().strip()
            if not new_id:
                QMessageBox.warning(
                    self,
                    "Could not save section",
                    "The section identifier must not be empty.",
                )
                return
            if error := shape_editor.error():
                QMessageBox.warning(self, "Could not save section", error)
                return
            written = written_options(old_id) if old_id is not None else {}
            lines = self.script_editor.toPlainText().splitlines()
            if old_id is not None:
                lines = [
                    line
                    for line in lines
                    if not (
                        len(tokens := shlex.split(line, comments=True)) >= 2
                        and tokens[0] == "section"
                        and tokens[1] == old_id
                    )
                ]
                for index, line in enumerate(lines):
                    tokens = shlex.split(line, comments=True)
                    if len(tokens) >= 4 and tokens[0] == "beam":
                        changed = [
                            _renamed_section(token, old_id, new_id) for token in tokens
                        ]
                        if changed != tokens:
                            lines[index] = _script_line(changed, "")
            options = shape_editor.options()
            known = profile_options()
            if options:
                options |= replaced
            elif known:
                options = {"profile": chosen_profile}
            else:
                options = {
                    key: _format_number(calculated[key].value())
                    for key in ("A", "I_yy", "I_zz", "I_T")
                }
            command = f"section {_script_token(new_id)} " + " ".join(
                f"{key}={value}" for key, value in options.items()
            )
            fields = {"I_w": i_w, **moduli}
            if known:
                fields = {
                    key: field
                    for key, field in fields.items()
                    if not math.isclose(
                        field.value(), known.get(key, 0.0), rel_tol=1e-6
                    )
                }
            if "I_w" in fields and i_w.value():
                command += f" I_w={_format_number(i_w.value())}"
            for key, field in moduli.items():
                if key in fields and field.value() and field.isEnabled():
                    command += f" {key}={_format_number(field.value())}"
            tokens = [f"{key}={value}" for key, value in written.items()]
            lines.append(keep_formulas(tokens, command))
            candidate = "\n".join(lines)
            try:
                compile_commands(candidate)
            except (TypeError, ValueError) as error:
                QMessageBox.warning(self, "Could not save section", str(error))
                return
            self._replace_script_text(candidate)
            dialog.accept()

        def delete_section() -> None:
            item = list_widget.currentItem()
            if item is None:
                return
            section_id = item.text()
            lines = self.script_editor.toPlainText().splitlines()
            lines = [
                line
                for line in lines
                if not (
                    len(tokens := shlex.split(line, comments=True)) >= 2
                    and tokens[0] == "section"
                    and tokens[1] == section_id
                )
            ]
            candidate = "\n".join(lines)
            try:
                compile_commands(candidate)
            except (TypeError, ValueError) as error:
                QMessageBox.warning(self, "Could not delete section", str(error))
                return
            self._replace_script_text(candidate)
            dialog.accept()

        buttons = QDialogButtonBox(dialog)
        new_button = buttons.addButton("New", QDialogButtonBox.ButtonRole.ActionRole)
        new_button.setObjectName("new_section_button")
        save_button = buttons.addButton("Save", QDialogButtonBox.ButtonRole.AcceptRole)
        delete_button = buttons.addButton(
            "Delete",
            QDialogButtonBox.ButtonRole.DestructiveRole,
        )
        close_button = buttons.addButton(
            "Close",
            QDialogButtonBox.ButtonRole.RejectRole,
        )

        def create_new_section() -> None:
            list_widget.setCurrentRow(-1)
            list_widget.clearSelection()
            identifier.clear()
            area.setValue(0.01491)
            i_yy.setValue(0.0002517)
            i_zz.setValue(0.00008563)
            i_t.setValue(0.00000185)
            i_w.setValue(0)
            for field in moduli.values():
                field.setValue(0)
            replaced.clear()
            shape_editor.set_shape(None)

        new_button.clicked.connect(create_new_section)
        save_button.clicked.connect(save_section)
        delete_button.clicked.connect(delete_section)
        close_button.clicked.connect(dialog.reject)
        layout.addWidget(buttons)
        dialog.exec()

    def edit_distributed_load(self, load_index: int) -> None:
        model = self._model_for_dialog()
        if model is None:
            return
        loads = model.get("loads")
        if not isinstance(loads, list):
            raise TypeError("Model loads must be a list")
        if load_index < 0 or load_index >= len(loads):
            QMessageBox.warning(self, "Cannot edit load", "The load no longer exists")
            return
        load = loads[load_index]
        if not isinstance(load, dict):
            raise TypeError("Each model load must be an object")

        beam_id = load.get("beam")
        direction = load.get("direction")
        beam_ids = _record_ids(model, "beams")
        if not isinstance(beam_id, str) or beam_id not in beam_ids:
            raise TypeError("The distributed load must reference a beam")
        validate_distributed_load(load)

        beam = QComboBox()
        beam.setObjectName("edit_load_beam")
        beam.addItems(beam_ids)
        beam.setCurrentText(beam_id)
        load_direction = QComboBox()
        load_direction.setObjectName("edit_load_direction")
        two_dimensional = self._plane_if_2d(model) is not None
        _add_distributed_directions(load_direction, model, two_dimensional, direction)
        load_direction.setCurrentIndex(load_direction.findData(direction))
        projected = _projected_box(load.get("reference") == "projected")

        def update_projected() -> None:
            projected.setEnabled(load_direction.currentData()[1].isupper())

        load_direction.currentIndexChanged.connect(update_projected)
        update_projected()

        value_start = _number_field(float(load["value_start"]))
        value_start.setObjectName("edit_load_value_start")
        value_end = _number_field(float(load["value_end"]))
        value_end.setObjectName("edit_load_value_end")
        position_start = _number_field(float(load["position_start"]), minimum=0)
        position_start.setObjectName("edit_load_position_start")
        position_end = _number_field(float(load["position_end"]), minimum=0)
        position_end.setObjectName("edit_load_position_end")

        height = _load_height_field(load.get("height", 0.0))

        dialog = QDialog(self)
        dialog.setObjectName("edit_distributed_load_dialog")
        dialog.setWindowTitle("Edit distributed load")
        form = QFormLayout(dialog)
        form.addRow("Beam", beam)
        form.addRow("Direction", load_direction)
        form.addRow(projected)
        form.addRow("Start value (N/m)", value_start)
        form.addRow("End value (N/m)", value_end)
        form.addRow("Start position (m)", position_start)
        form.addRow("End position (m)", position_end)
        form.addRow("Height above shear centre (m)", height)
        load_case = _load_case_box(model, str(load["case"]))
        form.addRow("Load case", load_case)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            dialog,
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        command = _distributed_load_command(
            beam.currentText(),
            load_direction.currentData(),
            value_start.value(),
            value_end.value(),
            position_start.value(),
            position_end.value(),
            float(
                next(
                    item["length"]
                    for item in model["beams"]
                    if item["id"] == beam.currentText()
                )
            ),
            include_default_direction=self._load_has_explicit_option(
                load_index, "direction", "FZ"
            ),
            projected=projected.isEnabled() and projected.isChecked(),
        )
        if height.value():
            command += f" height={_format_number(height.value())}"
        command += _case_option(load_case, False)
        self._replace_load_command(load_index, command, load_case)

    def edit_load(self, load_index: int) -> None:
        model = self._model_for_dialog()
        if model is None:
            return
        loads = model.get("loads")
        if not isinstance(loads, list):
            raise TypeError("Model loads must be a list")
        if load_index < 0 or load_index >= len(loads):
            QMessageBox.warning(self, "Cannot edit load", "The load no longer exists")
            return
        load = loads[load_index]
        if not isinstance(load, dict):
            raise TypeError("Each model load must be an object")

        load_type = load.get("type")
        if load_type == "beam_distributed":
            self.edit_distributed_load(load_index)
        elif load_type == "node":
            self.edit_nodal_load(load_index)
        elif load_type == "beam_point":
            self.edit_point_load(load_index)
        else:
            QMessageBox.warning(
                self,
                "Cannot edit load",
                f"Unsupported load type {load_type!r}",
            )

    def edit_nodal_load(self, load_index: int) -> None:
        model = self._model_for_dialog()
        if model is None:
            return
        loads = model.get("loads")
        if not isinstance(loads, list):
            raise TypeError("Model loads must be a list")
        if load_index < 0 or load_index >= len(loads):
            QMessageBox.warning(self, "Cannot edit load", "The load no longer exists")
            return
        load = loads[load_index]
        if not isinstance(load, dict) or load.get("type") != "node":
            raise TypeError("The load must be a nodal load")

        node_ids = _record_ids(model, "nodes")
        node_id = load.get("node")
        direction = load.get("direction")
        if not isinstance(node_id, str) or node_id not in node_ids:
            raise TypeError("The nodal load must reference a node")
        if direction not in ("FX", "FY", "FZ", "MX", "MY", "MZ"):
            raise TypeError("The nodal load direction must be a force or moment axis")

        node = QComboBox()
        node.setObjectName("edit_nodal_load_node")
        node.addItems(node_ids)
        node.setCurrentText(node_id)
        load_direction = QComboBox()
        load_direction.setObjectName("edit_nodal_load_direction")
        load_direction.addItems(("FZ", "FX", "FY", "MX", "MY", "MZ"))
        load_direction.setCurrentText(direction)
        value = _number_field(float(load["value"]))
        value.setObjectName("edit_nodal_load_value")

        dialog = QDialog(self)
        dialog.setObjectName("edit_nodal_load_dialog")
        dialog.setWindowTitle("Edit nodal load")
        form = QFormLayout(dialog)
        form.addRow("Node", node)
        form.addRow("Direction", load_direction)
        form.addRow("Value (N or N·m)", value)
        load_case = _load_case_box(model, str(load["case"]))
        form.addRow("Load case", load_case)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            dialog,
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        command = (
            f"load node {_script_token(node.currentText())} "
            f"direction={load_direction.currentText()} "
            f"value={_format_number(value.value())}{_case_option(load_case, True)}"
        )
        self._replace_load_command(load_index, command, load_case)

    def edit_point_load(self, load_index: int) -> None:
        model = self._model_for_dialog()
        if model is None:
            return
        loads = model.get("loads")
        if not isinstance(loads, list):
            raise TypeError("Model loads must be a list")
        if load_index < 0 or load_index >= len(loads):
            QMessageBox.warning(self, "Cannot edit load", "The load no longer exists")
            return
        load = loads[load_index]
        if not isinstance(load, dict) or load.get("type") != "beam_point":
            raise TypeError("The load must be a beam point load")

        beam_ids = _record_ids(model, "beams")
        beam_id = load.get("beam")
        direction = load.get("direction")
        if not isinstance(beam_id, str) or beam_id not in beam_ids:
            raise TypeError("The point load must reference a beam")
        if direction not in ("FX", "FY", "FZ", "MX", "MY", "MZ"):
            raise TypeError("The point load direction must be a force or moment axis")

        beam_records = model.get("beams")
        beam_length = 0.0
        if isinstance(beam_records, list):
            for record in beam_records:
                if isinstance(record, dict) and record.get("id") == beam_id:
                    beam_length = float(record["length"])
                    break

        beam = QComboBox()
        beam.setObjectName("edit_point_load_beam")
        beam.addItems(beam_ids)
        beam.setCurrentText(beam_id)
        load_direction = QComboBox()
        load_direction.setObjectName("edit_point_load_direction")
        load_direction.addItems(("FZ", "FX", "FY", "MX", "MY", "MZ"))
        load_direction.setCurrentText(direction)
        value = _number_field(float(load["value"]))
        value.setObjectName("edit_point_load_value")
        position = _number_field(
            float(load["position"]),
            minimum=0,
            maximum=beam_length,
        )
        position.setObjectName("edit_point_load_position")

        height = _load_height_field(load.get("height", 0.0))

        dialog = QDialog(self)
        dialog.setObjectName("edit_point_load_dialog")
        dialog.setWindowTitle("Edit point load")
        form = QFormLayout(dialog)
        form.addRow("Beam", beam)
        form.addRow("Direction", load_direction)
        form.addRow("Value (N or N·m)", value)
        form.addRow("Position (m)", position)
        form.addRow("Height above shear centre (m)", height)
        load_case = _load_case_box(model, str(load["case"]))
        form.addRow("Load case", load_case)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            dialog,
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        command = (
            f"load point {_script_token(beam.currentText())} "
            f"direction={load_direction.currentText()} "
            f"value={_format_number(value.value())} "
            f"position={_format_number(position.value())}"
        )
        written = self._load_has_explicit_option(load_index, "case", "default")
        command += _case_option(load_case, written)
        if height.value() and load_direction.currentText().startswith("F"):
            command += f" height={_format_number(height.value())}"
        self._replace_load_command(load_index, command, load_case)

    def delete_distributed_load(self, load_index: int) -> None:
        lines = self.script_editor.toPlainText().split("\n")
        matched = 0
        for index, line in enumerate(lines):
            try:
                tokens = shlex.split(line)
            except ValueError:
                continue
            if len(tokens) >= 2 and tokens[0] == "load":
                if matched == load_index:
                    del lines[index]
                    self._replace_script_text("\n".join(lines))
                    self.statusBar().showMessage(
                        f"Load {load_index + 1} deleted.", 3000
                    )
                    return
                matched += 1
        QMessageBox.warning(self, "Could not delete load", "The load no longer exists")

    def _replace_load_command(
        self, load_index: int, replacement: str, load_case: QComboBox
    ) -> None:
        lines = self.script_editor.toPlainText().split("\n")
        matched = 0
        for index, line in enumerate(lines):
            try:
                tokens = shlex.split(line)
            except ValueError:
                continue
            if len(tokens) >= 2 and tokens[0] == "load":
                if matched == load_index:
                    lines[index] = keep_formulas(tokens, replacement)
                    if "active=false" in tokens:
                        lines[index] += " active=false"
                    case = _chosen_case(load_case)
                    candidate, covered = cover_case("\n".join(lines), case)
                    try:
                        compile_commands(candidate)
                    except (TypeError, ValueError) as error:
                        QMessageBox.warning(self, "Could not edit load", str(error))
                        return
                    self._replace_script_text(candidate)
                    self._report_case(case, covered)
                    self.statusBar().showMessage(
                        f"Load {load_index + 1} updated.", 3000
                    )
                    return
                matched += 1
        QMessageBox.warning(self, "Could not edit load", "The load no longer exists")

    def _load_has_explicit_option(
        self, load_index: int, option: str, value: str
    ) -> bool:
        matched = 0
        for line in self.script_editor.toPlainText().splitlines():
            try:
                tokens = shlex.split(line, comments=True)
            except ValueError:
                continue
            if tokens and tokens[0] == "load":
                if matched == load_index:
                    return f"{option}={value}" in tokens
                matched += 1
        return False

    def add_load(self) -> None:
        model = self._model_for_dialog()
        if model is None:
            return
        node_ids = _record_ids(model, "nodes")
        beam_ids = _record_ids(model, "beams")
        if not node_ids:
            QMessageBox.information(self, "Add load", "Create a node first.")
            return

        beams = model.get("beams")
        if not isinstance(beams, list):
            raise TypeError("Model beams must be a list")

        def beam_length(identifier: str) -> float:
            for record in beams:
                if (
                    isinstance(record, dict)
                    and record.get("id") == identifier
                    and isinstance(record.get("length"), (float, int))
                    and not isinstance(record.get("length"), bool)
                ):
                    return float(record["length"])
            raise ValueError(f"Could not determine the length of beam {identifier!r}")

        load_type = QComboBox()
        load_type.setObjectName("load_type")
        load_type.addItem("Nodal load", "node")
        if beam_ids:
            load_type.addItem("Point load", "point")
            load_type.addItem("Distributed load", "distributed")
            load_type.addItem("Self-weight of all beams", "self_weight")
            load_type.addItem("Temperature", "temperature")
            load_type.addItem("Prestress", "prestress")
            load_type.addItem("Jump or kink in a beam", "jump")
        load_type.setCurrentIndex(
            load_type.findData("distributed" if beam_ids else "node")
        )

        target = QComboBox()
        target.setObjectName("load_target")
        direction = QComboBox()
        direction.setObjectName("load_direction")
        projected = _projected_box(False)
        value_start_label = QLabel("Start value (N)")
        value_start = _number_field(10_000)
        value_start.setObjectName("load_value_start")
        value_end_label = QLabel("End value (N/m)")
        value_end = _number_field(10_000)
        value_end.setObjectName("load_value_end")
        position_start_label = QLabel("Position (m)")
        position_start = _number_field(0, minimum=0)
        position_start.setObjectName("load_position_start")
        position_end_label = QLabel("End position (m)")
        position_end = _number_field(
            beam_length(beam_ids[0]) if beam_ids else 0,
            minimum=0,
        )
        position_end.setObjectName("load_position_end")

        height_label = QLabel("Height above shear centre (m)")
        height = _load_height_field(0.0)

        dialog = QDialog(self)
        dialog.setObjectName("add_load_dialog")
        dialog.setWindowTitle("Add load")
        form = QFormLayout(dialog)
        form.addRow("Load type", load_type)
        target_label = QLabel("Beam")
        form.addRow(target_label, target)
        direction_label = QLabel("Direction")
        form.addRow(direction_label, direction)
        form.addRow(projected)
        form.addRow(value_start_label, value_start)
        form.addRow(value_end_label, value_end)
        form.addRow(position_start_label, position_start)
        form.addRow(position_end_label, position_end)
        form.addRow(height_label, height)
        load_case = _load_case_box(model, "default")
        form.addRow("Load case", load_case)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            dialog,
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)

        two_dimensional = self._plane_if_2d(model) is not None
        gradient_axis = "z" if model.get("view_plane") == "xz" else "y"

        def update_target_length() -> None:
            if (
                load_type.currentData() not in ("point", "distributed", "jump")
                or not target.currentText()
            ):
                position_start.setMaximum(1e12)
                position_end.setMaximum(1e12)
                return
            length = beam_length(target.currentText())
            position_start.setMaximum(length)
            position_end.setMaximum(length)
            position_end.setValue(length)

        def update_load_fields() -> None:
            kind = load_type.currentData()
            is_node = kind == "node"
            is_distributed = kind == "distributed"
            is_self_weight = kind == "self_weight"
            is_strain = kind in ("temperature", "prestress")
            direction.setVisible(not is_strain)
            direction_label.setVisible(not is_strain)
            target.setVisible(not is_self_weight)
            target_label.setVisible(not is_self_weight)
            target_label.setText("Node" if is_node else "Beam")
            target.clear()
            target.addItems(node_ids if is_node else beam_ids)
            direction.clear()
            if is_distributed:
                _add_distributed_directions(direction, model, two_dimensional)
            elif kind == "jump":
                bending = {"z": ("Dz", "Ry"), "y": ("Dy", "Rz")}[gradient_axis]
                in_plane = (bending[1], bending[0], "Dx")
                direction.addItems(
                    in_plane
                    if two_dimensional
                    else (
                        *in_plane,
                        *(dof for dof in LOCAL_DOFS if dof not in in_plane),
                    )
                )
                value_start.setValue(0.01)
            else:
                moments = () if is_self_weight else ("MX", "MY", "MZ")
                direction.addItems(("FZ", "FX", "FY", *moments))
            if is_self_weight:
                in_xy = model.get("view_plane") == "xy"
                direction.setCurrentText("FY" if in_xy else "FZ")
                value_start.setValue(-1 if in_xy else 1)
            if is_strain:
                value_start.setValue(30 if kind == "temperature" else 10_000)
                value_end.setValue(0)
            has_second_value = is_distributed or kind == "temperature"
            value_end.setVisible(has_second_value)
            value_end_label.setVisible(has_second_value)
            has_position = not (is_node or is_self_weight or is_strain)
            position_start.setVisible(has_position)
            position_start_label.setVisible(has_position)
            position_end.setVisible(is_distributed)
            position_end_label.setVisible(is_distributed)
            update_target_length()
            if kind in ("point", "jump") and target.currentText():
                position_start.setValue(beam_length(target.currentText()) / 2)
            elif is_distributed:
                position_start.setValue(0)
            update_value_units()

        def update_value_units() -> None:
            moment = direction.currentText().startswith("M")
            kind = load_type.currentData()
            has_height = kind in ("point", "distributed") and not moment
            projected.setVisible(kind == "distributed")
            projected.setEnabled(direction.currentText()[1:2].isupper())
            height.setVisible(has_height)
            height_label.setVisible(has_height)
            if kind == "self_weight":
                value_start_label.setText("Factor on weight (sign = direction)")
                return
            if kind == "prestress":
                value_start_label.setText("Initial tension (N)")
                return
            if kind == "temperature":
                value_start_label.setText("Temperature change (K)")
                value_end_label.setText(f"Gradient along local {gradient_axis} (K/m)")
                return
            if kind == "jump":
                turning = direction.currentText().startswith("R")
                value_start_label.setText("Kink (rad)" if turning else "Jump (m)")
                return
            unit = "N·m" if moment else ("N/m" if kind == "distributed" else "N")
            value_start_label.setText(
                f"{'Start value' if kind == 'distributed' else 'Value'} ({unit})"
            )
            value_end_label.setText(f"End value ({unit})")

        load_type.currentIndexChanged.connect(update_load_fields)
        target.currentTextChanged.connect(update_target_length)
        direction.currentTextChanged.connect(update_value_units)
        update_load_fields()
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        load_kind = load_type.currentData()
        command_target = _script_token(target.currentText())
        if load_kind == "node":
            command = (
                f"load node {command_target} direction={direction.currentText()} "
                f"value={_format_number(value_start.value())}"
            )
        elif load_kind in ("point", "jump"):
            command = (
                f"load {load_kind} {command_target} direction={direction.currentText()} "
                f"value={_format_number(value_start.value())} "
                f"position={_format_number(position_start.value())}"
            )
        elif load_kind == "prestress":
            command = (
                f"load prestress {command_target} "
                f"value={_format_number(value_start.value())}"
            )
        elif load_kind == "temperature":
            command = (
                f"load temperature {command_target} "
                f"uniform={_format_number(value_start.value())}"
            )
            if value_end.value():
                command += (
                    f" gradient_{gradient_axis}={_format_number(value_end.value())}"
                )
        elif load_kind == "self_weight":
            command = (
                f"load self_weight direction={direction.currentText()} "
                f"factor={_format_number(value_start.value())}"
            )
        else:
            command = _distributed_load_command(
                target.currentText(),
                direction.currentData(),
                value_start.value(),
                value_end.value(),
                position_start.value(),
                position_end.value(),
                beam_length(target.currentText()),
                projected=projected.isEnabled() and projected.isChecked(),
            )
        moment = direction.currentText().startswith("M")
        if height.value() and load_kind in ("point", "distributed") and not moment:
            command += f" height={_format_number(height.value())}"
        command += _case_option(load_case, load_kind == "node")
        case = _chosen_case(load_case)
        text = self.script_editor.toPlainText()
        candidate, covered = cover_case(f"{text.rstrip()}\n{command}", case)
        if candidate == f"{text.rstrip()}\n{command}":
            if not self._append_model_command(command, "Could not add load"):
                return
        else:
            try:
                compile_commands(candidate)
            except (TypeError, ValueError) as error:
                QMessageBox.warning(self, "Could not add load", str(error))
                return
            self._replace_script_text(candidate)
        self._report_case(case, covered)

    def _report_case(self, case: str, covered: bool) -> None:
        """Say that a load has no effect, because no combination contains its case."""
        if not covered:
            QMessageBox.information(
                self,
                "Load case without a combination",
                f"No load combination contains the load case {case}, so this load has "
                "no effect yet. Use Analysis > Load combinations.",
            )

    def add_distributed_load(self) -> None:
        """Retain the previous dialog entry point for callers and tests."""
        self.add_load()

    def _initial_script(self) -> str:
        """Return the first lines of a new model, following the preferences."""
        if self._user_config.compression_positive:
            return "convention axial=compression"
        return ""

    def new_script(self) -> None:
        if not self._confirm_discard():
            return
        self.script_editor.setPlainText(self._initial_script())
        self.command_input.clear()
        self.script_editor.document().setModified(False)
        self.current_script = None
        self._new_model = True
        self.statusBar().showMessage(
            "New model. Save it to create .mfs and .json files.", 5000
        )

    def _add_command(self) -> None:
        command = self.command_input.text().strip()
        if not command:
            return

        if self._append_model_command(command, "Invalid command"):
            self.command_input.clear()

    def _nearest_existing_directory(self, path: Path) -> Path | None:
        candidate = path
        while True:
            if candidate.is_dir():
                return candidate
            if candidate.parent == candidate:
                return None
            candidate = candidate.parent

    def _open_start_directory(self) -> Path:
        for recent in self._user_config.recent_files:
            recent_path = Path(recent).expanduser()
            nearest = self._nearest_existing_directory(recent_path.parent)
            if nearest is not None:
                return nearest
        documents = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.DocumentsLocation
        )
        for fallback in (Path(documents) if documents else Path.home(), Path.home()):
            if fallback.is_dir():
                return fallback
        return _PROJECT_ROOT

    def _record_recent_file(self, path: Path) -> None:
        absolute = str(path.expanduser().resolve())
        recent = [absolute]
        recent.extend(
            item for item in self._user_config.recent_files if item != absolute
        )
        self._user_config.recent_files = recent[:10]
        save_user_config(self._config_path, self._user_config)
        self._refresh_recent_menu()

    def _refresh_recent_menu(self) -> None:
        if not hasattr(self, "recent_menu"):
            return
        self.recent_menu.clear()
        existing: list[str] = []
        for recent in self._user_config.recent_files:
            path = Path(recent).expanduser()
            if not path.is_file():
                continue
            existing.append(recent)
            action = self.recent_menu.addAction(path.name)
            action.setToolTip(str(path))
            action.triggered.connect(
                lambda _checked=False, selected=path: self.open_recent_file(selected)
            )
        if not existing:
            empty_action = self.recent_menu.addAction("(no recent files)")
            empty_action.setEnabled(False)
        if existing != self._user_config.recent_files:
            self._user_config.recent_files = existing
            save_user_config(self._config_path, self._user_config)

    def open_recent_file(self, path: Path) -> None:
        if not self._confirm_discard():
            return
        self.open_script_path(path)

    def open_script(self) -> None:
        if not self._confirm_discard():
            return
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Open MyFEM script",
            str(self._open_start_directory()),
            "MyFEM scripts (*.mfs);;MyFEM files (*.mfs *.json);;"
            "IQ 100 files (*.esw);;Abaqus files (*.inp);;Tables (*.csv);;All files (*)",
        )
        if not filename:
            return
        self.open_script_path(Path(filename))

    def open_script_path(self, path: Path) -> bool:
        """Open a .mfs script, or import a JSON model or a file of another program."""
        if path.suffix.lower() == ".esw":
            return self._import_iq100_file(path)
        if path.suffix.lower() == ".inp":
            return self._import_abaqus_file(path)
        if path.suffix.lower() == ".csv":
            return self._import_table_file(path)
        if path.suffix.lower() == ".json":
            script_path = path.with_suffix(".mfs")
            if script_path.is_file():
                return self.open_script_path(script_path)
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                text = model_to_commands(data)
            except (
                OSError,
                UnicodeError,
                json.JSONDecodeError,
                TypeError,
                ValueError,
            ) as error:
                QMessageBox.critical(self, "Could not import model", str(error))
                return False

            self.current_script = script_path
            self.script_editor.setPlainText(text)
            self.script_editor.document().setModified(False)
            self._new_model = False
            self.canvas_2d.zoom_to_model()
            self._record_recent_file(path)
            self.statusBar().showMessage(f"Imported {path}", 3000)
            return True

        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as error:
            QMessageBox.critical(self, "Could not open script", str(error))
            return False

        self.current_script = path
        self.script_editor.setPlainText(text)
        self.script_editor.document().setModified(False)
        self._new_model = False
        self.canvas_2d.zoom_to_model()
        self._record_recent_file(path)
        self.statusBar().showMessage(f"Opened {path}", 3000)
        return True

    def save_script(self) -> bool:
        if self.current_script is None:
            return self.save_script_as()
        return self._save_to(self.current_script)

    def save_script_as(self) -> bool:
        if self.current_script is not None:
            suggested_path = self.current_script
        else:
            filename = (
                datetime.now().astimezone().strftime("MyFEM-Model-%Y-%m-%d_%H_%M.mfs")
            )
            suggested_path = self._open_start_directory() / filename
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Save MyFEM script",
            str(suggested_path),
            "MyFEM scripts (*.mfs);;All files (*)",
        )
        if not filename:
            return False
        path = Path(filename)
        if path.suffix.lower() != ".mfs":
            path = path.with_suffix(".mfs")
        return self._save_to(path)

    def _save_to(self, path: Path) -> bool:
        text = self._resolve_duplicate_model_definitions(
            self.script_editor.toPlainText()
        )
        if text is None:
            return False
        text = self._with_moved_background(text, path)
        try:
            compile_commands(text, source_name=str(path))
            if self._new_model:
                text = self._new_script_source(text)
                compile_commands(text, source_name=str(path))
        except (TypeError, ValueError) as error:
            QMessageBox.critical(self, "Could not save model", str(error))
            return False

        try:
            path.write_text(text + "\n", encoding="utf-8")
        except OSError as error:
            QMessageBox.critical(
                self, "Could not save model", f"Could not save {path}:\n{error}"
            )
            return False

        self.current_script = path
        if self._new_model:
            self._replace_script_text(text)
            self._new_model = False
        elif text != self.script_editor.toPlainText():
            self._replace_script_text(text)
        self.script_editor.document().setModified(False)
        json_path = path.with_suffix(".json")
        try:
            write_model(path, json_path)
        except (OSError, TypeError, ValueError) as error:
            QMessageBox.critical(
                self,
                "Could not save JSON model",
                f"The script was saved to {path}, but {json_path} could not "
                f"be generated:\n{error}",
            )
            return False

        self._record_recent_file(path)
        self.statusBar().showMessage(f"Saved {path} and {json_path}", 3000)
        return True

    def _new_script_source(self, body: str) -> str:
        now = datetime.now().astimezone()
        model_lines: list[str] = []
        body_lines: list[str] = []
        for line in body.splitlines():
            tokens = shlex.split(line, comments=True)
            if tokens and tokens[0] == "model":
                model_lines.append(line)
            else:
                body_lines.append(line)
        if len(model_lines) > 1:
            raise ValueError("A model declaration may only appear once")
        if model_lines:
            model_line = model_lines[0]
        else:
            planar = is_planar(compile_commands(body), "xz")
            model_line = f"model {'2D' if planar else '3D'} xz x=right z=down"
        display_version = FORMAT_VERSION.split("_", maxsplit=1)[0]
        version_line = f"# Created with MyFEM GUI version {display_version}"
        return "\n".join(
            (
                version_line,
                f"# Created: {now.isoformat(timespec='seconds')}",
                model_line,
                *body_lines,
            )
        )

    def calculate(self, *, whole: bool = False) -> bool:
        """Calculate the model; ``whole`` needs all load combinations."""
        if not self.save_script() or self.current_script is None:
            return False

        script_path = self.current_script
        model_path = script_path.with_suffix(".json")
        python_path = script_path.with_suffix(".py")
        output_path = script_path.with_suffix(".out")
        self.statusBar().showMessage("Calculating...")
        last_only = self._user_config.last_combination_only and not whole
        try:
            model_data = json.loads(model_path.read_text(encoding="utf-8"))
            partial = last_combination_note(model_data) if last_only else []
            solver = self._solver_of(model_data)
            if solver == "iq100":
                if not self._run_iq100(model_path, python_path, output_path, last_only):
                    self.statusBar().showMessage("Calculation canceled.", 5000)
                    return False
            else:
                generate_and_run(
                    model_path,
                    python_path,
                    output_path,
                    solver,
                    self._user_config.refinement,
                    last_only,
                )
        except CalculationError as error:
            motions = read_motions(output_path)
            if motions:
                self._set_buckling_results([], motions=motions)
                self._show_buckling_mode((_MOTION, 1))
            self.statusBar().showMessage("Calculation failed.", 5000)
            QMessageBox.critical(self, "Calculation failed", str(error))
            return False
        except (
            OSError,
            TypeError,
            ValueError,
            ExtensionError,
            subprocess.CalledProcessError,
        ) as error:
            QMessageBox.critical(self, "Calculation failed", str(error))
            return False
        try:
            plane = model_data.get("view_plane", "xz")
            results = read_beam_results(output_path, plane)
            buckling = read_buckling_results(output_path)
            influence = read_influence_lines(output_path)
            plastic = read_plastic_results(output_path)
            vibration = read_vibrations(output_path)
        except (OSError, ValueError) as error:
            QMessageBox.critical(
                self,
                "Could not display the results",
                str(error),
            )
            return False
        self._only_last = bool(partial)
        self._set_combination_results(results)
        self._calculated_script_signature = self.script_editor.toPlainText()
        self._output_signature = (
            None if partial else (script_path, self._calculated_script_signature)
        )
        self._set_buckling_results(
            buckling, influence, plastic=plastic, vibration=vibration
        )
        active = active_model(model_data)
        warnings = [
            *section_warnings(active),
            *hinge_warnings(active),
            *envelope_warnings(model_data),
            *stage_warnings(model_data),
            *(text for result in (*buckling, *plastic) for text in result.warnings),
        ]
        if warnings:
            QMessageBox.warning(self, "Check the results", "\n\n".join(warnings))
        self.statusBar().showMessage(
            f"{' '.join([*partial, self._hidden_forces_note()])} "
            f"Calculation complete. Results saved to {output_path}".lstrip(),
            8000,
        )
        return True

    def _run_iq100(
        self, model_path: Path, python_path: Path, output: Path, last_only: bool
    ) -> bool:
        """Let the extension calculate; return False if the user cancels it."""
        extension = next((e for e in self._extensions() if e.id == IQ100), None)
        if extension is None:
            raise ExtensionError(
                "The solver IQ100 needs its extension, which was not found. Choose its "
                "folder in Settings > Extensions, or another solver in Settings > "
                "Preferences."
            )
        # A failed calculation shall not leave old results.
        output.unlink(missing_ok=True)
        # The script for PyNite does not depend on IQ 100 and allows a comparison.
        generate_python_script(model_path, python_path, output, last_only=last_only)
        with tempfile.TemporaryDirectory(
            prefix="myfem-iq100-", ignore_cleanup_errors=True
        ) as folder:
            model = json.loads(model_path.read_text(encoding="utf-8"))
            notes = inactive_notes(model)
            if last_only or notes:
                model = active_model(model)
                if last_only:
                    model = with_last_combination(model)
                model_path = Path(folder, model_path.name)
                model_path.write_text(json.dumps(model), encoding="utf-8")
            finished = run_extension(
                self,
                extension,
                [
                    str(model_path),
                    "--output",
                    str(output),
                    "--iq100",
                    self._program(extension),
                ],
                "IQ 100 calculates without showing its window...",
            )
            if finished and notes and output.is_file():
                with output.open("a", encoding="utf-8", newline="\n") as log:
                    log.writelines(f"WARNING: {note}\n" for note in notes)
            return finished

    def determine_reinforcement(self, extension: Extension) -> bool:
        """Let another program design the concrete beams at a few places."""
        title = f"Could not determine the reinforcement with {extension.name}"
        script = (self.current_script, self.script_editor.toPlainText())
        if self._output_signature != script and not self.calculate(whole=True):
            return False
        output_path = self.current_script.with_suffix(".out")
        try:
            model = compile_commands(self.script_editor.toPlainText())
            grades = [
                concrete_grade(item["id"])
                for item in model["materials"]
                if is_concrete(item)
            ]
            if not grades:
                raise ValueError("The model has no beams of concrete.")
            answer = self._ask_concrete_design(
                f"{extension.name}: determine reinforcement",
                "Designed are both ends of each beam, the largest moment, and the "
                "places that the export would use.",
                None in grades,
                default_load_factor(model),
                extension,
                _crack_choices(model) if extension.cracks else None,
                str(model.get("design", {}).get("annex", "EN")),
            )
            if answer is None:
                return False
            design, cracks, annex = answer
            settings = dict(model.get("design", {}))
            if annex != settings.get("annex", "EN"):
                model["design"] = settings = {**settings, "annex": annex}
                self._replace_script_text(
                    with_design_options(self.script_editor.toPlainText(), settings)
                )
                self._output_signature = (
                    self.current_script,
                    self.script_editor.toPlainText(),
                )
            with tempfile.TemporaryDirectory(
                prefix="myfem-design-", ignore_cleanup_errors=True
            ) as folder:
                files = [Path(folder, name) for name in ("m.json", "d.json", "r.json")]
                files[0].write_text(json.dumps(active_model(model)), encoding="utf-8")
                files[1].write_text(
                    json.dumps(dataclasses.asdict(design)), encoding="utf-8"
                )
                more = []
                if cracks is not None:
                    more = ["--cracks", str(Path(folder, "c.json"))]
                    Path(more[1]).write_text(
                        json.dumps(dataclasses.asdict(cracks)), encoding="utf-8"
                    )
                program = self._program(extension)
                finished = run_extension(
                    self,
                    extension,
                    [
                        str(files[0]),
                        *("--results", str(output_path)),
                        *(["--program", program] if program else []),
                        *("--design", str(files[1])),
                        *("--output", str(files[2])),
                        *more,
                    ],
                    f"{extension.name} determines the reinforcement...",
                )
                if not finished:
                    return False
                found = read_design(files[2])
        except (OSError, TypeError, ValueError, ExtensionError) as error:
            QMessageBox.critical(self, title, str(error))
            return False
        if not found.required:
            QMessageBox.critical(self, title, "\n".join(found.skipped))
            return False
        lengths = {str(beam["id"]): float(beam["length"]) for beam in model["beams"]}
        dialog = ReinforcementDialog(self, found, lengths)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.show()
        return True

    def show_checks(self) -> bool:
        """Compare stresses and deflections with their limits."""
        script = (self.current_script, self.script_editor.toPlainText())
        if self._output_signature != script and not self.calculate(whole=True):
            return False
        text = self.script_editor.toPlainText()
        try:
            model = compile_commands(text)
            results = read_beam_results(
                self.current_script.with_suffix(".out"),
                str(model.get("view_plane", "xz")),
            )
        except (OSError, TypeError, ValueError) as error:
            QMessageBox.critical(self, "Could not check the results", str(error))
            return False

        def calculate(design: dict[str, object]) -> tuple[list[Check], str]:
            changed = active_model({**model, "design": design})
            service = service_combinations(changed)
            checks = stress_checks(changed, results)
            checks += deflection_checks(changed, results, service)
            return checks, _checks_note(changed, service)

        names = [str(item["id"]) for item in model["load_combinations"]]
        design = model.get("design", {})
        dialog = ChecksDialog(self, design, names, calculate)
        dialog.exec()
        if dialog.design() != design:
            self._replace_script_text(with_design_options(text, dialog.design()))
        return True

    def show_design_checks(self, extension: Extension) -> bool:
        """Let an extension check the beams of its material, and show the results."""
        title = f"Could not check with {extension.name}"
        script = (self.current_script, self.script_editor.toPlainText())
        if self._output_signature != script and not self.calculate(whole=True):
            return False
        text = self.script_editor.toPlainText()
        output_path = self.current_script.with_suffix(".out")
        known: dict[str, tuple[list[Check], str]] = {}

        def calculate(design: dict[str, object]) -> tuple[list[Check], str]:
            key = json.dumps(design, sort_keys=True)
            if key not in known:
                with tempfile.TemporaryDirectory(
                    prefix="myfem-checks-", ignore_cleanup_errors=True
                ) as folder:
                    source, found = Path(folder, "m.json"), Path(folder, "c.json")
                    changed = active_model({**model, "design": design})
                    source.write_text(json.dumps(changed), encoding="utf-8")
                    arguments = [str(source), "--results", str(output_path)]
                    arguments += ["--output", str(found)]
                    if not run_extension(
                        self, extension, arguments, f"{extension.name} checks..."
                    ):
                        return [], "Canceled: no checks for these settings."
                    checks, notes = read_checks(found)
                known[key] = checks, " ".join(notes)
            return known[key]

        def update(design: dict[str, object]) -> tuple[list[Check], str]:
            try:
                return calculate(design)
            except (OSError, ValueError, ExtensionError) as error:
                QMessageBox.critical(self, title, str(error))
                return [], f"No checks: {error}"

        try:
            model = compile_commands(text)
            design = model.get("design", {})
            calculate(design)
        except (OSError, TypeError, ValueError, ExtensionError) as error:
            QMessageBox.critical(self, title, str(error))
            return False
        if not known:
            return False
        cases = list(
            dict.fromkeys(str(load.get("case", "")) for load in model["loads"])
        )
        dialog = ChecksDialog(
            self,
            design,
            None,
            update,
            cases if extension.material == "timber" else None,
            extension.annex,
            f"Design checks: {extension.name}",
        )
        dialog.exec()
        if dialog.design() != design:
            self._replace_script_text(with_design_options(text, dialog.design()))
        return True

    def export_teddy_dat(self) -> bool:
        """Export the current script's model as a SOFiSTiK TEDDY .dat file."""
        try:
            model = self._active_model()
        except (TypeError, ValueError) as error:
            QMessageBox.critical(self, "Could not export TEDDY model", str(error))
            return False

        suggested_path = (
            self.current_script.with_suffix(".dat")
            if self.current_script is not None
            else Path("MyFEM-Model.dat")
        )
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Export SOFiSTiK TEDDY model",
            str(suggested_path),
            "SOFiSTiK TEDDY files (*.dat);;All files (*)",
        )
        if not filename:
            return False
        destination = Path(filename)
        if destination.suffix.lower() != ".dat":
            destination = destination.with_suffix(".dat")
        try:
            write_dat(model, destination)
        except (OSError, TypeError, ValueError) as error:
            QMessageBox.critical(self, "Could not export TEDDY model", str(error))
            return False

        QMessageBox.warning(
            self,
            "SOFiSTiK export",
            "\n\n".join(
                [
                    (
                        f"Saved {destination}. Check units, local axes, supports, and loads "
                        "in TEDDY. SOFiSTiK results must be verified independently by a "
                        "qualified person."
                    ),
                    *self._left_out,
                ]
            ),
        )
        return True

    def export_condim(self) -> bool:
        """Export the extreme forces of all concrete sections for ConDim."""
        title = "Could not export to ConDim"
        if self._lacks_results() and not self.calculate(whole=True):
            return False
        try:
            model = self._active_model()
            results = {
                name: result
                for name, result in self._results.items()
                if result.lower is None  # Limits do not act at the same time.
            }
            export = prepare_export(model, results)
        except (TypeError, ValueError) as error:
            QMessageBox.critical(self, title, str(error))
            return False
        if not export.members:
            reasons = "\n".join(export.skipped)
            QMessageBox.critical(
                self, title, f"No beam can be exported to ConDim.\n\n{reasons}"
            )
            return False
        answer = self._ask_concrete_design(
            "Export to ConDim",
            f"{len(export.members)} cross sections in ConDim, "
            f"{len(export.skipped)} groups of beams not exported.\n"
            "Biaxial bending is not covered: ConDim designs each axis alone.",
            not all(member.concrete for member in export.members),
            default_load_factor(model),
        )
        if answer is None:
            return False
        design, *_ = answer
        suggested_path = (
            self.current_script.with_name(f"{self.current_script.stem}_ConDim.txt")
            if self.current_script is not None
            else Path("MyFEM_ConDim.txt")
        )
        filename, _ = QFileDialog.getSaveFileName(
            self, "Export to ConDim", str(suggested_path), "ConDim import (*.txt)"
        )
        if not filename:
            return False
        destination = Path(filename)
        if destination.suffix.lower() != ".txt":
            destination = destination.with_name(f"{destination.name}.txt")
        try:
            text = condim_text(export, design)
            destination.write_text(text, encoding="ascii", newline="")
        except (OSError, ValueError) as error:
            QMessageBox.critical(self, title, str(error))
            return False
        notes = [
            (
                f"Saved {destination}. Open it in ConDim with Datei > Importieren von "
                "Statik-Ergebnissen."
            ),
            *export.notes,
            *self._left_out,
        ]
        if export.skipped:
            notes.append("Not exported:\n" + "\n".join(export.skipped))
        notes.append(
            "Buckling lengths are 0; enter them in ConDim. "
            "The design must be verified by a qualified person."
        )
        QMessageBox.warning(self, "ConDim export", "\n\n".join(notes))
        return True

    def export_inca2(self) -> bool:
        """Export each cross section with its extreme forces as an INCA2 file."""
        title = "Could not export to INCA2"
        if self._lacks_results() and not self.calculate(whole=True):
            return False
        try:
            model = self._active_model()
            results = {
                name: result
                for name, result in self._results.items()
                if result.lower is None  # Limits do not act at the same time.
            }
            items, skipped = prepare_sections(model, results)
        except (TypeError, ValueError) as error:
            QMessageBox.critical(self, title, str(error))
            return False
        if not items:
            reasons = "\n".join(skipped)
            QMessageBox.critical(
                self, title, f"No cross section can be exported.\n\n{reasons}"
            )
            return False
        design = self._ask_inca2_design(items, len(skipped), default_load_factor(model))
        if design is None:
            return False
        script = self.current_script
        folder = QFileDialog.getExistingDirectory(
            self,
            "Folder for the INCA2 files",
            str(script.parent if script is not None else Path.home()),
        )
        if not folder:
            return False
        names = file_names(script.stem if script is not None else "MyFEM", items)
        existing = [name for name in names if (Path(folder) / name).exists()]
        if existing and (
            QMessageBox.question(
                self, "Replace files?", "Replace these files?\n\n" + "\n".join(existing)
            )
            != QMessageBox.StandardButton.Yes
        ):
            return False
        try:
            files = [inca2_file(item, design) for item in items]
            for name, data in zip(names, files, strict=True):
                (Path(folder) / name).write_bytes(data)
        except (OSError, ValueError) as error:
            QMessageBox.critical(self, title, str(error))
            return False
        notes = [*self._left_out, f"Saved in {folder}:"]
        for name, item in zip(names, items, strict=True):
            cases = (f"LF {i}: {case.name}" for i, case in enumerate(item.cases, 1))
            notes.append(f"{name}\n" + "\n".join(cases))
        if any(item.concrete != "" and "bars" not in item.shape for item in items):
            notes.append(
                "Add the reinforcement in INCA2. MyFEM only exports the bars of circles."
            )
        if skipped:
            notes.append("Not exported:\n" + "\n".join(skipped))
        notes.append(
            "INCA2 does not check shear and torsion here. The design must be verified "
            "by a qualified person."
        )
        QMessageBox.warning(self, "INCA2 export", "\n\n".join(notes))
        return True

    def import_iq100(self) -> bool:
        """Import an IQ 100 file as a new model that is not saved yet."""
        if not self._confirm_discard():
            return False
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Import from IQ 100",
            str(self._open_start_directory()),
            "IQ 100 files (*.esw);;All files (*)",
        )
        return bool(filename) and self._import_iq100_file(Path(filename))

    def _import_iq100_file(self, path: Path) -> bool:
        try:
            text, notes = iq100_commands(
                path.read_bytes(), path.name, self._user_config.second_order_loads
            )
        except (OSError, TypeError, ValueError) as error:
            QMessageBox.critical(self, "Could not import from IQ 100", str(error))
            return False
        self._show_imported(text, notes, "IQ 100")
        return True

    def import_stiff(self) -> bool:
        """Import a file of STIFF as a new model that is not saved yet."""
        if not self._confirm_discard():
            return False
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Import from STIFF",
            str(self._open_start_directory()),
            "STIFF files (*.xlsx *.xlsm);;All files (*)",
        )
        if not filename:
            return False
        path = Path(filename)
        try:
            text, notes = stiff_commands(path.read_bytes(), path.name)
        except (OSError, TypeError, ValueError) as error:
            QMessageBox.critical(self, "Could not import from STIFF", str(error))
            return False
        self._show_imported(text, notes, "STIFF")
        return True

    def import_abaqus(self) -> bool:
        """Import an input file of Abaqus as a new model that is not saved yet."""
        if not self._confirm_discard():
            return False
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Import from Abaqus (SI units)",
            str(self._open_start_directory()),
            "Abaqus files (*.inp);;All files (*)",
        )
        return bool(filename) and self._import_abaqus_file(Path(filename))

    def _import_abaqus_file(self, path: Path) -> bool:
        try:
            # Comments of older files can have another encoding.
            data = path.read_text(encoding="utf-8", errors="replace")
            text, notes = abaqus_commands(data, path.name, path.parent)
        except (OSError, TypeError, ValueError) as error:
            QMessageBox.critical(self, "Could not import from Abaqus", str(error))
            return False
        self._show_imported(text, notes, "Abaqus")
        return True

    def import_table(self) -> bool:
        """Import a table of nodes and beams as a new model that is not saved yet."""
        if not self._confirm_discard():
            return False
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Import nodes and beams (m)",
            str(self._open_start_directory()),
            "Tables (*.csv *.txt);;All files (*)",
        )
        return bool(filename) and self._import_table_file(Path(filename))

    def _import_table_file(self, path: Path) -> bool:
        try:
            text, notes = table_commands(path.read_bytes(), path.name)
        except (OSError, TypeError, ValueError) as error:
            QMessageBox.critical(self, "Could not import the table", str(error))
            return False
        self._show_imported(text, notes)
        return True

    def _show_imported(
        self, text: str, notes: list[str], program: str | None = None
    ) -> None:
        """Show an imported model that is not saved yet, and what differs."""
        self.current_script = None
        self._new_model = True
        self.script_editor.setPlainText(text)
        self.script_editor.document().setModified(True)
        self.canvas_2d.zoom_to_model()
        if program is None:
            QMessageBox.information(self, "Table import", "\n\n".join(notes))
            return
        notes = [
            *notes,
            f"Compare the results with {program} before you use the model.",
        ]
        QMessageBox.warning(self, f"{program} import", "\n\n".join(notes))

    def export_iq100(self) -> bool:
        """Export the frame as one IQ 100 file for each load combination."""
        title = "Could not export to IQ 100"
        try:
            model = self._active_model()
            second_order = analysis_order(model) == 2
        except (TypeError, ValueError) as error:
            QMessageBox.critical(self, title, str(error))
            return False
        # Second-order theory of IQ 100 starts from the axial forces of MyFEM.
        if second_order and self._lacks_results() and not self.calculate(whole=True):
            return False
        combinations = model["load_combinations"]
        if not combinations:
            QMessageBox.critical(self, title, "The model has no load combination.")
            return False
        try:
            files = [
                iq100_file(
                    model, item, self._results[item["id"]] if second_order else None
                )
                for item in combinations
            ]
        except (KeyError, TypeError, ValueError) as error:
            QMessageBox.critical(self, title, str(error))
            return False
        notes = []
        if second_order:
            notes.append(
                "The axial forces for second-order theory come from MyFEM. They do not "
                "change with the loads in IQ 100."
            )
        return self._save_combinations("IQ 100", ".esw", combinations, files, notes)

    def export_stiff(self) -> bool:
        """Export the frame as one STIFF file for each load combination."""
        title = "Could not export to STIFF"
        try:
            model = self._active_model()
            combinations = model["load_combinations"]
            if not combinations:
                raise ValueError("The model has no load combination.")
            files = [stiff_file(model, item) for item in combinations]
        except (KeyError, TypeError, ValueError) as error:
            QMessageBox.critical(self, title, str(error))
            return False
        return self._save_combinations(
            "STIFF",
            ".xlsx",
            combinations,
            files,
            [
                (
                    "Open STIFF, import a file there, and set the load factor to 1 before you "
                    "calculate. Opening the file directly in Excel shows only its tables."
                )
            ],
        )

    def _save_combinations(
        self,
        program: str,
        suffix: str,
        combinations: list[dict],
        files: list[bytes],
        notes: list[str],
    ) -> bool:
        """Ask for a folder and save one file for each load combination."""
        script = self.current_script
        folder = QFileDialog.getExistingDirectory(
            self,
            f"Folder for the {program} files",
            str(script.parent if script is not None else Path.home()),
        )
        if not folder:
            return False
        names = combination_file_names(
            script.stem if script is not None else "MyFEM", combinations, suffix
        )
        existing = [name for name in names if (Path(folder) / name).exists()]
        if existing and (
            QMessageBox.question(
                self, "Replace files?", "Replace these files?\n\n" + "\n".join(existing)
            )
            != QMessageBox.StandardButton.Yes
        ):
            return False
        try:
            for name, data in zip(names, files, strict=True):
                (Path(folder) / name).write_bytes(data)
        except OSError as error:
            QMessageBox.critical(self, f"Could not export to {program}", str(error))
            return False
        notes = [
            f"Saved in {folder}:\n" + "\n".join(names),
            *notes,
            *self._left_out,
            (
                "The loads contain the factors of the combination. Results must be verified "
                "by a qualified person."
            ),
        ]
        QMessageBox.warning(self, f"{program} export", "\n\n".join(notes))
        return True

    def export_nonlinear(self) -> bool:
        """Write a model for second-order theory with the relevant combinations."""
        title = "Could not export the relevant combinations"
        text = self.script_editor.toPlainText()
        if self._lacks_results():
            if not self.calculate(whole=True):
                return False
            text = self.script_editor.toPlainText()
        try:
            script, notes = relevant_script(text, self._results)
        except (KeyError, TypeError, ValueError) as error:
            QMessageBox.critical(self, title, str(error))
            return False
        source = self.current_script
        suggested = (
            source.with_name(f"{source.stem}_nonlinear.mfs")
            if source is not None
            else Path.home() / "MyFEM_nonlinear.mfs"
        )
        selected, _ = QFileDialog.getSaveFileName(
            self, "Export relevant combinations", str(suggested), "MyFEM script (*.mfs)"
        )
        if not selected:
            return False
        path = Path(selected)
        if source is not None and path.resolve() == source.resolve():
            QMessageBox.critical(
                self, title, "Choose another file, so that the open model is kept."
            )
            return False
        try:
            path.write_text(script, encoding="utf-8", newline="\n")
        except OSError as error:
            QMessageBox.critical(self, title, str(error))
            return False
        notes.append(f"Saved as {path}. Open it and choose Calculate.")
        QMessageBox.information(self, "Relevant combinations", "\n\n".join(notes))
        return True

    def export_abaqus(self) -> bool:
        """Export the model as one Abaqus file with a step for each combination."""
        title = "Could not export to Abaqus"
        try:
            model = self._active_model()
            data, notes = abaqus_text(model, self._plane_if_2d(model) is not None)
        except (KeyError, TypeError, ValueError) as error:
            QMessageBox.critical(self, title, str(error))
            return False
        script = self.current_script
        suggested = (
            script.with_name(f"{script.stem}_Abaqus.inp")
            if script is not None
            else Path.home() / "MyFEM_Abaqus.inp"
        )
        selected, _ = QFileDialog.getSaveFileName(
            self, "Export to Abaqus", str(suggested), "Abaqus input file (*.inp)"
        )
        if not selected:
            return False
        path = Path(selected)
        try:
            path.write_text(data, encoding="ascii", newline="\n")
        except OSError as error:
            QMessageBox.critical(self, title, str(error))
            return False
        notes = [
            (
                f"Saved as {path}\n\nThe units are N, m, kg, and s. Each load combination "
                "is a step, whose loads contain the factors."
            ),
            *notes,
            *self._left_out,
            "Results must be verified by a qualified person.",
        ]
        QMessageBox.information(self, "Abaqus export", "\n\n".join(notes))
        return True

    def export_ruckzuck(self) -> bool:
        """Export the nodes and beams as a structure for RuckZuck."""
        title = "Could not export to RuckZuck"
        try:
            data = ruckzuck_text(self._active_model())
        except (TypeError, ValueError) as error:
            QMessageBox.critical(self, title, str(error))
            return False
        script = self.current_script
        suggested = (
            script.with_name(f"{script.stem}_RuckZuck.csv")
            if script is not None
            else Path.home() / "MyFEM_RuckZuck.csv"
        )
        selected, _ = QFileDialog.getSaveFileName(
            self, "Export to RuckZuck", str(suggested), "RuckZuck structure (*.csv)"
        )
        if not selected:
            return False
        path = Path(selected)
        try:
            path.write_text(data, encoding="ascii", newline="")
        except OSError as error:
            QMessageBox.critical(self, title, str(error))
            return False
        QMessageBox.information(
            self,
            "RuckZuck export",
            f"Saved as {path}\n\nIn RuckZuck, open or create a system and choose "
            "Datei > Importieren > Struktur aus Textdatei. Then click where the first "
            "node shall be, and right-click to finish.\n\nThe file contains only nodes "
            "and beams. Add sections, materials, supports, hinges, and loads in "
            "RuckZuck." + "".join(f"\n\n{note}" for note in self._left_out),
        )
        return True

    def _ask_inca2_design(
        self, items: list[Inca2Section], skipped: int, load_factor: float
    ) -> ConcreteDesign | None:
        """Ask for the design input that INCA2 needs in addition to the model."""
        dialog = QDialog(self)
        dialog.setWindowTitle("Export to INCA2")
        form = QFormLayout(dialog)
        form.addRow(
            QLabel(
                f"{len(items)} INCA2 files, {skipped} groups of beams not exported.\n"
                "Design values of EN 1992-1-1 with 1.5 for concrete and 1.15 for "
                "reinforcement."
            )
        )
        defaults = ConcreteDesign()
        concrete, steel = QComboBox(dialog), QComboBox(dialog)
        concrete.addItems(CONCRETES)
        concrete.setCurrentText(defaults.concrete)
        concrete.setEnabled(any(item.concrete is None for item in items))
        concrete.setToolTip(
            "Used for materials without a grade such as C30/37 in the name"
        )
        steel.addItems(STEELS)
        steel.setCurrentText(defaults.steel)
        alpha_cc = _number_field(defaults.alpha_cc, 0.01, 1, 2)
        alpha_cc.setObjectName("alpha_cc")
        alpha_cc.setToolTip(_ALPHA_CC)
        factor = _number_field(load_factor, 0.01, 100, 2)
        factor.setObjectName("load_factor")
        factor.setToolTip(
            "MyFEM multiplies the forces by it. The proposal is 1.4 if no load "
            "combination has a factor above 1, and otherwise 1."
        )
        form.addRow("Concrete without a grade:", concrete)
        form.addRow("Reinforcement:", steel)
        form.addRow("alpha_cc:", alpha_cc)
        form.addRow("Load safety factor:", factor)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return None
        return ConcreteDesign(
            concrete=concrete.currentText(),
            steel=steel.currentText(),
            load_factor=factor.value(),
            alpha_cc=alpha_cc.value(),
        )

    def _ask_concrete_design(
        self,
        title: str,
        text: str,
        ask_grade: bool,
        load_factor: float,
        extension: Extension | None = None,
        crack_choices: list[tuple[str, tuple[str, ...]]] | None = None,
        annex: str = "EN",
    ) -> tuple[ConcreteDesign, CrackInput | None, str] | None:
        """Ask for the input that a design needs in addition to the model.

        Crack widths are only offered with ``crack_choices``.
        """
        dialog = QDialog(self)
        dialog.setWindowTitle(title)
        form = QFormLayout(dialog)
        form.addRow(QLabel(text))
        defaults = ConcreteDesign()
        concrete, steel = QComboBox(dialog), QComboBox(dialog)
        concrete.addItems(CONCRETES)
        concrete.setCurrentText(defaults.concrete)
        steel.addItems(STEELS)
        steel.setCurrentText(defaults.steel)
        top = _number_field(defaults.distance_top, 0.001, 10, 3)
        bottom = _number_field(defaults.distance_bottom, 0.001, 10, 3)
        for field in (top, bottom):
            field.setToolTip("From the concrete edge to the centre of the bars")
        factor = _number_field(load_factor, 0.01, 100, 2)
        factor.setObjectName("load_factor")
        factor.setToolTip(
            "The forces are multiplied by it. MyFEM proposes 1.4 if no load "
            "combination has a factor above 1, and otherwise 1."
        )
        concrete.setEnabled(ask_grade)
        alpha_cc = _number_field(defaults.alpha_cc, 0.01, 1, 2)
        alpha_cc.setObjectName("alpha_cc")
        alpha_cc.setToolTip(_ALPHA_CC)
        concrete.setToolTip(
            "Used for materials without a grade such as C30/37 in the name"
        )
        form.addRow("Concrete without a grade:", concrete)
        form.addRow("Reinforcement:", steel)
        form.addRow("Edge distance, top [m]:", top)
        form.addRow("Edge distance, bottom [m]:", bottom)
        annexes = QComboBox(dialog)
        annexes.setObjectName("annex")
        for key, name in ANNEXES.items():
            annexes.addItem(name if key != "EN" else "None, recommended values", key)
        annexes.setCurrentIndex(annexes.findData(annex))
        if extension is not None and extension.annex:
            form.addRow("National Annex:", annexes)

            def set_alpha() -> None:
                alpha_cc.setValue(0.85 if annexes.currentData() == "DE" else 1.0)

            annexes.currentIndexChanged.connect(set_alpha)
            set_alpha()
        else:
            annexes.hide()
        if extension is not None and extension.id != "condim":
            form.addRow("alpha_cc:", alpha_cc)
        else:
            alpha_cc.setParent(dialog)
            alpha_cc.hide()
        form.addRow("Load safety factor:", factor)
        cracks = None if crack_choices is None else CrackBox(crack_choices)
        if cracks is not None:
            if crack_choices and not crack_choices[0][0].endswith(_FACTORED):
                cracks.combination.setCurrentIndex(1)
            form.addRow(cracks)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return None
        design = ConcreteDesign(
            concrete.currentText(),
            steel.currentText(),
            top.value(),
            bottom.value(),
            factor.value(),
            alpha_cc.value(),
        )
        return (
            design,
            None if cracks is None else cracks.crack_input(),
            annexes.currentData(),
        )

    def _note_unsaved_script(self) -> None:
        """Keep a copy of unsaved changes, and none of a saved script."""
        if not self.script_editor.document().isModified():
            self._recovery_timer.stop()
            self._recovery.remove()
        elif not self._recovery_timer.isActive():
            self._recovery_timer.start()

    def _write_recovery(self) -> bool:
        if not self.script_editor.document().isModified():
            return False
        try:
            self._recovery.write(
                self.script_editor.toPlainText(), self.current_script, self._new_model
            )
        except OSError as error:
            self.statusBar().showMessage(
                f"No copy for a crash could be written: {error}", 5000
            )
            return False
        return True

    def offer_recovery(self) -> bool:
        """Offer the scripts that a crash left unsaved; return whether one was restored.

        The others are offered at the next start.
        """
        for file in self._recovery.left_behind():
            unsaved = read_copy(file)
            if unsaved is None:
                continue
            answer = self._ask_recovery(unsaved)
            if answer == QMessageBox.StandardButton.Discard:
                delete_copy(file)
            elif answer == QMessageBox.StandardButton.Yes:
                self.current_script = unsaved.script
                self.script_editor.setPlainText(unsaved.text)
                self._new_model = unsaved.new_model
                self.script_editor.document().setModified(True)
                if self._write_recovery():
                    delete_copy(file)
                self.statusBar().showMessage("Restored. Save the script to keep it.")
                return True
        return False

    def _ask_recovery(self, unsaved: UnsavedScript) -> QMessageBox.StandardButton:
        name = unsaved.script or "a new model"
        time = datetime.fromtimestamp(unsaved.time).strftime("%Y-%m-%d %H:%M")
        box = QMessageBox(self)
        box.setObjectName("recovery_dialog")
        box.setIcon(QMessageBox.Icon.Question)
        box.setWindowTitle("Restore unsaved changes?")
        box.setText(
            f"MyFEM ended before the changes to {name} were saved.\nLast change: {time}"
        )
        box.setInformativeText("The file itself only changes when you save.")
        buttons = QMessageBox.StandardButton
        for button, text in (
            (buttons.Yes, "Restore"),
            (buttons.Discard, "Delete changes"),
            (buttons.Cancel, "Ask later"),
        ):
            box.addButton(button).setText(text)
        box.setDefaultButton(buttons.Yes)
        return QMessageBox.StandardButton(box.exec())

    def _confirm_discard(self) -> bool:
        if not self.script_editor.document().isModified():
            return True
        answer = QMessageBox.question(
            self,
            "Unsaved script",
            "Save changes to the current script?",
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Save,
        )
        if answer == QMessageBox.StandardButton.Save:
            return self.save_script()
        return answer == QMessageBox.StandardButton.Discard

    def closeEvent(self, event: QCloseEvent) -> None:
        self._live_calculation_timer.stop()
        if (
            self._live_process is not None
            and self._live_process.state() != QProcess.ProcessState.NotRunning
        ):
            self._live_process.kill()
            self._live_process.waitForFinished(1000)
        if self._live_temp_directory is not None:
            self._live_temp_directory.cleanup()
        if self._confirm_discard():
            self._recovery_timer.stop()
            self._recovery.remove()
            event.accept()
        else:
            event.ignore()
