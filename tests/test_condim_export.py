# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 17:21 CET: Claude Opus 5.6: Tests the ConDim export

"""Test the export of the largest moment to ConDim."""

import json
from dataclasses import replace
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication, QDialog, QFileDialog, QMessageBox

from myfem.beam_results import read_beam_results
from myfem.condim_export import (
    ConcreteDesign,
    DesignForces,
    condim_text,
    design_notes,
    largest_moment,
)
from myfem.gui.main_window import MainWindow
from myfem.pynite_export import generate_and_run
from myfem.script import compile_commands

_MATERIAL = "material C E=33E9 G=13.75E9 nu=0.2 rho=25000\n"
_RECTANGLE = "section R shape=rectangle b=0.3 h=0.6\n"
_BEAM = """node A x=0 z=0
node B x=6 z=0
node C x=8 z=0
beam B1 A B
beam B2 B C
support A DX=true DZ=true RY=false
support B DX=false DZ=true RY=false
load distributed B1 direction=FZ value_start=30000 value_end=30000 case=G
load node C direction=FZ value=20000 case=Q
"""
_SPAN = "model 2D xz x=right z=down\n" + _MATERIAL + _RECTANGLE + _BEAM


def _solve(script: str, path: Path) -> tuple[dict, DesignForces]:
    model = compile_commands(script)
    model_path = path / "m.json"
    model_path.write_text(json.dumps(model), encoding="utf-8")
    generate_and_run(model_path, path / "m.py", path / "m.out")
    results = read_beam_results(path / "m.out", model["view_plane"])
    axial = model.get("conventions", {}).get("axial")
    return model, largest_moment(results, axial == "compression")


def test_span_moment_between_two_samples(tmp_path: Path) -> None:
    model, forces = _solve(_SPAN + "combination ULS G=1 Q=1\n", tmp_path)
    # V(0) = q*L/2 - P*a/L = 83.33 kN, M_max = V(0)^2 / (2*q) at x = V(0) / q
    reaction = 30 * 6 / 2 - 20 * 2 / 6
    assert forces.moment == pytest.approx(reaction**2 / (2 * 30), abs=0.01)
    assert forces.position * 6 == pytest.approx(reaction / 30, abs=0.001)
    assert forces.shear == 0

    lines = condim_text(model, forces, ConcreteDesign()).split("\r\n")
    # ConDim expects the standard and the unit of force in the fifth line.
    assert lines[4] == "1 2"
    assert lines[6] == "B1 R"
    assert lines[8] == "4 3 0.050 0.050 0 0"
    assert lines[10] == "1 0.300 0.600 0.000 0.000"
    assert lines[14] == "x=2.778m ULS"
    assert lines[16] == "115.74 0.00 0.00 0.00 1.00"


def test_negative_moment_of_another_combination_governs(tmp_path: Path) -> None:
    script = _SPAN + "combination ULS G=1 Q=1\ncombination Tip G=0 Q=4\n"
    _, forces = _solve(script, tmp_path)
    assert (forces.combination, forces.beam) == ("Tip", "B2")
    assert forces.moment == pytest.approx(-4 * 20 * 2)
    assert forces.shear == pytest.approx(80)


@pytest.mark.parametrize("convention", ["", "convention axial=compression\n"])
def test_compression_is_negative_in_both_conventions(
    convention: str, tmp_path: Path
) -> None:
    script = (
        "model 2D xz x=right z=down\n"
        + convention
        + _MATERIAL
        + "section K shape=circle d=0.4\n"
        "node A x=0 z=0\nnode B x=3 z=0\nbeam B1 A B\n"
        "support A DX=true DZ=true RY=true\n"
        "load node B direction=FZ value=10000 case=default\n"
        "load node B direction=FX value=-50000 case=default\n"
    )
    model, forces = _solve(script, tmp_path)
    assert (forces.moment, forces.axial) == (-30, -50)
    text = condim_text(model, forces, ConcreteDesign())
    assert "\r\n3 0.400 0.000 0.000 0.000\r\n" in text
    assert "\r\n-30.00 -50.00 10.00 0.00 1.00\r\n" in text


