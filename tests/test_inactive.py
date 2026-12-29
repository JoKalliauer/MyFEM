# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-29

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-29 01:10 CET: Claude Opus 5.6: Tests beams and loads that are switched off

"""Test beams and loads that are switched off with ``active=false``.

A model with them must give the results of a model that never had them.
"""

import json
from pathlib import Path

import pytest
from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QApplication, QMenu, QMessageBox

from myfem.beam_results import read_beam_results
from myfem.gui.main_window import MainWindow
from myfem.inactive import active_model, inactive_notes
from myfem.pynite_export import generate_and_run
from myfem.relevant import relevant_script
from myfem.ruckzuck_export import ruckzuck_text
from myfem.script import (
    compile_commands,
    model_to_commands,
    set_active,
    split_beams_at_node,
)

_SECTIONS = """material steel E=2.1E11 G=8.077E10 nu=0.3 rho=78500
section HEB300 A=0.0149 I_yy=0.0002517 I_zz=0.00008563 I_T=0.00000185
"""
_FRAME = (
    _SECTIONS
    + """node A x=0 z=0
node B x=0 z=-3
node C x=5 z=-3
node D x=5 z=0
beam 1 A B
beam 2 B C
beam 3 C D
beam 4 A C release_start=Ry release_end=Ry
support A DX=true DZ=true RY=true
support D DX=true DZ=true RY=true
load self_weight case=G
load distributed 2 value_start=10000 value_end=10000 case=G
load node B direction=FX value=20000 case=W
load point 2 direction=FZ value=7000 position=2 case=W
combination ULS G=1.35 W=1.5"""
)


def _results(script: str, folder: Path, solver: str):
    folder.mkdir()
    model, output = folder / "m.json", folder / "m.out"
    model.write_text(json.dumps(compile_commands(script)), encoding="utf-8")
    generate_and_run(model, folder / "m.py", output, solver)
    return read_beam_results(output, "xz"), output.read_text(encoding="utf-8")


@pytest.mark.parametrize("solver", ("pynite", "analytic"))
def test_results_are_those_without_the_parts(tmp_path: Path, solver: str) -> None:
    off = set_active(_FRAME, ["4"], [3], False)
    without = "\n".join(
        line
        for line in _FRAME.split("\n")
        if not line.startswith(("beam 4", "load point"))
    )
    found, log = _results(off, tmp_path / "off", solver)
    expected, _ = _results(without, tmp_path / "without", solver)
    whole, _ = _results(_FRAME, tmp_path / "whole", solver)
    assert set(found["ULS"].diagrams) == {"1", "2", "3"}
    assert found["ULS"].diagrams == expected["ULS"].diagrams
    assert found["ULS"].reactions == expected["ULS"].reactions
    assert found["ULS"].diagrams["1"] != whole["ULS"].diagrams["1"]
    assert "NOT in the results: beam 4 and 1 load." in log


def test_cantilever_without_its_second_load(tmp_path: Path) -> None:
    script = (
        _SECTIONS
        + """node A x=0 z=0
node B x=4 z=0
beam 1 A B
support A DX=true DZ=true RY=true
load point 1 direction=FZ value=5000 position=4
load point 1 direction=FZ value=9000 position=2 active=false"""
    )
    found, _ = _results(script, tmp_path / "m", "pynite")
    moments = [value for _, value in found["SLS"].diagrams["1"]["My"]]
    assert max(map(abs, moments)) == pytest.approx(5 * 4, abs=1e-3)  # M = P * L


def test_script_and_json_keep_the_option() -> None:
    off = set_active(_FRAME, ["4"], [0, 3], False)
    model = compile_commands(off)
    assert [beam["id"] for beam in model["beams"] if "active" in beam] == ["4"]
    assert [load.get("active", True) for load in model["loads"]] == [
        *(False, True, True),
        False,
    ]
    assert compile_commands(model_to_commands(model)) == model
    assert set_active(off, ["4"], [0, 3], True) == _FRAME
    assert "active" not in json.dumps(compile_commands(_FRAME))


