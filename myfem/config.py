# AI created the file
# Author: Copilot
# Copyright, License: GPLv3
# Created: 2026-11-28

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-11-28 06:32 CET: Copilot: Added TOML user configuration and recent files
# 2026-12-22 00:55 CET: Claude Opus 5.6: Adds result dimension, sign, and shear drawing preferences
# 2026-12-22 01:09 CET: Claude Opus 5.6: Draws shear forces along the forces (TU Wien) by default

"""Load and save MyFEM user configuration."""

import json
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

UserFileDirectoryMode = Literal["absolute", "relative", "none"]


@dataclass
class UserConfig:
    """Preferences which are not part of a model file."""

    user_file_directory_mode: UserFileDirectoryMode = "absolute"
    user_file_directory: str = ""
    recent_files: list[str] = field(default_factory=list)
    # Toolbar buttons: "2D" shows N, V, M; "3D" shows N, Vy, Vz, T, My, Mz.
    result_dimension: Literal["2D", "3D"] = "2D"
    # Written into new models, so that a file gives the same results everywhere.
    compression_positive: bool = False
    # "axes": positive shear along the positive local axis (TU Graz).
    # "forces": follows the forces from the beam start to its end (TU Wien).
    shear_drawing: Literal["axes", "forces"] = "forces"


def load_user_config(path: Path) -> UserConfig:
    """Load a TOML configuration, returning defaults for a missing file."""
    if not path.is_file():
        return UserConfig()

    try:
        with path.open("rb") as config_file:
            data = tomllib.load(config_file)
    except OSError, tomllib.TOMLDecodeError:
        return UserConfig()

    mode = data.get("user_files", {}).get("directory_mode", "absolute")
    if mode not in {"absolute", "relative", "none"}:
        mode = "absolute"
    directory = data.get("user_files", {}).get("directory", "")
    recent = data.get("recent_files", {}).get("paths", [])
    if not isinstance(directory, str):
        directory = ""
    if not isinstance(recent, list):
        recent = []
    recent_paths = [item for item in recent if isinstance(item, str)]
    results = data.get("results", {})
    return UserConfig(
        result_dimension="3D" if results.get("dimension") == "3D" else "2D",
        compression_positive=results.get("compression_positive") is True,
        shear_drawing="axes" if results.get("shear_drawing") == "axes" else "forces",
        user_file_directory_mode=mode,
        user_file_directory=directory,
        recent_files=recent_paths[:10],
    )


def save_user_config(path: Path, config: UserConfig) -> bool:
    """Save the TOML configuration and create only its configuration directory."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        return False
    lines = [
        "[user_files]",
        f"directory_mode = {json.dumps(config.user_file_directory_mode)}",
        f"directory = {json.dumps(config.user_file_directory)}",
        "",
        "[results]",
        f"dimension = {json.dumps(config.result_dimension)}",
        f"compression_positive = {json.dumps(config.compression_positive)}",
        f"shear_drawing = {json.dumps(config.shear_drawing)}",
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
