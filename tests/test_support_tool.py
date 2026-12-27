# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-27

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-27 11:20 CET: Claude Opus 5.6: Tests choosing the places of supports on the canvas

"""Tests of adding supports on the canvas."""

from collections.abc import Callable
from pathlib import Path

import pytest
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QLabel,
    QMenu,
    QPushButton,
)

from myfem.gui.main_window import MainWindow
from myfem.script import compile_commands

_FRAME = """model 2D xz x=right z=down
node A x=0 z=0
node B x=4 z=0
node C x=8 z=0
beam B1 A B
beam B2 B C"""
_CTRL = Qt.KeyboardModifier.ControlModifier
_LEFT, _RIGHT = Qt.MouseButton.LeftButton, Qt.MouseButton.RightButton
_ACCEPTED = QDialog.DialogCode.Accepted
_REJECTED = QDialog.DialogCode.Rejected


@pytest.fixture
def window(tmp_path: Path) -> MainWindow:
    application = QApplication.instance() or QApplication([])
    assert application is not None
    result = MainWindow(tmp_path / "config.toml")
    result.resize(1200, 700)
    result.show()
    result.script_editor.setPlainText(_FRAME)
    QApplication.processEvents()
    yield result
    result.script_editor.document().setModified(False)
    result.close()


@pytest.fixture
def dialogs(monkeypatch: pytest.MonkeyPatch) -> list:
    """Return a list for the reactions to the next dialogs; each gets the dialog."""
    reactions: list[Callable[[QDialog], int]] = []
    monkeypatch.setattr(QDialog, "exec", lambda dialog: reactions.pop(0)(dialog))
    return reactions


def _pixel(window: MainWindow, x: float, z: float) -> QPoint:
    canvas = window.canvas_2d
    return canvas.mapFromScene(QPointF(x, z) * canvas.pixels_per_meter)


def _click(window: MainWindow, x: float, z: float, more: bool = False) -> None:
    keys = _CTRL if more else Qt.KeyboardModifier.NoModifier
    viewport = window.canvas_2d.viewport()
    QTest.mouseClick(viewport, _LEFT, keys, _pixel(window, x, z))


def _supports(window: MainWindow) -> dict[str, list[str]]:
    """Return the free directions of all supports."""
    model = compile_commands(window.script_editor.toPlainText())
    return {
        support["node"]: [d for d in ("DX", "DZ", "RY") if not support[d]]
        for support in model["supports"]
    }


def _chosen(dialog: QDialog) -> str:
    assert dialog.objectName() == "add_support_dialog"
    return dialog.findChild(QComboBox, "support_node").currentText()


def _accept(expected: str, free: str = "") -> Callable[[QDialog], int]:
    def react(dialog: QDialog) -> int:
        assert _chosen(dialog) == expected
        if free:
            dialog.findChild(QCheckBox, f"support_{free}").setChecked(False)
        return _ACCEPTED

    return react


def _select_again(expected: str, free: str = "") -> Callable[[QDialog], int]:
    def react(dialog: QDialog) -> int:
        _accept(expected, free)(dialog)
        results = []
        dialog.finished.connect(results.append)
        dialog.show()
        dialog.findChild(QPushButton, "support_select").click()
        return results[0]

    return react


def test_support_tool_asks_after_the_click(window: MainWindow, dialogs: list) -> None:
    window.add_support_action.trigger()
    assert window.canvas_2d.mode == "support" and window.add_support_action.isChecked()
    dialogs.append(_accept("A"))
    _click(window, 0, 0)
    dialogs.append(_accept("C", "dx"))
    _click(window, 8, 0)
    assert _supports(window) == {"A": ["RY"], "C": ["DX", "RY"]}
    assert window.canvas_2d.mode == "support"
    window.add_support_action.trigger()
    assert window.canvas_2d.mode == "select"


@pytest.mark.parametrize("finish", ["click", "right", "enter"])
def test_several_nodes_get_one_support(
    window: MainWindow, dialogs: list, finish: str
) -> None:
    window.add_support_action.trigger()
    before = window.script_editor.toPlainText()
    _click(window, 0, 0, more=True)
    _click(window, 4, 0, more=True)
    _click(window, 4, 0, more=True)  # Not wanted after all
    if finish != "click":
        _click(window, 8, 0, more=True)
    assert window.script_editor.toPlainText() == before
    dialogs.append(_accept("A, C", "dx"))
    viewport = window.canvas_2d.viewport()
    if finish == "click":
        _click(window, 8, 0)
    elif finish == "right":
        QTest.mouseClick(viewport, _RIGHT, pos=_pixel(window, 2, 3))
    else:
        QTest.keyClick(window.canvas_2d, Qt.Key.Key_Return)
    assert not dialogs
    assert _supports(window) == {"A": ["DX", "RY"], "C": ["DX", "RY"]}
    window.script_editor.undo()
    assert window.script_editor.toPlainText() == before


def test_frame_chooses_nodes(window: MainWindow, dialogs: list) -> None:
    window.add_support_action.trigger()
    viewport = window.canvas_2d.viewport()
    dialogs.append(_accept("A, B"))
    QTest.mousePress(viewport, _LEFT, pos=_pixel(window, -1, -1))
    QTest.mouseMove(viewport, _pixel(window, 5, 1))
    QTest.mouseRelease(viewport, _LEFT, pos=_pixel(window, 5, 1))
    assert set(_supports(window)) == {"A", "B"}


