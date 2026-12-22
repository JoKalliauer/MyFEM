# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 17:21 CET: Claude Opus 5.6: Tests the ConDim export
# 2026-12-23 00:50 CET: Claude Opus 5.6: Tests the bars of circles
# 2026-12-22 17:51 CET: Claude Opus 5.6: Tests all extreme forces, T-beam reduction, and biaxial bending
# 2026-12-22 19:50 CET: Claude Opus 5.6: Tests that long names are cut off

"""Test the export of concrete sections to ConDim."""

import json
from dataclasses import replace
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication, QDialog, QFileDialog, QMessageBox

from myfem.beam_results import CombinationResult, read_beam_results
from myfem.condim_export import (
    ConcreteDesign,
    CondimExport,
    Member,
    condim_text,
    default_load_factor,
    is_concrete,
    prepare_export,
)
from myfem.gui.main_window import MainWindow
from myfem.pynite_export import generate_and_run
from myfem.script import compile_commands

_HEAD = "model 2D xz x=right z=down\nmaterial C E=33E9 G=13.75E9 nu=0.2 rho=25000\n"
_BEAM = """section R shape=rectangle b=0.3 h=0.6
node A x=0 z=0
node B x=6 z=0
node C x=8 z=0
beam B1 A B
beam B2 B C
support A DX=true DZ=true RY=false
support B DX=false DZ=true RY=false
load distributed B1 direction=FZ value_start=30000 value_end=30000 case=G
load node C direction=FZ value=20000 case=Q
load node C direction=FX value=-50000 case=Q
"""


def _solve(script: str, path: Path) -> CondimExport:
    model = compile_commands(script)
    model_path = path / "m.json"
    model_path.write_text(json.dumps(model), encoding="utf-8")
    generate_and_run(model_path, path / "m.py", path / "m.out")
    return prepare_export(model, read_beam_results(path / "m.out", model["view_plane"]))


def _values(member: Member) -> dict[str, tuple[float, ...]]:
    return {
        item.name: (item.moment, item.axial, item.shear, item.torsion)
        for item in member.positions
    }


_FORCES = ("N", "Vy", "Vz", "T", "My", "Mz")


def _export(sections: str, *states: dict[str, float], beams: str = "") -> CondimExport:
    """Export beam B1 with given forces at its sections, without a calculation."""
    model = compile_commands(
        _HEAD + sections + "\nnode A x=0 z=0\nnode B x=4 z=0\nbeam B1 A B\n" + beams
    )
    diagrams = {
        name: [(float(i), state.get(name, 0.0)) for i, state in enumerate(states)]
        for name in _FORCES
    }
    extremes = {
        name: (max(v for _, v in rows), min(v for _, v in rows))
        for name, rows in diagrams.items()
    }
    ids = [beam["id"] for beam in model["beams"]]
    result = CombinationResult(
        diagrams=dict.fromkeys(ids, diagrams), extremes=dict.fromkeys(ids, extremes)
    )
    return prepare_export(model, {"ULS": result})


def test_extreme_forces_of_all_beams_with_one_section(tmp_path: Path) -> None:
    export = _solve(_HEAD + _BEAM + "combination ULS G=1 Q=1\n", tmp_path)
    (member,) = export.members
    assert member.name == "B1;B2"
    values = _values(member)
    # V(0) = q*L/2 - P*a/L; the span moment V(0)^2 / (2*q) lies between two samples.
    reaction = 30 * 6 / 2 - 20 * 2 / 6
    assert values["max My"] == pytest.approx((reaction**2 / 60, -50, 0, 0), abs=0.01)
    assert values["min My"] == pytest.approx((-40, -50, reaction - 180, 0), abs=0.01)
    assert values["max |Vz|"] == values["min My"]
    # N is constant, so the place with the largest moment counts.
    assert (
        values["max N"]
        == values["min N"]
        == values["max My"][:2]
        + (
            values["min N"][2],
            0,
        )
    )
    assert "max |T|" not in values

    lines = condim_text(export, ConcreteDesign()).split("\r\n")
    # ConDim expects the standard and the unit of force in the fifth line.
    assert lines[4] == "1 2"
    assert lines[6] == "B1;B2"
    assert lines[8] == "4 3 0.050 0.050 0 0"
    assert lines[10] == "1 0.300 0.600 0.000 0.000"
    assert lines[14] == "max My"
    assert lines[16] == "115.74 -50.00 0.00 0.00 1.40"


