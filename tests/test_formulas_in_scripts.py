# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 02:26 CET: Claude Opus 5.6: Tests formulas as values of script commands

"""Test formulas such as ``x=sin(pi/4)`` in MyFEM scripts."""

import math
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QDialog, QDoubleSpinBox, QMessageBox

from myfem.gui.main_window import MainWindow
from myfem.script import compile_commands, is_planar, split_beams_at_node
from myfem.transform import Transformation, move_objects, scale_objects

_FORMULAS = """model 2D xz x=right z=down
material steel E=210*10^9 G=210e9/(2*(1+0.3)) nu=0.3 rho=78500 alpha=1.2*10^-5
section S A=0.1*0.2 I_yy=0.1*0.2^3/12 I_zz=0.2*0.1^3/12 I_T=1e-5
node N1 x=sin(pi/4) y=0 z=sqrt(2)/2
node N2 x=sin(pi/4)+sqrt(2) y=sin(pi) z=sqrt(2)/2
beam B1 N1 N2 material=steel section=S bedding_DZ=2*10^6
support N1 DX=true DZ=true RY=false u_DZ=1/100
support N2 DX=false DZ=false RY=false k_DZ=5*10^6
load point B1 direction=FZ value=1000*sqrt(2) position=sqrt(2)/2 case=G1
load distributed B1 value_start=-2*500 value_end=1e3 position_end=2^0.5 case=G1
load temperature B1 gradient_z=30/0.2 case=G1
combination ULS G1=1.35*0.9"""


def test_all_numbers_can_be_formulas() -> None:
    model = compile_commands(_FORMULAS)
    root = math.sqrt(2)
    first, second = model["nodes"]
    assert (first["x"], first["z"]) == pytest.approx((root / 2, root / 2))
    assert second["x"] == pytest.approx(1.5 * root)
    # sin(pi) is exactly zero, so the model stays planar.
    assert second["y"] == 0
    assert is_planar(model, "xz")
    assert model["materials"][0]["G"] == pytest.approx(210e9 / 2.6)
    assert model["sections"][0]["I_yy"] == pytest.approx(0.1 * 0.2**3 / 12)
    assert model["beams"][0]["bedding"] == {"DZ": 2e6}
    assert model["supports"][0]["displacements"] == {"DZ": 0.01}
    assert model["supports"][1]["springs"] == {"DZ": 5e6}
    point, line, temperature = model["loads"]
    assert (point["value"], point["position"]) == pytest.approx((1000 * root, root / 2))
    assert line["value_start"] == -1000
    # Rounding must not move the end of a load beyond the beam.
    assert line["position_end"] <= model["beams"][0]["length"]
    assert temperature["gradient_z"] == pytest.approx(150)
    cases = model["load_combinations"][0]["cases"]
    assert cases == pytest.approx({"G1": 1.215})


def test_a_point_load_can_be_at_the_calculated_beam_end() -> None:
    model = compile_commands(
        "node A x=0 z=0\nnode B x=0.1 z=0.7\nbeam B1 A B\n"
        "load point B1 direction=FZ value=1 position=sqrt(0.5)*(1+1e-15)"
    )
    assert model["loads"][0]["position"] <= model["beams"][0]["length"]


@pytest.mark.parametrize(
    ("value", "message"),
    [
        ("sin(pi/4", "'x' must be a number: .*not a complete formula"),
        ("abc", "'x' must be a number: Formulas may contain"),
        ("1/0", "Division by zero"),
        ("sqrt(-1)", "'x' must be a number"),
        ("__import__('os')", "'x' must be a number"),
        ("true", "'x' must be a number"),
    ],
)
def test_wrong_formulas_are_reported(value: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        compile_commands(f'node N1 "x={value}" z=0')


def test_names_that_look_like_formulas_stay_names() -> None:
    model = compile_commands(
        "material pi E=1 G=1 nu=0 rho=0\nnode N1 x=0 z=0\nnode N2 x=1 z=0\n"
        "beam B1 N1 N2 material=pi"
    )
    assert model["beams"][0]["material"] == "pi"


def test_editing_commands_understand_formulas() -> None:
    turn = Transformation.rotation("y", 180.0, (0.0, 0.0, 0.0))
    turned = move_objects(_FORMULAS, [], ["B1"], turn).text
    values = compile_commands(turned)
    assert values["loads"][0]["value"] == pytest.approx(-1000 * math.sqrt(2))
    assert "'" not in turned and "bedding_DZ=2000000" in turned

    scaled = scale_objects(_FORMULAS, [], ["B1"], (2.0, 1.0, 1.0), (0.0, 0.0, 0.0)).text
    assert compile_commands(scaled)["loads"][0]["position"] == pytest.approx(2**0.5)
    # Unchanged values keep their formula, without quotes.
    assert "value=1000*sqrt(2)" in scaled.split()

    half = "node N3 x=sin(pi/4)+sqrt(2)/2 z=sqrt(2)/2"
    parts = compile_commands(split_beams_at_node(_FORMULAS, half, ["B1"]))
    assert len(parts["beams"]) == 2
    assert sum(beam["length"] for beam in parts["beams"]) == pytest.approx(2**0.5)


@pytest.fixture
def window() -> MainWindow:
    application = QApplication.instance() or QApplication([])
    assert application is not None
    result = MainWindow()
    result.script_editor.setPlainText(_FORMULAS)
    yield result
    result.script_editor.document().setModified(False)
    result.close()


def test_dialogs_keep_unchanged_formulas(
    window: MainWindow, monkeypatch: pytest.MonkeyPatch
) -> None:
    accepted = QDialog.DialogCode.Accepted
    # A warning must fail the test instead of waiting for a click.
    monkeypatch.setattr(QMessageBox, "warning", lambda *texts: pytest.fail(texts[-1]))
    monkeypatch.setattr(QDialog, "exec", lambda _dialog: accepted)
    window.edit_node("N1")
    window.edit_support("N2")
    window.edit_beam("B1")
    window.edit_load(0)
    text = window.script_editor.toPlainText()
    for formula in (
        "x=sin(pi/4)",
        "z=sqrt(2)/2",
        "k_DZ=5*10^6",
        "bedding_DZ=2*10^6",
        "value=1000*sqrt(2)",
        "position=sqrt(2)/2",
    ):
        assert formula in text.split()

    def change(dialog: QDialog) -> QDialog.DialogCode:
        dialog.findChild(QDoubleSpinBox, "edit_node_x").setValue(0.5)
        return accepted

    monkeypatch.setattr(QDialog, "exec", change)
    window.edit_node("N1")
    assert "node N1 x=0.5 y=0 z=sqrt(2)/2" in window.script_editor.toPlainText()
