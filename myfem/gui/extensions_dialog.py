# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 03:17 CET: Claude Opus 5.6: Shows and installs free fonts
# 2026-12-25 03:28 CET: Claude Opus 5.6: Lists the fonts below the extension Fonts
# 2026-12-25 18:19 CET: Claude Opus 5.6: Shows the programs that extensions use
# 2026-12-25 20:24 CET: Claude Opus 5.6: Calculates crack widths with INCA2 and offers its download
# 2026-12-26 10:09 CET: Claude Opus 5.6: Moves the design by EN 1992 to EN 1995 to extensions, with National Annexes

"""Dialog with the optional parts of MyFEM: free fonts and other programs."""

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QByteArray, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QFontDatabase
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from myfem.extensions import find_extensions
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
    """Install free fonts and show the programs that extensions use."""

    def __init__(
        self,
        parent: QWidget | None,
        folder: Path,
        extensions: str = "",
        programs: dict[str, str] | None = None,
    ) -> None:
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
        self._programs = dict(programs or {})
        self._fields: dict[str, tuple[QLineEdit, str]] = {}
        box = QGroupBox("Design and programs", self)
        layout.addWidget(box)
        self._program_form = QFormLayout(box)
        self._folder_field = QLineEdit(extensions, box)
        self._folder_field.setObjectName("extensions_folder")
        self._folder_field.setToolTip(
            "Folder MyFEM-extensions, with design by Eurocodes and programs on Windows."
        )
        self._folder_field.editingFinished.connect(self._list_programs)
        self._program_form.addRow(
            "Extensions:", self._row(self._folder_field, self._choose_folder)
        )
        self._list_programs()
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Close,
            self,
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.resize(680, 460)
        self._update()

    def _row(self, field: QLineEdit, choose: Callable[[], None]) -> QWidget:
        row = QWidget(self)
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(field, 1)
        button = QPushButton("Browse...", row)
        button.setAutoDefault(False)
        button.clicked.connect(lambda: choose())
        layout.addWidget(button)
        return row

    def _choose_folder(self) -> None:
        chosen = QFileDialog.getExistingDirectory(
            self, "Folder with the extensions", self._folder_field.text()
        )
        if chosen:
            self._folder_field.setText(str(Path(chosen)))
            self._list_programs()

    def _choose_program(self, name: str, field: QLineEdit) -> None:
        chosen, _ = QFileDialog.getOpenFileName(
            self, f"Program {name}", field.text(), "Programs (*.exe)"
        )
        if chosen:
            field.setText(str(Path(chosen)))

    def _list_programs(self) -> None:
        """Show one field for the program of each installed extension."""
        self._programs = self.programs()
        self._fields = {}
        while self._program_form.rowCount() > 1:
            self._program_form.removeRow(1)
        text = self._folder_field.text().strip()
        for extension in find_extensions(Path(text)) if text else []:
            if not extension.program:
                state = QLabel("Ready, needs no other program.")
                self._program_form.addRow(f"{extension.name}:", state)
                continue
            field = QLineEdit(self._programs.get(extension.id) or extension.program)
            field.setObjectName(f"program_{extension.id}")
            field.setToolTip(f"Empty restores the usual place: {extension.program}")
            self._fields[extension.id] = field, extension.program
            row = self._row(
                field,
                lambda name=extension.name, field=field: self._choose_program(
                    name, field
                ),
            )
            if extension.website:
                button = QPushButton("Get...", row)
                button.setObjectName(f"get_{extension.id}")
                button.setAutoDefault(False)
                button.setToolTip(
                    f"Opens {extension.website}. Unpack the program anywhere, then "
                    "choose it here."
                )
                button.clicked.connect(
                    lambda _=False, address=extension.website: QDesktopServices.openUrl(
                        QUrl(address)
                    )
                )
                row.layout().addWidget(button)
            self._program_form.addRow(f"{extension.name}:", row)
        if self._program_form.rowCount() == 1:
            self._program_form.addRow(
                QLabel("No extension for this computer was found in the folder.")
            )

    def extensions_folder(self) -> str:
        """Return the folder with the extensions."""
        return self._folder_field.text().strip()

    def programs(self) -> dict[str, str]:
        """Return the chosen programs that are not in their usual place."""
        chosen = dict(self._programs)
        for name, (field, usual) in self._fields.items():
            chosen.pop(name, None)
            if field.text().strip() not in ("", usual):
                chosen[name] = field.text().strip()
        return chosen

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
