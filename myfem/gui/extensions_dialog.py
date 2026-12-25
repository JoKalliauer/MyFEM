# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 03:17 CET: Claude Opus 5.6: Shows and installs free fonts

"""Dialog that adds optional parts to MyFEM; for now free fonts."""

from pathlib import Path

from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QDialogButtonBox,
    QGridLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from myfem.fonts import (
    FREE_FONTS,
    FontError,
    FreeFont,
    available_font,
    install_font,
    installed_files,
)

_loaded: set[Path] = set()


def load_fonts(files: list[Path]) -> None:
    """Make font files available to MyFEM, without locking them."""
    for file in files:
        if file not in _loaded:
            try:
                content = file.read_bytes()
            except OSError:
                continue
            if QFontDatabase.addApplicationFontFromData(QByteArray(content)) >= 0:
                _loaded.add(file)


def script_font_family(wanted: str) -> str:
    """Return the existing font that shows the script for a chosen one."""
    fixed = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont).family()
    return available_font(wanted, QFontDatabase.families(), fixed)


class ExtensionsDialog(QDialog):
    """List the free fonts and install the missing ones."""

    def __init__(self, parent: QWidget | None, folder: Path) -> None:
        super().__init__(parent)
        self.setObjectName("extensions_dialog")
        self.setWindowTitle("Extensions")
        self._folder = folder
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("<b>Free fonts for the script window</b>"))
        grid = QGridLayout()
        layout.addLayout(grid)
        self._rows: dict[str, tuple[QLabel, QPushButton]] = {}
        for row, font in enumerate(FREE_FONTS):
            name = QLabel(f'{font.family}<br><a href="{font.project}">Project</a>')
            name.setOpenExternalLinks(True)
            state = QLabel()
            button = QPushButton("Install")
            button.setObjectName(f"install_{font.family.replace(' ', '')}")
            button.clicked.connect(lambda _=False, font=font: self._install(font))
            license_text = QLabel(font.license)
            license_text.setWordWrap(True)
            for column, widget in enumerate((name, license_text, state, button)):
                grid.addWidget(widget, row, column)
            self._rows[font.family] = state, button
        grid.setColumnStretch(1, 1)
        note = QLabel(
            f"Install downloads the font from its project into {folder}. Only MyFEM "
            "uses it, and no administrator rights are needed. On Linux, the packages "
            "fonts-liberation and fonts-dejavu install the fonts for all programs.\n\n"
            "Courier New can be used if the computer has it. Its license does not "
            "allow MyFEM to install it; Liberation Mono has the same character widths."
        )
        note.setWordWrap(True)
        layout.addWidget(note)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.resize(620, 300)
        self._update()

    def _update(self) -> None:
        own = {file.parent.name for file in installed_files(self._folder)}
        for family, (state, button) in self._rows.items():
            missing = script_font_family(family) != family
            state.setText(
                "Not installed"
                if missing
                else "Installed for MyFEM"
                if family.replace(" ", "") in own
                else "Installed on this computer"
            )
            button.setEnabled(missing)

    def _install(self, font: FreeFont) -> None:
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            load_fonts(install_font(font, self._folder))
        except FontError as error:
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(self, "Could not install the font", str(error))
            return
        QApplication.restoreOverrideCursor()
        self._update()
