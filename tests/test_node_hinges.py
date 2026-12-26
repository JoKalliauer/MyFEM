# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 03:17 CET: Claude Opus 5.6: Tests hinged nodes in the solver, the script, and the GUI
# 2026-12-27 00:19 CET: Claude Opus 5.6: Holds model IQ100 out of its plane with every solver

"""Tests of nodes that connect all their beams by a hinge."""

import json
import math
from pathlib import Path

import pytest
from PySide6.QtCore import QPoint
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QDialog,
    QMenu,
)
from result_log import MOMENT_TOLERANCE, parse_result_log

from myfem.beam_results import CombinationResult, read_beam_results
from myfem.buckling_results import read_buckling_results, read_plastic_results
from myfem.generator import add_structure, truss
from myfem.gui.main_window import MainWindow
from myfem.iq100_export import iq100_file
from myfem.pynite_export import CalculationError, generate_and_run
from myfem.script import (
    compile_commands,
    model_to_commands,
    set_node_hinges,
    write_model,
)

_XZ, _XY = "model 2D xz x=right z=down", "model 2D xy x=right y=up"
_STEEL = (
    "\nmaterial steel E=210E9 G=80770E6 nu=0.3 rho=78500 f_y=235E6"
    "\nsection s A=0.005 I_yy=2E-5 I_zz=2E-5 I_T=1E-6 W_pl_y=2E-4 W_pl_z=2E-4"
)


def _triangle(plane: str = _XZ) -> str:
    """Return a triangle of three bars, 4 m wide and 2 m high."""
    axis, sign, turn = ("z", -1, "RY") if plane == _XZ else ("y", 1, "RZ")
    return (
        f"{plane}{_STEEL}\nnode A x=0 {axis}=0 hinge=true\nnode B x=4 {axis}=0 hinge=true"
        f"\nnode C x=2 {axis}={2 * sign} hinge=true"
        "\nbeam AB A B\nbeam AC A C\nbeam CB C B"
        f"\nsupport A DX=true D{axis.upper()}=true {turn}=false"
        f"\nsupport B DX=false D{axis.upper()}=true {turn}=false"
    )


def _calculate(tmp_path: Path, text: str) -> Path:
    script = tmp_path / "model.mfs"
    script.write_text(text, encoding="utf-8")
    write_model(script, tmp_path / "model.json")
    output = tmp_path / "model.out"
    generate_and_run(tmp_path / "model.json", tmp_path / "model.py", output)
    return output


def _result(tmp_path: Path, text: str) -> CombinationResult:
    plane = str(compile_commands(text)["view_plane"])
    return read_beam_results(_calculate(tmp_path, text), plane)["SLS"]


@pytest.mark.parametrize("plane", (_XZ, _XY))
def test_ideal_truss(tmp_path: Path, plane: str) -> None:
    down = "FZ value=10000" if plane == _XZ else "FY value=-10000"
    result = _result(
        tmp_path, f"{_triangle(plane)}\nload node C direction={down} case=default"
    )
    # Half of the load runs down each bar at 45 degrees.
    for beam, force in (
        ("AB", 5),
        ("AC", -5 * math.sqrt(2)),
        ("CB", -5 * math.sqrt(2)),
    ):
        assert [value for _, value in result.diagrams[beam]["N"]] == pytest.approx(
            [force] * 11, abs=0.006
        )
        moment = result.extremes[beam]["My" if plane == _XZ else "Mz"]
        assert moment == pytest.approx((0, 0), abs=0.006)


@pytest.mark.parametrize("plane", (_XZ, _XY))
@pytest.mark.parametrize("order", (1, 2))
def test_moment_on_a_hinged_node_is_shared(
    tmp_path: Path, plane: str, order: int
) -> None:
    direction, component = ("MY", "My") if plane == _XZ else ("MZ", "Mz")
    text = (
        f"{_triangle(plane)}\nload node C direction={direction} value=8000 case=default"
        f"\nanalysis order={order}"
    )
    output = _calculate(tmp_path, text)
    assert "WARNING: All beams at node C are hinged" in output.read_text("utf-8")
    log = parse_result_log(output)["SLS"]
    vertical = "FZ" if plane == _XZ else "FY"
    # The moment turns counterclockwise in both views. The supports are 4 m apart and
    # form the opposite couple: up at A (z points down, y points up) and down at B.
    reactions = [log["reactions"][node][vertical] for node in "AB"]
    up = -1 if plane == _XZ else 1
    assert reactions == pytest.approx([up * 2000, -up * 2000], abs=10)
    result = read_beam_results(output, "xz" if plane == _XZ else "xy")["SLS"]
    for beam, end in (("AC", -1), ("CB", 0)):
        moments = [value for _, value in result.diagrams[beam][component]]
        assert max(map(abs, result.extremes[beam][component])) == pytest.approx(
            4, abs=0.02
        )
        far = moments[0 if end == -1 else -1]
        assert far == pytest.approx(0, abs=0.006)
    assert max(map(abs, result.extremes["AB"][component])) < 0.006


