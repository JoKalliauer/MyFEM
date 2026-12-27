# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 02:45 CET: Claude Opus 5.6: Tests the grid, the axis names, and ending a tool
# 2026-12-25 02:45 CET: Claude Opus 5.6: Tests zooming out, panning, selecting nodes, and the title
# 2026-12-25 02:52 CET: Claude Opus 5.6: Tests the places of texts, envelopes, and model RuckZuck
# 2026-12-26 15:48 CET: Claude Opus 5.6: Adds model IQ100
# 2026-12-27 10:15 CET: Claude Opus 5.6: Tests connected beams and the preview of the next one
# 2026-12-27 11:20 CET: Claude Opus 5.6: Tests zooming to a window

"""Tests of the grid, the axes, the view, and selecting on the canvas."""

from pathlib import Path

import numpy as np
import pytest
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QColor, QWheelEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QDoubleSpinBox,
    QGraphicsEllipseItem,
    QGraphicsSimpleTextItem,
)

from myfem.config import UserConfig, load_user_config, save_user_config
from myfem.distributed_loads import beam_axes
from myfem.gui.main_window import MainWindow
from myfem.script import compile_commands, model_to_commands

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


def _pixel(window: MainWindow, x: float, z: float) -> QPoint:
    canvas = window.canvas_2d
    return canvas.mapFromScene(QPointF(x, z) * canvas.pixels_per_meter)


def _click(window: MainWindow, x: float, z: float) -> None:
    viewport, pixel = window.canvas_2d.viewport(), _pixel(window, x, z)
    QTest.mouseMove(viewport, pixel)
    QTest.mouseClick(viewport, Qt.MouseButton.LeftButton, pos=pixel)


def _beams(window: MainWindow) -> list[str]:
    lines = window.script_editor.toPlainText().splitlines()
    return [line for line in lines if line.startswith("beam")]


def test_beams_are_connected_until_a_right_click(window: MainWindow) -> None:
    canvas = window.canvas_2d
    window.add_beam_action.trigger()
    for x in (0, 2, 4):
        _click(window, x, 0)
    assert _beams(window) == ["beam B1 N1 N2", "beam B2 N2 N3"]

    # On a node, too, the right-click only ends the chain.
    menus = []
    canvas.node_context_requested.connect(lambda *_: menus.append(1))
    right = Qt.MouseButton.RightButton
    QTest.mouseClick(canvas.viewport(), right, pos=_pixel(window, 4, 0))
    assert canvas.mode == "beam" and not menus
    _click(window, 0, 3)
    _click(window, 4, 3)
    assert _beams(window)[2:] == ["beam B3 N4 N5"]

    # A chain can end at an existing node and go on from there.
    _click(window, 4, 0)
    _click(window, 6, 0)
    assert _beams(window)[3:] == ["beam B4 N5 N3", "beam B5 N3 N6"]


def test_undo_keeps_a_valid_start_of_the_next_beam(window: MainWindow) -> None:
    window.add_beam_action.trigger()
    for x in (0, 2, 4):
        _click(window, x, 0)
    window.script_editor.undo()
    while "node N3" in window.script_editor.toPlainText():
        window.script_editor.undo()
    assert window.canvas_2d.beam_preview() is None
    _click(window, 2, 2)
    _click(window, 4, 2)
    assert _beams(window)[-1] == "beam B2 N3 N4"


def _drag(window: MainWindow, start: QPoint, end: QPoint, **options: object) -> None:
    viewport, left = window.canvas_2d.viewport(), Qt.MouseButton.LeftButton
    QTest.mousePress(viewport, left, pos=start, **options)
    QTest.mouseMove(viewport, end)
    QTest.mouseRelease(viewport, left, pos=end, **options)


