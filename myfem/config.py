# AI created the file
# Author: Copilot
# Copyright, License: GPLv3
# Created: 2026-11-28

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-03 22:22 CET: qwen3.5:9b(local): Added TOML user configuration and recent files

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
    return UserConfig(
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
        "[recent_files]",
        f"paths = {json.dumps(config.recent_files[:10], ensure_ascii=False)}",
        "",
    ]
    try:
        path.write_text("\n".join(lines), encoding="utf-8")
    except OSError, UnicodeError:
        return False
    return True