_FRAME = (
    f"{_XZ}{_STEEL}\nnode A x=0 z=0\nnode B x=0 z=-3{{}}\nnode C x=4 z=-3\nnode D x=4 z=0"
    "\nnode E x=-2 z=0"
    "\nbeam 1 A B\nbeam 2 B C{}\nbeam 3 C D\nbeam 4 E B{}"
    "\nsupport A DX=true DZ=true RY=true\nsupport D DX=true DZ=true RY=true"
    "\nsupport E DX=true DZ=true RY=true"
    "\nload distributed 2 value_start=5000 value_end=5000"
    "\nload node B direction=FX value=3000 case=default"
)


@pytest.mark.parametrize(
    "analysis", ("order=1", "order=2", "buckling=2", "plastic=true")
)
def test_same_as_releases_of_all_beams_but_one(tmp_path: Path, analysis: str) -> None:
    hinged = _FRAME.format(" hinge=true", "", "") + f"\nanalysis {analysis}"
    released = (
        _FRAME.format("", " release_start=Ry", " release_end=Ry")
        + f"\nanalysis {analysis}"
    )
    outputs = []
    for index, text in enumerate((hinged, released)):
        folder = tmp_path / str(index)
        folder.mkdir()
        outputs.append(_calculate(folder, text))
    first, second = (read_beam_results(output)["SLS"] for output in outputs)
    for node, reaction in second.reactions.items():
        assert first.reactions[node] == pytest.approx(reaction, abs=0.011)
    for beam, diagrams in second.diagrams.items():
        for name, samples in diagrams.items():
            assert [value for _, value in first.diagrams[beam][name]] == pytest.approx(
                [value for _, value in samples], abs=0.011
            )
    if analysis.startswith("buckling"):
        modes = [read_buckling_results(output)[0].modes for output in outputs]
        assert len(modes[0]) == 2
        for one, other in zip(*modes, strict=True):
            assert one.factor == pytest.approx(other.factor, rel=1e-3)
    if analysis.startswith("plastic"):
        one, other = (read_plastic_results(output)[0] for output in outputs)
        assert one == other


def test_a_clamped_support_holds_only_the_node(tmp_path: Path) -> None:
    text = (
        f"{_XZ}\nnode A x=0 z=0 hinge=true\nnode B x=4 z=0\nbeam 1 A B"
        "\nsupport A DX=true DZ=true RY=true\nsupport B DX=true DZ=true RY=false"
        "\nload distributed 1 value_start=1000 value_end=1000"
        "\nload node A direction=MY value=5000 case=default"
    )
    output = _calculate(tmp_path, text)
    assert "WARNING" not in output.read_text("utf-8")
    log = parse_result_log(output)["SLS"]
    assert log["beams"]["1"]["My_max"] == pytest.approx(2000, abs=MOMENT_TOLERANCE)
    assert log["reactions"]["A"]["MY"] == pytest.approx(-5000, abs=MOMENT_TOLERANCE)


_TRIPOD = (
    "model 3D xz x=right z=down\nnode A x=0 y=0 z=0 hinge=true"
    "\nnode B x=4 y=0 z=0 hinge=true\nnode C x=0 y=4 z=0 hinge=true"
    "\nnode T x=1 y=1 z=-3 hinge=true\nbeam 1 A T\nbeam 2 B T\nbeam 3 C T"
    + "".join(
        f"\nsupport {n} DX=true DY=true DZ=true RX=false RY=false RZ=false"
        for n in "ABC"
    )
)