def test_zoom_window_shows_the_frame_and_keeps_the_tool(window: MainWindow) -> None:
    canvas = window.canvas_2d
    window.add_beam_action.trigger()
    _click(window, 0, 0)
    window.zoom_window_action.trigger()
    assert canvas.zooming
    zoom = canvas.zoom
    start, end = _pixel(window, 1, 1), _pixel(window, 5, 3)
    corners = _place(window, start), _place(window, end)
    _drag(window, end, start)  # In both directions
    assert not canvas.zooming and canvas.zoom > 2 * zoom
    visible = canvas.mapToScene(canvas.viewport().rect()).boundingRect()
    for corner in corners:
        assert visible.contains(corner * canvas.pixels_per_meter)

    # The chain of beams goes on.
    _click(window, 3, 2)
    assert _beams(window) == ["beam B1 N1 N2"]


def test_zoom_window_can_be_canceled(window: MainWindow) -> None:
    canvas, zoom = window.canvas_2d, window.canvas_2d.zoom
    window.add_node_action.trigger()
    window.zoom_window_action.trigger()
    QTest.mouseClick(canvas.viewport(), Qt.MouseButton.RightButton)
    assert not canvas.zooming
    window.zoom_window_action.trigger()
    window.select_shortcut.activated.emit()
    assert not canvas.zooming and canvas.mode == "node" and canvas.zoom == zoom
    assert not window.script_editor.toPlainText()


def test_thin_line_previews_the_next_beam(window: MainWindow) -> None:
    canvas = window.canvas_2d
    window.add_beam_action.trigger()

    def preview(x: float, z: float) -> tuple[float, ...] | None:
        QTest.mouseMove(canvas.viewport(), _pixel(window, x, z))
        line = canvas.beam_preview()
        if line is None:
            return None
        places = (line.x1(), line.y1(), line.x2(), line.y2())
        return tuple(round(place / canvas.pixels_per_meter, 6) for place in places)

    assert preview(1, 1) is None
    _click(window, 0, 0)
    before = canvas.viewport().grab().toImage()
    assert preview(3.1, 1.9) == (0, 0, 3, 2)  # Snaps to the grid like a click.
    middle = _pixel(window, 1.5, 1) * before.devicePixelRatio()
    colors = {
        canvas.viewport().grab().toImage().pixel(middle + QPoint(0, dy))
        for dy in (-1, 0, 1)
    }
    assert min(QColor(color).lightness() for color in colors) < 180
    assert not _beams(window)

    _click(window, 3, 2)
    assert preview(5, 0) == (3, 2, 5, 0)
    assert preview(0.2, 0.2) == (3, 2, 0, 0)  # Snaps to an existing node.
    QTest.mouseClick(
        canvas.viewport(), Qt.MouseButton.RightButton, pos=_pixel(window, 5, 3)
    )
    assert preview(5, 1) is None

    _click(window, 5, 3)
    assert preview(6, 3) is not None
    window.select_shortcut.activated.emit()
    assert preview(6, 2) is None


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


_TRUSS = """
material S E=210E9 G=81E9 nu=0.3 rho=78500
section Q A=0.002 I_yy=4E-6 I_zz=4E-6 I_T=1E-7
node A x=0 z=0
node B x=3 z=0
node C x=6 z=0
node D x=3 z=-2
beam 1 A B release_end=Ry
beam 2 B C
beam 3 A D release_start=Ry
beam 4 D C release_start=Ry release_end=Ry
beam 5 B D release_start=Ry release_end=Ry
support A DX=true DZ=true RY=false
support C DX=false DZ=true RY=false
load node D direction=FX value=3000 case=W
load node D direction=FZ value=-20000 case=W
load node B direction=FX value=2000 case=G
load node B direction=FZ value=9000 case=G
combination G G=1
combination GW G=1 W=1.5
"""


def _texts(window: MainWindow) -> list[QGraphicsSimpleTextItem]:
    return [
        item
        for item in window.canvas_2d.scene().items()
        if isinstance(item, QGraphicsSimpleTextItem)
        and item.isVisible()
        and item.data(0) != "axes"
    ]


def _assert_no_overlap(window: MainWindow) -> None:
    texts = _texts(window)
    for index, text in enumerate(texts):
        for other in texts[index + 1 :]:
            assert not text.sceneBoundingRect().intersects(other.sceneBoundingRect()), (
                f"{text.text()} covers {other.text()}"
            )


