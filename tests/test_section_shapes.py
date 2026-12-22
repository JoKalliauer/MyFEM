# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 09:39 CET: Claude Opus 5.6: Tests section shapes

"""Section shapes compared with analytical section properties."""

import json
import math
from pathlib import Path

import pytest
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
)

from myfem.beam_results import read_beam_results
from myfem.gui.main_window import MainWindow
from myfem.pynite_export import generate_and_run
from myfem.script import compile_commands, model_to_commands
from myfem.section_shapes import shape_properties

_T_BEAM = "shape=rectangles rectangles=1.0,0.2,0,0.1;0.3,0.5,0,0.45"
_ANGLE = "shape=polygon points=0,0;0.1,0;0.1,0.01;0.01,0.01;0.01,0.1;0,0.1"


def _section(options: str) -> dict[str, object]:
    return compile_commands(f"section S {options}")["sections"][0]


def _polygon(*points: tuple[float, float]) -> dict[str, float]:
    return shape_properties({"type": "polygon", "points": [list(p) for p in points]})


def _model(options: str) -> str:
    return (
        "model 2D xz x=right z=down\n"
        "material M E=30E9 G=12.5E9 nu=0.2 rho=25000\n"
        f"section S {options}\n"
        "node N1 x=0 z=0\nnode N2 x=4 z=0\nbeam B1 N1 N2\n"
        "support N1 DX=true DY=true DZ=true RX=true RY=true RZ=true\n"
        "load node N2 direction=FZ value=10000 case=default"
    )


def test_rectangle() -> None:
    section = _section("shape=rectangle b=0.3 h=1/2")
    assert section["shape"] == {"type": "rectangle", "b": 0.3, "h": 0.5}
    assert section["A"] == pytest.approx(0.15)
    assert section["A_web"] == section["A"]
    assert section["I_yy"] == pytest.approx(0.3 * 0.5**3 / 12)
    assert section["I_zz"] == pytest.approx(0.5 * 0.3**3 / 12)
    assert section["W_pl_y"] == pytest.approx(0.3 * 0.5**2 / 4)
    assert section["W_pl_z"] == pytest.approx(0.5 * 0.3**2 / 4)
    # Tables for a square: I_T = 0.1406 * b^4
    assert _section("shape=rectangle b=1 h=1")["I_T"] == pytest.approx(0.14058, 1e-4)


def test_circle() -> None:
    section = _section("shape=circle d=0.4")
    assert section["A"] == pytest.approx(math.pi * 0.2**2)
    assert section["I_yy"] == section["I_zz"] == pytest.approx(math.pi * 0.2**4 / 4)
    assert section["I_T"] == pytest.approx(math.pi * 0.2**4 / 2)
    assert section["W_pl_y"] == pytest.approx(0.4**3 / 6)


def test_joined_rectangles() -> None:
    section = _section(_T_BEAM)
    centroid = (0.2 * 0.1 + 0.15 * 0.45) / 0.35
    assert section["A"] == pytest.approx(0.35)
    assert section["I_yy"] == pytest.approx(
        (1.0 * 0.2**3 + 0.3 * 0.5**3) / 12
        + 0.2 * (centroid - 0.1) ** 2
        + 0.15 * (0.45 - centroid) ** 2
    )
    assert section["I_zz"] == pytest.approx((0.2 * 1.0**3 + 0.5 * 0.3**3) / 12)
    # The plastic neutral axis lies in the flange, at z = 0.35 / 2 / 1.0.
    axis = 0.175
    assert section["W_pl_y"] == pytest.approx(
        axis**2 / 2 + (0.2 - axis) ** 2 / 2 + 0.15 * (0.45 - axis)
    )
    assert "I_yz" not in section and "A_web" not in section

    # Two halves act as one rectangle, wherever the origin is.
    halves = _section("shape=rectangles rectangles=0.3,0.2,50,7;0.3,0.3,50,7.25")
    whole = _section("shape=rectangle b=0.3 h=0.5")
    for key in ("A", "I_yy", "I_zz", "W_pl_y", "W_pl_z"):
        assert halves[key] == pytest.approx(whole[key], 1e-9)
    assert halves["I_T"] == pytest.approx(whole["I_T"], 2e-4)


