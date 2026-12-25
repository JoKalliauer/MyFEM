# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 02:45 CET: Claude Opus 5.6: Tests the grid, the axis names, and ending a tool
# 2026-12-25 03:05 CET: Claude Opus 5.6: Tests zooming out, panning, selecting nodes, and the title

"""Tests of the grid, the axes, the view, and selecting on the canvas."""

from pathlib import Path

import pytest
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QColor, QWheelEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QDoubleSpinBox,
    QGraphicsEllipseItem,
)

from myfem.config import UserConfig, load_user_config, save_user_config
from myfem.gui.main_window import MainWindow

_BRIDGE = "model 2D xz x=right z=down\nnode A x=0 z=0\nnode B x=300 z=0\nbeam 1 A B"
_GRID_COLORS = {QColor("#e5eaf0").rgb(), QColor("#d0d9e3").rgb()}


@pytest.fixture
def window(tmp_path: Path) -> MainWindow:
    application = QApplication.instance() or QApplication([])
    assert application is not None
    result = MainWindow(tmp_path / "config.toml")
    result.resize(1200, 700)
    result.show()
    QApplication.processEvents()
    yield result
    result.script_editor.document().setModified(False)
    result.close()


def _grid_columns(window: MainWindow) -> list[int]:
    """Return the pixel columns with a grid line, near the top of the view."""
    image = window.canvas_2d.viewport().grab().toImage()
    ratio = image.devicePixelRatio()
    row = [image.pixel(x, round(3 * ratio)) for x in range(image.width())]
    background = QColor("#fbfcfe").rgb()
    return [x for x, color in enumerate(row) if color != background]


def _names_are_visible(window: MainWindow) -> bool:
    canvas = window.canvas_2d
    area = canvas.viewport().rect()
    return all(
        area.contains(canvas.mapFromScene(name.pos()))
        and area.contains(
            canvas.mapFromScene(name.pos())
            + QPoint(
                int(name.boundingRect().width()), int(name.boundingRect().height())
            )
        )
        for name in canvas._axis_names
    )


def test_axis_names_stay_visible(window: MainWindow) -> None:
    canvas = window.canvas_2d
    assert len(canvas._axis_names) == 2 and _names_are_visible(window)
    canvas.scale(4, 4)
    canvas.centerOn(300, -200)
    assert _names_are_visible(window)
    window.resize(900, 600)
    QApplication.processEvents()
    assert _names_are_visible(window)
    window.script_editor.setPlainText(_BRIDGE)
    window.zoom_action.trigger()
    assert _names_are_visible(window)


def test_grid_covers_a_long_bridge(window: MainWindow) -> None:
    canvas = window.canvas_2d
    assert canvas.grid_step == 0.5
    window.script_editor.setPlainText(_BRIDGE)
    window.zoom_action.trigger()
    visible = canvas.mapToScene(canvas.viewport().rect()).boundingRect()
    assert visible.contains(QPointF(0, 0)) and visible.contains(
        QPointF(300 * canvas.pixels_per_meter, 0)
    )
    assert canvas.grid_step in (5, 10, 20)
    assert canvas.grid_step * 30 * canvas.zoom >= 12
    columns = _grid_columns(window)
    assert columns[0] < 60 and columns[-1] > canvas.viewport().width() - 60
    assert 10 < len(columns) < canvas.viewport().width() / 3


def test_fixed_grid_disappears_when_too_dense(window: MainWindow) -> None:
    canvas = window.canvas_2d
    canvas.set_grid_step(1.0)
    assert _grid_columns(window)
    window.script_editor.setPlainText(_BRIDGE)
    window.zoom_action.trigger()
    assert canvas.grid_step == 1.0
    # Only the stronger lines (every 5 m) could remain, if they are far enough apart.
    canvas.set_grid_step(0.1)
    assert _grid_columns(window) in ([], _axis_column(window))


def _axis_column(window: MainWindow) -> list[int]:
    canvas = window.canvas_2d
    x = canvas.mapFromScene(QPointF(0, 0)).x()
    return [column for column in _grid_columns(window) if abs(column - x) <= 2]


def test_clicks_snap_to_the_chosen_grid(window: MainWindow) -> None:
    canvas = window.canvas_2d
    canvas.set_grid_step(0.1)
    canvas.scale(4, 4)
    canvas.centerOn(0, 0)
    window._set_canvas_mode("node")
    for x in (0.31, 0.42):  # Nodes 0.1 m apart are possible.
        place = canvas.mapFromScene(QPointF(30 * x, -30 * 0.2))
        QTest.mouseClick(canvas.viewport(), Qt.MouseButton.LeftButton, pos=place)
    lines = window.script_editor.toPlainText().splitlines()
    assert "node N1 x=0.3 y=0 z=-0.2" in lines and "node N2 x=0.4 y=0 z=-0.2" in lines