def test_empty_place_gets_a_node_with_the_support(
    window: MainWindow, dialogs: list
) -> None:
    window.add_support_action.trigger()
    before = window.script_editor.toPlainText()
    dialogs.append(lambda _dialog: _REJECTED)
    _click(window, 2.1, 2.9)
    assert window.script_editor.toPlainText() == before

    dialogs.append(_accept("N1 (new), B, N2 (new)"))
    _click(window, 2.1, 2.9, more=True)
    _click(window, 4, 0, more=True)
    _click(window, 6, 3)
    lines = window.script_editor.toPlainText().splitlines()[6:]
    assert lines[:2] == ["node N1 x=2 y=0 z=3", "node N2 x=6 y=0 z=3"]
    assert set(_supports(window)) == {"N1", "B", "N2"}
    window.script_editor.undo()
    assert window.script_editor.toPlainText() == before


def test_first_node_of_a_model_in_the_xy_plane(
    window: MainWindow, dialogs: list
) -> None:
    window.script_editor.setPlainText("model 2D xy x=right y=up")
    window.add_support()  # There is no node yet, so the canvas asks for a place.
    assert window.canvas_2d.mode == "support"
    dialogs.append(_accept("N1 (new)"))
    _click(window, 1, -2)
    assert "node N1 x=1 y=2 z=0" in window.script_editor.toPlainText()


def test_new_node_can_split_a_beam(
    window: MainWindow, dialogs: list, monkeypatch: pytest.MonkeyPatch
) -> None:
    questions = []
    monkeypatch.setattr(
        window, "_confirm_beam_split", lambda text: questions.append(text) or True
    )
    window.add_support_action.trigger()
    dialogs.append(_accept("N1 (new)"))
    _click(window, 2, 0)
    model = compile_commands(window.script_editor.toPlainText())
    assert len(questions) == 1 and "B1" in questions[0]
    assert len(model["beams"]) == 3 and set(_supports(window)) == {"N1"}


def test_dialog_sends_back_to_the_canvas(window: MainWindow, dialogs: list) -> None:
    dialogs.append(_select_again("A", "dx"))
    window.add_support("A")
    assert window.canvas_2d.mode == "support" and not _supports(window)
    # The settings stay, and Ctrl keeps the nodes chosen so far.
    _click(window, 4, 0, more=True)
    dialogs.append(_select_again("A, B, C"))
    _click(window, 8, 0)
    dialogs.append(_accept("B"))
    _click(window, 4, 0)
    assert _supports(window) == {"B": ["DX", "RY"]}
    assert window.canvas_2d.mode == "select"

    dialogs.append(_select_again("A"))
    window.add_support("A")
    window.select_shortcut.activated.emit()
    assert window.canvas_2d.mode == "select" and window._waiting_support_dialog is None
    window.add_support_action.trigger()
    dialogs.append(_accept("C"))
    _click(window, 8, 0)
    assert set(_supports(window)) == {"B", "C"}


def test_existing_supports_are_edited_or_replaced(
    window: MainWindow, dialogs: list
) -> None:
    window.script_editor.setPlainText(
        f"{_FRAME}\nsupport A DX=false DZ=true RY=false\nsupport B DX=true DZ=true RY=true"
    )
    window.add_support_action.trigger()

    def edit(dialog: QDialog) -> int:
        assert dialog.objectName() == "edit_support_dialog"
        return _REJECTED

    dialogs.append(edit)
    _click(window, 0, 0)

    def replace(dialog: QDialog) -> int:
        assert _chosen(dialog) == "A, C"
        note = dialog.findChild(QLabel, "support_replaced")
        assert note.text() == "Replaces the support at A."
        return _ACCEPTED

    dialogs.append(replace)
    _click(window, 0, 0, more=True)
    _click(window, 8, 0)
    # The dialog starts with the existing support.
    assert _supports(window) == {"A": ["DX", "RY"], "B": [], "C": ["DX", "RY"]}


def test_selected_nodes_need_no_second_choice(
    window: MainWindow, dialogs: list, monkeypatch: pytest.MonkeyPatch
) -> None:
    window.canvas_2d.select_nodes_and_beams(["A", "C"], [])
    dialogs.append(_accept("A, C"))
    window.add_support_action.trigger()
    assert set(_supports(window)) == {"A", "C"}
    assert window.canvas_2d.mode == "select" and window.select_action.isChecked()
    assert not window.add_support_action.isChecked()

    def use_menu(menu: QMenu, _position: QPoint) -> None:
        (action,) = (
            a for a in menu.actions() if a.objectName() == "supports_context_action"
        )
        assert action.text() == "Support at 2 nodes"
        action.trigger()

    monkeypatch.setattr(window, "_execute_context_menu", use_menu)
    window.canvas_2d.select_nodes_and_beams(["B", "C"], [])
    dialogs.append(_accept("B, C", "dx"))
    viewport = window.canvas_2d.viewport()
    QTest.mouseClick(viewport, _RIGHT, pos=_pixel(window, 4, 0))
    assert set(_supports(window)) == {"A", "B", "C"} and not dialogs