@pytest.mark.parametrize("steps", [-12, -5, 0, 6])
def test_texts_do_not_cover_each_other(
    window: MainWindow, tmp_path: Path, steps: int
) -> None:
    window.script_editor.setPlainText(_TRUSS)
    window.current_script = tmp_path / "truss.mfs"
    assert window.calculate()
    _wheel(window, steps, QPoint(200, 100))
    names = {"A", "B", "C", "D"}
    loads = {"FX +3 kN", "FZ -20 kN", "FX +2 kN", "FZ +9 kN"}
    for diagram in (None, "N", "M", "V", "u"):
        window._set_result_diagram(diagram or "N")
        for index in range(window.combination_box.count()):
            window._choose_combination(index)
            _assert_no_overlap(window)
            # Loads and names are never left out.
            assert names | loads <= {item.text() for item in _texts(window)}


def test_envelope_labels_show_maximum_and_minimum(
    window: MainWindow, tmp_path: Path
) -> None:
    window.script_editor.setPlainText(_TRUSS)
    window.current_script = tmp_path / "truss.mfs"
    assert window.calculate()
    window._set_result_diagram("N")
    window._choose_combination(window.combination_box.count() - 1)
    window.zoom_action.trigger()
    canvas = window.canvas_2d
    shown = {item.text() for item in _texts(window) if item.data(0) == "result_value"}
    expected = set()
    for beam in "12345":
        single = [
            window._results[name].diagrams[beam]["N"][5][1] for name in ("G", "GW")
        ]
        assert canvas._extremes[beam]["N"] == pytest.approx((max(single), min(single)))
        expected |= {f"{value:.3f}" for value in single if abs(value) >= 0.0005}
    assert shown == expected


def test_envelope_labels_belong_to_their_line(
    window: MainWindow, tmp_path: Path
) -> None:
    source = Path(__file__).parents[1] / "docs" / "screenshots" / "models" / "frame.mfs"
    window.script_editor.setPlainText(source.read_text(encoding="utf-8"))
    window.current_script = tmp_path / "frame.mfs"
    assert window.calculate()
    window._set_result_diagram("M")
    window._choose_combination(window.combination_box.count() - 1)
    window.zoom_action.trigger()
    canvas = window.canvas_2d
    lines = [
        (beam, diagrams[canvas._result_diagram])
        for lines_of_all in (canvas._beam_diagrams, canvas._lower_diagrams)
        for beam, diagrams in lines_of_all.items()
    ]
    largest = max(abs(value) for _, line in lines for _, value in line)
    ends = {beam: (start, end) for beam, start, end in canvas._beam_endpoints}
    checked = 0
    for label in canvas._labels:
        if label.item.data(0) != "result_value":
            continue
        # Values of the curve points that are drawn exactly where the label belongs.
        values = [
            sample[1]
            for beam, line in lines
            for sample in line
            if (
                canvas._diagram_point(
                    beam,
                    canvas._node_positions[ends[beam][0]],
                    canvas._node_positions[ends[beam][1]],
                    sample,
                    largest,
                )
                - label.anchor
            ).manhattanLength()
            < 0.01
        ]
        number = float(label.item.text())
        # The exact extreme may lie between two points of the curve.
        assert any(abs(number - value) < 0.03 * largest for value in values)
        checked += 1
    assert checked >= 8


def test_ruckzuck_settings_replace_the_preferences(window: MainWindow) -> None:
    window._user_config.result_dimension = "3D"
    window._apply_result_preferences()
    canvas = window.canvas_2d
    beam = "node A x=0 z=0\nnode B x=3 z=0\nbeam 1 A B"
    for name in ("RuckZuck", "Ruckzuck"):
        window.script_editor.setPlainText(f"model {name}\n{beam}")
        assert canvas._shear_drawing == "axes"
        assert window._result_actions["V"].isVisible()
        assert not window._result_actions["Vz"].isVisible()
        model = compile_commands(window.script_editor.toPlainText())
        assert window._plane_if_2d(model) == "xz"
        window.script_editor.setPlainText(f"model 2D xz x=right z=down\n{beam}")
        assert canvas._shear_drawing == "forces"
        assert window._result_actions["Vz"].isVisible()


