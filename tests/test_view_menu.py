# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 09:54 CET: Claude Opus 5.6: Tests the View menu and the example models
# 2026-12-25 02:52 CET: Claude Opus 5.6: Measures the view in m
# 2026-12-26 20:52 CET: Claude Opus 5.6: Expects results with three decimals

"""The View menu hides parts of the drawing but never changes the model."""

from pathlib import Path

import pytest
from PySide6.QtCore import QPointF
from PySide6.QtWidgets import QApplication, QGraphicsSimpleTextItem

from myfem.config import UserConfig, load_user_config, save_user_config
from myfem.gui.main_window import MainWindow
from myfem.script import compile_script

_FOLDER = Path(__file__).resolve().parents[1] / "docs" / "screenshots"
_BEAM = (_FOLDER / "models" / "beam.mfs").read_text(encoding="utf-8")


@pytest.fixture
def window(tmp_path: Path) -> MainWindow:
    application = QApplication.instance() or QApplication([])
    assert application is not None
    result = MainWindow(tmp_path / "config.toml")
    result.script_editor.setPlainText(_BEAM)
    result.current_script = tmp_path / "beam.mfs"
    assert result.calculate()
    result._set_result_diagram("M")
    yield result
    result.script_editor.document().setModified(False)
    result.close()


def _texts(window: MainWindow) -> list[str]:
    return [
        item.text()
        for item in window.canvas_2d.scene().items()
        if isinstance(item, QGraphicsSimpleTextItem) and item.isVisible()
    ]


@pytest.mark.parametrize(
    ("part", "text"),
    [
        ("axes", "x (m) →"),
        ("node_names", "A"),
        ("load_values", "FZ +20 kN"),
        ("loads", "FZ +20 kN"),
        ("reaction_values", "Rz = -14.792 kN"),
        ("reactions", "Rz = -14.792 kN"),
        ("result_values", "56.500"),
    ],
)
def test_texts_can_be_hidden(window: MainWindow, part: str, text: str) -> None:
    script = window.script_editor.toPlainText()
    assert text in _texts(window)
    window.view_actions[part].setChecked(False)
    assert text not in _texts(window)
    window.show_all_action.trigger()
    assert text in _texts(window)
    assert window.script_editor.toPlainText() == script


@pytest.mark.parametrize("part", ["grid", "fibers", "supports", "diagram_points"])
def test_lines_can_be_hidden(window: MainWindow, part: str) -> None:
    before = len(window.canvas_2d.scene().items())
    window.view_actions[part].setChecked(False)
    assert len(window.canvas_2d.scene().items()) < before
    window.view_actions[part].setChecked(True)
    assert len(window.canvas_2d.scene().items()) == before


def test_beams_that_meet_share_an_equal_value(window: MainWindow) -> None:
    assert _texts(window).count("-45.000") == 1


def test_hidden_loads_are_named_and_cannot_be_clicked(window: MainWindow) -> None:
    canvas, note = window.canvas_2d, window._hidden_note
    load = QPointF(-4 * 30, -15)  # The arrow of the point load at x = -4 m
    assert canvas._nearest_load(load) is not None
    assert note.text() == ""
    canvas._select_object(("load", "1"))
    window.view_actions["loads"].setChecked(False)
    window.view_actions["supports"].setChecked(False)
    assert canvas._nearest_load(load) is None
    assert canvas._nearest_support(QPointF(-8 * 30, 15)) is None
    assert canvas.selected_object() is None
    assert note.text() == "Hidden: supports, loads"


def test_choice_is_remembered(window: MainWindow, tmp_path: Path) -> None:
    window.values_button.click()
    window.view_actions["script"].setChecked(False)
    assert not window.view_actions["result_values"].isChecked()
    path = tmp_path / "config.toml"
    assert load_user_config(path).hidden_parts == ["result_values", "script"]

    other = MainWindow(path)
    assert not other.values_button.isChecked()
    assert other.script_editor.isHidden() and other.command_row.isHidden()
    other.show_all_action.trigger()
    assert other.values_button.isChecked() and not other.script_editor.isHidden()
    other.close()

    save_user_config(path, UserConfig(hidden_parts=["from a later version"]))
    MainWindow(path).close()
    path.write_text("[view]\nhidden = 3\n", encoding="utf-8")
    assert load_user_config(path).hidden_parts == []


def test_zoom_shows_the_whole_model(window: MainWindow) -> None:
    window.resize(1200, 700)
    window.show()
    QApplication.processEvents()
    window.zoom_action.trigger()
    canvas = window.canvas_2d
    visible = canvas.mapToScene(canvas.viewport().rect()).boundingRect()
    scale = canvas.pixels_per_meter
    assert visible.contains(QPointF(-8 * scale, 0))
    assert visible.contains(QPointF(3 * scale, 0))
    assert visible.width() < 20 * scale


def test_example_models_and_pictures_exist() -> None:
    models = sorted((_FOLDER / "models").glob("*.mfs"))
    assert models
    for path in models:
        assert compile_script(path)["beams"]
    text = (_FOLDER / "README.md").read_text(encoding="utf-8")
    for picture in _FOLDER.glob("*.png"):
        assert f"({picture.name})" in text
    for path in models:
        assert f"(models/{path.name})" in text
