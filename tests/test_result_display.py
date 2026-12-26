# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 02:11 CET: Claude Opus 5.6: Tests angle units, combinations, envelopes, and deflections
# 2026-12-25 05:38 CET: Claude Opus 5.6: Checks the envelope command
# 2026-12-26 20:52 CET: Claude Opus 5.6: Expects results with three decimals

"""Test the angle field and the results shown on the canvas."""

import math
import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPointF
from PySide6.QtWidgets import QApplication

from myfem.beam_results import envelope, read_beam_results
from myfem.config import UserConfig, load_user_config, save_user_config
from myfem.gui.angle_field import AngleSpinBox, angle_unit_box
from myfem.gui.main_window import MainWindow
from myfem.script import compile_commands, model_to_commands

# Simply supported, L = 4 m, E*I = 21 MNm^2; combination B acts upwards.
_BEAM = """model 2D xz x=right z=down
material steel E=210E9 G=80.77E9 nu=0.3 rho=78500
section S A=0.01 I_yy=0.0001 I_zz=0.0001 I_T=0.0001
node N1 x=0 z=0
node N2 x=4 z=0
beam B1 N1 N2 material=steel section=S
support N1 DX=true DZ=true RY=false
support N2 DX=false DZ=true RY=false
load distributed B1 direction=FZ value_start=10000 value_end=10000 case=q
combination A q=1
combination B q=-0.5"""


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    return QApplication.instance() or QApplication([])


def _enter(field: AngleSpinBox, text: str) -> None:
    field.lineEdit().setText(text)
    field.interpretText()


@pytest.mark.parametrize(
    ("text", "angle", "shown"),
    [
        ("1.57", math.pi / 2, "pi/2"),
        ("1,575", math.pi / 2, "pi/2"),
        ("1.58", math.pi / 2, "pi/2"),
        ("1.56", 1.56, "1.56"),
        ("1.59", 1.59, "1.59"),
        ("-1.58", -math.pi / 2, "-pi/2"),
        ("3.14", math.pi, "pi"),
        ("3.15", math.pi, "pi"),
        ("4.71", 3 * math.pi / 2, "3*pi/2"),
        ("6.28", 2 * math.pi, "2*pi"),
        ("0.01", 0.01, "0.01"),
        ("0", 0.0, "0*pi"),
        ("tau/8", math.pi / 4, "pi/4"),
        ("rad(30)", math.pi / 6, "pi/6"),
    ],
)
def test_angles_in_rad_snap(
    qapp: QApplication, text: str, angle: float, shown: str
) -> None:
    field = AngleSpinBox()
    assert field.lineEdit().text() == "0*pi"
    _enter(field, text)
    assert field.radians() == pytest.approx(angle, abs=1e-15)
    field.editingFinished.emit()
    assert field.lineEdit().text().replace(",", ".") == shown


def test_angle_units_describe_the_same_angle(qapp: QApplication) -> None:
    field = AngleSpinBox(math.pi / 2)
    box = angle_unit_box([field], "rad")
    assert field.lineEdit().text() == "pi/2"
    for unit, shown in (("deg", "90"), ("gon", "100"), ("tau", "0.25")):
        box.setCurrentIndex(box.findData(unit))
        assert field.lineEdit().text().replace(",", ".") == shown
        _enter(field, "0")
        assert field.radians() == 0
        _enter(field, shown)
        assert field.radians() == math.pi / 2
    # Only entries in rad snap.
    box.setCurrentIndex(box.findData("deg"))
    _enter(field, "90.2")
    assert field.radians() == pytest.approx(math.radians(90.2))


def test_given_angles_stay_exact_until_they_are_changed(qapp: QApplication) -> None:
    field = AngleSpinBox(1.5751)
    field.interpretText()
    field.editingFinished.emit()
    assert field.radians() == 1.5751
    field.set_unit("deg")
    field.set_unit("rad")
    assert field.radians() == 1.5751


