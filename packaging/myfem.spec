# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 08:23 CET: Claude Opus 5.6: Packs MyFEM with PyInstaller
# 2026-12-26 23:08 CET: Claude Opus 5.6: Adds the version and the product name for signing

"""PyInstaller description of the program folder; see packaging/README.md."""

import re
import sys
from importlib.metadata import distributions
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules, copy_metadata

ROOT = Path(SPECPATH).parent
ICONS = ROOT / "myfem" / "gui" / "icons"
sys.path.insert(0, str(ROOT))
VERSION = next(
    line.split('"')[1]
    for line in (ROOT / "pyproject.toml").read_text(encoding="utf-8").splitlines()
    if line.startswith("version = ")
)
# Packages that only build or test the program
NOT_PACKED = {"pyinstaller", "pyinstaller-hooks-contrib", "pytest", "pluggy", "iniconfig"}
NOT_PACKED |= {"altgraph", "pefile", "pywin32-ctypes", "macholib", "setuptools", "pygments"}
NOT_PACKED |= {"pyside6_pdf", "pyside6_webengine"}


def licenses():
    """Return the license files of all packed Python packages."""
    found = []
    for package in distributions():
        name = package.metadata["Name"]
        if name.lower() in NOT_PACKED or name.lower().startswith("myfem"):
            continue
        for file in package.files or ():
            if file.name.upper().startswith(("LICENSE", "LICENCE", "COPYING", "NOTICE")):
                source = Path(package.locate_file(file))
                if source.is_file():
                    parts = [part for part in file.parent.parts if ".." not in part]
                    found.append((str(source), str(Path("licenses", name, *parts))))
    return found


analysis = Analysis(
    [str(ROOT / "packaging" / "launcher.py")],
    pathex=[str(ROOT), str(ROOT / "converter" / "src")],
    datas=[
        (str(ROOT / "docs"), "docs"),
        (str(ROOT / "not_GPLv3"), "not_GPLv3"),
        (str(ROOT / "LICENSE"), "."),
        (str(ICONS), "myfem/gui/icons"),
        *copy_metadata("PyNiteFEA"),
        *licenses(),
    ],
    # Only generated scripts import these.
    hiddenimports=[
        *collect_submodules("myfem"),
        "Pynite.Analysis",
        "Pynite.Member3D",
        "scipy.linalg",
        "scipy.optimize",
        "scipy.sparse.linalg",
    ],
    excludes=["tkinter", "pytest", "IPython", "vtk", "pyvista"],
)


# Parts of Qt that MyFEM does not use, such as the touch keyboard
UNUSED = ("Qt6Quick", "Qt6Qml", "Qt6Pdf", "Qt6VirtualKeyboard", "qtvirtualkeyboard")
UNUSED += ("QtQuick", "QtQml", "QtPdf", "QtVirtualKeyboard", "opengl32sw", "qpdf")
# Every Linux desktop has these libraries. Older copies would disturb its graphics
# drivers, fonts, and GTK, which load their own newer dependencies.
SYSTEM = """X11 X11-xcb Xau Xdmcp Xext Xrender atk blkid bsd cairo cairo-gobject cap com_err
datrie dbus-1 expat fontconfig freetype fribidi gcc_s gcrypt gdk_pixbuf-2.0 gio-2.0 glib-2.0
gmodule-2.0 gobject-2.0 gpg-error graphite2 gssapi_krb5 gthread-2.0 harfbuzz jpeg k5crypto
keyutils krb5 krb5support lz4 lzma md mount pango-1.0 pangocairo-1.0 pangoft2-1.0 pcre pcre2-8
pixman-1 png16 selinux stdc++ systemd thai uuid wayland-client wayland-cursor wayland-egl
z zstd""".split()
SYSTEM = {f"lib{name}.so" for name in SYSTEM} if sys.platform == "linux" else set()


def needed(entries):
    """Leave out unused parts of Qt, libraries packed twice, and system libraries."""
    names = [name.replace("\\", "/") for name, *_ in entries]
    # Libraries of wheels are loaded from here, so a copy in the main folder is unused.
    wheels = {name.split("/")[1] for name in names if ".libs/" in name}
    return [
        entry
        for name, entry in zip(names, entries, strict=True)
        if "/translations/" not in name
        and name not in wheels
        and re.sub(r"(?<=\.so)\.[\d.]+$", "", name) not in SYSTEM
        and not name.split("/")[-1].removeprefix("lib").startswith(UNUSED)
    ]


def version_info():
    """Return what Windows shows under Properties > Details; SignPath checks it."""
    from PyInstaller.utils.win32 import versioninfo as info

    # Windows allows four numbers: 0.3.2026.12.26.20.3 becomes 0.3.2026.1226.
    major, minor, year, month, day = [*map(int, VERSION.split(".")), 0, 0, 0][:5]
    numbers = (major, minor, year, 100 * month + day)
    texts = {
        "CompanyName": "MyFEM",
        "FileDescription": "MyFEM",
        "FileVersion": VERSION,
        "LegalCopyright": "Johannes Kalliauer, GPLv3",
        "OriginalFilename": "MyFEM.exe",
        "ProductName": "MyFEM",
        "ProductVersion": VERSION,
    }
    strings = [info.StringStruct(name, text) for name, text in texts.items()]
    return info.VSVersionInfo(
        ffi=info.FixedFileInfo(filevers=numbers, prodvers=numbers),
        kids=[
            info.StringFileInfo([info.StringTable("040904B0", strings)]),
            info.VarFileInfo([info.VarStruct("Translation", [0x0409, 1200])]),
        ],
    )


program = EXE(
    PYZ(analysis.pure),
    analysis.scripts,
    exclude_binaries=True,
    name="MyFEM" if sys.platform in ("win32", "darwin") else "myfem",
    icon=str(ICONS / "myfem.ico") if sys.platform != "linux" else None,
    console=False,
    version=version_info() if sys.platform == "win32" else None,
)
folder = COLLECT(
    program,
    needed(analysis.binaries),
    needed(analysis.datas),
    name="myfem",
)
if sys.platform == "darwin":
    BUNDLE(
        folder,
        name="MyFEM.app",
        icon=str(ICONS / "myfem.ico"),
        bundle_identifier="io.github.jokalliauer.MyFEM",
        version=VERSION,
        info_plist={"NSHighResolutionCapable": True},
    )