def test_switching_keeps_comments() -> None:
    script = "node A x=0 z=0\nnode B x=1 z=0\n  beam 1 A B # a # note\n# load x"
    changed = set_active(script, ["1"], [], False)
    assert changed.split("\n")[2:] == [
        "  beam 1 A B active=false # a # note",
        "# load x",
    ]


def test_model_without_switched_off_parts_is_the_same_object() -> None:
    model = compile_commands(_FRAME)
    assert active_model(model) is model
    assert inactive_notes(model) == []


def test_everything_on_a_beam_goes_with_it() -> None:
    script = (
        _FRAME
        + """
node E x=8 z=-3
beam 5 C E
support E DX=false DZ=true RY=false
load node E direction=FZ value=1 case=G
load distributed 5 value_start=1 value_end=1 case=G
influence section 5 component=My position=1
influence section 2 component=My position=1
design member path=5"""
    )
    model = compile_commands(set_active(script, ["5"], [], False))
    active = active_model(model)
    assert "E" not in {node["id"] for node in active["nodes"]}
    assert [item["node"] for item in active["supports"]] == ["A", "D"]
    assert len(active["loads"]) == 4
    assert [line["beam"] for line in active["influence_lines"]] == ["2"]
    assert active["influence_lines"][0]["path"] == ["2"]
    assert active["design"]["members"] == []
    assert inactive_notes(model) == [
        "Switched off (active=false) and NOT in the results: beam 5.",
        (
            "With the beams that are switched off, MyFEM leaves out 2 loads there, the "
            "support at E, the influence lines, the design members."
        ),
    ]


def test_bow_and_stages_without_the_beam() -> None:
    bowed = compile_commands(
        set_active(_FRAME, ["4"], [], False)
        + "\nimperfection bow 4 direction=DY value=0.01"
        "\nimperfection sway direction=DX value=0.005"
    )
    assert [item["type"] for item in active_model(bowed)["imperfections"]] == ["sway"]
    staged = compile_commands(
        set_active(_FRAME, ["4"], [], False) + "\nstage S1 G=1\nstage S2 W=1 beams=4"
    )
    assert active_model(staged)["stages"][1].get("beams") == []


def test_what_cannot_be_calculated_is_named() -> None:
    model = compile_commands(set_active(_FRAME, "1234", [], False))
    with pytest.raises(ValueError, match="All beams are switched off"):
        active_model(model)
    script = _FRAME + (
        "\ntrain T path=2 axles=1000 direction=FZ\nenvelope E G=1..1 T=0..1"
    )
    model = compile_commands(set_active(script, ["2"], [], False))
    with pytest.raises(ValueError, match="Train 'T' runs over .* switched off: 2"):
        active_model(model)


@pytest.mark.parametrize(
    "command", ("beam 1 A B", "load node A direction=FX value=1 case=G")
)
def test_the_option_needs_true_or_false(command: str) -> None:
    script = "node A x=0 z=0\nnode B x=1 z=0\n"
    assert "active" not in json.dumps(
        compile_commands(f"{script}{command} active=true\ncombination C G=1")
    )
    with pytest.raises(ValueError, match="'active' must be true or false"):
        compile_commands(f"{script}{command} active=no")


def test_json_needs_a_boolean(tmp_path: Path) -> None:
    model = compile_commands(_FRAME)
    model["loads"][1]["active"] = "no"
    path = tmp_path / "m.json"
    path.write_text(json.dumps(model), encoding="utf-8")
    with pytest.raises(TypeError, match="active must be true or false"):
        generate_and_run(path, tmp_path / "m.py", tmp_path / "m.out")


def test_split_beam_stays_switched_off() -> None:
    off = set_active(_FRAME, ["2"], [1, 3], False)
    split = split_beams_at_node(off, "node M x=2.5 z=-3", ["2"])
    model = compile_commands(split)
    assert sum(beam.get("active") is False for beam in model["beams"]) == 2
    assert sum(load.get("active") is False for load in model["loads"]) == 3