def test_angle_unit_is_a_preference(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    assert UserConfig().angle_unit == "rad"
    save_user_config(path, UserConfig(angle_unit="gon"))
    assert load_user_config(path).angle_unit == "gon"


def test_only_planar_models_are_written_as_2d() -> None:
    def declaration(script: str) -> str:
        return model_to_commands(compile_commands(script)).splitlines()[0]

    assert declaration(_BEAM) == "model 2D xz x=right z=down"
    for old, new in (
        ("x=4 z=0", "x=4 y=1 z=0"),
        ("direction=FZ", "direction=FY"),
        ("DX=false DZ=true RY=false", "DX=false DZ=true RY=false RX=false"),
    ):
        assert old in _BEAM
        assert declaration(_BEAM.replace(old, new)).startswith("model 3D xz")


def test_combinations_deflections_and_envelope(
    qapp: QApplication, tmp_path: Path
) -> None:
    window = MainWindow(tmp_path / "config.toml")
    window.script_editor.setPlainText(_BEAM)
    window.current_script = tmp_path / "beam.mfs"
    assert window.calculate()

    results = read_beam_results(tmp_path / "beam.out")
    assert list(results) == ["A", "B"]
    # M = q L^2 / 8 and w = 5 q L^4 / (384 E I)
    for name, load in (("A", 10.0), ("B", -5.0)):
        moment = dict(results[name].diagrams["B1"]["My"])[5.0]
        assert moment == pytest.approx(load * 4**2 / 8, abs=0.01)
        middle = results[name].deflections["B1"][10]
        assert middle[0] == 0.5
        sag = 5 * load * 1e3 * 4**4 / (384 * 210e9 * 1e-4) * 1e3
        assert middle[3] == pytest.approx(sag, rel=1e-4)
        assert results[name].reactions["N1"][1] == pytest.approx(-load * 2, abs=0.01)
    limits = envelope(results)
    assert limits.lower is not None
    assert limits.extremes["B1"]["My"] == pytest.approx((20.0, -10.0), abs=0.01)
    assert dict(limits.lower["B1"]["My"])[5.0] == pytest.approx(-10, abs=0.01)
    assert not limits.reactions and not limits.deflections

    canvas, box = window.canvas_2d, window.combination_box

    def values() -> set[str]:
        items = canvas.scene().items()
        return {item.text() for item in items if item.data(0) == "result_value"}

    def choose(index: int) -> None:
        box.setCurrentIndex(index)
        box.activated.emit(index)

    # Reactions and diagrams belong to the same combination.
    assert box.count() == 3
    window.result_buttons["M"].click()
    assert values() == {"20.000"}
    assert canvas._support_reactions["N1"][1] == pytest.approx(-20, abs=0.01)
    assert canvas._values_at(QPointF(61, 0)) == "B1, 2 m from N1\nMy = 20.000 kNm"
    choose(1)
    assert values() == {"-10.000"}
    assert canvas._support_reactions["N1"][1] == pytest.approx(10, abs=0.01)
    choose(2)
    assert values() == {"20.000", "-10.000"}
    assert "My = 20.000 / -10.000 kNm" in canvas._values_at(QPointF(61, 0))
    window.values_button.click()
    assert values() == set()
    window.values_button.click()

    window.result_buttons["u"].click()
    assert "Choose a load combination" in window.statusBar().currentMessage()
    choose(0)
    assert values() == {"1.587 mm"}
    assert "u_z = 1.587 mm" in canvas._values_at(QPointF(60, 0))
    lines = [i for i in canvas.scene().items() if i.data(0) == "deflection"]
    assert lines[0].path().boundingRect().bottom() == pytest.approx(45, abs=0.5)

    # A new calculation keeps the chosen combination.
    choose(1)
    assert window.calculate()
    assert box.currentData() == "B"
    window.script_editor.document().setModified(False)
    window.close()


def test_envelope_command_without_combinations(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = MainWindow(tmp_path / "config.toml")
    lines = [line for line in _BEAM.split("\n") if not line.startswith("combination")]
    window.script_editor.setPlainText(
        "\n".join(lines).replace("case=q", "case=Q")
        + "\ntrain T path=B1 axles=10E3,10E3 spacing=1\nenvelope E T=0..1.5\n"
    )
    window.current_script = tmp_path / "beam.mfs"
    assert window.calculate()
    assert window.combination_box.itemData(0) == "E"
    canvas = window.canvas_2d
    window.result_buttons["M"].click()
    drawn = {
        item.text() for item in canvas.scene().items() if item.data(0) == "result_value"
    }
    # 1.5 * 2 P / L * (L / 2 - a / 4)^2 in the most unfavourable position
    largest = 1.5 * 2 * 10 / 4 * (2 - 0.25) ** 2
    found = window._results["E"].extremes["B1"]["My"]
    assert found == pytest.approx((largest, 0), rel=0.01)
    assert drawn
    window.result_buttons["u"].click()
    assert "no deflection line" in window.statusBar().currentMessage()

    # Only combinations have internal forces that act together.
    messages: list[str] = []
    monkeypatch.setattr(
        "myfem.gui.main_window.QMessageBox.critical",
        lambda *args: messages.append(args[2]),
    )
    monkeypatch.setattr(
        "myfem.gui.main_window.QMessageBox.warning",
        lambda *args: messages.append(args[2]),
    )
    assert not window.export_inca2()
    window.buckling_action.trigger()
    assert "load combination" in messages[-1]
    assert not window.buckling_action.isChecked()
