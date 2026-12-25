# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 03:17 CET: Claude Opus 5.6: Chooses the script font and downloads free fonts

"""Fonts of the script window, and the download of free fonts.

Downloaded fonts are stored in a folder of MyFEM and only MyFEM uses them. The
archives come from the projects that make the fonts, and their checksums are fixed
here. This module does not import Qt.
"""

import hashlib
import io
import tarfile
import urllib.request
import zipfile
from collections.abc import Callable, Collection
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

_TIMEOUT_SECONDS = 60
Downloader = Callable[[str], bytes]


class FontError(RuntimeError):
    """A font could not be installed; the message explains why."""


@dataclass(frozen=True)
class FreeFont:
    """A font whose license allows everybody to use and distribute it."""

    family: str
    license: str
    project: str
    archive: str
    sha256: str
    files: tuple[str, ...]


FREE_FONTS = (
    FreeFont(
        "Liberation Mono",
        "SIL Open Font License 1.1 (copyleft)",
        "https://github.com/liberationfonts/liberation-fonts",
        "https://github.com/liberationfonts/liberation-fonts/files/7261482/"
        "liberation-fonts-ttf-2.1.5.tar.gz",
        "7191c669bf38899f73a2094ed00f7b800553364f90e2637010a69c0e268f25d0",
        (
            "LiberationMono-Regular.ttf",
            "LiberationMono-Bold.ttf",
            "LiberationMono-Italic.ttf",
            "LiberationMono-BoldItalic.ttf",
        ),
    ),
    FreeFont(
        "DejaVu Sans Mono",
        "Bitstream Vera license (free, not copyleft); changes in the public domain",
        "https://dejavu-fonts.github.io",
        "https://github.com/dejavu-fonts/dejavu-fonts/releases/download/version_2_37/"
        "dejavu-fonts-ttf-2.37.zip",
        "7576310b219e04159d35ff61dd4a4ec4cdba4f35c00e002a136f00e96a908b0a",
        (
            "DejaVuSansMono.ttf",
            "DejaVuSansMono-Bold.ttf",
            "DejaVuSansMono-Oblique.ttf",
            "DejaVuSansMono-BoldOblique.ttf",
        ),
    ),
)
# The choices on every system, in the order in which they replace a missing one.
# Courier New has the character widths of Liberation Mono. It comes with Windows and
# macOS; its license does not allow MyFEM to install it.
SCRIPT_FONTS = ("Liberation Mono", "Courier New", "DejaVu Sans Mono")


def available_font(wanted: str, families: Collection[str], fallback: str) -> str:
    """Return the wanted script font, or the best one that exists instead."""
    # Fontconfig can add the foundry: "Courier New [Monotype]".
    names = {family.partition(" [")[0] for family in families}
    for name in (wanted, *SCRIPT_FONTS):
        if name in names:
            return name
    return fallback


def font_folder(folder: Path, font: FreeFont) -> Path:
    return folder / font.family.replace(" ", "")


def installed_files(folder: Path) -> list[Path]:
    """Return the font files that MyFEM has downloaded."""
    return [
        font_folder(folder, font) / name
        for font in FREE_FONTS
        for name in font.files
        if (font_folder(folder, font) / name).is_file()
    ]


def _download(address: str) -> bytes:
    with urllib.request.urlopen(address, timeout=_TIMEOUT_SECONDS) as response:
        return response.read()


def _read_members(archive: bytes, wanted: Collection[str]) -> dict[str, bytes]:
    """Return the wanted files of a .zip or .tar.gz archive by their base names."""
    stream = io.BytesIO(archive)
    if zipfile.is_zipfile(stream):
        with zipfile.ZipFile(stream) as source:
            return {
                name: source.read(member)
                for member in source.namelist()
                if (name := PurePosixPath(member).name) in wanted
            }
    stream.seek(0)
    found = {}
    with tarfile.open(fileobj=stream, mode="r:gz") as source:
        for member in source:
            name = PurePosixPath(member.name).name
            content = source.extractfile(member) if member.isfile() else None
            if name in wanted and content is not None:
                found[name] = content.read()
    return found


def install_font(
    font: FreeFont, folder: Path, downloader: Downloader | None = None
) -> list[Path]:
    """Download a font with its license into ``folder`` and return the font files."""
    try:
        archive = (downloader or _download)(font.archive)
    except OSError as error:
        raise FontError(f"Could not download {font.archive}: {error}") from error
    if hashlib.sha256(archive).hexdigest() != font.sha256:
        raise FontError(
            f"The download of {font.family} is not the expected file, so it was not "
            f"installed: {font.archive}"
        )
    contents = _read_members(archive, (*font.files, "LICENSE"))
    target = font_folder(folder, font)
    try:
        target.mkdir(parents=True, exist_ok=True)
        # The licenses require that their text stays with the fonts.
        for name in ("LICENSE", *font.files):
            (target / name).write_bytes(contents[name])
    except OSError as error:
        raise FontError(f"Could not write {target}: {error}") from error
    return [target / name for name in font.files]
