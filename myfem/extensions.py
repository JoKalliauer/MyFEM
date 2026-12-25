# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 18:03 CET: Claude Opus 5.6: Finds extensions that let MyFEM use other programs
# 2026-12-25 20:24 CET: Claude Opus 5.6: Calculates crack widths with INCA2 and offers its download

"""Find the extensions that let MyFEM use other programs, such as IQ 100.

An extension is a folder with a file ``extension.toml``:

    id = "iq100"                 # name in the settings of MyFEM
    name = "IQ 100"              # name of the program
    kind = "solver"              # or "reinforcement"
    script = "iq100_solver.py"   # run with the Python of MyFEM
    program = 'C:\\...\\iq100.exe'  # usual place of the program
    platform = "win32"           # sys.platform on which it works
    website = "https://..."      # optional, where everybody can get the program

MyFEM starts the script as a process of its own and exchanges only files with it.
"""

import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

MANIFEST = "extension.toml"
# IQ 100 is offered as a solver even while its extension is missing.
IQ100 = "iq100"
_KINDS = ("solver", "reinforcement")


@dataclass(frozen=True)
class Extension:
    """An extension that works on this computer."""

    id: str
    name: str
    kind: str
    script: Path
    program: str
    website: str = ""


def default_folder(project: Path) -> Path:
    """Return where the extensions are expected: next to the folder of MyFEM."""
    return project.parent / "MyFEM-extensions"


def find_extensions(folder: Path, platform: str = sys.platform) -> list[Extension]:
    """Return the usable extensions in the subfolders, sorted by name."""
    found = {}
    for manifest in sorted(folder.glob(f"*/{MANIFEST}")):
        try:
            data = tomllib.loads(manifest.read_text(encoding="utf-8"))
            texts = [data[key] for key in ("id", "name", "kind", "script", "program")]
        except OSError, ValueError, KeyError:
            continue
        if not all(isinstance(text, str) and text for text in texts):
            continue
        identifier, name, kind, script, program = texts
        path = manifest.parent / script
        website = data.get("website", "")
        if not isinstance(website, str) or not website.startswith("https://"):
            website = ""
        if (
            kind in _KINDS
            and data.get("platform", platform) == platform
            and path.resolve().parent == manifest.parent.resolve()
            and path.is_file()
        ):
            found.setdefault(
                identifier, Extension(identifier, name, kind, path, program, website)
            )
    return sorted(found.values(), key=lambda item: item.name.casefold())
