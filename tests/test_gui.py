# AI created the file
# Author: Copilot
# Copyright, License: GPLv3
# Created: 2026-11-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-11-24 22:30 CET: Copilot: Tested double-click node coordinate editing
# 2026-11-24 22:40 CET: Copilot: Tested undo toolbar and undoable model edits
# 2026-11-24 22:50 CET: Copilot: Tested beam and support selection and editing
# 2026-11-24 23:05 CET: Copilot: Tested node-on-beam confirmation and undo
# 2026-11-24 23:15 CET: Copilot: Tested context menus and new-file metadata
# 2026-11-24 23:24 CET: Copilot: Tested canvas zoom and concise node deletion
# 2026-11-24 23:39 CET: Copilot: Tests coordinated application and format versions
# 2026-11-24 23:47 CET: Copilot: Tests timestamped save filename suggestion
# 2026-11-24 23:51 CET: Copilot: Tests the Yes-first split confirmation
# 2026-11-25 00:01 CET: Copilot: Tests the Help menu instructions
# 2026-11-25 19:18 CET: Copilot: Tests distributed load canvas display
# 2026-11-27 19:49 CET: Copilot: Tests red nodes and outlined distributed loads
# 2026-11-27 20:17 CET: Copilot: Tests opening scripts by filesystem path
# 2026-11-27 20:22 CET: Copilot: Tests zero N diagrams and toolbar button placement
# 2026-11-27 20:27 CET: Copilot: Tests automatic calculation and diagram toggle
# 2026-11-28 06:32 CET: Copilot: Tests recent files, preferences, and .mfs help
# 2026-11-28 06:36 CET: Copilot: Tests automatic beam endpoints and doubled node snapping
# 2026-11-28 06:45 CET: Copilot: Tests beam node creation outside existing-node snap radius
# 2026-11-28 22:03 CET: Copilot: Tests nodal and point load input
# 2026-12-01 20:12 CET: Copilot: Tests Delete-key removal of selected canvas objects
# 2026-12-01 20:24 CET: Copilot: Tests material and section management actions
# 2026-12-02 15:04 CET: Copilot: Tests the shortened generated model version comment
# 2026-12-01 19:42 CET: Copilot: Tests canvas editing of nodal and point loads
# 2026-12-01 19:57 CET: Copilot: Tests live background calculation
# 2026-12-02 15:07 CET: Copilot: Tests concise distributed-load commands
# 2026-12-02 23:40 CET: Copilot: Tests duplicate support resolution in GUI saves
# 2026-12-02 23:55 CET: Copilot: Tests duplicate node and beam resolution
# 2026-12-02 23:59 CET: Copilot: Tests default distributed-load direction handling
# 2026-12-02 23:59 CET: Copilot: Tests point-load case and modulus formatting
# 2026-12-04 23:49 CET: Copilot: Tests opening JSON models from Open Script
# 2026-12-05 13:50 CET: Copilot: Tests geometry-only SOFiSTiK export action
# 2026-12-05 19:45 CET: Copilot: Tests editable 3D coordinates, restraints, and view planes
# 2026-12-05 22:04 CET: Copilot: Tests saving legacy 2D x-z model declarations
# 2026-12-07 19:30 CET: Claude: Tests the complete SOFiSTiK model export action;
#   avoids the blocking unsaved-script dialog in the x-y canvas test
#   and matches the current x-z/x-y GUI instructions
# 2026-12-15 12:00 CET: Claude: Tests the "Update now" button and update flow
# 2026-12-16 10:30 CET: Claude: Tests forcing the update over local changes
# 2026-12-22 02:11 CET: Claude Opus 5.6: Covers 2D as default and angles in rad
# 2026-12-21 23:27 CET: Claude Opus 5.6: Tests hinge, spring, self-weight, and P-Delta input
# 2026-12-21 23:59 CET: Claude Opus 5.6: Tests the buckling menu, shapes, and warnings
# 2026-12-22 00:06 CET: Claude Opus 5.6: Tests imperfections, I_w, and load heights
# 2026-12-22 00:38 CET: Claude Opus 5.6: Tests strains, bedding, influence lines, mechanisms,
#   and stiffness matrices
# 2026-12-22 00:55 CET: Claude Opus 5.6: Tests 2D/3D result buttons and sign preferences
# 2026-12-22 00:59 CET: Claude Opus 5.6: Tests the plastic hinge menu, drawing, and property fields
# 2026-12-22 01:29 CET: Claude Opus 5.6: Tests multiple selection, transform dialogs, and formula fields
# 2026-12-22 01:49 CET: Claude Opus 5.6: Tests the Analysis menu, inclined supports, scaling, intersecting, and background images
# 2026-12-22 01:56 CET: Claude Opus 5.6: Tests the support dialog of 2D models
# 2026-12-22 15:50 CET: Claude Opus 5.6: Compares the help path independent of the OS
# 2026-12-22 17:08 CET: Claude Opus 5.6: Tests the application icon
# 2026-12-22 19:50 CET: Claude Opus 5.6: Tests that MyFEM shows the model-format version
# 2026-12-23 21:32 CET: Claude Opus 5.6: Tests the desktop entry name
# 2026-12-25 05:25 CET: Claude Opus 5.6: Adds cross sections that vary along a beam
# 2026-12-25 07:50 CET: Claude Opus 5.6: Tests crossing frames and the export of relevant combinations
# 2026-12-25 08:16 CET: Claude Opus 5.6: Adds the analytical solver
# 2026-12-25 13:43 CET: Claude Opus 5.6: Checks the GitHub releases for a newer packed program
# 2026-12-25 18:19 CET: Claude Opus 5.6: Adds the solver setting and the menu Extensions
# 2026-12-25 20:41 CET: Claude Opus 5.6: Chooses the solver only in the settings, no longer in the menu Analysis
# 2026-12-25 20:51 CET: Claude Opus 5.6: Generates load combinations by EN 1990 and asks for the load case of loads
# 2026-12-25 21:51 CET: Claude Opus 5.6: Adds springs between nodes and at beam ends, and offset beam ends
# 2026-12-25 22:00 CET: Claude Opus 5.6: Calculates natural frequencies
# 2026-12-25 22:23 CET: Claude Opus 5.6: Designs steel by EN 1993-1-1 and timber by EN 1995-1-1
# 2026-12-26 10:09 CET: Claude Opus 5.6: Moves the design by EN 1992 to EN 1995 to extensions, with National Annexes
# 2026-12-26 12:03 CET: Claude Opus 5.6: Adds construction stages
# 2026-12-26 16:06 CET: Claude Opus 5.6: Adds third-order theory (large deformations)
# 2026-12-26 20:03 CET: Claude Opus 5.6: Adds jumps and kinks in beams
# 2026-12-26 20:37 CET: Claude Opus 5.6: Adds a setting for the number of elements
# 2026-12-26 20:52 CET: Claude Opus 5.6: Expects results with three decimals
# 2026-12-26 21:44 CET: Claude Opus 5.6: Tests the live calculation with IQ 100
# 2026-12-26 22:03 CET: Claude Opus 5.6: Expects the new symbol of sliding supports
# 2026-12-26 23:43 CET: Claude Opus 5.6: Names second- and third-order theory instead of P-Delta
# 2026-12-26 23:56 CET: Claude Opus 5.6: Calculates like IQ 100 only in the plane if IQ 100 is chosen

import json
import math
import os
import re
import sys
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

import pytest
from PySide6.QtCore import QPoint, QPointF, QProcess, Qt
from PySide6.QtGui import QColor, QDesktopServices, QIcon, QPixmap, QWheelEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QGraphicsEllipseItem,
    QGraphicsLineItem,
    QGraphicsPolygonItem,
    QGraphicsRectItem,
    QGraphicsSimpleTextItem,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMenu,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QSplitter,
    QTableView,
    QTextBrowser,
)

from myfem.beam_results import read_beam_results
from myfem.buckling_results import read_vibrations
from myfem.gui import __main__ as gui_main
from myfem.gui.__main__ import (
    _APPLICATION_ICON,
    _configure_wayland_textinput_logging,
)
from myfem.gui.main_window import (
    MainWindow,
    _renamed_section,
    _script_token,
)
from myfem.gui.number_field import FormulaSpinBox
from myfem.pynite_export import generate_and_run
from myfem.script import compile_commands, write_model
from myfem.updater import RELEASE_PAGE, Release
from myfem.versioning import FORMAT_VERSION

REFERENCE_SCRIPT = (
    Path(__file__).parent
    / "reference"
    / "simply_supported_beam"
    / "simply_supported_beam_heb300.mfs"
)