def test_all_combinations_and_the_compression_convention_count(tmp_path: Path) -> None:
    script = (
        _HEAD
        + "convention axial=compression\n"
        + _BEAM
        + "combination ULS G=1 Q=1\ncombination Tip G=0 Q=4\n"
    )
    values = _values(_solve(script, tmp_path).members[0])
    assert values["min My"] == pytest.approx((-160, -200, values["min My"][2], 0))
    assert values["min N"][1] == -200
    assert values["max N"][1] == -50


@pytest.mark.parametrize(
    ("combinations", "factor"),
    [
        ("", 1.4),
        ("combination A default=1\n", 1.4),
        ("combination A default=0.7\n", 1.4),
        ("combination A default=1\ncombination B default=1.35\n", 1.0),
    ],
)
def test_load_factor_depends_on_the_combinations(
    combinations: str, factor: float
) -> None:
    script = (
        _HEAD
        + "node A x=0 z=0\nnode B x=4 z=0\nbeam B1 A B\n"
        + "load node B direction=FZ value=1 case=default\n"
        + combinations
    )
    assert default_load_factor(compile_commands(script)) == factor


def test_bending_about_both_axes_gives_two_members() -> None:
    export = _export(
        "section R shape=rectangle b=0.3 h=0.6",
        {"My": 100, "Vz": 5, "Mz": -20, "Vy": 7, "N": -30, "T": -4},
        {"My": -60, "Vz": -9, "Mz": 10, "Vy": 2, "N": 10},
    )
    about_y, about_z = export.members
    assert (about_y.name, about_z.name) == ("B1 My", "B1 Mz")
    assert about_y.sizes == (0.3, 0.6, 0, 0)
    assert about_z.sizes == (0.6, 0.3, 0, 0)
    assert _values(about_y) == {
        "max My": (100, -30, 5, -4),
        "min My": (-60, 10, -9, 0),
        "max |Vz|": (-60, 10, -9, 0),
        "max N": (-60, 10, -9, 0),
        "min N": (100, -30, 5, -4),
        "max |T|": (100, -30, 5, -4),
    }
    # Mz stretches the -y side, so the shear force in ConDim is -Vy.
    assert _values(about_z) == {
        "max Mz": (10, 10, -2, 0),
        "min Mz": (-20, -30, -7, -4),
        "max |Vy|": (-20, -30, -7, -4),
    }
    assert "BIAXIAL BENDING IS NOT COVERED" in export.notes[0]


def test_bending_only_about_z_contains_the_axial_force() -> None:
    export = _export("section R shape=rectangle b=0.6 h=0.3", {"Mz": 30, "N": -5})
    (member,) = export.members
    assert (member.name, member.sizes) == ("B1", (0.3, 0.6, 0, 0))
    assert set(_values(member)) == {"max Mz", "min Mz", "max N", "min N"}
    assert not export.notes


def test_circle_uses_resultants() -> None:
    export = _export(
        "section K shape=circle d=0.4",
        {"My": 30, "Mz": -40, "Vy": 6, "Vz": 8, "N": -5},
        {"My": 45, "T": 2},
    )
    (member,) = export.members
    assert _values(member) == {
        "max sqrt(My^2+Mz^2)": (50, -5, 10, 0),
        "max sqrt(Vy^2+Vz^2)": (50, -5, 10, 0),
        "min N": (50, -5, 10, 0),
    }
    # ConDim has one edge distance and no torsion for circles.
    text = condim_text(export, ConcreteDesign(distance_top=0.04, distance_bottom=0.06))
    assert "\r\n4 3 0.060 0.060 0 0\r\n" in text
    assert "\r\n3 0.400 0.000 0.000 0.000\r\n" in text
    (note,) = export.notes
    assert "B1 (max |T| = 2.00 kNm)" in note