def test_preference_is_stored(
    window: MainWindow, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def choose(dialog: QDialog) -> int:
        field = dialog.findChild(QDoubleSpinBox, "grid_step")
        assert field.text() == "Automatic"
        field.setValue(2.5)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", choose)
    window.show_preferences()
    path = tmp_path / "config.toml"
    assert window.canvas_2d.grid_step == load_user_config(path).grid_step == 2.5
    other = MainWindow(path)
    assert other.canvas_2d.grid_step == 2.5
    other.close()


@pytest.mark.parametrize("value", ["-1", "nan", "true", '"1"', "1e9"])
def test_invalid_stored_grid_is_ignored(tmp_path: Path, value: str) -> None:
    path = tmp_path / "config.toml"
    save_user_config(path, UserConfig())
    text = path.read_text(encoding="utf-8")
    path.write_text(
        text.replace("grid_step = 0.0", f"grid_step = {value}"), encoding="utf-8"
    )
    assert load_user_config(path).grid_step == 0


def test_second_click_ends_a_tool(window: MainWindow) -> None:
    node, beam = window.add_node_action, window.add_beam_action
    node.trigger()
    assert window.canvas_2d.mode == "node" and node.isChecked()
    beam.trigger()
    assert window.canvas_2d.mode == "beam"
    assert beam.isChecked() and not node.isChecked()
    beam.trigger()
    assert window.canvas_2d.mode == "select" and not beam.isChecked()
    node.trigger()
    window.select_shortcut.activated.emit()
    assert window.canvas_2d.mode == "select" and not node.isChecked()


def _wheel(window: MainWindow, steps: int, pixel: QPoint) -> None:
    viewport = window.canvas_2d.viewport()
    event = QWheelEvent(
        QPointF(pixel),
        QPointF(viewport.mapToGlobal(pixel)),
        QPoint(),
        QPoint(0, 120 * steps),
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
        Qt.ScrollPhase.ScrollUpdate,
        False,
    )
    QApplication.sendEvent(viewport, event)


def _place(window: MainWindow, pixel: QPoint) -> QPointF:
    canvas = window.canvas_2d
    return canvas.mapToScene(pixel) / canvas.pixels_per_meter


def test_symbols_keep_their_size_when_zoomed_out(window: MainWindow) -> None:
    canvas = window.canvas_2d
    window.script_editor.setPlainText(_BRIDGE)
    window.zoom_action.trigger()
    assert canvas.zoom < 0.2 and canvas.transform().m11() == 1
    nodes = [
        canvas.mapFromScene(item.sceneBoundingRect()).boundingRect()
        for item in canvas.scene().items()
        if isinstance(item, QGraphicsEllipseItem)
    ]
    assert len(nodes) == 2 and all(10 <= node.width() <= 14 for node in nodes)
    place = canvas.mapFromScene(QPointF(300 * canvas.pixels_per_meter - 9, 0))
    QTest.mouseClick(canvas.viewport(), Qt.MouseButton.LeftButton, pos=place)
    assert canvas.selected_object() == ("node", "B")


@pytest.mark.parametrize("steps", [-12, -3, 5])
def test_wheel_keeps_the_place_under_the_mouse(window: MainWindow, steps: int) -> None:
    pixel = QPoint(200, 100)
    before, zoom = _place(window, pixel), window.canvas_2d.zoom
    _wheel(window, steps, pixel)
    after = _place(window, pixel)
    tolerance = 2 / (30 * window.canvas_2d.zoom)  # two pixels in m
    assert (after - before).manhattanLength() < 2 * tolerance
    _wheel(window, -steps, pixel)
    assert window.canvas_2d.zoom == pytest.approx(zoom, rel=1e-6) or steps == -12


@pytest.mark.parametrize("zoom", [-6, 0, 4])
def test_middle_button_moves_and_shows_everything(
    window: MainWindow, zoom: int
) -> None:
    canvas, viewport = window.canvas_2d, window.canvas_2d.viewport()
    window.script_editor.setPlainText("node A x=0 z=0\nnode B x=6 z=0\nbeam 1 A B")
    window.add_node_action.trigger()
    _wheel(window, zoom, QPoint(300, 200))
    middle, start = Qt.MouseButton.MiddleButton, QPoint(300, 200)
    text = window.script_editor.toPlainText()
    for _ in range(4):  # Further than the area around the model.
        grabbed = _place(window, start)
        QTest.mousePress(viewport, middle, pos=start)
        QTest.mouseMove(viewport, start + QPoint(250, 150))
        moved = _place(window, start + QPoint(250, 150))
        assert (moved - grabbed).manhattanLength() * 30 * canvas.zoom < 5
        QTest.mouseRelease(viewport, middle, pos=start + QPoint(250, 150))
    assert canvas.mode == "node" and window.script_editor.toPlainText() == text
    assert canvas.cursor().shape() == Qt.CursorShape.CrossCursor

    QTest.mouseDClick(viewport, middle, pos=start)
    visible = canvas.mapToScene(viewport.rect()).boundingRect()
    assert visible.contains(QPointF(0, 0))
    assert visible.contains(QPointF(6 * canvas.pixels_per_meter, 0))


def test_node_is_preferred_to_beams_and_loads(window: MainWindow) -> None:
    canvas = window.canvas_2d
    window.script_editor.setPlainText(
        "node A x=0 z=0\nnode B x=6 z=0\nnode C x=6.5 z=0\n"
        "beam 1 A B\nbeam 2 B C\nload node A direction=FZ value=1000 case=default"
    )
    assert canvas._object_at(QPointF(9, 0)) == ("node", "A")
    assert canvas._object_at(QPointF(0, -4)) == ("node", "A")
    assert canvas._object_at(QPointF(0, -18)) == ("load", "0")
    assert canvas._object_at(QPointF(40, 2)) == ("beam", "1")
    # A beam of only 15 pixels can still be selected in its middle.
    assert canvas._object_at(QPointF(187.5, 0)) == ("beam", "2")


def test_title_shows_the_file_name(window: MainWindow, tmp_path: Path) -> None:
    assert window.windowTitle() == "New model[*] - MyFEM"
    window.current_script = tmp_path / "bridge.mfs"
    assert window.windowTitle() == "bridge.mfs[*] - MyFEM"
    window.script_editor.document().setModified(False)
    window.new_script()
    assert window.windowTitle() == "New model[*] - MyFEM"