def test_wayland_textinput_filter_respects_existing_rules(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-0")
    monkeypatch.setenv("QT_LOGGING_RULES", "qt.qml.*=false")

    _configure_wayland_textinput_logging()

    assert os.environ["QT_LOGGING_RULES"] == (
        "qt.qml.*=false;qt.qpa.wayland.textinput.warning=false"
    )

    monkeypatch.setenv("QT_LOGGING_RULES", "qt.qpa.wayland.textinput.warning=true")
    _configure_wayland_textinput_logging()
    assert os.environ["QT_LOGGING_RULES"] == "qt.qpa.wayland.textinput.warning=true"


@pytest.fixture(scope="session")
def qapp() -> QApplication:
    return QApplication.instance() or QApplication([])


def test_application_icon_has_small_and_large_sizes(qapp: QApplication) -> None:
    sizes = {size.width() for size in QIcon(str(_APPLICATION_ICON)).availableSizes()}
    assert {16, 32, 48, 256} <= sizes
    # GNOME only recognizes SVG files by a tag near their start.
    start = _APPLICATION_ICON.with_suffix(".svg").read_bytes()[:256]
    assert b"<svg" in start


def test_window_belongs_to_the_installed_desktop_entry(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Without this name, Wayland shows a generic icon.
    monkeypatch.setattr(gui_main, "QApplication", lambda _arguments: qapp)
    monkeypatch.setattr(QApplication, "exec", lambda *_: 0)
    monkeypatch.setattr(MainWindow, "show", lambda _window: None)
    monkeypatch.setattr(sys, "argv", ["myfem"])
    assert gui_main.main() == 0
    installer = Path(__file__).parents[1] / "packaging" / "install-ubuntu-mfs.sh"
    name = qapp.desktopFileName()
    assert f"/{name}.desktop" in installer.read_text(encoding="utf-8")


def test_gui_command_is_saved_and_generates_json(
    qapp: QApplication, tmp_path: Path
) -> None:
    window = MainWindow()
    window.command_input.setText("node N1 x=0 z=0")

    QTest.mouseClick(window.add_button, Qt.MouseButton.LeftButton)

    script_path = tmp_path / "model.mfs"
    assert window._save_to(script_path)
    saved_lines = script_path.read_text(encoding="utf-8").splitlines()
    display_version = FORMAT_VERSION.split("_", maxsplit=1)[0]
    assert saved_lines[0] == (f"# Created with MyFEM GUI version {display_version}")
    assert saved_lines[1].startswith("# Created: ")
    assert saved_lines[2] == "model 2D xz x=right z=down"
    assert saved_lines[3] == "node N1 x=0 z=0"

    output_path = script_path.with_suffix(".json")
    assert output_path.is_file()
    data = json.loads(output_path.read_text(encoding="utf-8"))
    assert data["nodes"] == [{"id": "N1", "x": 0.0, "y": 0.0, "z": 0.0}]
    assert window.script_editor.toPlainText().splitlines() == saved_lines
    window.close()


def test_gui_saves_2d_xz_declaration_as_3d_xz_model(
    qapp: QApplication, tmp_path: Path
) -> None:
    window = MainWindow()
    window.script_editor.setPlainText("model 2D xz x=right z=down\nnode N1 x=0 z=0\n")
    script_path = tmp_path / "2d-model.mfs"

    assert window._save_to(script_path)
    saved_script = script_path.read_text(encoding="utf-8")
    assert "model 2D xz x=right z=down" in saved_script.splitlines()
    model = json.loads(script_path.with_suffix(".json").read_text(encoding="utf-8"))
    assert model["dimension"] == 3
    assert model["view_plane"] == "xz"
    assert model["nodes"] == [{"id": "N1", "x": 0.0, "y": 0.0, "z": 0.0}]
    window.close()


def test_open_script_path_loads_existing_file(
    qapp: QApplication, tmp_path: Path
) -> None:
    script_path = tmp_path / "existing.mfs"
    script_path.write_text(
        "node N1 x=0 z=0\n",
        encoding="utf-8",
    )
    window = MainWindow()

    assert window.open_script_path(script_path)
    assert window.current_script == script_path
    assert window.script_editor.toPlainText() == "node N1 x=0 z=0\n"
    assert not window._new_model
    window.close()


def test_open_json_imports_model_when_matching_script_is_missing(
    qapp: QApplication, tmp_path: Path
) -> None:
    source_path = REFERENCE_SCRIPT.with_suffix(".json")
    json_path = tmp_path / "imported.json"
    json_path.write_text(source_path.read_text(encoding="utf-8"), encoding="utf-8")
    window = MainWindow()

    assert window.open_script_path(json_path)
    imported_model = compile_commands(window.script_editor.toPlainText())
    source_model = json.loads(json_path.read_text(encoding="utf-8"))
    assert imported_model == source_model
    assert window.current_script == json_path.with_suffix(".mfs")
    assert not window.current_script.exists()
    window.close()


def test_open_json_prefers_matching_script(qapp: QApplication, tmp_path: Path) -> None:
    json_path = tmp_path / "existing.json"
    json_path.write_text("{}", encoding="utf-8")
    script_path = json_path.with_suffix(".mfs")
    script_path.write_text("node N1 x=0 z=0\n", encoding="utf-8")
    window = MainWindow()

    assert window.open_script_path(json_path)
    assert window.current_script == script_path
    assert window.script_editor.toPlainText() == "node N1 x=0 z=0\n"
    window.close()


def test_gui_exports_current_model_to_teddy_dat(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    destination = tmp_path / "geometry.dat"
    window = MainWindow()
    window.script_editor.setPlainText(
        "model 3D xz x=right z=down\nnode N1 x=0 z=0\nnode N2 x=4 z=1\nbeam B1 N1 N2\n"
    )
    monkeypatch.setattr(
        QFileDialog,
        "getSaveFileName",
        lambda *args: (str(destination), ""),
    )
    monkeypatch.setattr(
        QMessageBox, "warning", lambda *args: QMessageBox.StandardButton.Ok
    )

    assert window.export_teddy_dat()
    exported = destination.read_text(encoding="utf-8")
    assert "KNOT 1 X 0 Y 0 Z 0 $ N1" in exported
    assert "STAB NR 1 KA 1 KE 2 QNR 1" in exported
    assert "+PROG AQUA" in exported
    assert "verified independently" in exported
    window.close()


def test_open_dialog_starts_at_recent_file_parent(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    existing_parent = tmp_path / "existing"
    existing_parent.mkdir()
    missing_parent = existing_parent / "missing"
    config_path = tmp_path / "config.toml"
    window = MainWindow(config_path=config_path)
    window._user_config.recent_files = [str(missing_parent / "old.mfs")]
    selected_directory: list[str] = []
    selected_filters: list[str] = []

    def cancel_open_dialog(*args: object) -> tuple[str, str]:
        selected_directory.append(str(args[2]))
        selected_filters.append(str(args[3]))
        return "", ""

    monkeypatch.setattr(QFileDialog, "getOpenFileName", cancel_open_dialog)
    window.open_script()

    assert selected_directory == [str(existing_parent)]
    assert selected_filters == [
        "MyFEM scripts (*.mfs);;MyFEM files (*.mfs *.json);;IQ 100 files (*.esw);;All files (*)"
    ]
    window.close()


def test_new_models_are_saved_next_to_the_last_file(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = MainWindow(config_path=tmp_path / "config.toml")
    window._user_config.recent_files = [str(tmp_path / "missing" / "old.mfs")]
    suggested_paths: list[Path] = []

    def cancel_save_dialog(*args: object) -> tuple[str, str]:
        suggested_paths.append(Path(str(args[2])))
        return "", ""

    monkeypatch.setattr(QFileDialog, "getSaveFileName", cancel_save_dialog)
    window.save_script_as()
    assert suggested_paths[0].parent == tmp_path
    assert not (tmp_path / "missing").exists()
    window.close()


def test_preferences_show_the_settings_file(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config_path = tmp_path / "config.toml"
    # The default directory of earlier versions is ignored and then removed.
    config_path.write_text(
        '[user_files]\ndirectory_mode = "absolute"\ndirectory = "/old"\n'
        '[results]\ndimension = "3D"\n',
        encoding="utf-8",
    )
    window = MainWindow(config_path=config_path)
    opened: list[str] = []
    monkeypatch.setattr(
        QDesktopServices, "openUrl", lambda url: opened.append(url.toLocalFile())
    )

    def inspect_preferences(dialog: QDialog) -> QDialog.DialogCode:
        location = dialog.findChild(QLineEdit, "settings_path")
        assert location.text() == str(config_path)
        assert location.isReadOnly()
        dialog.findChild(QPushButton, "open_settings_folder").click()
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", inspect_preferences)
    window.show_preferences()
    assert [Path(path) for path in opened] == [tmp_path]
    text = config_path.read_text(encoding="utf-8")
    assert "directory" not in text
    assert 'dimension = "3D"' in text
    window.close()


def test_saving_an_opened_script_does_not_add_new_file_metadata(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    script_path = tmp_path / "existing.mfs"
    original = "node N1 x=0 z=0"
    script_path.write_text(original, encoding="utf-8")
    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        lambda *_args: (str(script_path), ""),
    )
    window = MainWindow()

    window.open_script()
    assert not window._new_model
    assert window._save_to(script_path)

    saved = script_path.read_text(encoding="utf-8")
    assert saved == f"{original}\n"
    assert "# Created with MyFEM GUI" not in saved
    window.close()


def test_new_model_suggests_timestamped_mfs_filename(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    suggested_paths: list[str] = []

    def cancel_save_dialog(*args: object) -> tuple[str, str]:
        suggested_paths.append(str(args[2]))
        return "", ""

    monkeypatch.setattr(QFileDialog, "getSaveFileName", cancel_save_dialog)
    window = MainWindow()

    assert not window.save_script_as()
    assert re.fullmatch(
        r"MyFEM-Model-\d{4}-\d{2}-\d{2}_\d{2}_\d{2}\.mfs",
        Path(suggested_paths[0]).name,
    )
    window.close()


def test_toolbar_icons_load_and_new_clears_document(
    qapp: QApplication, tmp_path: Path
) -> None:
    window = MainWindow()
    window.current_script = tmp_path / "existing.mfs"
    window.script_editor.setPlainText("node N1 x=0 y=0 z=0")
    window.command_input.setText("node N2 x=1 y=0 z=0")
    window.script_editor.document().setModified(False)

    assert window.toolBarArea(window.file_toolbar) == Qt.ToolBarArea.TopToolBarArea
    for action in (
        window.new_action,
        window.open_action,
        window.save_action,
        window.undo_action,
        window.redo_action,
        window.select_action,
        window.add_node_action,
        window.add_beam_action,
        window.add_support_action,
        window.add_load_action,
        window.manage_materials_action,
        window.manage_sections_action,
        window.calculate_action,
    ):
        assert not action.icon().isNull()
        assert window.file_toolbar.widgetForAction(action) is not None
    actions = window.file_toolbar.actions()
    assert actions[:13] == [
        window.new_action,
        window.open_action,
        window.save_action,
        window.undo_action,
        window.redo_action,
        window.select_action,
        window.add_node_action,
        window.add_beam_action,
        window.add_support_action,
        window.add_load_action,
        window.manage_materials_action,
        window.manage_sections_action,
        window.calculate_action,
    ]
    assert actions[13].isSeparator()
    assert window.file_toolbar.widgetForAction(actions[14]) is window.result_n_button
    assert window.file_toolbar.widgetForAction(actions[15]) is window.result_v_button
    assert window.file_toolbar.widgetForAction(actions[16]) is window.result_m_button

    window.new_action.trigger()

    assert window.script_editor.toPlainText() == ""
    assert window.command_input.text() == ""
    assert window.current_script is None
    assert window._new_model
    assert not window.script_editor.document().isModified()

    new_script_path = tmp_path / "new_model.mfs"
    assert window._save_to(new_script_path)
    model = json.loads(new_script_path.with_suffix(".json").read_text(encoding="utf-8"))
    assert model["nodes"] == []
    window.close()


def test_undo_toolbar_action_reverts_a_recorded_command(qapp: QApplication) -> None:
    window = MainWindow()
    assert not window.undo_action.isEnabled()

    assert window._append_model_command("node N1 x=0 y=0 z=0", "Could not add node")
    assert window.script_editor.toPlainText() == "node N1 x=0 y=0 z=0"
    assert window.undo_action.isEnabled()

    window.undo_action.trigger()

    assert window.script_editor.toPlainText() == ""
    assert not window.undo_action.isEnabled()
    assert not window.script_editor.document().isModified()
    window.close()


def test_toolbar_dialogs_append_complete_model_commands(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = MainWindow()

    def accept_dialog(dialog: QDialog) -> QDialog.DialogCode:
        dialog_name = dialog.objectName()
        if dialog_name == "add_node_dialog":
            y_field = dialog.findChild(QDoubleSpinBox, "node_y")
            assert y_field is not None
            assert not y_field.isReadOnly()
            if window.script_editor.toPlainText():
                x_field = dialog.findChild(QDoubleSpinBox, "node_x")
                assert x_field is not None
                x_field.setValue(8)
                y_field.setValue(0.5)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", accept_dialog)
    window.add_node()
    window.add_node()
    window.add_beam()
    window.add_support()
    window.add_distributed_load()

    assert window.script_editor.toPlainText().splitlines() == [
        "node N1 x=0 y=0 z=0",
        "node N2 x=8 y=0.5 z=0",
        "beam B1 N1 N2",
        "support N1 DX=true DY=true DZ=true RX=true RY=false RZ=true",
        "load distributed B1 value_start=10000 value_end=10000",
    ]
    window.script_editor.document().setModified(False)
    window.close()


def test_partial_distributed_load_writes_only_non_default_positions(
    qapp: QApplication,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    window = MainWindow()
    window.script_editor.setPlainText("node N1 x=0 z=0\nnode N2 x=8 z=0\nbeam B1 N1 N2")

    def accept_partial_load(dialog: QDialog) -> QDialog.DialogCode:
        start = dialog.findChild(QDoubleSpinBox, "load_position_start")
        end = dialog.findChild(QDoubleSpinBox, "load_position_end")
        assert start is not None
        assert end is not None
        start.setValue(1.25)
        end.setValue(7.5)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", accept_partial_load)
    window.add_load()

    assert window.script_editor.toPlainText().splitlines()[-1] == (
        "load distributed B1 value_start=10000 value_end=10000 "
        "position_start=1.25 position_end=7.5"
    )
    window.script_editor.document().setModified(False)
    window.close()


def test_edited_distributed_load_uses_selected_beam_length(
    qapp: QApplication,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    window = MainWindow()
    window.script_editor.setPlainText(
        "node N1 x=0 z=0\n"
        "node N2 x=8 z=0\n"
        "node N3 x=12 z=0\n"
        "beam B1 N1 N2\n"
        "beam B2 N1 N3\n"
        "load distributed B1 direction=FZ value_start=1000 value_end=1000 "
        "position_start=0 position_end=8 case=default"
    )

    def accept_edit(dialog: QDialog) -> QDialog.DialogCode:
        beam = dialog.findChild(QComboBox, "edit_load_beam")
        end = dialog.findChild(QDoubleSpinBox, "edit_load_position_end")
        assert beam is not None
        assert end is not None
        beam.setCurrentText("B2")
        end.setValue(12)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", accept_edit)
    window.edit_distributed_load(0)

    assert window.script_editor.toPlainText().splitlines()[-1] == (
        "load distributed B2 direction=FZ value_start=1000 value_end=1000"
    )
    window.script_editor.document().setModified(False)
    window.close()


def test_edit_distributed_load_keeps_implicit_fz_omitted(
    qapp: QApplication,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    window = MainWindow()
    window.script_editor.setPlainText(
        "node N1 x=0 z=0\n"
        "node N2 x=8 z=0\n"
        "beam B1 N1 N2\n"
        "load distributed B1 value_start=1000 value_end=1000"
    )
    monkeypatch.setattr(QDialog, "exec", lambda _dialog: QDialog.DialogCode.Accepted)

    window.edit_distributed_load(0)

    assert window.script_editor.toPlainText().splitlines()[-1] == (
        "load distributed B1 value_start=1000 value_end=1000"
    )
    window.script_editor.document().setModified(False)
    window.close()


@pytest.mark.parametrize(
    ("load_type", "direction", "expected_prefix"),
    (
        ("node", "MY", "load node N1 direction=MY"),
        ("node", "FY", "load node N1 direction=FY"),
        ("point", "MY", "load point B1 direction=MY"),
        ("point", "MZ", "load point B1 direction=MZ"),
        ("distributed", "FZ", "load distributed B1 value_start=10000"),
        ("distributed", "FX", "load distributed B1 direction=FX"),
        ("distributed", "FY", "load distributed B1 direction=FY"),
    ),
)
def test_load_dialog_selects_nodal_point_and_distributed_loads(
    qapp: QApplication,
    monkeypatch: pytest.MonkeyPatch,
    load_type: str,
    direction: str,
    expected_prefix: str,
) -> None:
    window = MainWindow()
    window.script_editor.setPlainText("node N1 x=0 z=0\nnode N2 x=8 z=0\nbeam B1 N1 N2")

    def accept_load_dialog(dialog: QDialog) -> QDialog.DialogCode:
        type_combo = dialog.findChild(QComboBox, "load_type")
        direction_combo = dialog.findChild(QComboBox, "load_direction")
        assert type_combo is not None
        assert direction_combo is not None
        type_combo.setCurrentIndex(type_combo.findData(load_type))
        directions = [
            direction_combo.itemText(index) for index in range(direction_combo.count())
        ]
        assert ("MY" in directions) == (load_type != "distributed")
        direction_combo.setCurrentText(direction)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", accept_load_dialog)
    window.add_load()

    command = window.script_editor.toPlainText().splitlines()[-1]
    assert command.startswith(expected_prefix)
    if load_type == "point":
        assert "case=default" not in command
    assert compile_commands(window.script_editor.toPlainText())["loads"]
    window.script_editor.document().setModified(False)
    window.close()


def test_model_toolbar_icons_use_left_click_for_graphics_and_right_for_dialogs(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = MainWindow()
    window.show()
    qapp.processEvents()
    dialog_requests: list[str] = []
    monkeypatch.setattr(window, "add_node", lambda: dialog_requests.append("node"))
    monkeypatch.setattr(window, "add_beam", lambda: dialog_requests.append("beam"))

    node_icon = window.file_toolbar.widgetForAction(window.add_node_action)
    beam_icon = window.file_toolbar.widgetForAction(window.add_beam_action)
    assert node_icon is not None
    assert beam_icon is not None

    QTest.mouseClick(node_icon, Qt.MouseButton.LeftButton)
    assert window.canvas_2d.mode == "node"
    assert dialog_requests == []
    QTest.mouseClick(node_icon, Qt.MouseButton.RightButton)
    assert dialog_requests == ["node"]

    QTest.mouseClick(beam_icon, Qt.MouseButton.LeftButton)
    assert window.canvas_2d.mode == "beam"
    QTest.mouseClick(beam_icon, Qt.MouseButton.RightButton)
    assert dialog_requests == ["node", "beam"]

    window.close()


def test_2d_canvas_adds_snapped_nodes_and_beam(qapp: QApplication) -> None:
    window = MainWindow()
    window.show()
    qapp.processEvents()

    node_icon = window.file_toolbar.widgetForAction(window.add_node_action)
    assert node_icon is not None
    QTest.mouseClick(node_icon, Qt.MouseButton.LeftButton)
    for x, z in ((1.24, -0.74), (4.1, -0.24)):
        position = window.canvas_2d.mapFromScene(QPointF(x * 30, z * 30))
        QTest.mouseClick(
            window.canvas_2d.viewport(), Qt.MouseButton.LeftButton, pos=position
        )

    beam_icon = window.file_toolbar.widgetForAction(window.add_beam_action)
    assert beam_icon is not None
    QTest.mouseClick(beam_icon, Qt.MouseButton.LeftButton)
    for x, z in ((1.0, -0.5), (4.0, 0.0)):
        position = window.canvas_2d.mapFromScene(QPointF(x * 30, z * 30))
        QTest.mouseClick(
            window.canvas_2d.viewport(), Qt.MouseButton.LeftButton, pos=position
        )

    assert window.script_editor.toPlainText().splitlines() == [
        "node N1 x=1 y=0 z=-0.5",
        "node N2 x=4 y=0 z=0",
        "beam B1 N1 N2",
    ]
    window.script_editor.document().setModified(False)
    window.close()


def test_2d_canvas_beam_adds_end_nodes_to_empty_model(
    qapp: QApplication,
) -> None:
    window = MainWindow()
    window.show()
    qapp.processEvents()

    beam_icon = window.file_toolbar.widgetForAction(window.add_beam_action)
    assert beam_icon is not None
    QTest.mouseClick(beam_icon, Qt.MouseButton.LeftButton)

    for x, z in ((1.24, -0.74), (4.1, -0.24)):
        position = window.canvas_2d.mapFromScene(QPointF(x * 30, z * 30))
        QTest.mouseClick(
            window.canvas_2d.viewport(),
            Qt.MouseButton.LeftButton,
            pos=position,
        )

    assert window.script_editor.toPlainText().splitlines() == [
        "node N1 x=1 y=0 z=-0.5",
        "node N2 x=4 y=0 z=0",
        "beam B1 N1 N2",
    ]
    window.script_editor.document().setModified(False)
    window.close()


def test_2d_canvas_beam_uses_double_node_snap_radius(
    qapp: QApplication,
) -> None:
    window = MainWindow()
    window.show()
    qapp.processEvents()
    window.script_editor.setPlainText("node N1 x=0 z=0\nnode N2 x=4 z=0\n")
    qapp.processEvents()

    beam_icon = window.file_toolbar.widgetForAction(window.add_beam_action)
    assert beam_icon is not None
    QTest.mouseClick(beam_icon, Qt.MouseButton.LeftButton)

    for x, z in ((0.7, 0.2), (3.3, -0.2)):
        position = window.canvas_2d.mapFromScene(QPointF(x * 30, z * 30))
        QTest.mouseClick(
            window.canvas_2d.viewport(),
            Qt.MouseButton.LeftButton,
            pos=position,
        )

    assert window.script_editor.toPlainText().splitlines() == [
        "node N1 x=0 z=0",
        "node N2 x=4 z=0",
        "beam B1 N1 N2",
    ]
    window.script_editor.document().setModified(False)
    window.close()


def test_2d_canvas_beam_creates_node_when_outside_existing_snap_radius(
    qapp: QApplication,
) -> None:
    window = MainWindow()
    window.show()
    qapp.processEvents()
    window.script_editor.setPlainText("node N1 x=0 z=0\nnode N2 x=4 z=0\n")
    qapp.processEvents()

    beam_icon = window.file_toolbar.widgetForAction(window.add_beam_action)
    assert beam_icon is not None
    QTest.mouseClick(beam_icon, Qt.MouseButton.LeftButton)

    for x, z in ((1.24, -0.74), (4.1, -0.24)):
        position = window.canvas_2d.mapFromScene(QPointF(x * 30, z * 30))
        QTest.mouseClick(
            window.canvas_2d.viewport(),
            Qt.MouseButton.LeftButton,
            pos=position,
        )

    assert window.script_editor.toPlainText().splitlines() == [
        "node N1 x=0 z=0",
        "node N2 x=4 z=0",
        "node N3 x=1 y=0 z=-0.5",
        "beam B1 N3 N2",
    ]
    window.script_editor.document().setModified(False)
    window.close()


def test_2d_canvas_zooms_with_mouse_wheel(qapp: QApplication) -> None:
    window = MainWindow()
    window.show()
    qapp.processEvents()
    canvas = window.canvas_2d
    initial_scale = canvas.zoom
    local_position = QPointF(canvas.viewport().rect().center())
    global_position = QPointF(canvas.viewport().mapToGlobal(local_position.toPoint()))

    def send_wheel(delta: int) -> None:
        event = QWheelEvent(
            local_position,
            global_position,
            QPoint(),
            QPoint(0, delta),
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
            Qt.ScrollPhase.ScrollUpdate,
            False,
        )
        QApplication.sendEvent(canvas.viewport(), event)
        assert event.isAccepted()

    send_wheel(120)
    zoomed_scale = canvas.zoom
    assert zoomed_scale > initial_scale

    send_wheel(-120)
    assert canvas.zoom == pytest.approx(initial_scale)
    window.close()


def test_adding_node_on_beam_prompts_and_splits_undoably(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = "node N1 x=0 y=0 z=0\nnode N2 x=4 y=0 z=0\nbeam B1 N1 N2"
    window = MainWindow()
    window.script_editor.setPlainText(source)
    window.script_editor.document().setModified(False)
    window.show()
    qapp.processEvents()
    questions: list[str] = []

    def confirm_split(dialog: QDialog) -> QDialog.DialogCode:
        assert dialog.objectName() == "split_beam_dialog"
        question = dialog.findChild(QLabel, "split_beam_question")
        yes_button = dialog.findChild(QPushButton, "split_beam_yes")
        no_button = dialog.findChild(QPushButton, "split_beam_no")
        button_row = dialog.findChild(QHBoxLayout, "split_beam_button_row")
        assert question is not None
        assert yes_button is not None
        assert no_button is not None
        assert button_row is not None
        assert button_row.itemAt(1).widget() is yes_button
        assert button_row.itemAt(2).widget() is no_button
        assert yes_button.isDefault()
        questions.append(question.text())
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", confirm_split)
    node_icon = window.file_toolbar.widgetForAction(window.add_node_action)
    assert node_icon is not None
    QTest.mouseClick(node_icon, Qt.MouseButton.LeftButton)
    node_position = window.canvas_2d.mapFromScene(QPointF(60, 0))
    QTest.mouseClick(
        window.canvas_2d.viewport(), Qt.MouseButton.LeftButton, pos=node_position
    )

    assert len(questions) == 1
    assert "B1" in questions[0]
    assert window.script_editor.toPlainText().splitlines() == [
        "node N1 x=0 y=0 z=0",
        "node N2 x=4 y=0 z=0",
        "node N3 x=2 y=0 z=0",
        "beam B1a N1 N3",
        "beam B1b N3 N2",
    ]
    model = compile_commands(window.script_editor.toPlainText())
    assert [beam["id"] for beam in model["beams"]] == ["B1a", "B1b"]

    window.undo_action.trigger()
    assert window.script_editor.toPlainText() == source
    assert not window.script_editor.document().isModified()
    window.close()


def test_declining_beam_split_adds_only_the_node(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = MainWindow()
    window.script_editor.setPlainText(
        "node N1 x=0 y=0 z=0\nnode N2 x=4 y=0 z=0\nbeam B1 N1 N2"
    )
    window.script_editor.document().setModified(False)
    monkeypatch.setattr(
        QDialog,
        "exec",
        lambda _dialog: QDialog.DialogCode.Rejected,
    )

    window._record_new_node("N3", 2, 0, "node N3 x=2 y=0 z=0")

    assert window.script_editor.toPlainText().splitlines() == [
        "node N1 x=0 y=0 z=0",
        "node N2 x=4 y=0 z=0",
        "beam B1 N1 N2",
        "node N3 x=2 y=0 z=0",
    ]
    window.script_editor.document().setModified(False)
    window.close()


def test_node_context_menu_deletes_node_and_connected_model_objects(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = (
        "node N1 x=0 z=0\n"
        "node N2 x=4 z=0\n"
        "beam B1 N1 N2\n"
        "load distributed B1 direction=FZ value_start=1 value_end=1 "
        "position_start=0 position_end=4 case=default\n"
        "support N1 DX=true DZ=true RY=false"
    )
    window = MainWindow()
    window.script_editor.setPlainText(source)
    window.script_editor.document().setModified(False)
    window.show()
    qapp.processEvents()

    def delete_from_menu(menu: QMenu, _position: object) -> None:
        action = next(
            action
            for action in menu.actions()
            if action.objectName() == "delete_node_context_action"
        )
        assert action.text() == "Delete node"
        action.trigger()

    monkeypatch.setattr(window, "_execute_context_menu", delete_from_menu)
    node_position = window.canvas_2d.mapFromScene(QPointF(0, 0))
    QTest.mouseClick(
        window.canvas_2d.viewport(), Qt.MouseButton.RightButton, pos=node_position
    )

    model = compile_commands(window.script_editor.toPlainText())
    assert [node["id"] for node in model["nodes"]] == ["N2"]
    assert model["beams"] == []
    assert model["loads"] == []
    assert model["supports"] == []
    window.undo_action.trigger()
    assert window.script_editor.toPlainText() == source
    window.script_editor.document().setModified(False)
    window.close()


def test_node_context_menu_creates_or_edits_support_at_that_node(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = MainWindow()
    window.script_editor.setPlainText("node N1 x=0 z=0")
    window.script_editor.document().setModified(False)
    window.show()
    qapp.processEvents()
    support_actions: list[str] = []

    def create_support_from_menu(menu: QMenu, _position: object) -> None:
        action = next(
            action
            for action in menu.actions()
            if action.objectName() == "support_context_action"
        )
        support_actions.append(action.text())
        action.trigger()

    def accept_support_dialog(dialog: QDialog) -> QDialog.DialogCode:
        if dialog.objectName() == "add_support_dialog":
            node = dialog.findChild(QComboBox, "support_node")
            assert node is not None
            assert node.currentText() == "N1"
        else:
            assert dialog.objectName() == "edit_support_dialog"
            ry = dialog.findChild(QCheckBox, "edit_support_ry")
            assert ry is not None
            ry.setChecked(True)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(window, "_execute_context_menu", create_support_from_menu)
    monkeypatch.setattr(QDialog, "exec", accept_support_dialog)
    node_position = window.canvas_2d.mapFromScene(QPointF(0, 0))
    QTest.mouseClick(
        window.canvas_2d.viewport(), Qt.MouseButton.RightButton, pos=node_position
    )
    QTest.mouseClick(
        window.canvas_2d.viewport(), Qt.MouseButton.RightButton, pos=node_position
    )

    assert support_actions == ["Add support", "Edit support"]
    assert window.script_editor.toPlainText().splitlines() == [
        "node N1 x=0 z=0",
        "support N1 DX=true DZ=true RY=true",
    ]
    window.script_editor.document().setModified(False)
    window.close()


def test_editing_support_with_all_restraints_free_removes_it(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = "model 3D xz x=right z=down\nnode N1 x=0 z=0\nsupport N1 DX=true DZ=true RY=false"
    window = MainWindow()
    window.script_editor.setPlainText(original)
    window.script_editor.document().setModified(False)

    def release_support(dialog: QDialog) -> QDialog.DialogCode:
        assert dialog.objectName() == "edit_support_dialog"
        for field_name in (
            "edit_support_dx",
            "edit_support_dy",
            "edit_support_dz",
            "edit_support_rx",
            "edit_support_ry",
            "edit_support_rz",
        ):
            field = dialog.findChild(QCheckBox, field_name)
            assert field is not None
            field.setChecked(False)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", release_support)
    window.edit_support("N1")

    assert (
        window.script_editor.toPlainText()
        == "model 3D xz x=right z=down\nnode N1 x=0 z=0"
    )
    window.undo_action.trigger()
    assert window.script_editor.toPlainText() == original
    window.script_editor.document().setModified(False)
    window.close()


def test_adding_support_with_all_restraints_free_adds_nothing(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = MainWindow()
    window.script_editor.setPlainText("model 3D xz x=right z=down\nnode N1 x=0 z=0")
    window.script_editor.document().setModified(False)

    def accept_unrestrained_support(dialog: QDialog) -> QDialog.DialogCode:
        assert dialog.objectName() == "add_support_dialog"
        for field_name in (
            "support_dx",
            "support_dy",
            "support_dz",
            "support_rx",
            "support_ry",
            "support_rz",
        ):
            field = dialog.findChild(QCheckBox, field_name)
            assert field is not None
            field.setChecked(False)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", accept_unrestrained_support)
    window.add_support("N1")

    assert (
        window.script_editor.toPlainText()
        == "model 3D xz x=right z=down\nnode N1 x=0 z=0"
    )
    assert not window.undo_action.isEnabled()
    window.close()


def test_saving_identical_duplicate_supports_removes_duplicate(
    qapp: QApplication, tmp_path: Path
) -> None:
    window = MainWindow()
    window._new_model = False
    window.script_editor.setPlainText(
        "node N1 x=0 z=0\n"
        "support N1 DX=true DZ=true RY=false\n"
        "support N1 DX=true DY=true DZ=true RX=true RY=false RZ=true"
    )
    path = tmp_path / "duplicate_support.mfs"

    assert window._save_to(path)

    assert path.read_text(encoding="utf-8").splitlines() == [
        "node N1 x=0 z=0",
        "support N1 DX=true DZ=true RY=false",
    ]
    assert (
        window.script_editor.toPlainText().splitlines()
        == path.read_text(encoding="utf-8").splitlines()
    )
    window.close()


@pytest.mark.parametrize(
    ("choice", "expected_support"),
    (
        (
            QMessageBox.StandardButton.Yes,
            "support N1 DX=true DZ=false RY=false",
        ),
        (
            QMessageBox.StandardButton.No,
            "support N1 DX=true DZ=true RY=false",
        ),
    ),
)
def test_saving_conflicting_supports_prompts_to_replace_or_keep(
    qapp: QApplication,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    choice: QMessageBox.StandardButton,
    expected_support: str,
) -> None:
    window = MainWindow()
    window._new_model = False
    window.script_editor.setPlainText(
        "node N1 x=0 z=0\n"
        "support N1 DX=true DZ=true RY=false\n"
        "support N1 DX=true DZ=false RY=false"
    )
    path = tmp_path / "conflicting_support.mfs"
    questions: list[str] = []

    def answer_question(
        _parent: object,
        title: str,
        text: str,
        *_args: object,
    ) -> QMessageBox.StandardButton:
        questions.append(f"{title}: {text}")
        return choice

    monkeypatch.setattr(QMessageBox, "question", answer_question)

    assert window._save_to(path)

    assert len(questions) == 1
    assert expected_support in window.script_editor.toPlainText().splitlines()
    saved_supports = [
        line
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.startswith("support ")
    ]
    assert saved_supports == [expected_support]
    window.close()


@pytest.mark.parametrize(
    ("kind", "source", "choice", "expected_definition"),
    (
        (
            "node",
            ("node N1 x=0 z=0\nnode N2 x=1 z=0\nbeam B1 N1 N2\nnode N2 x=3 z=2"),
            QMessageBox.StandardButton.Yes,
            "node N2 x=3 z=2",
        ),
        (
            "node",
            ("node N1 x=0 z=0\nnode N2 x=1 z=0\nbeam B1 N1 N2\nnode N2 x=3 z=2"),
            QMessageBox.StandardButton.No,
            "node N2 x=1 z=0",
        ),
        (
            "beam",
            (
                "node N1 x=0 z=0\n"
                "node N2 x=1 z=0\n"
                "node N3 x=2 z=0\n"
                "beam B1 N1 N2\n"
                "beam B1 N2 N3"
            ),
            QMessageBox.StandardButton.Yes,
            "beam B1 N2 N3",
        ),
        (
            "beam",
            (
                "node N1 x=0 z=0\n"
                "node N2 x=1 z=0\n"
                "node N3 x=2 z=0\n"
                "beam B1 N1 N2\n"
                "beam B1 N2 N3"
            ),
            QMessageBox.StandardButton.No,
            "beam B1 N1 N2",
        ),
    ),
)
def test_saving_conflicting_nodes_and_beams_prompts_to_replace_or_keep(
    qapp: QApplication,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    kind: str,
    source: str,
    choice: QMessageBox.StandardButton,
    expected_definition: str,
) -> None:
    window = MainWindow()
    window._new_model = False
    window.script_editor.setPlainText(source)
    path = tmp_path / f"duplicate_{kind}.mfs"
    questions: list[str] = []

    def answer_question(
        _parent: object,
        title: str,
        text: str,
        *_args: object,
    ) -> QMessageBox.StandardButton:
        questions.append(f"{title}: {text}")
        return choice

    monkeypatch.setattr(QMessageBox, "question", answer_question)

    assert window._save_to(path)

    assert len(questions) == 1
    lines = window.script_editor.toPlainText().splitlines()
    assert lines.count(expected_definition) == 1
    assert sum(line.startswith(f"{kind} ") for line in lines) == (
        2 if kind == "node" else 1
    )
    assert path.read_text(encoding="utf-8").splitlines() == lines
    window.close()


def test_saving_identical_duplicate_nodes_and_beams_removes_duplicates(
    qapp: QApplication, tmp_path: Path
) -> None:
    window = MainWindow()
    window._new_model = False
    window.script_editor.setPlainText(
        "node N1 x=0 z=0\n"
        "node N1 x=0.0 y=0 z=0.0\n"
        "node N2 x=1 z=0\n"
        "beam B1 N1 N2\n"
        "beam B1 N1 N2 material=default section=default"
    )
    path = tmp_path / "identical_nodes_beams.mfs"

    assert window._save_to(path)

    lines = window.script_editor.toPlainText().splitlines()
    assert sum(line.startswith("node N1 ") for line in lines) == 1
    assert sum(line.startswith("beam B1 ") for line in lines) == 1
    assert path.read_text(encoding="utf-8").splitlines() == lines
    window.close()


def test_escape_returns_to_select_mode_from_focused_editor(
    qapp: QApplication,
) -> None:
    window = MainWindow()
    window.show()
    qapp.processEvents()

    node_icon = window.file_toolbar.widgetForAction(window.add_node_action)
    assert node_icon is not None
    QTest.mouseClick(node_icon, Qt.MouseButton.LeftButton)
    assert window.canvas_2d.mode == "node"

    QTest.keyClick(window.script_editor, Qt.Key.Key_Escape)

    assert window.canvas_2d.mode == "select"
    window.close()


def test_double_click_node_edits_coordinates_and_preserves_comment(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = MainWindow()
    window.script_editor.setPlainText(
        "node N1 x=0 y=0 z=0 # origin\n"
        "node N2 x=2 y=0 z=0\n"
        "beam B1 N1 N2 material=default section=default"
    )
    window.show()
    qapp.processEvents()
    warnings: list[tuple[str, str]] = []
    monkeypatch.setattr(
        QMessageBox,
        "warning",
        lambda _parent, title, text: warnings.append((title, text)),
    )

    def accept_edit(dialog: QDialog) -> QDialog.DialogCode:
        assert dialog.objectName() == "edit_node_dialog"
        x_field = dialog.findChild(QDoubleSpinBox, "edit_node_x")
        y_field = dialog.findChild(QDoubleSpinBox, "edit_node_y")
        z_field = dialog.findChild(QDoubleSpinBox, "edit_node_z")
        assert x_field is not None
        assert y_field is not None
        assert z_field is not None
        x_field.setValue(1.5)
        y_field.setValue(0.25)
        z_field.setValue(0.5)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", accept_edit)
    position = window.canvas_2d.mapFromScene(QPointF(0, 0))
    QTest.mouseDClick(
        window.canvas_2d.viewport(), Qt.MouseButton.LeftButton, pos=position
    )

    assert warnings == []
    assert window.script_editor.toPlainText().splitlines() == [
        "node N1 x=1.5 y=0.25 z=0.5 # origin",
        "node N2 x=2 y=0 z=0",
        "beam B1 N1 N2 material=default section=default",
    ]
    model = compile_commands(window.script_editor.toPlainText())
    assert model["nodes"][0]["x"] == pytest.approx(1.5)
    assert model["nodes"][0]["y"] == pytest.approx(0.25)
    assert model["nodes"][0]["z"] == pytest.approx(0.5)
    window.undo_action.trigger()
    assert window.script_editor.toPlainText().splitlines() == [
        "node N1 x=0 y=0 z=0 # origin",
        "node N2 x=2 y=0 z=0",
        "beam B1 N1 N2 material=default section=default",
    ]
    assert not window.script_editor.document().isModified()
    window.close()


def test_selecting_beam_and_support_highlights_each_object(
    qapp: QApplication,
) -> None:
    window = MainWindow()
    window.script_editor.setPlainText(
        "node N1 x=0 y=0 z=0\n"
        "node N2 x=2 y=0 z=0\n"
        "beam B1 N1 N2\n"
        "support N1 DX=true DY=true DZ=true RX=true RY=false RZ=true"
    )
    window.script_editor.document().setModified(False)
    window.show()
    qapp.processEvents()
    selections: list[tuple[str, str]] = []
    window.canvas_2d.object_selected.connect(
        lambda kind, identifier: selections.append((kind, identifier))
    )

    support_position = window.canvas_2d.mapFromScene(QPointF(0, 15))
    QTest.mouseClick(
        window.canvas_2d.viewport(), Qt.MouseButton.LeftButton, pos=support_position
    )
    assert selections[-1] == ("support", "N1")
    assert any(
        isinstance(item, QGraphicsLineItem) and item.pen().color().name() == "#e67700"
        for item in window.canvas_2d.scene().items()
    )

    beam_position = window.canvas_2d.mapFromScene(QPointF(30, 0))
    QTest.mouseClick(
        window.canvas_2d.viewport(), Qt.MouseButton.LeftButton, pos=beam_position
    )
    assert selections[-1] == ("beam", "B1")
    selected_beams = [
        item
        for item in window.canvas_2d.scene().items()
        if isinstance(item, QGraphicsLineItem)
        and item.pen().color().name() == "#e67700"
    ]
    assert len(selected_beams) == 1
    window.close()


def test_double_click_beam_edits_end_node_and_preserves_properties(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = MainWindow()
    window.script_editor.setPlainText(
        "material steel E=2.1e11 G=8.077e10 nu=0.3 rho=78500\n"
        "section custom A=0.01 I_yy=0.0001 I_zz=0.00005 I_T=0.000001\n"
        "node N1 x=0 y=0 z=0\n"
        "node N2 x=2 y=0 z=0\n"
        "node N3 x=4 y=0 z=0\n"
        "beam B1 N1 N2 material=steel section=custom # keep"
    )
    window.script_editor.document().setModified(False)
    window.show()
    qapp.processEvents()

    def accept_beam_edit(dialog: QDialog) -> QDialog.DialogCode:
        assert dialog.objectName() == "edit_beam_dialog"
        end_node = dialog.findChild(QComboBox, "edit_beam_end_node")
        material = dialog.findChild(QComboBox, "edit_beam_material")
        section = dialog.findChild(QComboBox, "edit_beam_section")
        assert end_node is not None
        assert material is not None
        assert section is not None
        assert material.currentText() == "steel"
        assert section.currentText() == "custom"
        end_node.setCurrentText("N3")
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", accept_beam_edit)
    beam_position = window.canvas_2d.mapFromScene(QPointF(30, 0))
    QTest.mouseDClick(
        window.canvas_2d.viewport(), Qt.MouseButton.LeftButton, pos=beam_position
    )

    assert window.script_editor.toPlainText().splitlines()[-1] == (
        "beam B1 N1 N3 material=steel section=custom # keep"
    )
    assert (
        compile_commands(window.script_editor.toPlainText())["beams"][0]["node_end"]
        == "N3"
    )
    window.script_editor.document().setModified(False)
    window.close()


def test_edit_beam_accepts_property_definitions_after_beam(
    qapp: QApplication,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    window = MainWindow()
    window.script_editor.setPlainText(
        "node N1 x=0 z=0\n"
        "node N2 x=8 z=0\n"
        "beam B1 N1 N2\n"
        "material Stahl_JK E=210E9 G=80770000000 nu=0.25 rho=78500\n"
        "section test_JK A=0.01491 I_yy=0.000252 I_zz=8.6e-05 I_T=2e-06"
    )

    def accept_beam_edit(dialog: QDialog) -> QDialog.DialogCode:
        material = dialog.findChild(QComboBox, "edit_beam_material")
        section = dialog.findChild(QComboBox, "edit_beam_section")
        assert material is not None
        assert section is not None
        material.setCurrentText("Stahl_JK")
        section.setCurrentText("test_JK")
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", accept_beam_edit)
    window.edit_beam("B1")

    model = compile_commands(window.script_editor.toPlainText())
    assert model["beams"][0]["material"] == "Stahl_JK"
    assert model["beams"][0]["section"] == "test_JK"
    lines = window.script_editor.toPlainText().splitlines()
    beam_index = next(
        index for index, line in enumerate(lines) if line.startswith("beam B1 ")
    )
    material_index = next(
        index
        for index, line in enumerate(lines)
        if line.startswith("material Stahl_JK ")
    )
    section_index = next(
        index for index, line in enumerate(lines) if line.startswith("section test_JK ")
    )
    assert material_index < beam_index
    assert section_index < beam_index
    window.script_editor.document().setModified(False)
    window.close()


def test_double_click_support_edits_2d_restraint_and_preserves_other_dofs(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = MainWindow()
    window.script_editor.setPlainText(
        "node N1 x=0 y=0 z=0\n"
        "support N1 DX=true DY=false DZ=true RX=false RY=true RZ=false # keep"
    )
    window.script_editor.document().setModified(False)
    window.show()
    qapp.processEvents()

    def accept_support_edit(dialog: QDialog) -> QDialog.DialogCode:
        assert dialog.objectName() == "edit_support_dialog"
        dz = dialog.findChild(QCheckBox, "edit_support_dz")
        assert dz is not None
        assert dz.isChecked()
        dz.setChecked(False)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", accept_support_edit)
    support_position = window.canvas_2d.mapFromScene(QPointF(0, 15))
    QTest.mouseDClick(
        window.canvas_2d.viewport(), Qt.MouseButton.LeftButton, pos=support_position
    )

    assert window.script_editor.toPlainText().splitlines()[-1] == (
        "support N1 DX=true DY=false DZ=false RX=false RY=true RZ=false # keep"
    )
    support = compile_commands(window.script_editor.toPlainText())["supports"][0]
    assert support["DZ"] is False
    assert support["DY"] is False
    assert support["RX"] is False
    assert support["RZ"] is False
    window.script_editor.document().setModified(False)
    window.close()


def test_beam_diagrams_are_parsed_from_output(
    qapp: QApplication, tmp_path: Path
) -> None:
    output_path = tmp_path / "model.out"
    output_path.write_text(
        "=== RESULTS: SLS ===\n"
        "--- Beam results ---\n"
        "B1:\n"
        "  N diagram: 0.00, -1.00, -2.00 kN\n"
        "  V diagram: 4.00, 3.00, 2.00 kN\n"
        "  M diagram: 0.00, 5.00, 0.00 kNm\n",
        encoding="utf-8",
    )

    diagrams = read_beam_results(output_path)["SLS"].diagrams
    assert diagrams["B1"]["N"] == [(0.0, 0.0), (1.0, -1.0), (2.0, -2.0)]
    assert diagrams["B1"]["V"][2] == (2.0, 2.0)
    assert diagrams["B1"]["M"][1] == (1.0, 5.0)


def test_result_diagram_buttons_are_checkable(qapp: QApplication) -> None:
    window = MainWindow()
    window._calculated_script_signature = window.script_editor.toPlainText()

    assert window.result_n_button.isCheckable()
    assert window.result_v_button.isCheckable()
    assert window.result_m_button.isCheckable()

    window.result_m_button.click()
    assert window.result_m_button.isChecked()
    assert not window.result_n_button.isChecked()
    assert not window.result_v_button.isChecked()
    window.result_m_button.click()
    assert not window.result_m_button.isChecked()
    assert window.canvas_2d._result_diagram is None
    window.close()


def test_selecting_result_diagram_calculates_when_needed(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = MainWindow()
    window.script_editor.setPlainText(
        "node N1 x=-8 z=2\nnode N2 x=0 z=2\nbeam B1 N1 N2\n"
    )
    calculation_requested = False

    def fake_calculate() -> bool:
        nonlocal calculation_requested
        calculation_requested = True
        window._calculated_script_signature = window.script_editor.toPlainText()
        window.canvas_2d.set_beam_diagrams(
            {"B1": {"N": [(float(index), 0.0) for index in range(11)]}}
        )
        return True

    monkeypatch.setattr(window, "calculate", fake_calculate)
    window.result_n_button.click()

    assert calculation_requested
    assert window.result_n_button.isChecked()
    window.close()


def test_result_diagram_handles_zero_values(qapp: QApplication) -> None:
    window = MainWindow()
    model = compile_commands(
        "node N1 x=-8 y=0 z=2\nnode N2 x=0 y=0 z=2\nbeam B1 N1 N2\n"
    )
    window.canvas_2d.set_model(model)
    window.canvas_2d.set_beam_diagrams(
        {"B1": {"N": [(float(index), 0.0) for index in range(11)]}}
    )
    window._calculated_script_signature = window.script_editor.toPlainText()

    window.result_n_button.click()
    assert window.result_n_button.isChecked()
    window.close()


def test_load_can_be_deleted_through_canvas_context_action(
    qapp: QApplication,
) -> None:
    window = MainWindow()
    window.script_editor.setPlainText(
        "node N1 x=0 y=0 z=0\n"
        "node N2 x=8 y=0 z=0\n"
        "beam B1 N1 N2\n"
        "load distributed B1 direction=FZ value_start=10000 "
        "value_end=10000 position_start=0 position_end=8 case=default"
    )
    window.delete_distributed_load(0)

    assert "load distributed" not in window.script_editor.toPlainText()
    window.script_editor.document().setModified(False)
    window.close()


def test_point_load_can_be_deleted_after_a_nodal_load(qapp: QApplication) -> None:
    window = MainWindow()
    window.script_editor.setPlainText(
        "node N1 x=0 z=0\n"
        "node N2 x=8 z=0\n"
        "beam B1 N1 N2\n"
        "load node N1 direction=MY value=1000 case=default\n"
        "load point B1 direction=MY value=500 position=4 case=default"
    )

    window.delete_distributed_load(1)

    loads = compile_commands(window.script_editor.toPlainText())["loads"]
    assert len(loads) == 1
    assert loads[0]["type"] == "node"
    window.script_editor.document().setModified(False)
    window.close()


@pytest.mark.parametrize(
    ("load_command", "load_index", "dialog_name", "value_name", "updated_value"),
    (
        (
            "load node N1 direction=FZ value=1000 case=default",
            0,
            "edit_nodal_load_dialog",
            "edit_nodal_load_value",
            2500.0,
        ),
        (
            "load point B1 direction=MY value=800 position=4 case=default",
            0,
            "edit_point_load_dialog",
            "edit_point_load_value",
            1200.0,
        ),
    ),
)
def test_nodal_and_point_loads_can_be_edited_through_canvas(
    qapp: QApplication,
    monkeypatch: pytest.MonkeyPatch,
    load_command: str,
    load_index: int,
    dialog_name: str,
    value_name: str,
    updated_value: float,
) -> None:
    window = MainWindow()
    window.script_editor.setPlainText(
        f"node N1 x=0 z=0\nnode N2 x=8 z=0\nbeam B1 N1 N2\n{load_command}"
    )

    def accept_edit_dialog(dialog: QDialog) -> QDialog.DialogCode:
        assert dialog.objectName() == dialog_name
        value = dialog.findChild(QDoubleSpinBox, value_name)
        assert value is not None
        value.setValue(updated_value)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", accept_edit_dialog)
    window.edit_load(load_index)

    loads = compile_commands(window.script_editor.toPlainText())["loads"]
    assert loads[0]["value"] == updated_value
    if dialog_name == "edit_point_load_dialog":
        point_line = next(
            line
            for line in window.script_editor.toPlainText().splitlines()
            if line.startswith("load point ")
        )
        assert point_line.endswith("case=default")
    window.script_editor.document().setModified(False)
    window.close()


def test_canvas_prefers_a_node_over_load_at_the_same_position(
    qapp: QApplication,
) -> None:
    window = MainWindow()
    model = compile_commands(
        "node N1 x=0 z=0\n"
        "node N2 x=8 z=0\n"
        "beam B1 N1 N2\n"
        "load node N1 direction=FZ value=1000 case=default"
    )
    window.canvas_2d.set_model(model)
    position = QPointF(0, 0)

    assert window.canvas_2d._object_at(position) == ("node", "N1")
    window.close()


def test_canvas_prefers_load_arrow_over_node_and_beam(
    qapp: QApplication,
) -> None:
    window = MainWindow()
    model = compile_commands(
        "node N1 x=0 z=0\n"
        "node N2 x=8 z=0\n"
        "beam B1 N1 N2\n"
        "load node N1 direction=FZ value=1000 case=default"
    )
    window.canvas_2d.set_model(model)
    position = QPointF(0, -24)

    assert window.canvas_2d._object_at(position) == ("load", "0")
    window.close()


def test_support_reactions_are_parsed_from_output(
    qapp: QApplication, tmp_path: Path
) -> None:
    output_path = tmp_path / "model.out"
    output_path.write_text(
        "=== RESULTS: SLS ===\n"
        "--- Support reactions ---\n"
        "N1: FX=12.34 kN, FZ=-40.00 kN\n"
        "N2: FX=-1.25 kN, FZ=40.00 kN\n"
        "--- Beam results ---\n",
        encoding="utf-8",
    )

    assert read_beam_results(output_path)["SLS"].reactions == {
        "N1": (12.34, -40.0),
        "N2": (-1.25, 40.0),
    }


def test_xy_canvas_projects_y_up_and_creates_nodes_with_z_zero(
    qapp: QApplication,
) -> None:
    window = MainWindow()
    window.script_editor.setPlainText("model 3D xy x=right y=up\nnode N1 x=1 y=2 z=3")
    window.canvas_2d.set_mode("node")
    window.show()
    qapp.processEvents()

    assert window.canvas_2d._node_positions["N1"] == QPointF(30, -60)
    click_position = window.canvas_2d.mapFromScene(QPointF(60, -30))
    QTest.mouseClick(
        window.canvas_2d.viewport(), Qt.MouseButton.LeftButton, pos=click_position
    )

    model = compile_commands(window.script_editor.toPlainText())
    assert model["nodes"][-1] == {"id": "N2", "x": 2.0, "y": 1.0, "z": 0.0}
    window.script_editor.document().setModified(False)
    window.close()


def test_xy_support_reactions_use_global_fy_component(
    qapp: QApplication, tmp_path: Path
) -> None:
    output_path = tmp_path / "model.out"
    output_path.write_text(
        "=== RESULTS: SLS ===\n"
        "--- Support reactions ---\n"
        "N1: FX=12.34 kN, FZ=-40.00 kN, FY=25.50 kN\n"
        "--- Beam results ---\n",
        encoding="utf-8",
    )

    assert read_beam_results(output_path, "xy")["SLS"].reactions == {
        "N1": (12.34, 25.5)
    }


def test_2d_canvas_displays_support_reactions(qapp: QApplication) -> None:
    window = MainWindow()
    model = compile_commands(
        "node N1 x=0 y=0 z=0\n"
        "node N2 x=8 y=0 z=0\n"
        "beam B1 N1 N2\n"
        "support N1 DX=true DZ=true RY=false\n"
        "support N2 DX=false DZ=true RY=false"
    )
    window.canvas_2d.set_model(model)
    window.canvas_2d.set_support_reactions({"N1": (12.34, -40.0), "N2": (0.0, 40.0)})

    reaction_labels = [
        item.text()
        for item in window.canvas_2d.scene().items()
        if isinstance(item, QGraphicsSimpleTextItem)
        and item.brush().color().name() == "#2e7d32"
    ]
    assert "Rx = 12.340 kN" in reaction_labels
    assert "Rz = -40.000 kN" in reaction_labels
    assert "Rz = 40.000 kN" in reaction_labels
    window.close()


def test_2d_canvas_displays_distributed_loads(qapp: QApplication) -> None:
    window = MainWindow()
    model = compile_commands(
        "node N1 x=0 y=0 z=0\n"
        "node N2 x=8 y=0 z=0\n"
        "beam B1 N1 N2\n"
        "load distributed B1 direction=FZ value_start=10000 "
        "value_end=10000 position_start=0 position_end=8 case=default"
    )
    window.canvas_2d.set_model(model)

    load_lines = [
        item
        for item in window.canvas_2d.scene().items()
        if isinstance(item, QGraphicsLineItem)
        and item.pen().color().name() == "#1976d2"
    ]
    load_regions = [
        item
        for item in window.canvas_2d.scene().items()
        if isinstance(item, QGraphicsPolygonItem)
        and item.pen().color().name() == "#1976d2"
        and item.brush().style() == Qt.BrushStyle.NoBrush
    ]
    load_labels = [
        item.text()
        for item in window.canvas_2d.scene().items()
        if isinstance(item, QGraphicsSimpleTextItem)
        and item.brush().color().name() == "#1976d2"
    ]
    node_fills = [
        item
        for item in window.canvas_2d.scene().items()
        if isinstance(item, QGraphicsEllipseItem)
        and item.brush().color().name() == "#c62828"
    ]

    assert len(load_lines) >= 3
    assert len(load_regions) == 1
    assert len(node_fills) == 2
    assert load_labels == ["FZ +10 kN/m"]
    window.close()


def test_2d_canvas_displays_nodal_and_point_moments(qapp: QApplication) -> None:
    window = MainWindow()
    model = compile_commands(
        "node N1 x=0 z=0\n"
        "node N2 x=8 z=0\n"
        "beam B1 N1 N2\n"
        "load node N1 direction=MY value=1200 case=default\n"
        "load point B1 direction=MY value=800 position=4 case=default"
    )
    window.canvas_2d.set_model(model)

    load_labels = [
        item.text()
        for item in window.canvas_2d.scene().items()
        if isinstance(item, QGraphicsSimpleTextItem)
        and item.brush().color().name() == "#1976d2"
    ]

    assert set(load_labels) == {"MY +1.2 kN·m", "MY +800 N·m"}
    window.close()


def test_2d_reference_fiber_points_below_and_right(qapp: QApplication) -> None:
    window = MainWindow()
    model = compile_commands(
        "node H1 x=0 y=0 z=0\n"
        "node H2 x=2 y=0 z=0\n"
        "node V1 x=3 y=0 z=2\n"
        "node V2 x=3 y=0 z=0\n"
        "node L1 x=0 y=0 z=4\n"
        "node L2 x=8 y=0 z=4\n"
        "beam B1 H1 H2\n"
        "beam B2 V1 V2\n"
        "beam B3 L1 L2"
    )
    window.canvas_2d.set_model(model)

    fiber_lines = [
        item
        for item in window.canvas_2d.scene().items()
        if isinstance(item, QGraphicsLineItem)
        and item.pen().color().name() == "#747c85"
    ]
    beam_lines = [
        item
        for item in window.canvas_2d.scene().items()
        if isinstance(item, QGraphicsLineItem)
        and item.pen().color().name() == "#26384d"
    ]
    axis_lines = [
        item
        for item in window.canvas_2d.scene().items()
        if isinstance(item, QGraphicsLineItem)
        and item.pen().color().name() == "#b4c0cc"
    ]

    assert len(fiber_lines) == 9
    assert len(beam_lines) == 3
    assert len(axis_lines) == 2
    assert beam_lines[0].pen().widthF() > axis_lines[0].pen().widthF()
    assert all(
        fiber.pen().widthF() < beam_lines[0].pen().widthF() for fiber in fiber_lines
    )
    assert (
        beam_lines[0].pen().color().lightness()
        < axis_lines[0].pen().color().lightness()
    )
    horizontal_fibers = [
        item for item in fiber_lines if item.line().y1() == pytest.approx(7)
    ]
    vertical_fibers = [
        item for item in fiber_lines if item.line().x1() == pytest.approx(97)
    ]
    long_beam_fibers = [
        item for item in fiber_lines if item.line().y1() == pytest.approx(127)
    ]
    assert len(horizontal_fibers) == len(vertical_fibers) == 3
    assert len(long_beam_fibers) == 3
    assert sum(
        (item.line().x1() + item.line().x2()) / 2 for item in horizontal_fibers
    ) / 3 == pytest.approx(30)
    assert sum(
        (item.line().y1() + item.line().y2()) / 2 for item in vertical_fibers
    ) / 3 == pytest.approx(30)
    assert sum(
        (item.line().x1() + item.line().x2()) / 2 for item in long_beam_fibers
    ) / 3 == pytest.approx(120)
    assert max(item.line().x2() - item.line().x1() for item in long_beam_fibers) > (
        max(item.line().x2() - item.line().x1() for item in horizontal_fibers)
    )
    window.close()


def test_2d_canvas_draws_pin_roller_and_fixed_supports(
    qapp: QApplication,
) -> None:
    window = MainWindow()
    model = compile_commands(
        "node P x=0 y=0 z=0\n"
        "node R x=1 y=0 z=0\n"
        "node F x=2 y=0 z=0\n"
        "support P DX=true DY=true DZ=true RX=true RY=false RZ=true\n"
        "support R DX=false DY=true DZ=true RX=true RY=false RZ=true\n"
        "support F DX=true DY=true DZ=true RX=true RY=true RZ=true"
    )
    window.canvas_2d.set_model(model)
    scene_items = window.canvas_2d.scene().items()

    assert sum(isinstance(item, QGraphicsPolygonItem) for item in scene_items) == 2
    assert sum(isinstance(item, QGraphicsRectItem) for item in scene_items) == 1
    # Only the nodes are round.
    assert sum(isinstance(item, QGraphicsEllipseItem) for item in scene_items) == 3
    window.close()


def test_dx_and_rotation_support_symbols_do_not_overlap_node_label(
    qapp: QApplication,
) -> None:
    window = MainWindow()
    model = compile_commands(
        "node N1 x=0 y=0 z=0\n"
        "support N1 DX=true DY=true DZ=false RX=true RY=true RZ=true"
    )
    window.canvas_2d.set_model(model)
    scene_items = window.canvas_2d.scene().items()
    labels = {
        item.text(): item
        for item in scene_items
        if isinstance(item, QGraphicsSimpleTextItem)
    }

    assert "N1" in labels
    assert "RY" in labels
    assert (
        not labels["N1"]
        .sceneBoundingRect()
        .intersects(labels["RY"].sceneBoundingRect())
    )
    support_items = [
        item
        for item in scene_items
        if isinstance(item, (QGraphicsEllipseItem, QGraphicsLineItem))
        and item.pen().color().name() == "#46525e"
    ]
    assert all(
        not labels["N1"].sceneBoundingRect().intersects(item.sceneBoundingRect())
        for item in support_items
    )
    window.close()


def test_help_menu_shows_attributions_version_and_manual_update(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = MainWindow()
    assert window.help_menu.title() == "&Help"
    assert window.settings_menu.title() == "&Settings"
    assert [action.text() for action in window.help_menu.actions()] == [
        "&GUI instructions...",
        "Help on the &command",
        "&MyFEM .mfs documentation...",
        "&Update instructions...",
        "&About MyFEM",
        "",
        "MyFEM on &GitHub",
    ]
    central_layout = window.centralWidget().layout()
    assert central_layout is not None
    assert isinstance(central_layout.itemAt(0).widget(), QSplitter)

    about_content: dict[str, str] = {}

    def inspect_about_dialog(dialog: QDialog) -> QDialog.DialogCode:
        browser = dialog.findChild(QTextBrowser)
        assert browser is not None
        assert browser.openExternalLinks()
        about_content["html"] = browser.toHtml()
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", inspect_about_dialog)
    window.about_action.trigger()
    about_html = about_content["html"]
    assert FORMAT_VERSION in about_html
    assert "Johannes Kalliauer" in about_html
    assert "GNU GPLv3" in about_html
    assert "D. Craig Brinck" in about_html
    assert "Craig (@JWock82)" in about_html
    assert "MIT" in about_html
    assert "contributor list" in about_html
    assert "@ndre@s" in about_html
    assert "CC BY-SA 3.0" in about_html
    assert "CC BY-SA 4.0" in about_html
    assert "AI disclosure" in about_html
    assert "majority of MyFEM" in about_html
    assert "LLM-based AI" in about_html
    assert "Safety and liability" in about_html

    messages: dict[str, str] = {}
    monkeypatch.setattr(
        QMessageBox,
        "information",
        lambda _parent, title, text: messages.update({title: text}),
    )
    window.instructions_action.trigger()
    assert "x-z or x-y canvas plane" in messages["GUI instructions"]
    assert "0.5 m" in messages["GUI instructions"]
    assert "reference fiber" in messages["GUI instructions"]
    assert "Esc" in messages["GUI instructions"]

    update_dialogs: list[QMessageBox] = []

    def inspect_update_dialog(dialog: QMessageBox) -> int:
        update_dialogs.append(dialog)
        messages[dialog.windowTitle()] = dialog.text()
        return 0

    monkeypatch.setattr(QMessageBox, "exec", inspect_update_dialog)
    monkeypatch.setattr(
        window, "install_update", lambda: pytest.fail("update must not start")
    )
    window.update_action.trigger()

    assert FORMAT_VERSION in messages["MyFEM update instructions"]
    assert "git pull --ff-only" in messages["MyFEM update instructions"]
    assert "Update now" in messages["MyFEM update instructions"]
    assert [button.text() for button in update_dialogs[0].buttons()].count(
        "Update now"
    ) == 1

    documentation_paths: list[Path] = []
    monkeypatch.setattr(
        QDesktopServices,
        "openUrl",
        lambda url: documentation_paths.append(Path(url.toLocalFile())) or True,
    )
    window.mfs_documentation_action.trigger()
    assert documentation_paths == [
        Path(__file__).parents[1] / "docs" / "mfs" / "README.md"
    ]
    window.close()


def test_calculate_creates_same_basename_outputs(
    qapp: QApplication, tmp_path: Path
) -> None:
    script_path = tmp_path / "beam.mfs"
    window = MainWindow()
    window.current_script = script_path
    window.script_editor.setPlainText(REFERENCE_SCRIPT.read_text(encoding="utf-8"))

    window.calculate_action.trigger()

    assert script_path.is_file()
    assert script_path.with_suffix(".json").is_file()
    assert script_path.with_suffix(".py").is_file()
    output = script_path.with_suffix(".out").read_text(encoding="utf-8")
    assert "My max/min: 80.000 / 0.000 kNm" in output
    assert "dz max: 10.089 mm" in output
    window.close()


def test_live_calculation_like_iq100_does_not_buckle_sideways(
    qapp: QApplication, tmp_path: Path
) -> None:
    window = MainWindow(tmp_path / "config.toml")
    # The column buckles sideways at 65 kN, but in the plane only at 6.5 MN.
    script = (
        "analysis order=2\nmaterial M E=210E9 G=81E9 nu=0.3 rho=78500\n"
        "section S A=0.01 I_yy=2E-4 I_zz=2E-6 I_T=1E-6\n"
        "node N1 x=0 z=0\nnode N2 x=0 z=-4\nbeam B1 N1 N2 material=M section=S\n"
        "support N1 DX=true DZ=true RY=true\n"
        "load node N2 direction=FZ value=100000 case=default\n"
    )
    for solver, calculates in (("iq100", True), ("analytic", False)):
        window._user_config.solver = solver
        window._results = {}
        window.script_editor.setPlainText(script)
        window._live_signature_pending = window.script_editor.toPlainText()
        window._start_live_calculation()
        process = window._live_process
        assert process.waitForFinished(30000)
        qapp.processEvents()
        assert bool(window._results) == calculates
        message = window.statusBar().currentMessage()
        assert ("without buckling out of the plane" in message) == calculates
    window.script_editor.document().setModified(False)
    window.close()


@pytest.mark.parametrize(
    ("more", "analytic"),
    (
        ("support N2 DX=false DZ=true RY=false\n", True),
        # The analytical solver does not know envelopes.
        ("support N2 DX=false DZ=true RY=false\nenvelope E default=0..1\n", False),
        # The beam can turn, and only PyNite shows how.
        ("", False),
    ),
)
def test_live_calculation_replaces_iq100(
    qapp: QApplication, tmp_path: Path, more: str, analytic: bool
) -> None:
    window = MainWindow(tmp_path / "config.toml")
    window._user_config.solver = "iq100"
    window.script_editor.setPlainText(
        "material M E=210E9 G=81E9 nu=0.3 rho=78500\n"
        "section S A=0.01 I_yy=1E-4 I_zz=1E-4 I_T=1E-5\n"
        "node N1 x=0 z=0\nnode N2 x=8 z=0\nbeam B1 N1 N2 material=M section=S\n"
        "support N1 DX=true DZ=true RY=false\n"
        f"load node N2 direction=FX value=1000 case=default\n{more}"
    )
    window._live_signature_pending = window.script_editor.toPlainText()
    window._start_live_calculation()
    for _ in range(300):
        process = window._live_process
        if process.state() == QProcess.ProcessState.NotRunning:
            qapp.processEvents()
            if window._live_process is process:
                break
        process.waitForFinished(100)
        qapp.processEvents()
    output = Path(window._live_temp_directory.name, "live.out")
    text = output.read_text(encoding="utf-8")
    assert ("Analytical solution" in text) == analytic
    assert bool(window._results) == bool(more)
    if not more:
        assert "can move freely" in window.statusBar().currentMessage()
    window.script_editor.document().setModified(False)
    window.close()


def test_live_calculation_timer_schedules_unsaved_model(
    qapp: QApplication,
) -> None:
    window = MainWindow()
    window.show()
    window.script_editor.setPlainText(
        "node N1 x=0 z=0\n"
        "node N2 x=8 z=0\n"
        "beam B1 N1 N2\n"
        "support N1 DX=true DZ=true RY=false\n"
        "support N2 DX=false DZ=true RY=false"
    )

    assert window.current_script is None
    assert window._live_calculation_timer.isActive()
    assert window._live_signature_pending == window.script_editor.toPlainText()
    window.script_editor.document().setModified(False)
    window.close()


@pytest.mark.parametrize(
    ("selected_kind", "selected_id", "expected_removed"),
    (
        ("node", "N1", "node N1"),
        ("beam", "B1", "beam B1"),
        ("support", "N1", "support N1"),
        ("load", "0", "load distributed"),
    ),
)
def test_delete_key_removes_selected_canvas_object(
    qapp: QApplication,
    selected_kind: str,
    selected_id: str,
    expected_removed: str,
) -> None:
    window = MainWindow()
    window.script_editor.setPlainText(
        "node N1 x=0 z=0\n"
        "node N2 x=8 z=0\n"
        "beam B1 N1 N2\n"
        "support N1 DX=true DZ=true RY=false\n"
        "load distributed B1 direction=FZ value_start=1000 "
        "value_end=1000 position_start=0 position_end=8 case=default"
    )
    window.canvas_2d.set_model(compile_commands(window.script_editor.toPlainText()))
    window.canvas_2d._select_object((selected_kind, selected_id))

    QTest.keyClick(window, Qt.Key.Key_Delete)

    remaining = window.script_editor.toPlainText()
    assert expected_removed not in remaining
    assert window.canvas_2d.selected_object() is None
    window.script_editor.document().setModified(False)
    window.close()


def test_material_and_section_actions_have_toolbar_icons(
    qapp: QApplication,
) -> None:
    window = MainWindow()
    for action in (
        window.manage_materials_action,
        window.manage_sections_action,
    ):
        assert not action.icon().isNull()
        assert window.file_toolbar.widgetForAction(action) is not None
    window.close()


@pytest.mark.parametrize(
    ("manager_name", "dialog_name", "list_name", "identifier_name", "command"),
    (
        (
            "manage_materials",
            "manage_materials_dialog",
            "materials_list",
            "material_id",
            "material test E=210E9 G=80770E6 nu=0.3 rho=7850",
        ),
        (
            "manage_sections",
            "manage_sections_dialog",
            "sections_list",
            "section_id",
            "section test A=0.01 I_yy=0.001 I_zz=0.0005 I_T=0.0001",
        ),
    ),
)
def test_property_dialogs_append_complete_definitions(
    qapp: QApplication,
    monkeypatch: pytest.MonkeyPatch,
    manager_name: str,
    dialog_name: str,
    list_name: str,
    identifier_name: str,
    command: str,
) -> None:
    window = MainWindow()
    existing_command = (
        "material existing E=200 G=80 nu=0.25 rho=7800"
        if manager_name == "manage_materials"
        else "section existing A=0.02 I_yy=0.002 I_zz=0.001 I_T=0.0002"
    )
    window.script_editor.setPlainText(existing_command)

    def accept_dialog(dialog: QDialog) -> QDialog.DialogCode:
        assert dialog.objectName() == dialog_name
        list_widget = dialog.findChild(QListWidget, list_name)
        assert list_widget is not None
        assert list_widget.currentItem() is not None
        new_button = dialog.findChild(
            QPushButton,
            "new_material_button"
            if manager_name == "manage_materials"
            else "new_section_button",
        )
        assert new_button is not None
        new_button.click()
        assert list_widget.currentItem() is None
        identifier = dialog.findChild(QLineEdit, identifier_name)
        assert identifier is not None
        if manager_name == "manage_materials":
            identifier.setText("test")
            elastic_modulus = dialog.findChild(QDoubleSpinBox, "material_E")
            shear_modulus = dialog.findChild(QDoubleSpinBox, "material_G")
            poisson_ratio = dialog.findChild(QDoubleSpinBox, "material_nu")
            density = dialog.findChild(QDoubleSpinBox, "material_rho")
            assert elastic_modulus is not None
            assert shear_modulus is not None
            assert poisson_ratio is not None
            assert density is not None
            elastic_modulus.setValue(210_000_000_000)
            shear_modulus.setValue(80_770_000_000)
            poisson_ratio.setValue(0.3)
            density.setValue(7850)
        else:
            identifier.setText("test")
            area = dialog.findChild(QDoubleSpinBox, "section_A")
            i_yy = dialog.findChild(QDoubleSpinBox, "section_I_yy")
            i_zz = dialog.findChild(QDoubleSpinBox, "section_I_zz")
            i_t = dialog.findChild(QDoubleSpinBox, "section_I_T")
            assert area is not None
            assert i_yy is not None
            assert i_zz is not None
            assert i_t is not None
            area.setValue(0.01)
            i_yy.setValue(0.001)
            i_zz.setValue(0.0005)
            i_t.setValue(0.0001)
        save_button = next(
            button
            for button in dialog.findChildren(QPushButton)
            if button.text() == "Save"
        )
        save_button.click()
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", accept_dialog)
    getattr(window, manager_name)()

    lines = window.script_editor.toPlainText().splitlines()
    assert existing_command in lines
    assert command in lines
    compile_commands(window.script_editor.toPlainText())
    window.script_editor.document().setModified(False)
    window.close()


@pytest.mark.parametrize("quoted_name", ('"QS1"', "'QS1'", "QS1"))
def test_script_token_removes_surrounding_identifier_quotes(
    quoted_name: str,
) -> None:
    assert _script_token(quoted_name) == "QS1"


@pytest.mark.parametrize("confirmed", [True, False])
def test_update_now_runs_the_chosen_update_after_confirmation(
    qapp: QApplication,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    confirmed: bool,
) -> None:
    import myfem.gui.main_window as main_window_module
    from myfem.updater import UpdateResult

    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "myfem"\n', encoding="utf-8"
    )
    calls: list[tuple[Path, str]] = []

    def fake_update(
        root: Path, method: str, git: object, backup: str, force: bool = False
    ):
        calls.append((root, method))
        return UpdateResult("download", ["myfem/a.py"], tmp_path / "b", "done")

    monkeypatch.setattr(main_window_module, "installation_root", lambda: tmp_path)
    monkeypatch.setattr(main_window_module, "find_git", lambda: None)
    monkeypatch.setattr(main_window_module, "run_update", fake_update)
    questions: list[str] = []

    def answer(_parent, _title, text, *_args):
        questions.append(text)
        if confirmed:
            return QMessageBox.StandardButton.Yes
        return QMessageBox.StandardButton.No

    monkeypatch.setattr(QMessageBox, "question", answer)
    messages: dict[str, str] = {}
    monkeypatch.setattr(
        QMessageBox,
        "information",
        lambda _parent, title, text: messages.update({title: text}),
    )

    window = MainWindow()
    window.install_update()

    assert "Git is not installed" in questions[0]
    if confirmed:
        assert calls == [(tmp_path, "download")]
        assert "1 file(s) updated" in messages["MyFEM update installed"]
        assert str(tmp_path / "b") in messages["MyFEM update installed"]
        assert "Restart MyFEM" in messages["MyFEM update installed"]
    else:
        assert calls == []
        assert messages == {}
    window.close()


@pytest.mark.parametrize("forced", [True, False])
def test_update_offers_to_force_over_local_changes(
    qapp: QApplication,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    forced: bool,
) -> None:
    import myfem.gui.main_window as main_window_module
    from myfem.updater import ForceableUpdateError, UpdateResult

    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "myfem"\n', encoding="utf-8"
    )
    (tmp_path / ".git").mkdir()
    force_values: list[bool] = []

    def fake_update(
        root: Path, method: str, git: object, backup: str, force: bool = False
    ):
        force_values.append(force)
        if not force:
            raise ForceableUpdateError("Files that would be overwritten:\n  a.py")
        return UpdateResult("git-pull", ["a.py"], tmp_path / "b", "Updated.")

    monkeypatch.setattr(main_window_module, "installation_root", lambda: tmp_path)
    monkeypatch.setattr(main_window_module, "find_git", lambda: "git")
    monkeypatch.setattr(main_window_module, "run_update", fake_update)
    titles: list[str] = []

    def answer(_parent, title, _text, *_args):
        titles.append(title)
        if title == "Force MyFEM update?" and not forced:
            return QMessageBox.StandardButton.No
        return QMessageBox.StandardButton.Yes

    monkeypatch.setattr(QMessageBox, "question", answer)
    messages: dict[str, str] = {}
    monkeypatch.setattr(
        QMessageBox,
        "information",
        lambda _parent, title, text: messages.update({title: text}),
    )

    window = MainWindow()
    window.install_update()

    assert titles == ["Install MyFEM update", "Force MyFEM update?"]
    if forced:
        assert force_values == [False, True]
        assert "MyFEM update installed" in messages
    else:
        assert force_values == [False]
        assert messages == {}
    window.close()


_OPTION_SCRIPT = (
    "model 3D xz x=right z=down\n"
    "material steel E=210E9 G=80.77E9 nu=0.3 rho=78500\n"
    "section S A=0.01 I_yy=0.0001 I_zz=0.0001 I_T=0.0001\n"
    "node N1 x=0 z=0\nnode N2 x=4 z=0\n"
    "beam B1 N1 N2 release_end=Ry\n"
    "support N1 DX=true DY=true DZ=true RX=true RY=true RZ=true\n"
    "support N2 DX=false DY=true DZ=false RX=true RY=true RZ=true k_DZ=5000"
)


def _option_window() -> MainWindow:
    window = MainWindow()
    window.script_editor.setPlainText(_OPTION_SCRIPT)
    window.script_editor.document().setModified(False)
    return window


def _close(window: MainWindow) -> None:
    window.script_editor.document().setModified(False)
    window.close()


def test_accepting_unchanged_dialogs_keeps_beam_and_support_options(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = _option_window()
    monkeypatch.setattr(QDialog, "exec", lambda _dialog: QDialog.DialogCode.Accepted)
    window.edit_support("N2")
    window.edit_beam("B1")
    assert window.script_editor.toPlainText() == _OPTION_SCRIPT
    _close(window)


def test_dialogs_edit_releases_springs_and_displacements(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = _option_window()

    def fill(dialog: QDialog) -> QDialog.DialogCode:
        if dialog.objectName() == "edit_beam_dialog":
            dialog.findChild(QCheckBox, "edit_beam_release_start_ry").setChecked(True)
            dialog.findChild(QCheckBox, "edit_beam_release_end_ry").setChecked(False)
            dialog.findChild(QComboBox, "edit_beam_axial").setCurrentIndex(1)
        else:
            dialog.findChild(QCheckBox, "edit_support_dz").setChecked(True)
            spring = dialog.findChild(QDoubleSpinBox, "edit_support_dz_spring")
            moved = dialog.findChild(QDoubleSpinBox, "edit_support_dz_displacement")
            assert not spring.isEnabled()
            assert moved.isEnabled()
            moved.setValue(0.0025)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", fill)
    window.edit_beam("B1")
    window.edit_support("N2")
    lines = window.script_editor.toPlainText().splitlines()
    assert "beam B1 N1 N2 release_start=Ry tension_only=true" in lines
    assert lines[-1] == (
        "support N2 DX=false DY=true DZ=true RX=true RY=true RZ=true u_DZ=0.0025"
    )
    _close(window)


def test_dialogs_edit_springs_and_offsets(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = _option_window()

    def fill(dialog: QDialog) -> QDialog.DialogCode:
        if dialog.objectName() == "edit_beam_dialog":
            box = dialog.findChild(QCheckBox, "edit_beam_connections")
            spring = dialog.findChild(QDoubleSpinBox, "edit_beam_spring_start_ry")
            assert not box.isChecked() and spring.isHidden()
            box.setChecked(True)
            assert not spring.isHidden()
            spring.setValue(8e6)
            dialog.findChild(QDoubleSpinBox, "edit_beam_offset_end_z").setValue(-0.2)
        else:
            dialog.findChild(QComboBox, "spring_node_end").setCurrentText("N2")
            dialog.findChild(QDoubleSpinBox, "spring_axial").setValue(5e6)
            dialog.findChild(QPushButton, "add_spring_button").click()
            assert dialog.findChild(QListWidget, "springs_list").count() == 1
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", fill)
    window.edit_beam("B1")
    window.manage_springs()
    lines = window.script_editor.toPlainText().splitlines()
    beam = next(line for line in lines if line.startswith("beam B1 "))
    assert "k_start_Ry=8000000 offset_end=0,0,-0.2" in beam
    assert "spring S1 N1 N2 k_axial=5000000" in lines
    drawn = [item.data(0) for item in window.canvas_2d.scene().items()]
    assert drawn.count("offset") == 1 and drawn.count("coupling") == 1
    _, end = window.canvas_2d._ends_of("B1")
    node = window.canvas_2d._node_positions["N2"]
    assert end.y() - node.y() == pytest.approx(
        -0.2 * window.canvas_2d._pixels_per_meter
    )
    _close(window)


def test_construction_stages_are_added_and_shown(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    window = MainWindow()
    window.script_editor.setPlainText(
        "material S E=2.1E11 G=8E10 nu=0.3 rho=78500\n"
        "section H A=0.015 I_yy=2.5E-4 I_zz=8E-5 I_T=2E-6\n"
        "node N1 x=0 z=0\nnode N2 x=8 z=0\nnode N3 x=16 z=0\n"
        "beam B1 N1 N2\nbeam B2 N2 N3\n"
        "support N1 DX=true DZ=true RY=false\nsupport N2 DX=false DZ=true RY=false\n"
        "support N3 DX=false DZ=true RY=false\n"
        "load distributed B1 direction=FZ value_start=1000 value_end=1000 case=G\n"
        "load distributed B2 direction=FZ value_start=1000 value_end=1000 case=G"
    )
    window.script_path = tmp_path / "stages.mfs"
    window.current_script = window.script_path

    def fill(dialog: QDialog) -> int:
        add = dialog.findChild(QPushButton, "add_stage_button")
        cases = dialog.findChild(QLineEdit, "stage_cases")
        cases.setText("G=1")
        add.click()
        assert not cases.text()
        dialog.findChild(QLineEdit, "stage_beams").setText("B2")
        add.click()
        assert dialog.findChild(QListWidget, "stages_list").count() == 2
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", fill)
    window.manage_stages()
    lines = window.script_editor.toPlainText().splitlines()
    assert lines[-2:] == ["stage Stage1 G=1", "stage Stage2 beams=B2"]

    assert window.calculate()
    box = window.combination_box
    assert [box.itemData(index) for index in range(2)] == ["Stage1", "Stage2"]
    window._set_result_diagram("M")
    for index in range(box.count()):  # Also the envelope of both stages
        window._choose_combination(index)
        drawn = set(window.canvas_2d._beam_diagrams)
        assert drawn == ({"B1"} if index == 0 else {"B1", "B2"})
    window._set_result_diagram("u")
    window._choose_combination(0)
    assert set(window.canvas_2d._deflections) == {"B1"}
    _close(window)


def test_natural_frequencies_are_chosen_and_drawn(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    window = MainWindow()
    window.script_editor.setPlainText(
        "material S E=2.1E11 G=8E10 nu=0.3 rho=78500\n"
        "section H A=0.015 I_yy=2.5E-4 I_zz=8E-5 I_T=2E-6\n"
        "node N1 x=0 z=0\nnode N2 x=6 z=0\nbeam B1 N1 N2\n"
        "support N1 DX=true DZ=true RY=true\n"
        "load node N2 direction=FZ value=1E3 case=default\nanalysis buckling=1"
    )

    def fill(dialog: QDialog) -> QDialog.DialogCode:
        dialog.findChild(QSpinBox, "vibration_count").setValue(2)
        dialog.findChild(QComboBox, "vibration_mass").setCurrentIndex(1)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", fill)
    window.set_natural_frequencies()
    last = window.script_editor.toPlainText().splitlines()[-1]
    assert last == "analysis buckling=1 vibration=2 mass=SLS"
    path = tmp_path / "model.mfs"
    path.write_text(window.script_editor.toPlainText(), encoding="utf-8")
    write_model(path, path.with_suffix(".json"))
    output = path.with_suffix(".out")
    generate_and_run(path.with_suffix(".json"), path.with_suffix(".py"), output)
    window._set_buckling_results([], vibration=read_vibrations(output))
    assert window.buckling_box.currentText().startswith("Vibration 1: ")
    assert "Modal mass" in window.canvas_2d._buckling_caption
    # Other settings of the analysis keep the frequencies.
    window._set_buckling(False)
    last = window.script_editor.toPlainText().splitlines()[-1]
    assert last == "analysis vibration=2 mass=SLS"
    _close(window)


def test_self_weight_dialog_and_second_order_menu(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = _option_window()

    def choose_self_weight(dialog: QDialog) -> QDialog.DialogCode:
        load_type = dialog.findChild(QComboBox, "load_type")
        load_type.setCurrentIndex(load_type.findData("self_weight"))
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", choose_self_weight)
    window.add_load()
    window.second_order_action.trigger()
    assert window.script_editor.toPlainText().splitlines()[-2:] == [
        "load self_weight direction=FZ factor=1",
        "analysis order=2",
    ]
    assert window.second_order_action.isChecked()
    window.second_order_action.trigger()
    assert "analysis" not in window.script_editor.toPlainText()
    assert not window.second_order_action.isChecked()
    window.second_order_action.trigger()
    window.third_order_action.trigger()
    assert window.script_editor.toPlainText().splitlines()[-1] == "analysis order=3"
    assert window.third_order_action.isChecked()
    assert not window.second_order_action.isChecked()
    window.third_order_action.trigger()
    assert "analysis" not in window.script_editor.toPlainText()
    _close(window)


def test_canvas_marks_hinges_and_springs_and_selects_the_spring(
    qapp: QApplication,
) -> None:
    window = _option_window()
    kinds = [item.data(0) for item in window.canvas_2d.scene().items()]
    assert kinds.count("hinge") == 1
    assert "spring" in kinds
    assert window.canvas_2d._nearest_support(QPointF(120, 20)) == "N2"
    _close(window)


def test_saving_identical_duplicate_spring_supports_removes_one(
    qapp: QApplication,
) -> None:
    window = _option_window()
    duplicate = _OPTION_SCRIPT.splitlines()[-1].replace("5000", "5e3")
    resolved = window._resolve_duplicate_model_definitions(
        f"{_OPTION_SCRIPT}\n{duplicate}"
    )
    assert resolved == _OPTION_SCRIPT
    _close(window)


def test_exceeded_buckling_load_is_explained_to_the_user(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = _option_window()
    window.script_editor.appendPlainText(
        "load node N2 direction=FX value=-1e9 case=default\nanalysis order=2"
    )
    window.current_script = tmp_path / "buckling.mfs"
    messages: list[str] = []
    monkeypatch.setattr(
        QMessageBox, "critical", lambda _parent, _title, text: messages.append(text)
    )
    assert not window.calculate()
    assert "exceeds the critical (buckling) load" in messages[0]
    _close(window)


def _buckling_window(tmp_path: Path, force: float) -> MainWindow:
    window = MainWindow(tmp_path / "config.toml")
    window.script_editor.setPlainText(
        "material steel E=210E9 G=80.77E9 nu=0.3 rho=78500\n"
        "section S A=0.01 I_yy=0.0001 I_zz=0.0002 I_T=0.0001\n"
        "node N1 x=0 z=0\nnode N2 x=6 z=0\nbeam B1 N1 N2\n"
        "support N1 DX=true DZ=true RY=false\nsupport N2 DX=false DZ=true RY=false\n"
        f"load node N2 direction=FX value={-force} case=default"
    )
    window._new_model = False
    window.current_script = tmp_path / "column.mfs"
    return window


def test_buckling_menu_and_shape_selection(qapp: QApplication, tmp_path: Path) -> None:
    window = _buckling_window(tmp_path, 1e6)
    assert not window._buckling_box_action.isVisible()
    window.second_order_action.trigger()
    window.buckling_action.trigger()
    assert window.script_editor.toPlainText().endswith("\nanalysis order=2 buckling=3")
    window.second_order_action.trigger()
    assert window.script_editor.toPlainText().endswith("\nanalysis buckling=3")
    assert window.buckling_action.isChecked()
    assert not window.second_order_action.isChecked()
    assert window._buckling_box_action.isVisible()

    def drawn() -> list[str]:
        items = window.canvas_2d.scene().items()
        return [item.data(0) for item in items if "buckling" in str(item.data(0))]

    assert not drawn()
    assert window.calculate()
    # Enabling the analysis selects the first mode; pi^2*E*I/L^2 = 5.757 MN.
    assert window.buckling_box.currentText() == "SLS mode 1: factor 5.758"
    assert sorted(drawn()) == ["buckling", "buckling_caption"]

    window.result_m_button.click()
    assert window.buckling_box.currentIndex() == 0
    assert not drawn()
    window.buckling_box.setCurrentIndex(2)
    window.buckling_box.activated.emit(2)
    assert not window.result_m_button.isChecked()
    assert sorted(drawn()) == ["buckling", "buckling_caption"]

    window.buckling_action.trigger()
    assert "analysis" not in window.script_editor.toPlainText()
    assert not drawn()
    _close(window)


def test_exceeded_critical_load_warns_after_calculation(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = _buckling_window(tmp_path, 7e6)
    window.buckling_action.trigger()
    messages: list[str] = []
    monkeypatch.setattr(
        QMessageBox, "warning", lambda _parent, _title, text: messages.append(text)
    )
    assert window.calculate()
    assert "exceed the critical (buckling) load" in messages[0]
    _close(window)


def test_imperfection_dialog_adds_and_deletes(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = _buckling_window(tmp_path, 1e6)

    def use(dialog: QDialog) -> QDialog.DialogCode:
        kind = dialog.findChild(QComboBox, "imperfection_type")
        add = dialog.findChild(QPushButton, "add_imperfection_button")
        entries = dialog.findChild(QListWidget, "imperfections_list")
        add.click()
        kind.setCurrentIndex(kind.findData("bow"))
        add.click()
        kind.setCurrentIndex(kind.findData("mode"))
        add.click()
        assert entries.count() == 3
        entries.setCurrentRow(0)
        dialog.findChild(QPushButton, "delete_imperfection_button").click()
        assert entries.count() == 2
        return QDialog.DialogCode.Rejected

    monkeypatch.setattr(QDialog, "exec", use)
    window.imperfections_action.trigger()
    assert window.script_editor.toPlainText().splitlines()[-2:] == [
        "imperfection bow B1 direction=DZ value=0.01",
        "imperfection mode number=1 value=0.01",
    ]
    window.delete_beam("B1")
    assert "imperfection bow" not in window.script_editor.toPlainText()
    _close(window)


def test_dialogs_keep_section_precision_and_load_height(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = _buckling_window(tmp_path, 1e6)
    section = "section S A=0.00538 I_yy=8.356E-05 I_zz=6.038E-06 I_T=2.007E-07"
    source = window.script_editor.toPlainText()
    old = next(line for line in source.splitlines() if line.startswith("section"))
    window.script_editor.setPlainText(
        source.replace(old, f"{section} I_w=1.259E-07")
        + "\nload distributed B1 value_start=1 value_end=1 height=0.15"
        "\nload point B1 direction=FZ value=1 position=3 height=-0.1"
    )
    before = compile_commands(window.script_editor.toPlainText())

    def accept(dialog: QDialog) -> QDialog.DialogCode:
        if dialog.objectName() == "manage_sections_dialog":
            buttons = dialog.findChildren(QPushButton)
            next(button for button in buttons if button.text() == "Save").click()
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", accept)
    window.manage_sections()
    window.edit_load(1)
    window.edit_load(2)
    after = compile_commands(window.script_editor.toPlainText())
    assert after["sections"] == before["sections"]
    assert after["loads"] == before["loads"]
    _close(window)


def _shape_items(window: MainWindow) -> list[str]:
    names = ("buckling", "influence", "strain_label")
    items = window.canvas_2d.scene().items()
    return sorted(item.data(0) for item in items if item.data(0) in names)


def test_influence_line_dialog_and_drawing(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = _buckling_window(tmp_path, 1000)
    assert not window._buckling_box_action.isVisible()

    def use(dialog: QDialog) -> QDialog.DialogCode:
        kind = dialog.findChild(QComboBox, "influence_type")
        add = dialog.findChild(QPushButton, "add_influence_button")
        kind.setCurrentIndex(kind.findData("reaction"))
        add.click()
        kind.setCurrentIndex(kind.findData("section"))
        dialog.findChild(QLineEdit, "influence_path").setText("B1")
        add.click()
        assert dialog.findChild(QListWidget, "influence_list").count() == 2
        return QDialog.DialogCode.Rejected

    monkeypatch.setattr(QDialog, "exec", use)
    window.influence_action.trigger()
    assert window.script_editor.toPlainText().splitlines()[-2:] == [
        "influence reaction N1 component=FZ",
        "influence section B1 component=My position=3 path=B1",
    ]
    assert window._buckling_box_action.isVisible()
    assert window.calculate()
    # The line added last is shown.
    assert window.buckling_box.currentText() == "Influence My of beam B1 at 3 m"
    assert _shape_items(window) == ["influence"]
    window.result_m_button.click()
    assert _shape_items(window) == []
    window.delete_beam("B1")
    assert "influence" not in window.script_editor.toPlainText()
    _close(window)


def test_calculation_of_a_mechanism_draws_the_motion(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = _buckling_window(tmp_path, 1000)
    stable = window.script_editor.toPlainText()
    support = "support N2 DX=false DZ=true RY=false"
    window.script_editor.setPlainText(stable.replace(support, ""))
    messages: list[str] = []
    monkeypatch.setattr(
        QMessageBox, "critical", lambda _parent, _title, text: messages.append(text)
    )
    assert not window.calculate()
    assert "can move freely in 1 way, mainly DZ at node N2" in messages[0]
    assert window.buckling_box.currentText() == "Motion 1: DZ at node N2"
    assert _shape_items(window) == ["buckling"]
    window.script_editor.setPlainText(stable)
    assert _shape_items(window) == []
    assert not window._buckling_box_action.isVisible()
    _close(window)


def test_strain_load_dialog_and_labels(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = _buckling_window(tmp_path, 1000)

    def set_expansion(dialog: QDialog) -> QDialog.DialogCode:
        dialog.findChild(QDoubleSpinBox, "material_alpha").setValue(1.2e-5)
        buttons = dialog.findChildren(QPushButton)
        next(button for button in buttons if button.text() == "Save").click()
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", set_expansion)
    window.manage_materials()
    material = compile_commands(window.script_editor.toPlainText())["materials"][0]
    assert material["alpha"] == pytest.approx(1.2e-5)

    for kind in ("temperature", "prestress", "jump"):

        def add(dialog: QDialog, kind: str = kind) -> QDialog.DialogCode:
            load_type = dialog.findChild(QComboBox, "load_type")
            load_type.setCurrentIndex(load_type.findData(kind))
            if kind == "temperature":
                dialog.findChild(QDoubleSpinBox, "load_value_end").setValue(50)
            if kind == "jump":
                direction = dialog.findChild(QComboBox, "load_direction")
                # A plane model offers only the directions in its plane.
                choices = [direction.itemText(i) for i in range(direction.count())]
                assert choices == ["Ry", "Dz", "Dx"]
                dialog.findChild(QDoubleSpinBox, "load_position_start").setValue(1)
            return QDialog.DialogCode.Accepted

        monkeypatch.setattr(QDialog, "exec", add)
        window.add_load()
    assert window.script_editor.toPlainText().splitlines()[-3:] == [
        "load temperature B1 uniform=30 gradient_z=50",
        "load prestress B1 value=10000",
        "load jump B1 direction=Ry value=0.01 position=1",
    ]
    assert _shape_items(window) == ["strain_label"]
    _close(window)


def test_beam_dialog_edits_and_keeps_the_bedding(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = _buckling_window(tmp_path, 1000)

    def set_bedding(dialog: QDialog) -> QDialog.DialogCode:
        dialog.findChild(QDoubleSpinBox, "edit_beam_bedding_dz").setValue(1e7)
        dialog.findChild(QDoubleSpinBox, "edit_beam_bedding_local_ry").setValue(1e6)
        # A plane model does not offer directions out of its plane.
        assert dialog.findChild(QDoubleSpinBox, "edit_beam_bedding_dy") is None
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", set_bedding)
    window.edit_beam("B1")
    monkeypatch.setattr(QDialog, "exec", lambda _dialog: QDialog.DialogCode.Accepted)
    window.edit_beam("B1")
    beam = compile_commands(window.script_editor.toPlainText())["beams"][0]
    assert beam["bedding"] == {"DZ": 1e7, "Ry": 1e6}
    _close(window)


def test_beam_dialog_sets_the_section_at_the_end(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = _buckling_window(tmp_path, 1000)
    text = window.script_editor.toPlainText()
    window.script_editor.setPlainText(f"section X shape=rectangle b=0.2 h=0.5\n{text}")

    def choose(dialog: QDialog) -> QDialog.DialogCode:
        dialog.findChild(QComboBox, "edit_beam_section_end").setCurrentText("X")
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", choose)
    window.edit_beam("B1")
    monkeypatch.setattr(QDialog, "exec", lambda _dialog: QDialog.DialogCode.Accepted)
    window.edit_beam("B1")
    beam = compile_commands(window.script_editor.toPlainText())["beams"][0]
    assert beam["section_end"] == "X"
    assert _renamed_section("sections_between=X,Y", "X", "Z") == "sections_between=Z,Y"
    assert _renamed_section("material=X", "X", "Z") == "material=X"
    window.show_stiffness_matrix()
    assert "varying cross section" in window.statusBar().currentMessage()
    _close(window)


def test_stiffness_dialog_shows_the_matrix(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = _buckling_window(tmp_path, 1000)
    shown = []

    def read(dialog: QDialog) -> QDialog.DialogCode:
        items = dialog.findChild(QTableView, "stiffness_table").model()
        dialog.findChild(QComboBox, "stiffness_axes").setCurrentIndex(1)
        shown.append(items.headerData(2, Qt.Orientation.Horizontal))
        shown.append(items.index(0, 0).data())
        shown.append(items.index(0, 1).data())
        return QDialog.DialogCode.Rejected

    monkeypatch.setattr(QDialog, "exec", read)
    window.stiffness_action.trigger()
    assert shown == ["DZ start", "3.5e+08", "0"]
    _close(window)


def test_result_preferences_switch_buttons_signs_and_shear_side(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = _buckling_window(tmp_path, 1000)
    window.script_editor.appendPlainText(
        "load point B1 direction=FZ value=1000 position=3\n"
        "load point B1 direction=FY value=1000 position=3"
    )
    text = window.script_editor.toPlainText().replace("RY=false", "RY=false RZ=false")
    window.script_editor.setPlainText(text)

    def visible() -> list[str]:
        actions = window._result_actions.items()
        return [name for name, action in actions if action.isVisible()]

    def lowest() -> float:
        pen = "#7b1fa2"
        lines = window.canvas_2d.scene().items()
        return max(
            max(item.line().y1(), item.line().y2())
            for item in lines
            if isinstance(item, QGraphicsLineItem) and item.pen().color().name() == pen
        )

    assert visible() == ["N", "V", "M", "u"]
    window.result_v_button.click()
    assert window.canvas_2d._result_diagram == "Vz"
    assert "Not shown in 2D: Mz, Vy" in window.statusBar().currentMessage()
    # The support force at the start is drawn upwards by default.
    samples = window.canvas_2d._beam_diagrams["B1"]["Vz"]
    assert samples[0][1] == pytest.approx(0.5)
    assert window.canvas_2d._diagram_side("B1", "Vz") == -1
    assert window.canvas_2d._diagram_side("B1", "My") == 1

    def choose(dialog: QDialog) -> QDialog.DialogCode:
        dialog.findChild(QComboBox, "result_dimension").setCurrentIndex(1)
        dialog.findChild(QComboBox, "axial_convention").setCurrentIndex(1)
        dialog.findChild(QComboBox, "shear_drawing").setCurrentIndex(1)
        limit = dialog.findChild(QSpinBox, "second_order_loads")
        assert (limit.value(), limit.maximum()) == (4, 8)
        limit.setValue(8)
        elements = dialog.findChild(QComboBox, "refinement")
        assert elements.currentData() == 1
        elements.setCurrentIndex(elements.findData(4))
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", choose)
    window.show_preferences()
    assert visible() == ["N", "Vy", "Vz", "T", "My", "Mz", "u"]
    assert window._active_result_diagram is None
    window.result_buttons["Vz"].click()
    # Vz is positive in the first half, and local z points down.
    assert window.canvas_2d._diagram_side("B1", "Vz") == 1
    assert lowest() > 0
    window.result_buttons["Mz"].click()
    assert window.canvas_2d._result_diagram == "Mz"
    # An existing model keeps its convention; a new one records the preference.
    assert "convention" not in window.script_editor.toPlainText()
    window.script_editor.document().setModified(False)
    window.new_script()
    assert window.script_editor.toPlainText() == "convention axial=compression"
    _close(window)
    reopened = MainWindow(tmp_path / "config.toml")
    assert reopened._user_config.result_dimension == "3D"
    assert reopened._user_config.shear_drawing == "axes"
    assert reopened._user_config.second_order_loads == 8
    assert reopened._user_config.refinement == 4
    assert reopened.script_editor.toPlainText() == "convention axial=compression"
    _close(reopened)


@pytest.mark.parametrize(("start", "end"), ((0, 6), (6, 0)))
def test_moments_in_the_xy_view_are_drawn_on_the_tension_side(
    qapp: QApplication, tmp_path: Path, start: int, end: int
) -> None:
    window = MainWindow(tmp_path / "config.toml")
    window.script_editor.setPlainText(
        "model 2D xy x=right y=up\n"
        f"node N1 x={start} y=0\nnode N2 x={end} y=0\nbeam B1 N1 N2\n"
        "support N1 DX=true DY=true RZ=false\nsupport N2 DX=false DY=true RZ=false\n"
        "load point B1 direction=FY value=-1000 position=3"
    )
    window._new_model = False
    window.current_script = tmp_path / "xy.mfs"
    window.result_m_button.click()
    assert window.canvas_2d._result_diagram == "Mz"
    assert window.canvas_2d._beam_diagrams["B1"]["Mz"][5][1] == pytest.approx(1.5)
    points = [
        item.line().y2()
        for item in window.canvas_2d.scene().items()
        if isinstance(item, QGraphicsLineItem)
        and item.pen().color().name() == "#7b1fa2"
    ]
    assert max(points) == pytest.approx(60)  # downwards on the screen
    assert min(points) == pytest.approx(0, abs=1)
    _close(window)


def test_plastic_hinges_are_requested_and_drawn(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = _buckling_window(tmp_path, 1)
    messages: list[str] = []
    monkeypatch.setattr(
        QMessageBox, "warning", lambda _parent, _title, text: messages.append(text)
    )
    window.plastic_action.trigger()
    assert "needs f_y=" in messages.pop()
    assert not window.plastic_action.isChecked()

    def set_strength(dialog: QDialog) -> QDialog.DialogCode:
        values = {
            "material_f_y": 235e6,
            "section_W_pl_y": 0.001,
            "section_A_web": 0.0035,
            "section_A_Vz": 0.0031,
        }
        for name, value in values.items():
            if field := dialog.findChild(QDoubleSpinBox, name):
                field.setValue(value)
        buttons = dialog.findChildren(QPushButton)
        next(button for button in buttons if button.text() == "Save").click()
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", set_strength)
    window.manage_materials()
    window.manage_sections()
    assert " A_Vz=0.0031" in window.script_editor.toPlainText()
    window.script_editor.appendPlainText(
        "load point B1 direction=FZ value=100000 position=2"
    )
    window.plastic_action.trigger()
    assert window.script_editor.toPlainText().endswith("\nanalysis plastic=true")
    assert window.calculate()
    # M_pl * L / (a * b) / P = 235 * 6 / (2 * 4) / 100
    assert window.buckling_box.currentText() == "SLS collapse: factor 1.762"
    names = [item.data(0) for item in window.canvas_2d.scene().items()]
    assert names.count("plastic_hinge") == 1
    assert names.count("buckling") == 1
    assert not messages
    window.plastic_action.trigger()
    assert "analysis" not in window.script_editor.toPlainText()
    _close(window)


PORTAL = (
    "node N1 x=0 z=0\nnode N2 x=0 z=-4\nnode N3 x=6 z=-4\nbeam C1 N1 N2\n"
    "beam B1 N2 N3\nsupport N1 DX=true DZ=true RY=true\n"
    "load node N3 direction=FX value=1000 case=default"
)


def _click(window: MainWindow, x: float, z: float, modifier=None) -> None:
    place = window.canvas_2d.mapFromScene(QPointF(30 * x, 30 * z))
    QTest.mouseClick(
        window.canvas_2d.viewport(),
        Qt.MouseButton.LeftButton,
        modifier or Qt.KeyboardModifier.NoModifier,
        place,
    )


def test_selecting_and_deleting_several_objects(
    qapp: QApplication, tmp_path: Path
) -> None:
    window = MainWindow(tmp_path / "config.toml")
    window.resize(1500, 900)
    window.show()
    window.script_editor.setPlainText(PORTAL)
    canvas = window.canvas_2d
    control = Qt.KeyboardModifier.ControlModifier
    _click(window, 0, -2)
    assert canvas.selected_nodes_and_beams() == ([], ["C1"])
    _click(window, 6, -4, control)
    assert canvas.selected_nodes_and_beams() == (["N3"], ["C1"])
    assert canvas.selected_object() is None
    _click(window, 0, -2, control)
    assert canvas.selected_object() == ("node", "N3")

    # A frame around the left column takes its nodes and the whole beam only.
    start, end = (
        canvas.mapFromScene(QPointF(30 * x, 30 * z))
        for x, z in ((-1.5, -5), (1.5, 1.7))
    )
    view, left = canvas.viewport(), Qt.MouseButton.LeftButton
    QTest.mousePress(view, left, pos=start)
    QTest.mouseMove(view, (start + end) / 2)
    QTest.mouseMove(view, end)
    QTest.mouseRelease(view, left, pos=end)
    assert canvas.selected_nodes_and_beams() == (["N1", "N2"], ["C1"])
    assert not canvas._frame.crossing
    # From right to left, it also takes the beam that it crosses.
    QTest.mousePress(view, left, pos=end)
    QTest.mouseMove(view, (start + end) / 2)
    QTest.mouseMove(view, start)
    assert canvas._frame.crossing
    QTest.mouseRelease(view, left, pos=start)
    assert canvas.selected_nodes_and_beams() == (["N1", "N2"], ["C1", "B1"])
    # No end of the beam has to be in the frame, but the frame must touch it.
    for low, wanted in ((-3, ["B1"]), (-4.4, [])):
        first, last = (
            canvas.mapFromScene(QPointF(30 * x, 30 * z)) for x, z in ((4, low), (2, -5))
        )
        QTest.mousePress(view, left, pos=first)
        QTest.mouseMove(view, last)
        QTest.mouseRelease(view, left, pos=last)
        assert canvas.selected_nodes_and_beams() == ([], wanted)
    QTest.keyClick(canvas, Qt.Key.Key_A, control)
    assert canvas.selected_nodes_and_beams() == (["N1", "N2", "N3"], ["C1", "B1"])

    canvas.select_nodes_and_beams([], ["C1", "B1"])
    QTest.keyClick(window, Qt.Key.Key_Delete)
    assert "beam" not in window.script_editor.toPlainText()
    window.script_editor.undo()
    assert window.script_editor.toPlainText() == PORTAL
    _close(window)


def test_export_of_relevant_combinations(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = MainWindow(tmp_path / "config.toml")
    source, target = tmp_path / "a.mfs", tmp_path / "b.mfs"
    source.write_text(
        "material M E=210E9 G=81E9 nu=0.3 rho=0\n"
        "section S A=0.01 I_yy=1E-4 I_zz=1E-4 I_T=1E-5\n"
        "node A x=0 z=0\nnode B x=6 z=0\nbeam AB A B\n"
        "support A DX=true DZ=true RY=false\nsupport B DX=false DZ=true RY=false\n"
        "load point AB direction=FZ value=1000 position=3 case=Q\n"
        "envelope E Q=0..1.5\n",
        encoding="utf-8",
    )
    window.script_editor.setPlainText(source.read_text(encoding="utf-8"))
    window.current_script = source
    chosen = [source]
    monkeypatch.setattr(
        QFileDialog, "getSaveFileName", lambda *_: (str(chosen[-1]), "")
    )
    shown: list[str] = []
    for kind in ("critical", "information", "warning"):
        monkeypatch.setattr(
            QMessageBox, kind, lambda _parent, _title, text: shown.append(text)
        )
    assert window.calculate()
    before = source.read_text(encoding="utf-8")
    assert not window.export_nonlinear()
    assert "another file" in shown[-1]
    assert source.read_text(encoding="utf-8") == before
    chosen.append(target)
    assert window.export_nonlinear()
    assert "combination E_1 Q=1.5" in target.read_text(encoding="utf-8")
    _close(window)


def test_transform_dialogs(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = MainWindow(tmp_path / "config.toml")
    window.script_editor.setPlainText(PORTAL)
    entries: dict[str, str] = {}
    choices: dict[str, str] = {}
    messages: list[str] = []
    monkeypatch.setattr(
        QMessageBox, "warning", lambda _parent, _title, text: messages.append(text)
    )

    def fill(dialog: QDialog) -> None:
        for name, text in entries.items():
            field = dialog.findChild(QDoubleSpinBox, name)
            field.lineEdit().setText(text)
            field.interpretText()
        for name, data in choices.items():
            box = dialog.findChild(QComboBox, name)
            box.setCurrentIndex(box.findData(data))
        dialog.findChild(QCheckBox, "transform_copy").setChecked(copy)
        buttons = dialog.findChildren(QPushButton)
        next(b for b in buttons if b.text().replace("&", "") == "OK").click()

    monkeypatch.setattr(QDialog, "exec", fill)

    # Mirroring the whole model at its right end is the suggestion.
    copy = True
    window.transform_actions["mirror"].trigger()
    model = compile_commands(window.script_editor.toPlainText())
    assert [node["x"] for node in model["nodes"]] == [0, 0, 6, 12, 12]
    assert len(model["supports"]) == 2
    assert window.canvas_2d.selected_nodes_and_beams() == (["N4", "N5"], ["C2", "B2"])
    window.script_editor.undo()
    assert window.script_editor.toPlainText() == PORTAL

    window.canvas_2d.select_nodes_and_beams([], ["C1"])
    entries = {"transform_by_x": "2*3", "transform_by_z": "0"}
    choices = {"transform_supports": "none"}
    window.transform_actions["shift"].trigger()
    model = compile_commands(window.script_editor.toPlainText())
    assert [node["x"] for node in model["nodes"]] == [0, 0, 6, 6]
    assert len(model["supports"]) == 1
    window.script_editor.undo()

    window.canvas_2d.select_all()
    entries, choices, copy = {"transform_angle": "1,57"}, {}, False
    window.transform_actions["rotate"].trigger()
    model = compile_commands(window.script_editor.toPlainText())
    assert [(node["x"], node["z"]) for node in model["nodes"]] == [
        (0, 0),
        (-4, 0),
        (-4, -6),
    ]
    assert (model["loads"][0]["direction"], model["loads"][0]["value"]) == ("FZ", -1000)

    assert not messages
    entries = {"transform_angle": "rad(30)"}
    window.script_editor.appendPlainText(
        "node N9 x=9 z=9\nsupport N9 DX=false DZ=true RY=true"
    )
    before = window.script_editor.toPlainText()
    window.canvas_2d.select_all()
    window.transform_actions["rotate"].trigger()
    assert not messages
    support = compile_commands(window.script_editor.toPlainText())["supports"][1]
    assert support["node"] == "N9"
    assert support["rotation"] == pytest.approx({"RY": math.radians(30)})
    window.script_editor.undo()
    assert window.script_editor.toPlainText() == before
    _close(window)


def test_number_fields_accept_formulas(qapp: QApplication) -> None:
    dialog = QDialog()
    row = QHBoxLayout(dialog)
    field, other = FormulaSpinBox(), FormulaSpinBox()
    save, cancel = QPushButton("Save"), QPushButton("Cancel")
    for widget in (field, other, save, cancel):
        row.addWidget(widget)
    field.setRange(0, 1000)
    field.setDecimals(6)
    field.setSuffix(" N/m")
    dialog.show()
    field.selectAll()
    QTest.keyClicks(field, "5*2,5^2/8*(1")
    assert field.error()
    assert not save.isEnabled()
    assert cancel.isEnabled()
    QTest.keyClicks(field, "+1)")
    assert not field.error()
    assert save.isEnabled()
    QTest.keyClick(field, Qt.Key.Key_Return)
    assert field.value() == pytest.approx(7.8125)
    assert field.text().replace(",", ".") == "7.8125 N/m"
    field.selectAll()
    QTest.keyClicks(field, "5000")
    assert "from 0 to 1000" in field.error()
    dialog.close()


def test_analysis_menu_holds_the_calculation(qapp: QApplication) -> None:
    window = MainWindow()
    titles = [action.text().replace("&", "") for action in window.menuBar().actions()]
    assert titles == [
        "File",
        "Edit",
        "View",
        "Analysis",
        "Settings",
        "Extensions",
        "Help",
    ]
    entries = [
        action.text().replace("&", "") for action in window.analysis_menu.actions()
    ]
    assert [entry for entry in entries if entry] == [
        "Calculate",
        "Second-order theory",
        "Third-order theory (large deformations)",
        "Buckling analysis",
        "Plastic hinge analysis",
        "Natural frequencies...",
        "Load combinations (EN 1990)...",
        "Imperfections...",
        "Construction stages...",
        "Influence lines...",
        "Stresses and deflections...",
        "Stiffness matrix...",
    ]
    _close(window)


@pytest.mark.parametrize(
    ("version", "expected"),
    [(None, "No version"), (FORMAT_VERSION, "up to date"), ("9.0", "available: 9.0")],
)
def test_packed_program_checks_for_releases(
    qapp: QApplication,
    monkeypatch: pytest.MonkeyPatch,
    version: str | None,
    expected: str,
) -> None:
    monkeypatch.setattr("myfem.gui.main_window.is_packed", lambda: True)
    release = Release(version, ()) if version else None
    monkeypatch.setattr("myfem.gui.main_window.latest_release", lambda: release)
    shown, opened = [], []
    monkeypatch.setattr(
        QMessageBox, "information", lambda _parent, _title, text: shown.append(text)
    )

    def press_download(dialog: QMessageBox) -> int:
        shown.append(dialog.text())
        dialog.buttons()[0].click()
        return 0

    monkeypatch.setattr(QMessageBox, "exec", press_download)
    monkeypatch.setattr(
        QMessageBox, "clickedButton", lambda dialog: dialog.buttons()[0]
    )
    monkeypatch.setattr(
        "myfem.gui.main_window.QDesktopServices.openUrl",
        lambda url: opened.append(url.toString()) or True,
    )
    window = MainWindow()
    assert window.update_action.text() == "Check for &updates..."
    window.update_action.trigger()
    assert expected in shown[0]
    assert opened == ([RELEASE_PAGE] if version == "9.0" else [])
    _close(window)


def test_analysis_menu_keeps_the_solver_of_the_script(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = MainWindow(tmp_path / "config.toml")
    beam = (
        "material M E=210E9 G=81E9 nu=0.3 rho=78500\n"
        "section S A=0.01 I_yy=1E-4 I_zz=1E-4 I_T=1E-5\n"
        "node N1 x=0 z=0\nnode N2 x=4 z=0\nbeam B1 N1 N2 material=M section=S"
    )
    for solver in ("analytic", "pynite"):
        window.script_editor.setPlainText(f"{beam}\nanalysis solver={solver}")
        window.second_order_action.trigger()
        text = window.script_editor.toPlainText()
        assert f"analysis order=2 solver={solver}" in text
        window.second_order_action.trigger()
    # An unsupported combination changes nothing and names the reason.
    window.script_editor.setPlainText(f"{beam}\nanalysis solver=analytic")
    messages = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: messages.append(args[2]))
    window.buckling_action.trigger()
    assert "does not support buckling modes" in messages[0]
    assert not window.buckling_action.isChecked()
    assert window.script_editor.toPlainText().endswith("analysis solver=analytic")
    _close(window)


def _press_ok(dialog: QDialog) -> None:
    buttons = dialog.findChildren(QPushButton)
    next(b for b in buttons if b.text().replace("&", "") == "OK").click()


def _number(dialog: QDialog, name: str, value: float) -> None:
    dialog.findChild(QDoubleSpinBox, name).setValue(value)


def test_inclined_support_dialog_symbol_and_reactions(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = MainWindow(tmp_path / "config.toml")
    window.script_editor.setPlainText(
        "node N1 x=0 z=0\nnode N2 x=4 z=0\nbeam B1 N1 N2\n"
        "support N1 DX=true DZ=true RY=false\nsupport N2 DX=false DZ=true RY=false"
    )
    canvas = window.canvas_2d
    assert canvas._nearest_support(QPointF(120, 18)) == "N2"

    def turn(dialog: QDialog) -> None:
        _number(dialog, "edit_support_rotate_ry", math.pi / 2)
        _press_ok(dialog)
        dialog.setResult(QDialog.DialogCode.Accepted)

    monkeypatch.setattr(
        QDialog, "exec", lambda dialog: turn(dialog) or QDialog.DialogCode.Accepted
    )
    window.edit_support("N2")
    support = compile_commands(window.script_editor.toPlainText())["supports"][1]
    assert support["rotation"] == pytest.approx({"RY": math.radians(90)})
    # Positive angles turn counterclockwise, so the roller moves to the right.
    assert canvas._nearest_support(QPointF(120, 18)) is None
    assert canvas._nearest_support(QPointF(138, 0)) == "N2"

    # An unchanged dialog keeps the exact angle.
    text = window.script_editor.toPlainText().replace("rotate_RY=pi/2", "rotate_RY=0.5")
    assert "rotate_RY=0.5" in text
    window.script_editor.setPlainText(text)
    monkeypatch.setattr(QDialog, "exec", lambda _dialog: QDialog.DialogCode.Accepted)
    window.edit_support("N2")
    assert "rotate_RY=0.5" in window.script_editor.toPlainText().split()

    # The free direction DX also gets a reaction in the global x direction.
    canvas.set_support_reactions({"N2": (3.0, -5.0)})
    labels = [item.text() for item in canvas.scene().items() if hasattr(item, "text")]
    assert "Rx = 3.000 kN" in labels and "Rz = -5.000 kN" in labels
    _close(window)


def test_scale_dialog_and_intersect_action(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = MainWindow(tmp_path / "config.toml")
    script = (
        "node N1 x=0 z=0\nnode N2 x=4 z=0\nnode N3 x=2 z=-1\nnode N4 x=2 z=1\n"
        "beam B1 N1 N2\nbeam B2 N3 N4"
    )
    window.script_editor.setPlainText(script)

    def fill(dialog: QDialog) -> None:
        assert dialog.objectName() == "scale_dialog"
        _number(dialog, "scale_factor_x", 1.5)
        assert dialog.findChild(QDoubleSpinBox, "scale_factor_z").value() == 1.5
        _press_ok(dialog)

    monkeypatch.setattr(QDialog, "exec", fill)
    window.scale_action.trigger()
    nodes = compile_commands(window.script_editor.toPlainText())["nodes"]
    assert [(node["x"], node["z"]) for node in nodes] == [
        (0, 0),
        (6, 0),
        (3, -1.5),
        (3, 1.5),
    ]
    window.script_editor.undo()
    assert window.script_editor.toPlainText() == script

    window.canvas_2d.clear_selection()
    window.intersect_action.trigger()
    beams = compile_commands(window.script_editor.toPlainText())["beams"]
    assert [beam["id"] for beam in beams] == ["B1a", "B1b", "B2a", "B2b"]
    assert window.canvas_2d.selected_nodes_and_beams()[0] == ["N5"]
    window.script_editor.undo()
    assert window.script_editor.toPlainText() == script
    _close(window)


def test_background_image(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = tmp_path / "project"
    folder.mkdir()
    pixmap = QPixmap(200, 100)
    pixmap.fill(QColor("#ff0000"))
    assert pixmap.save(str(folder / "my plan.png"))
    window = MainWindow(tmp_path / "config.toml")
    window.resize(1500, 900)
    window.show()
    window.script_editor.setPlainText("node N1 x=0 z=0\nnode N2 x=4 z=0")
    warnings: list[str] = []
    monkeypatch.setattr(
        QMessageBox, "warning", lambda _parent, _title, text: warnings.append(text)
    )
    file = "missing.png"

    def fill(dialog: QDialog) -> QDialog.DialogCode:
        if dialog.objectName() == "measure_dialog":
            _number(dialog, "measure_distance", 5.0)
            _number(dialog, "measure_x", 1.0)
            _number(dialog, "measure_z", 0.0)
            return QDialog.DialogCode.Accepted
        dialog.findChild(QLineEdit, "background_file").setText(file)
        _number(dialog, "background_z", -4.0)
        _press_ok(dialog)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", fill)
    window.background_action.trigger()
    assert "missing.png" in warnings.pop()
    file = (folder / "my plan.png").as_posix()
    window.background_action.trigger()
    assert not warnings

    def image():
        return next(
            (i for i in window.canvas_2d.scene().items() if i.data(0) == "background"),
            None,
        )

    assert image().sceneBoundingRect().getRect() == pytest.approx((0, -120, 300, 150))
    # Two clicks 2 m apart are 5 m in reality, and the first one belongs to x=1, z=0.
    assert window.canvas_2d.mode == "measure"
    _click(window, 2, -2)
    _click(window, 4, -2)
    assert window.canvas_2d.mode == "select"
    model = compile_commands(window.script_editor.toPlainText())
    background = model["background"]
    assert background["width"] == pytest.approx(25, rel=0.03)
    assert background["x"] == pytest.approx(1 - 2 * 2.5, abs=0.2)
    assert background["z"] == pytest.approx(-2 * 2.5, abs=0.2)
    assert len(model["nodes"]) == 2

    # Below the folder of the script, the path becomes portable.
    assert window._save_to(folder / "model.mfs")
    text = window.script_editor.toPlainText()
    assert "background 'my plan.png' x=" in text
    assert image() is not None
    assert window._save_to(tmp_path / "copy.mfs")
    assert "'project/my plan.png'" in window.script_editor.toPlainText()
    assert window.open_script_path(folder / "model.mfs")
    assert image() is not None

    monkeypatch.setattr(
        QDialog,
        "exec",
        lambda dialog: dialog.findChild(QPushButton, "background_remove").click(),
    )
    window.background_action.trigger()
    assert image() is None
    assert "background" not in window.script_editor.toPlainText()
    _close(window)


@pytest.mark.parametrize(
    ("declaration", "shown"),
    [
        ("model 2D xz x=right z=down", {"dx", "dz", "ry"}),
        ("model 2D xy x=right y=up", {"dx", "dy", "rz"}),
        ("model 3D xz x=right z=down", {"dx", "dy", "dz", "rx", "ry", "rz"}),
    ],
)
def test_2d_support_dialog_shows_only_the_drawing_plane(
    qapp: QApplication,
    monkeypatch: pytest.MonkeyPatch,
    declaration: str,
    shown: set[str],
) -> None:
    window = MainWindow()
    vertical = "z" if " xz " in declaration else "y"
    window.script_editor.setPlainText(f"{declaration}\nnode N1 x=0 {vertical}=0")
    seen: list[set[str]] = []
    turns: list[int] = []

    def accept(dialog: QDialog) -> QDialog.DialogCode:
        prefix = (
            "edit_support_" if dialog.objectName().startswith("edit") else "support_"
        )
        boxes = {box.objectName() for box in dialog.findChildren(QCheckBox)}
        seen.append({name.removeprefix(prefix) for name in boxes})
        fields = dialog.findChildren(QDoubleSpinBox)
        turns.append(sum("_rotate_" in field.objectName() for field in fields))
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", accept)
    window.add_support("N1")
    window.edit_support("N1")
    assert seen == [shown, shown]
    assert turns == [3 if len(shown) == 6 else 1] * 2
    support = compile_commands(window.script_editor.toPlainText())["supports"][0]
    rotation = "RY" if vertical == "z" else "RZ"
    assert [
        dof for dof in ("DX", "DY", "DZ", "RX", "RY", "RZ") if not support[dof]
    ] == [rotation]
    if len(shown) == 3:
        last = window.script_editor.toPlainText().splitlines()[-1]
        assert last == f"support N1 DX=true D{vertical.upper()}=true {rotation}=false"

        # Values outside the drawing plane must not be hidden or lost.
        hidden = "RX"
        window.script_editor.setPlainText(
            window.script_editor.toPlainText() + f" {hidden}=false"
        )
        window.edit_support("N1")
        assert len(seen[-1]) == 6
        support = compile_commands(window.script_editor.toPlainText())["supports"][0]
        assert support[hidden] is False
    _close(window)