@pytest.mark.parametrize(
    "convention", ["", "convention axial=tension", "convention axial=compression"]
)
@pytest.mark.parametrize("first", [True, False])
def test_ruckzuck_model_survives_json(convention: str, first: bool) -> None:
    lines = [convention, "model RuckZuck"] if first else ["model RuckZuck", convention]
    model = compile_commands("\n".join([*lines, "node A x=0 z=0"]))
    axial = "compression" if "compression" in convention else "tension"
    assert model["view_plane"] == "xz"
    assert model["conventions"] == {"axial": axial, "shear_drawing": "axes"}
    commands = model_to_commands(model)
    assert "model RuckZuck" in commands.splitlines()
    assert compile_commands(commands)["conventions"] == model["conventions"]


def test_wrong_ruckzuck_conventions_are_rejected() -> None:
    with pytest.raises(ValueError, match="may only appear once"):
        compile_commands("model RuckZuck\nmodel 2D xz x=right z=down")
    model = compile_commands("model RuckZuck\nnode A x=0 z=0")
    model["view_plane"] = "xy"
    with pytest.raises(ValueError, match="x-z plane"):
        model_to_commands(model)


def test_the_pointer_icon_ends_every_tool(window: MainWindow) -> None:
    canvas, pointer = window.canvas_2d, window.select_action
    assert pointer.isChecked()
    pointer.trigger()  # A click must not switch the only active tool off.
    assert pointer.isChecked()
    for start in (
        window.add_node_action.trigger,
        window.add_beam_action.trigger,
        window._start_measuring,
    ):
        start()
        assert canvas.mode != "select"
        assert not pointer.isChecked()
        pointer.trigger()
        assert canvas.mode == "select"
        assert [a.isChecked() for a in window._tool_actions.values()] == [
            True,
            False,
            False,
            False,
        ]


def test_iq100_model_survives_json() -> None:
    model = compile_commands("model IQ100\nnode A x=0 y=0")
    assert model["view_plane"] == "xy"
    assert model["conventions"] == {"axial": "tension", "signs": "IQ100"}
    commands = model_to_commands(model)
    assert "model IQ100" in commands.splitlines()
    assert compile_commands(commands)["conventions"] == model["conventions"]
    model["view_plane"] = "xz"
    with pytest.raises(ValueError, match="needs the x-y plane"):
        model_to_commands(model)


@pytest.mark.parametrize(("x", "y"), [(3, 0), (-3, 0), (0, 3), (0, -3), (2, 1)])
def test_iq100_signs_do_not_depend_on_the_local_axes(
    window: MainWindow, x: float, y: float
) -> None:
    window.script_editor.setPlainText(
        f"model IQ100\nnode A x=0 y=0\nnode B x={x} y={y}\nbeam 1 A B"
    )
    canvas = window.canvas_2d
    assert window.result_buttons["V"].text() == "Q"
    assert window._result_actions["V"].isVisible()
    axes = beam_axes(compile_commands(window.script_editor.toPlainText()))["1"]
    canvas.set_beam_diagrams({}, {"1": dict(zip("xyz", axes, strict=True))}, {})
    # The reference fiber lies to the right of the beam direction.
    towards = np.sign(y * axes[1][0] - x * axes[1][1])
    # Positive moments stretch the reference fiber and are drawn there; Mz stretches -y.
    assert canvas._shown_sign("1", "Mz") == -towards
    assert canvas._diagram_side("1", "Mz") * canvas._shown_sign("1", "Mz") == 1
    # On the face at the beam end, positive shear forces point to the reference fiber.
    assert canvas._shown_sign("1", "Vy") == towards
    assert canvas._diagram_side("1", "Vy") * canvas._shown_sign("1", "Vy") == -1
    assert canvas._shown_sign("1", "N") == 1
    assert canvas._diagram_side("1", "N") == -1
    window.script_editor.setPlainText(
        "model 2D xy x=right y=up\nnode A x=0 y=0\nnode B x=3 y=0\nbeam 1 A B"
    )
    assert window.result_buttons["V"].text() == "V"
    assert canvas._shown_sign("1", "Vy") == 1
    assert canvas._diagram_side("1", "N") == 1