def test_relevant_combinations_ignore_the_beam(tmp_path: Path) -> None:
    off = set_active(_FRAME, ["4"], [], False) + "\ncombination ULS2 G=1.35"
    results, _ = _results(off, tmp_path / "m", "analytic")
    script, _ = relevant_script(off, results)
    assert "beam 4 A C release_start=Ry release_end=Ry active=false" in script


def test_exports_get_the_active_model() -> None:
    model = compile_commands(set_active(_FRAME, ["4"], [], False))
    assert "Members;3\r\n" in ruckzuck_text(active_model(model))


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    return QApplication.instance() or QApplication([])


@pytest.fixture
def window(qapp: QApplication, tmp_path: Path):
    window = MainWindow(tmp_path / "config.toml")
    window.script_editor.setPlainText(_FRAME)
    yield window
    window.script_editor.document().setModified(False)
    window.close()


def _choose(window: MainWindow, monkeypatch: pytest.MonkeyPatch, name: str) -> str:
    """Let the next context menu trigger an action, and return its text."""
    texts = []

    def click(menu: QMenu, _position: QPoint) -> None:
        action = next(a for a in menu.actions() if a.objectName() == name)
        texts.append(action.text())
        action.trigger()

    monkeypatch.setattr(window, "_execute_context_menu", click)
    return texts


def test_context_menus_switch_in_one_undo_step(
    window: MainWindow, monkeypatch: pytest.MonkeyPatch
) -> None:
    texts = _choose(window, monkeypatch, "active_beam_context_action")
    window.canvas_2d.beam_context_requested.emit("4", QPoint())
    before = window.script_editor.toPlainText()
    assert "release_end=Ry active=false" in before
    assert window._inactive_note.text() == "Switched off: 1 beam"
    window.canvas_2d.select_nodes_and_beams([], ["1", "4"])
    window.canvas_2d.beam_context_requested.emit("4", QPoint())
    assert window._inactive_note.text() == "Switched off: 2 beams"
    window.script_editor.undo()
    assert window.script_editor.toPlainText() == before
    window.canvas_2d.clear_selection()
    window.canvas_2d.beam_context_requested.emit("4", QPoint())
    assert window.script_editor.toPlainText() == _FRAME
    assert window._inactive_note.text() == ""
    assert texts == ["Switch off", "Switch 2 beams off", "Switch on"]

    texts = _choose(window, monkeypatch, "active_load_context_action")
    window.canvas_2d.load_context_requested.emit("3", QPoint())
    assert "position=2 case=W active=false" in window.script_editor.toPlainText()
    window.canvas_2d.load_context_requested.emit("3", QPoint())
    assert window.script_editor.toPlainText() == _FRAME
    assert texts == ["Switch off", "Switch on"]


def test_editing_keeps_a_beam_switched_off(window: MainWindow) -> None:
    window.set_active(["4"], [], False)
    window._replace_model_command("beam", "4", "beam 4 A D", "beam")
    assert "beam 4 A D active=false" in window.script_editor.toPlainText()


def test_calculate_checks_and_shows_what_is_left(
    window: MainWindow, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    boxes = []
    for kind in ("warning", "critical"):
        monkeypatch.setattr(QMessageBox, kind, lambda *args, **_: boxes.append(args[2]))
    window.set_active(["4"], [3], False)
    window.current_script = tmp_path / "m.mfs"
    assert window.calculate()
    assert boxes == []
    assert set(window._results["ULS"].diagrams) == {"1", "2", "3"}
    saved = json.loads((tmp_path / "m.json").read_text(encoding="utf-8"))
    assert saved["beams"][3]["active"] is False
    for name in ("N", "V", "M", "u"):
        window._set_result_diagram(name)
    # A note of MyFEM after the results of IQ 100 must not disturb them.
    output = tmp_path / "m.out"
    before = read_beam_results(output, "xz")
    with output.open("a", encoding="utf-8") as log:
        log.write("WARNING: " + inactive_notes(saved)[0] + "\n")
    assert read_beam_results(output, "xz") == before
