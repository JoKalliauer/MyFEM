# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-27

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-27 11:20 CET: Claude Opus 5.6: Finds the calculator of the system, and installs Qalculate!

"""Find a calculator on this computer, and install the free calculator Qalculate!.

Qalculate! publishes a program that runs without installation only for Windows. Linux and
macOS get it from their own package managers.
"""

import hashlib
import io
import os
import shutil
import sys
import tempfile
import urllib.request
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

QALCULATE_LICENSE = "GPL-2.0-or-later"
QALCULATE_WEBSITE = "https://qalculate.github.io"
_VERSION = "5.13.2"
QALCULATE_ARCHIVE = (
    "https://github.com/Qalculate/libqalculate/releases/download/"
    f"v{_VERSION}/qalculate-{_VERSION}-x64.zip"
)
_SHA256 = "6e8a39df926d6eae4e9139472b550a8e72a359888fd2f5ab6f060acc73fa677a"
_TIMEOUT_SECONDS = 60
_BLOCK = 256 * 1024
_FLATPAK = "io.github.Qalculate.qalculate-qt"

# Bytes so far and in total, or 0 if the total is unknown.
Progress = Callable[[int, int], None]
Downloader = Callable[[str, Progress], bytes]

# The Qt program is the newer one; the names without -qt belong to the GTK program.
_QALCULATE = ("qalculate-qt", _FLATPAK, "qalculate-gtk", "qalculate")
_LINUX = (
    *("gnome-calculator", "kcalc", "galculator", "mate-calc", "xfce4-calculator"),
    *("deepin-calculator", "lxqt-calculator", "speedcrunch", "xcalc"),
    "calc.exe",  # Windows, seen from WSL
)


class CalculatorError(RuntimeError):
    """Qalculate! could not be installed; the message explains why."""


@dataclass(frozen=True)
class Calculator:
    """A calculator and how to start it."""

    name: str
    command: tuple[str, ...]


def own_qalculate(folder: Path) -> Path:
    """Return the place of the Qalculate! that MyFEM installs below ``folder``."""
    return folder / "qalculate" / "qalculate-qt.exe"


def _which(name: str) -> str | None:
    """Look for a program; in WSL, the folders of Windows are slow and left out."""
    folders = os.environ.get("PATH", os.defpath).split(os.pathsep)
    if not name.endswith(".exe"):
        folders = [folder for folder in folders if not folder.startswith("/mnt/")]
    return shutil.which(name, path=os.pathsep.join(folders))


def _usual_places() -> list[Path]:
    """Return where Qalculate! can be although its folder is not in the PATH."""
    if sys.platform == "win32":
        return [
            Path(r"C:\Program Files\Qalculate") / f"{name}.exe"
            for name in ("qalculate-qt", "qalculate-gtk", "qalculate")
        ]
    if sys.platform == "darwin":
        return [
            *(
                Path("/opt/homebrew/bin/qalculate-qt"),
                Path("/usr/local/bin/qalculate-qt"),
            ),
        ]
    return [
        folder / "exports" / "bin" / _FLATPAK
        for folder in (
            Path.home() / ".local" / "share" / "flatpak",
            Path("/var/lib/flatpak"),
        )
    ]


def find_qalculate(folder: Path) -> Path | None:
    """Return Qalculate!, first the one that MyFEM has installed below ``folder``."""
    if own_qalculate(folder).is_file():
        return own_qalculate(folder)
    for name in _QALCULATE:
        if found := _which(name):
            return Path(found)
    return next((place for place in _usual_places() if place.is_file()), None)


def find_calculator(folder: Path) -> Calculator | None:
    """Return Qalculate! if it exists, else the calculator of the system, else None."""
    if qalculate := find_qalculate(folder):
        return Calculator("Qalculate!", (str(qalculate),))
    if sys.platform == "darwin":
        return Calculator("Calculator", ("/usr/bin/open", "-a", "Calculator"))
    names = ("calc.exe",) if sys.platform == "win32" else _LINUX
    for name in names:
        if found := _which(name):
            return Calculator(name.removesuffix(".exe"), (found,))
    return None


def package_command() -> tuple[str, ...] | None:
    """Return the command that installs Qalculate! by the package manager, if any.

    ``pkexec`` asks for the password of an administrator in a window of the system.
    """
    if sys.platform == "win32":
        return None
    if shutil.which("brew"):
        return "brew", "install", "qalculate-qt"
    if sys.platform == "darwin":
        return None
    for manager, options in (
        ("apt-get", ("install", "-y")),
        ("dnf", ("install", "-y")),
        ("zypper", ("--non-interactive", "install")),
        ("pacman", ("-S", "--noconfirm")),
    ):
        if shutil.which(manager):
            return "pkexec", manager, *options, "qalculate-qt"
    if shutil.which("flatpak"):
        options = ("install", "--user", "--noninteractive", "flathub")
        return "flatpak", *options, _FLATPAK
    return None


def _download(address: str, progress: Progress) -> bytes:
    content = bytearray()
    with urllib.request.urlopen(address, timeout=_TIMEOUT_SECONDS) as response:
        total = int(response.headers.get("Content-Length") or 0)
        while block := response.read(_BLOCK):
            content += block
            progress(len(content), total)
    return bytes(content)


def install_qalculate(
    folder: Path, progress: Progress, downloader: Downloader | None = None
) -> Path:
    """Download Qalculate! for Windows below ``folder`` and return the program.

    ``progress`` can raise an exception to cancel; nothing is installed then.
    """
    try:
        archive = (downloader or _download)(QALCULATE_ARCHIVE, progress)
    except OSError as error:
        raise CalculatorError(
            f"Could not download {QALCULATE_ARCHIVE}: {error}"
        ) from error
    if hashlib.sha256(archive).hexdigest() != _SHA256:
        raise CalculatorError(
            "The download of Qalculate! is not the expected file, so it was not "
            f"installed: {QALCULATE_ARCHIVE}"
        )
    program = own_qalculate(folder)
    try:
        folder.mkdir(parents=True, exist_ok=True)
        # Renamed only when complete, so that a canceled installation leaves nothing.
        with tempfile.TemporaryDirectory(dir=folder, prefix="qalculate-") as name:
            with zipfile.ZipFile(io.BytesIO(archive)) as source:
                members = source.infolist()
                for number, member in enumerate(members, 1):
                    source.extract(member, name)
                    progress(number, len(members))
            (Path(name) / program.parent.name).rename(program.parent)
    except (OSError, zipfile.BadZipFile) as error:
        raise CalculatorError(f"Could not write {program.parent}: {error}") from error
    return program