def test_ball_joints_in_a_3d_model(tmp_path: Path) -> None:
    text = f"{_TRIPOD}\nload node T direction=FZ value=12000 case=default"
    output = _calculate(tmp_path, text)
    log = parse_result_log(output)["SLS"]
    # The load stands above a point with the weights 1/2, 1/4, and 1/4.
    for node, share in (("A", 6000), ("B", 3000), ("C", 3000)):
        assert log["reactions"][node]["FZ"] == pytest.approx(-share, abs=6)
        for name in ("MX", "MY", "MZ"):
            assert log["reactions"][node][name] == pytest.approx(0, abs=6)
    result = read_beam_results(output)["SLS"]
    for beam in "123":
        for name in ("T", "My", "Mz"):
            assert result.extremes[beam][name] == pytest.approx((0, 0), abs=0.006)


@pytest.mark.parametrize(
    ("load", "message"),
    (
        ("load node T direction=MY value=1 case=default", "cannot act on node 'T'"),
        ("load point 1 direction=MZ value=1 position=1", "spin about its axis"),
    ),
)
def test_moments_without_resistance_are_rejected(load: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        compile_commands(f"{_TRIPOD}\n{load}")


def test_moment_needs_a_beam_with_bending() -> None:
    text = _triangle().replace("beam AC A C", "beam AC A C tension_only=true")
    text = text.replace("beam CB C B", "beam CB C B tension_only=true")
    with pytest.raises(ValueError, match="tension or compression only"):
        compile_commands(f"{text}\nload node C direction=MY value=1 case=default")


def test_a_hinge_inside_a_beam_is_a_mechanism(tmp_path: Path) -> None:
    text = (
        f"{_XZ}\nnode A x=0 z=0\nnode B x=2 z=0 hinge=true\nnode C x=4 z=0"
        "\nbeam 1 A B\nbeam 2 B C\nsupport A DX=true DZ=true RY=false"
        "\nsupport C DX=true DZ=true RY=false"
        "\nload node B direction=FZ value=1000 case=default"
    )
    with pytest.raises(CalculationError, match="move freely in 1 way.*DZ at node B"):
        _calculate(tmp_path, text)


def test_script_keeps_and_changes_hinges() -> None:
    text = "node A x=0 z=0  # left\nnode B x=sqrt(2) z=0\nbeam 1 A B"
    hinged = set_node_hinges(text, ["A", "B"], True)
    assert hinged.splitlines()[:2] == [
        "node A x=0 z=0 hinge=true # left",
        "node B x=sqrt(2) z=0 hinge=true",
    ]
    model = compile_commands(hinged)
    assert all(node["hinge"] is True for node in model["nodes"])
    # The releases exist only in the solver, so the beam stays as it was written.
    assert "releases_start" not in model["beams"][0]
    assert compile_commands(model_to_commands(model))["nodes"] == model["nodes"]
    assert "hinge" not in set_node_hinges(hinged, ["A", "B"], False)
    with pytest.raises(ValueError, match="'hinge' must be true or false"):
        compile_commands("node A x=0 z=0 hinge=3")


def test_iq100_gets_one_rigid_beam_per_node() -> None:
    hinged = _FRAME.format(" hinge=true", "", "")
    released = _FRAME.format("", " release_start=Ry", " release_end=Ry")
    files = []
    for text in (hinged, released):
        model = compile_commands(text)
        combination = {"id": "SLS", "cases": {"default": 1.0}}
        files.append(iq100_file(model, combination))
    assert files[0] == files[1]


def test_generated_truss_with_hinged_nodes(tmp_path: Path) -> None:
    text, nodes, beams = add_structure("", truss(6, 1.5, 4, all_hinged=True))
    assert text.count("hinge=true") == len(nodes) == 9
    assert "release" not in text
    loads = f"\nload node {nodes[2]} direction=FZ value=10000 case=default"
    result = _result(tmp_path, text + loads)
    # Moment of the whole truss at midspan over its height: 10 * 6 / 4 / 1.5.
    force = max(abs(result.extremes[beam]["N"][1]) for beam in beams)
    assert force == pytest.approx(10, abs=0.01)
    assert all(abs(v) < 0.006 for b in beams for v in result.extremes[b]["My"])


@pytest.fixture
def window(tmp_path: Path) -> MainWindow:
    application = QApplication.instance() or QApplication([])
    assert application is not None
    window = MainWindow(tmp_path / "config.toml")
    yield window
    window.script_editor.document().setModified(False)
    window.close()


def test_context_menu_hinges_all_selected_nodes(
    window: MainWindow, monkeypatch: pytest.MonkeyPatch
) -> None:
    window.script_editor.setPlainText(_triangle().replace(" hinge=true", ""))
    canvas = window.canvas_2d
    states = []

    def click(menu: QMenu, _position: QPoint) -> None:
        action = next(
            a for a in menu.actions() if a.objectName() == "hinge_node_context_action"
        )
        states.append((action.text(), action.isChecked()))
        action.trigger()

    monkeypatch.setattr(window, "_execute_context_menu", click)
    canvas.select_nodes_and_beams(["A", "B"], [])
    window._show_node_context_menu("A", QPoint())
    assert canvas._hinged_nodes == {"A", "B"}
    canvas.select_nodes_and_beams([], [])
    window._show_node_context_menu("C", QPoint())
    assert canvas._hinged_nodes == {"A", "B", "C"}
    window._show_node_context_menu("C", QPoint())
    assert canvas._hinged_nodes <= {"A", "B", "C"}
    assert states[0] == ("Hinge at 2 nodes", False)
    assert states[1:] == [("Hinge", False), ("Hinge", True)]
    window.script_editor.undo()
    assert canvas._hinged_nodes == {"A", "B", "C"}


def test_node_dialog_keeps_and_changes_the_hinge(
    window: MainWindow, monkeypatch: pytest.MonkeyPatch
) -> None:
    window.script_editor.setPlainText(_triangle())
    checks = []

    def accept(dialog: QDialog) -> int:
        box = dialog.findChild(QCheckBox, "node_hinge")
        checks.append(box.isChecked())
        box.setChecked(len(checks) != 2)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", accept)
    for expected in (True, False):
        window.edit_node("C")
        assert ("C" in window.canvas_2d._hinged_nodes) is expected
    window.add_node()
    assert checks == [True, True, False]
    assert compile_commands(window.script_editor.toPlainText())["nodes"][-1]["hinge"]


_SIDEWAYS = """
material S E=210E9 G=81E9 nu=0.3 rho=78500
section Q A=0.01 I_yy=2E-5 I_zz=2E-4 I_T=1E-6
node A x=0 y=0
node B x=0 y=4
node C x=0 y=8
beam AB A B material=S section=Q
beam BC B C material=S section=Q
support A DX=true DY=true RZ=true
load node C direction=FX value=1000 case=default
"""


@pytest.mark.parametrize("solver", ["pynite", "analytic"])
def test_model_iq100_is_held_out_of_its_plane(tmp_path: Path, solver: str) -> None:
    def calculate(declaration: str, load: float, more: str = "") -> str:
        files = [tmp_path / f"model.{end}" for end in ("json", "py", "out")]
        commands = (
            f"{declaration}{_SIDEWAYS}analysis order=2 solver={solver}\n{more}"
            f"load node C direction=FY value={-load} case=default\n"
        )
        files[0].write_text(json.dumps(compile_commands(commands)), encoding="utf-8")
        generate_and_run(*files)
        return files[2].read_text(encoding="utf-8")

    def critical(inertia: float, length: float) -> float:
        return math.pi**2 * 210e9 * inertia / length**2

    # Sideways, the column buckles as a cantilever, or between its held nodes.
    assert critical(2e-5, 16) < 400e3 < critical(2e-4, 16) < critical(2e-5, 2)
    with pytest.raises(CalculationError, match="critical"):
        calculate(_XY, 400e3)
    text = calculate("model IQ100", 400e3)
    # Only the support of the user has reactions.
    reactions = text.split("Support reactions ---")[1].split("---")[0]
    assert [line[:2] for line in reactions.strip().splitlines()] == ["A:"]
    extremes = read_beam_results(tmp_path / "model.out", "xy")["SLS"].extremes
    k = math.sqrt(400e3 / (210e9 * 2e-4))
    moments = [abs(value) for beam in extremes.values() for value in beam["Mz"]]
    assert max(moments) == pytest.approx(math.tan(8 * k) / k, rel=1e-3)

    # In the plane, it still buckles, and an explicit support switches this off.
    with pytest.raises(CalculationError, match="critical"):
        calculate("model IQ100", 1.01 * critical(2e-4, 16))
    free = "support B " + " ".join(f"{d}{a}=false" for d in "DR" for a in "XYZ") + "\n"
    with pytest.raises(CalculationError, match="critical"):
        calculate("model IQ100", 400e3, free)