def test_moment_about_z_swaps_width_and_height(tmp_path: Path) -> None:
    script = (
        "model 2D xy x=right y=up\n"
        + _MATERIAL
        + "section R shape=rectangle b=0.6 h=0.3\n"
        "node A x=0 y=0\nnode B x=4 y=0\nbeam B1 A B\n"
        "support A DX=true DY=true RZ=false\nsupport B DX=false DY=true RZ=false\n"
        "load point B1 direction=FY value=-40000 position=1 case=default\n"
    )
    model, forces = _solve(script, tmp_path)
    # The lower side is stretched: M = P*a*b/L, with the larger shear force P*b/L.
    assert (forces.axis, forces.moment, forces.shear) == ("Mz", 30, 30)
    assert "\r\n1 0.300 0.600 0.000 0.000\r\n" in condim_text(
        model, forces, ConcreteDesign()
    )


_FORCES = DesignForces("ULS", "B1", 0.5, "My", 100.0, 0.0, 0.0, 0.0, 0.0)


def _model(section: str, name: str = "S") -> dict:
    return compile_commands(
        "model 2D xz x=right z=down\n"
        + _MATERIAL
        + f"section {name} {section}\n"
        + "node A x=0 z=0\nnode B x=4 z=0\nbeam B1 A B\n"
    )


def test_t_beam_lists_the_web_before_the_flange() -> None:
    model = _model("shape=rectangles rectangles=1.0,0.2,0,0.1;0.3,0.5,0,0.45")
    design = ConcreteDesign("C30/37", "BSt 500", 0.06, 0.03, 1.4)
    text = condim_text(model, _FORCES, design)
    assert "\r\n2 0.300 0.500 1.000 0.200\r\n" in text
    # The lower edge distance comes first.
    assert "\r\n5 2 0.030 0.060 0 0\r\n" in text
    assert "\r\n100.00 0.00 0.00 0.00 1.40\r\n" in text
    with pytest.raises(ValueError, match="cannot be exported for Mz"):
        condim_text(model, replace(_FORCES, axis="Mz"), design)


@pytest.mark.parametrize(
    ("section", "message"),
    [
        ("A=0.1 I_yy=0.001 I_zz=0.001 I_T=0.001", "has no shape"),
        ("shape=polygon points=0,0;0.3,0;0.3,0.5", "cannot be exported"),
        (
            "shape=rectangles rectangles=1.0,0.2,0,0.1;0.3,0.5,0.1,0.45",
            "cannot be exported",
        ),
        ("shape=rectangle b=0.3 h=0.1", "edge distances"),
    ],
)
def test_unsuitable_sections_are_rejected(section: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        condim_text(_model(section), _FORCES, ConcreteDesign())


def test_names_are_short_ascii_texts() -> None:
    model = _model(
        "shape=rectangle b=0.3 h=0.6", "Unterzug_über_Straße_mit_langem_Namen"
    )
    line = condim_text(model, _FORCES, ConcreteDesign()).split("\r\n")[6]
    assert line == "B1 Unterzug_ueber_Strasse_mit_langem_Namen"[:32]


def test_missing_moments_and_biaxial_bending_are_reported() -> None:
    with pytest.raises(ValueError, match="no bending moment"):
        largest_moment({})
    assert len(design_notes(_FORCES)) == 1
    assert "Mz = 20.00 kNm" in design_notes(replace(_FORCES, other_moment=20.0))[1]


def test_gui_calculates_and_exports(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    application = QApplication.instance() or QApplication([])
    assert application is not None
    window = MainWindow()
    window.current_script = tmp_path / "beam.mfs"
    window.script_editor.setPlainText(_SPAN + "combination ULS G=1 Q=1\n")
    destination = tmp_path / "design.txt"
    messages: list[str] = []
    monkeypatch.setattr(QDialog, "exec", lambda _: QDialog.DialogCode.Accepted)
    monkeypatch.setattr(
        QFileDialog, "getSaveFileName", lambda *_: (str(destination), "")
    )
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: messages.append(a[-1]))
    assert window.export_condim()
    assert b"\r\n115.74 0.00 0.00 0.00 1.00\r\n" in destination.read_bytes()
    assert "Importieren von Statik-Ergebnissen" in messages[-1]
    window.close()
