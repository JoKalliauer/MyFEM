# AI created the file
# Author: Copilot
# Copyright, License: GPLv3
# Created: 2026-11-28

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-11-28 06:32 CET: Copilot: Added TOML user configuration and recent files
# 2026-12-22 01:29 CET: Claude Opus 5.6: Adds result and sign preferences; draws shear forces along
#   the forces (TU Wien) by default; removes the default directory
# 2026-12-22 09:52 CET: Claude Opus 5.6: Stores the angle unit and the hidden parts of the view
# 2026-12-25 07:50 CET: Claude Opus 5.6: Stores the grid, the script font, and the limit of variable
#   loads for second-order theory
# 2026-12-25 18:19 CET: Claude Opus 5.6: Stores the solver and the programs of extensions
# 2026-12-26 20:37 CET: Claude Opus 5.6: Adds a setting for the number of elements
# 2026-12-27 16:15 CET: Claude Opus 5.6: Adds a setting to calculate only the last load combination

"""Load and save MyFEM user configuration."""

import json
import math
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from myfem.fonts import SCRIPT_FONTS
from myfem.pynite_export import REFINEMENTS
from myfem.relevant import DEFAULT_VARIABLE_LOADS, MAX_VARIABLE_LOADS


@dataclass
class UserConfig:
    """Preferences which are not part of a model file."""

    recent_files: list[str] = field(default_factory=list)
    # Toolbar buttons: "2D" shows N, V, M; "3D" shows N, Vy, Vz, T, My, Mz.
    result_dimension: Literal["2D", "3D"] = "2D"
    # Unit that angle fields start with: "rad", "deg", "gon", or "tau" (full turn).
    angle_unit: Literal["rad", "deg", "gon", "tau"] = "rad"
    # Written into new models, so that a file gives the same results everywhere.
    compression_positive: bool = False
    # "axes": positive shear along the positive local axis (TU Graz).
    # "forces": follows the forces from the beam start to its end (TU Wien).
    shear_drawing: Literal["axes", "forces"] = "forces"
    # Parts of the window that are switched off in the View menu.
    hidden_parts: list[str] = field(default_factory=list)
    # Distance of the grid lines in m; 0 fits it to the zoom.
    grid_step: float = 0.0
    # Font of the script window; empty and 0 keep the font of the program.
    script_font: str = ""
    script_font_size: int = 0
    # Largest number of loads that can act or be absent for second-order theory; each
    # one doubles the number of load combinations.
    second_order_loads: int = DEFAULT_VARIABLE_LOADS
    # Solver of models without ``analysis solver=``; "iq100" needs an extension.
    solver: Literal["pynite", "analytic", "iq100"] = "pynite"
    # Factor for the number of elements per beam in PyNite: 1, 2, or 4.
    refinement: int = 1
    # Calculate only the last load combination of the script, which is faster.
    last_combination_only: bool = False
    # Folder with the extensions; empty looks next to the folder of MyFEM.
    extensions_folder: str = ""
    # Programs that the extensions use, by the id of the extension.
    programs: dict[str, str] = field(default_factory=dict)


def load_user_config(path: Path) -> UserConfig:
    """Load a TOML configuration, returning defaults for a missing file."""
    if not path.is_file():
        return UserConfig()

    try:
        with path.open("rb") as config_file:
            data = tomllib.load(config_file)
    except OSError, tomllib.TOMLDecodeError:
        return UserConfig()

    recent = data.get("recent_files", {}).get("paths", [])
    if not isinstance(recent, list):
        recent = []
    recent_paths = [item for item in recent if isinstance(item, str)]
    results = data.get("results", {})
    hidden = data.get("view", {}).get("hidden", [])
    if not isinstance(hidden, list):
        hidden = []
    grid_step = data.get("view", {}).get("grid_step")
    if (
        isinstance(grid_step, bool)
        or not isinstance(grid_step, (int, float))
        or not (math.isfinite(grid_step) and 0.001 <= grid_step <= 1000)
    ):
        grid_step = 0.0
    font = data.get("view", {}).get("script_font")
    size = data.get("view", {}).get("script_font_size")
    if isinstance(size, bool) or not isinstance(size, int) or not 6 <= size <= 48:
        size = 0
    variable = data.get("analysis", {}).get("second_order_loads")
    if (
        isinstance(variable, bool)
        or not isinstance(variable, int)
        or not 1 <= variable <= MAX_VARIABLE_LOADS
    ):
        variable = DEFAULT_VARIABLE_LOADS
    solver = data.get("analysis", {}).get("solver")
    refinement = data.get("analysis", {}).get("refinement")
    if isinstance(refinement, bool) or refinement not in REFINEMENTS:
        refinement = 1
    folder = data.get("extensions", {}).get("folder")
    programs = data.get("extensions", {}).get("programs", {})
    if not isinstance(programs, dict):
        programs = {}
    angle_unit = data.get("input", {}).get("angle_unit")
    return UserConfig(
        angle_unit=angle_unit if angle_unit in ("deg", "gon", "tau") else "rad",
        result_dimension="3D" if results.get("dimension") == "3D" else "2D",
        compression_positive=results.get("compression_positive") is True,
        shear_drawing="axes" if results.get("shear_drawing") == "axes" else "forces",
        grid_step=float(grid_step),
        script_font=font if font in SCRIPT_FONTS else "",
        script_font_size=size,
        second_order_loads=variable,
        solver=solver if solver in ("analytic", "iq100") else "pynite",
        refinement=refinement,
        last_combination_only=data.get("analysis", {}).get("last_combination_only")
        is True,
        extensions_folder=folder if isinstance(folder, str) else "",
        programs={key: v for key, v in programs.items() if isinstance(v, str)},
        hidden_parts=[item for item in hidden if isinstance(item, str)],
        recent_files=recent_paths[:10],
    )


def save_user_config(path: Path, config: UserConfig) -> bool:
    """Save the TOML configuration and create only its configuration directory."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        return False
    lines = [
        "[input]",
        f"angle_unit = {json.dumps(config.angle_unit)}",
        "",
        "[results]",
        f"dimension = {json.dumps(config.result_dimension)}",
        f"compression_positive = {json.dumps(config.compression_positive)}",
        f"shear_drawing = {json.dumps(config.shear_drawing)}",
        "",
        "[analysis]",
        f"second_order_loads = {config.second_order_loads}",
        f"solver = {json.dumps(config.solver)}",
        f"refinement = {config.refinement}",
        f"last_combination_only = {json.dumps(config.last_combination_only)}",
        "",
        "[extensions]",
        f"folder = {json.dumps(config.extensions_folder, ensure_ascii=False)}",
        "",
        "[extensions.programs]",
        *(
            f"{json.dumps(key)} = {json.dumps(value, ensure_ascii=False)}"
            for key, value in sorted(config.programs.items())
        ),
        "",
        "[view]",
        f"hidden = {json.dumps(config.hidden_parts, ensure_ascii=False)}",
        f"grid_step = {config.grid_step}",
        f"script_font = {json.dumps(config.script_font)}",
        f"script_font_size = {config.script_font_size}",
        "",
        "[recent_files]",
        f"paths = {json.dumps(config.recent_files[:10], ensure_ascii=False)}",
        "",
    ]
    try:
        path.write_text("\n".join(lines), encoding="utf-8")
    except OSError, UnicodeError:
        return False
    return True