def test_box_section_with_a_hole() -> None:
    t, m = 0.01, 0.99  # Thickness and centre line of a square tube, 1 m wide
    plates = f"1,{t},0,0;1,{t},0,{m};{t},{1 - 2 * t},{-m / 2},{m / 2};{t},{1 - 2 * t},{m / 2},{m / 2}"
    section = _section(f"shape=rectangles rectangles={plates}")
    assert section["I_yy"] == pytest.approx((1 - 0.98**4) / 12)
    assert section["W_pl_y"] == pytest.approx((1 - 0.98**3) / 4)
    # Bredt's formula 4 * A_m^2 / (s / t) for thin walls
    assert section["I_T"] == pytest.approx(m**3 * t, 0.01)


def test_polygon() -> None:
    height = math.sqrt(3) / 2
    triangle = _polygon((0, 0), (1, 0), (0.5, height))
    assert triangle["A"] == pytest.approx(height / 2)
    assert triangle["I_yy"] == pytest.approx(height**3 / 36)
    assert triangle["I_zz"] == pytest.approx(height / 48)
    assert triangle["I_T"] == pytest.approx(math.sqrt(3) / 80, 3e-4)
    assert triangle["W_pl_y"] == pytest.approx(height**2 * (2 - math.sqrt(2)) / 6)
    # The order of the corners does not matter.
    assert _polygon((0.5, height), (1, 0), (0, 0)) == pytest.approx(triangle)

    corners = [
        (math.cos(a / 50 * math.pi), math.sin(a / 50 * math.pi)) for a in range(100)
    ]
    assert _polygon(*corners)["I_T"] == pytest.approx(math.pi / 2, 2e-3)

    thin = _polygon((0, 0), (0.01, 0), (0.01, 1), (0, 1))
    assert thin["I_T"] == pytest.approx(0.01**3 / 3 * (1 - 0.0063), 3e-3)


def test_angle_has_a_product_of_inertia() -> None:
    section = _section(_ANGLE)
    c = (0.001 * 0.05 + 0.0009 * 0.005) / 0.0019
    expected = 0.001 * (0.05 - c) * (0.005 - c) + 0.0009 * (0.005 - c) * (0.055 - c)
    assert section["I_yz"] == pytest.approx(expected)