def test_bars_of_circles_give_the_edge_distance_and_the_name() -> None:
    export = _export(
        "section K shape=circle d=0.5 bars=12 bar_d=0.02 bar_distance=0.06", {"My": 30}
    )
    text = condim_text(export, ConcreteDesign(distance_top=0.04, distance_bottom=0.04))
    assert "\r\nB1, 12 d20 = 37.70 cm2\r\n" in text
    assert "\r\n4 3 0.060 0.060 0 0\r\n" in text
    (note,) = export.notes
    assert "cannot read bars" in note


_T = "1.0,0.2,0,0.1;0.3,0.5,0,0.45"
_L = "1.0,0.2,0,0.1;0.3,0.5,-0.35,0.45"
_INVERTED_T = "0.3,0.5,0,0.25;1.0,0.2,0,0.6"


@pytest.mark.parametrize(
    ("rectangles", "sizes"),
    [
        (_T, (0.3, 0.5, 1.0, 0.2)),
        (_L, (0.3, 0.5, 1.0, 0.2)),
        (_INVERTED_T, (1.0, 0.2, 0.3, 0.5)),
    ],
)
def test_two_rectangles_are_one_t_beam_for_both_signs(
    rectangles: str, sizes: tuple[float, ...]
) -> None:
    export = _export(
        f"section S shape=rectangles rectangles={rectangles}", {"My": 5}, {"My": -8}
    )
    (member,) = export.members
    assert member.sizes == pytest.approx(sizes)
    assert _values(member) == {"max My": (5, 0, 0, 0), "min My": (-8, 0, 0, 0)}


# Upper plate 1.0 x 0.2, lower plate 0.8 x 0.1, and two webs of 0.15 x 0.7 or one of 0.3.
_BOX = "1.0,0.2,0,0.1;0.15,0.7,-0.325,0.55;0.15,0.7,0.325,0.55;0.8,0.1,0,0.95"
_I = "1.0,0.2,0,0.1;0.3,0.7,0,0.55;0.8,0.1,0,0.95"


@pytest.mark.parametrize("rectangles", [_BOX, _I])
def test_boxes_and_i_sections_get_a_member_for_each_compression_side(
    rectangles: str,
) -> None:
    export = _export(
        f"section S shape=rectangles rectangles={rectangles}",
        {"My": 50, "Vz": 3},
        {"My": -80, "Vz": -6, "N": -2},
    )
    upright, turned = export.members
    assert (upright.name, turned.name) == ("B1 My>0", "B1 My<0 turned")
    assert upright.sizes == pytest.approx((0.3, 0.8, 1.0, 0.2))
    assert turned.sizes == pytest.approx((0.3, 0.9, 0.8, 0.1))
    assert _values(upright) == {"max My": (50, 0, 3, 0)}
    assert _values(turned) == {
        name: (80, -2, 6, 0) for name in ("min My", "max |Vz|", "min N")
    }
    text = condim_text(export, ConcreteDesign(distance_top=0.06, distance_bottom=0.03))
    # Lower distance first; it changes sides with the section.
    assert "\r\n4 3 0.030 0.060 0 0\r\n2 0.300" not in text
    assert text.index("4 3 0.030 0.060") < text.index("4 3 0.060 0.030")


def test_t_beam_about_z_becomes_its_narrowest_rectangle() -> None:
    export = _export(
        f"section S shape=rectangles rectangles={_T}", {"Mz": 5}, {"Mz": -8}
    )
    (member,) = export.members
    # Beside the web, only the flange with a thickness of 0.2 m is left.
    assert member.sizes == pytest.approx((0.2, 1.0, 0, 0))


