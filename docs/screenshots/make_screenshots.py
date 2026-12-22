# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 09:53 CET: Claude Opus 5.6: Takes the screenshots of the documentation

"""Take all screenshots of this folder again: uv run docs/screenshots/make_screenshots.py

The window is drawn without a display. Models and settings are copied to a temporary
folder, so neither the example models nor your own settings change.
"""

import os
import shutil
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QLocale
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox, QWidget

from myfem.gui.main_window import MainWindow

_FOLDER = Path(__file__).resolve().parent
_CALM = ("node_names", "fibers", "load_values", "diagram_points")
# File name, model, result button, hidden parts, start of the text in the shape list,
# and start of the text in the list of load combinations.
_WINDOWS = (
    ("beam_moment", "beam", "M", _CALM, "", ""),
    ("beam_everything", "beam", "M", (), "", ""),
    ("beam_shear", "beam", "V", _CALM, "", ""),
    ("beam_deflection", "beam", "u", _CALM, "", ""),
    ("frame_moment", "frame", "M", (*_CALM, "loads", "grid", "axes"), "", "ULS"),
    ("frame_envelope", "frame", "M", (*_CALM, "loads", "grid"), "", "Envelope"),
    ("buckling_shape", "buckling", None, (*_CALM, "reactions"), "SLS mode 1", ""),
    ("truss_axial", "truss", "N", (*_CALM, "grid"), "", ""),
    ("influence_line", "influence", None, (*_CALM, "loads", "reactions"), "Infl", ""),
    ("plastic_hinges", "plastic", None, (*_CALM, "reactions"), "SLS collapse", ""),
)


def _fail(_parent: QWidget, title: str, text: str) -> None:
    raise RuntimeError(f"{title}: {text}")


def _index(box, start: str) -> int:
    for index in range(box.count()):
        if box.itemText(index).startswith(start):
            return index
    raise ValueError(f"No entry {start!r} in {box.objectName()}")


def _save(widget: QWidget, name: str, target: Path) -> None:
    QApplication.processEvents()
    if not widget.grab().save(str(target / f"{name}.png")):
        raise OSError(f"Could not write {name}.png to {target}")


def _open(window: MainWindow, model: str, folder: Path) -> None:
    path = folder / f"{model}.mfs"
    if not path.is_file():
        shutil.copy(_FOLDER / "models" / path.name, path)
    if window.current_script == path:
        return
    if not window.open_script_path(path) or not window.calculate():
        raise RuntimeError(f"Could not calculate {path.name}")
    # Start with the model instead of the file header.
    QApplication.processEvents()
    block = window.script_editor.document().begin()
    while not block.text().startswith("model "):
        block = block.next()
    window.script_editor.verticalScrollBar().setValue(block.firstLineNumber())


def make_screenshots(target: Path) -> None:
    """Write all screenshots to a folder."""
    QLocale.setDefault(QLocale.c())
    application = QApplication.instance() or QApplication([])
    application.setStyle("Fusion")
    QMessageBox.critical = QMessageBox.warning = _fail
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        window = MainWindow(folder / "config.toml")
        window.resize(1200, 640)
        window.show()
        for picture, model, diagram, hidden, shape, combination in _WINDOWS:
            _open(window, model, folder)
            for part, action in window.view_actions.items():
                action.setChecked(part not in hidden)
            if window._active_result_diagram != diagram:
                window._set_result_diagram(diagram or window._active_result_diagram)
            if combination:
                window._choose_combination(_index(window.combination_box, combination))
            index = _index(window.buckling_box, shape or "Shapes")
            window.buckling_box.setCurrentIndex(index)
            window._choose_buckling_mode(index)
            QApplication.processEvents()
            window.zoom_action.trigger()
            window.statusBar().clearMessage()
            _save(window, picture, target)

        _open(window, "beam", folder)
        window.view_menu.popup(window.mapToGlobal(window.rect().topLeft()))
        _save(window.view_menu, "view_menu", target)
        window.view_menu.close()

        def show_dialog(dialog: QDialog) -> QDialog.DialogCode:
            dialog.show()
            _save(dialog, "section_dialog", target)
            return QDialog.DialogCode.Rejected

        original = QDialog.exec
        QDialog.exec = show_dialog
        try:
            _open(window, "section", folder)
            window.manage_sections()
        finally:
            QDialog.exec = original
        window.script_editor.document().setModified(False)
        window.close()


if __name__ == "__main__":
    make_screenshots(_FOLDER)
