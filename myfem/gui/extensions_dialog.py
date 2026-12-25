# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 03:17 CET: Claude Opus 5.6: Shows and installs free fonts
# 2026-12-25 03:28 CET: Claude Opus 5.6: Lists the fonts below the extension Fonts

"""Dialog that adds optional parts to MyFEM; for now free fonts."""

from pathlib import Path

from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QDialog,
    QDialogButtonBox,
    QLabel,
    QMessageBox,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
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
        self.tree = QTreeWidget(self)
        self.tree.setHeaderLabels(["Extension", "License", "State", ""])
        self.tree.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        layout.addWidget(self.tree)
        fonts = QTreeWidgetItem(self.tree, ["Fonts"])
        self._rows: dict[str, tuple[QTreeWidgetItem, QPushButton]] = {}
        for font in FREE_FONTS:
            item = QTreeWidgetItem(fonts, [font.family, font.license])
            item.setToolTip(0, font.project)
            item.setToolTip(1, font.license)
            button = QPushButton("Install")
            button.setObjectName(f"install_{font.family.replace(' ', '')}")
            button.clicked.connect(lambda _=False, font=font: self._install(font))
            self.tree.setItemWidget(item, 3, button)
            self._rows[font.family] = item, button
        fonts.setExpanded(True)
        note = QLabel(
            f"Install downloads the font from its project into {folder}. Only MyFEM "
            "uses it, and no administrator rights are needed. On Linux, the packages "
            "fonts-liberation and fonts-dejavu install the fonts for all programs."
        )
        note.setWordWrap(True)
        layout.addWidget(note)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.resize(860, 300)
        self._update()

    def _update(self) -> None:
        own = {file.parent.name for file in installed_files(self._folder)}
        for family, (item, button) in self._rows.items():
            missing = script_font_family(family) != family
            item.setText(
                2,
                "Not installed"
                if missing
                else "Installed for MyFEM"
                if family.replace(" ", "") in own
                else "Installed on this computer",
            )
            button.setEnabled(missing)
        for column in range(self.tree.columnCount()):
            self.tree.resizeColumnToContents(column)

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