def test_only_concrete_with_a_supported_shape_is_exported() -> None:
    beams = """material S235 E=210E9 G=81E9 nu=0.3 rho=78500
material C30/37 E=33E9 G=13.75E9 nu=0.2 rho=25000
material C60/75 E=39E9 G=16E9 nu=0.2 rho=25000
section P shape=polygon points=0,0;0.3,0;0.3,0.5
section V A=0.1 I_yy=0.001 I_zz=0.001 I_T=0.001
beam steel A B material=S235 section=R
beam poly A B material=C section=P
beam values A B material=C section=V
beam high A B material=C60/75 section=R
beam grade A B material=C30/37 section=R
"""
    export = _export("section R shape=rectangle b=0.3 h=0.6", {"My": 5}, beams=beams)
    assert [(m.name, m.concrete) for m in export.members] == [
        ("B1", None),
        ("grade", "C30/37"),
    ]
    reasons = "\n".join(export.skipped)
    assert "steel (R): the material is not concrete" in reasons
    assert "poly (P): ConDim does not support polygons" in reasons
    assert "values (V): the cross section has no shape" in reasons
    assert "high (R): ConDim has no concrete C60" in reasons
    text = condim_text(export, ConcreteDesign(concrete="C20/25"))
    assert "\r\n3 3 0.050" in text
    assert "\r\n5 3 0.050" in text


@pytest.mark.parametrize(
    ("material", "expected"),
    [
        ({"E": 33e9, "rho": 25000}, True),
        ({"E": 33e9}, True),
        ({"E": 210e9, "rho": 78500}, False),
        ({"E": 70e9, "rho": 27000}, False),
        ({"E": 11e9, "rho": 4200}, False),
        ({"E": 17e9, "rho": 7000}, False),
        ({"E": 33e9, "rho": 25000, "f_y": 235e6}, False),
    ],
)
def test_concrete_is_recognized(material: dict[str, float], expected: bool) -> None:
    assert is_concrete(material) is expected


def test_unloaded_beams_and_wrong_input_are_reported() -> None:
    section = "section R shape=rectangle b=0.3 h=0.09"
    export = _export(section, {})
    assert export.skipped == ("B1 (R): no internal forces",)
    with pytest.raises(ValueError, match="No beam can be exported"):
        condim_text(export, ConcreteDesign())
    with pytest.raises(ValueError, match="height of section R"):
        condim_text(_export(section, {"My": 1}), ConcreteDesign())


def test_names_are_unique_ascii_texts() -> None:
    export = _export(
        "section R shape=rectangle b=0.3 h=0.6\nsection Q shape=rectangle b=0.3 h=0.5",
        {"My": 5},
        beams="beam Träger_ß A B section=Q\n",
    )
    assert [member.name for member in export.members] == ["B1", "Traeger_ss"]
    twice = _export(
        "section R shape=rectangle b=0.3 h=0.6\nsection Q shape=rectangle b=0.3 h=0.5",
        {"My": 5},
        beams="beam b1 A B section=Q\n",
    )
    assert [member.name for member in twice.members] == ["B1", "b1 (2)"]
    many = _export(
        "section R shape=rectangle b=0.3 h=0.6",
        {"My": 5},
        beams="".join(f"beam Beam_{i} A B\n" for i in range(100, 200)),
    )
    name = many.members[0].name
    assert name.startswith("B1;Beam_100;Beam_101;")
    assert name.endswith(";Beam_123")
    assert len(name) <= 220
    assert many.notes == ()
    crowded = replace(export, members=export.members * 400)
    with pytest.raises(ValueError, match="too many"):
        condim_text(crowded, ConcreteDesign())


def test_gui_calculates_and_exports(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    application = QApplication.instance() or QApplication([])
    assert application is not None
    window = MainWindow()
    window.current_script = tmp_path / "beam.mfs"
    window.script_editor.setPlainText(_HEAD + _BEAM + "combination ULS G=1.35 Q=1.5\n")
    destination = tmp_path / "design.txt"
    messages: list[str] = []
    monkeypatch.setattr(QDialog, "exec", lambda _: QDialog.DialogCode.Accepted)
    monkeypatch.setattr(
        QFileDialog, "getSaveFileName", lambda *_: (str(destination), "")
    )
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: messages.append(a[-1]))
    assert window.export_condim()
    text = destination.read_bytes()
    assert b"\r\nB1;B2\r\n" in text
    # The combination contains partial safety factors, so ConDim adds none.
    assert b" 1.00\r\n*** Endekriterium" in text
    assert "Importieren von Statik-Ergebnissen" in messages[-1]
    window.close()