@pytest.mark.parametrize(
    ("options", "message"),
    [
        ("shape=rectangle b=0.3", "needs h"),
        ("shape=rectangle b=0.3 h=0", "h must be a positive"),
        ("shape=rectangle b=0.3 h=0.5 d=1", "Unknown option"),
        ("shape=ellipse d=1", "shape must be one of"),
        ("shape=circle d=big", "d must be a number"),
        ("shape=rectangles rectangles=1,1,0", "Entry 1 of rectangles needs b,h,y,z"),
        ("shape=rectangles rectangles=1,1,0,0;1,1,0,0.5", "1 and 2 overlap"),
        ("shape=rectangles rectangles=1,1,0,0;1,1,0,2", "not connected"),
        ("shape=rectangles rectangles=1,1,0,0;1,1,1,1", "not connected"),
        ("shape=polygon points=0,0;1,0", "needs 3 to"),
        ("shape=polygon points=0,0;1,1;1,0;0,1", "cross or touch"),
        ("shape=polygon points=0,0;1,0;2,0", "cross or touch"),
        ("shape=polygon points=0,0;1,0;1,1;0,0", "are equal"),
        ("shape=polygon points=0,0;2,0;2,1;1,0;0,1", "cross or touch"),
        ("A=1 I_yy=1 I_zz=1", "Missing option"),
    ],
)
def test_impossible_shapes_are_rejected(options: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        _section(options)


def test_json_round_trip_keeps_shapes_and_replaced_values() -> None:
    for options in (
        "shape=rectangle b=0.3 h=0.5 I_T=0 A_Vz=0.125",
        "shape=circle d=0.4 A=0.1",
        _T_BEAM,
        _ANGLE,
    ):
        model = compile_commands(_model(options))
        text = model_to_commands(json.loads(json.dumps(model)))
        assert compile_commands(text)["sections"] == model["sections"]
        line = next(line for line in text.splitlines() if line.startswith("section"))
        assert "I_yy" not in line and "'" not in line
    assert _section("shape=rectangle b=0.3 h=0.5 I_T=0")["I_T"] == 0


def test_cantilever_with_a_shape(tmp_path: Path) -> None:
    for options, warns in (("shape=rectangle b=0.3 h=0.5", False), (_ANGLE, True)):
        model = compile_commands(_model(options))
        source, output = tmp_path / "m.json", tmp_path / "m.out"
        source.write_text(json.dumps(model), encoding="utf-8")
        generate_and_run(source, tmp_path / "m.py", output)
        text = output.read_text(encoding="utf-8")
        assert ("WARNING: The local y and z axes" in text) is warns
        end = read_beam_results(output)["SLS"].deflections["B1"][-1]
        inertia = model["sections"][0]["I_yy"]
        assert end[-1] == pytest.approx(1000 * 1e4 * 4**3 / (3 * 30e9 * inertia), 1e-4)


def test_json_with_an_impossible_shape_is_rejected(tmp_path: Path) -> None:
    model = compile_commands(_model("shape=circle d=0.4"))
    model["sections"][0]["shape"]["d"] = -1
    source = tmp_path / "m.json"
    source.write_text(json.dumps(model), encoding="utf-8")
    with pytest.raises(ValueError, match="'S': d must be a positive"):
        generate_and_run(source, tmp_path / "m.py", tmp_path / "m.out")


def test_section_dialog_edits_shapes(monkeypatch: pytest.MonkeyPatch) -> None:
    application = QApplication.instance() or QApplication([])
    assert application is not None
    window = MainWindow()
    window.script_editor.setPlainText(_model("shape=rectangle b=0.3 h=1/2 I_T=0"))
    warnings: list[str] = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: warnings.append(a[-1]))

    def run(action) -> str:
        def execute(dialog: QDialog) -> QDialog.DialogCode:
            action(dialog)
            buttons = dialog.findChildren(QPushButton)
            next(button for button in buttons if button.text() == "Save").click()
            return QDialog.DialogCode.Accepted

        monkeypatch.setattr(QDialog, "exec", execute)
        window.manage_sections()
        lines = window.script_editor.toPlainText().splitlines()
        return next(line for line in lines if line.startswith("section"))

    def value(dialog: QDialog, name: str) -> QDoubleSpinBox:
        return dialog.findChild(QDoubleSpinBox, f"section_{name}")

    def widen(dialog: QDialog) -> None:
        assert not value(dialog, "A").isEnabled()
        value(dialog, "b").setValue(0.4)
        assert value(dialog, "A").value() == pytest.approx(0.2)
        assert value(dialog, "I_T").value() == 0

    # The formula and the replaced value stay.
    assert run(widen) == "section S shape=rectangle b=0.4 h=1/2 I_T=0"

    def choose(dialog: QDialog, kind: str, text: str) -> None:
        box = dialog.findChild(QComboBox, "section_shape")
        box.setCurrentIndex(box.findData(kind))
        name = {"polygon": "section_points"}.get(kind, "section_rectangles")
        dialog.findChild(QPlainTextEdit, name).setPlainText(text)

    line = run(lambda dialog: choose(dialog, "polygon", "0, 0\n1, 0\n\n1, 1"))
    assert line == "section S shape=polygon points=0,0;1,0;1,1 I_T=0"

    def cross(dialog: QDialog) -> None:
        choose(dialog, "rectangles", "1, 1, 0, 0\n1, 1, 0, 0.5")
        message = dialog.findChild(QLabel, "section_shape_message")
        assert "overlap" in message.text()

    assert run(cross) == line
    assert "overlap" in warnings.pop()

    def plain(dialog: QDialog) -> None:
        dialog.findChild(QComboBox, "section_shape").setCurrentIndex(0)
        assert value(dialog, "A").isEnabled()

    assert run(plain).startswith("section S A=0.5 I_yy=")
    assert not warnings
    window.script_editor.document().setModified(False)
    window.close()
