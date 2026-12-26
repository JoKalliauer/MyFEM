# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 23:58 CET: Claude Opus 5.6: Tests the INCA2 export
# 2026-12-23 00:50 CET: Claude Opus 5.6: Tests .inc files with forces and bars
# 2026-12-26 10:09 CET: Claude Opus 5.6: Moves the design by EN 1992 to EN 1995 to extensions, with National Annexes

"""Test the export of cross sections and forces to INCA2.

``test_equilibrium_found_by_inca2`` contains strains that INCA2 calculated for a file
of this export on 2026-12-23.
"""

import math
import struct
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication, QDialog, QFileDialog, QMessageBox

from myfem.beam_results import CombinationResult
from myfem.condim_export import ConcreteDesign
from myfem.gui.main_window import MainWindow
from myfem.gui.section_shape import SectionShapeEditor
from myfem.inca2_export import (
    Bar,
    Inca2Section,
    LoadCase,
    file_names,
    inca2_file,
    mean_strengths,
    prepare_sections,
)
from myfem.script import compile_commands, model_to_commands
from myfem.section_shapes import shape_properties

_CONCRETE = "material C30/37 E=33E9 G=13.75E9 nu=0.2 rho=25000\n"
_NODES = "node A x=0 z=0\nnode B x=4 z=0\n"
_RECTANGLE = {"type": "rectangle", "b": 0.3, "h": 0.5}
_CIRCLE = "section K shape=circle d=0.5 bars=12 bar_d=0.02 bar_distance=0.05\n"
_L = "section L shape=rectangles rectangles=0.1,0.5,0.05,0.25;0.3,0.1,0.25,0.45\n"
_FORCES = ("N", "Vy", "Vz", "T", "My", "Mz")
_FACTOR_1 = ConcreteDesign(load_factor=1.0)


def _prepare(script: str, *states: dict[str, float]):
    """Prepare all beams with given forces at their places, without a calculation."""
    model = compile_commands(script)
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
    return prepare_sections(model, {"ULS": result})


def _read(data: bytes) -> dict[str, object]:
    """Read an INCA2 file completely, as described in the notes on its format."""
    offset = 74

    def take(layout: str) -> tuple:
        nonlocal offset
        values = struct.unpack_from(f"<{layout}", data, offset)
        offset += struct.calcsize(f"<{layout}")
        return values

    assert data[:8] == b"\x99\xac\x8d\x01" + struct.pack("<i", 202)
    polygons = []
    for _ in range(take("i")[0]):
        material, *_, solid, count = take("i3dii")
        assert solid == 1
        polygons.append((material, take(f"{count}i")))
    points = [take("3di") for _ in range(take("i")[0])]
    groups = [take("3di") for _ in range(take("i")[0])]
    materials = []
    for _ in range(take("i")[0]):
        length, name, *rest = take("B41s5B30d")
        materials.append((name[:length].decode("cp1252"), rest[5:]))
    cases = [take("3di2d") for _ in range(take("i")[0])]
    settings = take("9d")
    assert len(data) - offset == 168
    return {
        "title": data[9 : 9 + data[8]].decode("cp1252"),
        "polygons": [[points[i][:2] for i in corners] for _, corners in polygons],
        "bars": [point for point in points if point[3]],
        "groups": groups,
        "materials": materials,
        "cases": cases,
        "limits": settings,
    }


def test_section_is_centred_and_keeps_its_axes() -> None:
    script = _CONCRETE + _L + _NODES + "beam B1 A B\n"
    (item,), skipped = _prepare(script, {"My": 18, "Mz": 12, "N": -300})
    assert skipped == []
    file = _read(inca2_file(item, _FACTOR_1))
    assert file["title"] == "MyFEM: L, B1"
    web, flange = file["polygons"]
    # The centroid is at y = 0.125 and z = 0.325.
    assert web[0] == pytest.approx((-0.125, -0.325))
    assert web[2] == pytest.approx((-0.025, 0.175))
    assert max(y for y, _ in flange) == pytest.approx(0.275)
    assert file["bars"] == []
    # The forces act at the given coordinates (0, 0).
    assert file["cases"] == [(-300.0, 18.0, 12.0, 4, 0.0, 0.0)]


def test_circle_with_bars() -> None:
    script = _CONCRETE + _CIRCLE + _NODES + "beam B1 A B\n"
    (item,), _ = _prepare(script, {"My": 10})
    file = _read(inca2_file(item, ConcreteDesign(alpha_cc=0.85, load_factor=1.4)))
    (outline,) = file["polygons"]
    area = sum(
        (y1 * z2 - y2 * z1) / 2
        for (y1, z1), (y2, z2) in zip(outline, outline[1:] + outline[:1])
    )
    assert area == pytest.approx(math.pi / 4 * 0.5**2)
    assert len(file["bars"]) == 12
    assert file["bars"][0] == pytest.approx((0, 0.2, math.pi, 1), abs=1e-12)
    assert file["bars"][3][:2] == pytest.approx((0.2, 0), abs=1e-12)
    assert [group[3] for group in file["groups"]] == [-1, 0]
    (steel, steel_curve), (concrete, curve) = file["materials"]
    assert (steel, concrete) == ("BSt 550, design values", "C30/37, design values")
    assert steel_curve[10] == pytest.approx(550e3 / 1.15)
    assert curve[:3] == pytest.approx((-0.85 * 30e3 / 1.5, -2.0, 2.0))
    assert file["cases"][0][1] == pytest.approx(14)
    assert file["limits"][:3] == (-3.5, -2.0, 25.0)


def test_equilibrium_found_by_inca2() -> None:
    # INCA2: strain = 0.0407 - 1.5986 y - 4.7949 z for N = -750, My = -180, Mz = 60.
    script = _CONCRETE + _CIRCLE + _NODES + "beam B1 A B\n"
    (item,), _ = _prepare(script, {"N": -750, "My": -180, "Mz": 60})
    file = _read(inca2_file(item, _FACTOR_1))
    steel, concrete = (curve for _, curve in file["materials"])

    def strain(y: float, z: float) -> float:
        return 0.0407 - 1.5986 * y - 4.7949 * z

    def concrete_stress(e: float) -> float:
        share = min(max(-e, 0.0) / -concrete[1], 1.0)
        return concrete[0] * (1 - (1 - share) ** concrete[2])

    def steel_stress(e: float) -> float:
        return steel[10] * max(-1.0, min(1.0, e / steel[11]))

    size = 0.5 / 200
    middles = [-0.25 + (index + 0.5) * size for index in range(200)]
    parts = [
        (y, z, concrete_stress(strain(y, z)) * size**2)
        for y in middles
        for z in middles
        if y**2 + z**2 < 0.25**2
    ]
    # The bars replace concrete.
    parts += [
        (y, z, (steel_stress(strain(y, z)) - concrete_stress(strain(y, z))) * a / 1e4)
        for y, z, a, _ in file["bars"]
    ]
    assert sum(force for *_, force in parts) == pytest.approx(-750, rel=0.003)
    assert sum(force * z for _, z, force in parts) == pytest.approx(-180, rel=0.003)
    assert sum(-force * y for y, _, force in parts) == pytest.approx(60, rel=0.003)


def test_extreme_forces_with_the_forces_at_the_same_place() -> None:
    script = _CONCRETE + _CIRCLE + _NODES + "beam B1 A B\n"
    (item,), _ = _prepare(
        script,
        {"N": -100, "My": 30, "Mz": 5},
        {"N": -100, "My": -20, "Mz": -8},
        {"N": 40, "My": 1, "Mz": 1, "Vz": 99},
    )
    assert {case.name: (case.N, case.My, case.Mz) for case in item.cases} == {
        "max My, max Mz, max sqrt(My²+Mz²), min N": (-100, 30, 5),
        "min My, min Mz": (-100, -20, -8),
        "max N": (40, 1, 1),
    }


def test_steel_section_and_skipped_sections() -> None:
    script = (
        "material S E=210E9 G=80E9 nu=0.3 rho=78500 f_y=235E6\n"
        "material W E=11E9 G=0.7E9 nu=0.3 rho=5000\n"
        "section R shape=rectangle b=0.1 h=0.2\n"
        "section V A=0.01 I_yy=1E-4 I_zz=1E-4 I_T=1E-6\n"
        + _NODES
        + "beam B1 A B material=S section=R\nnode C x=8 z=0\nnode D x=12 z=0\n"
        "beam B2 B C material=S section=V\nbeam B3 C D material=W section=R\n"
    )
    (item,), skipped = _prepare(script, {"My": 5})
    file = _read(inca2_file(item, _FACTOR_1))
    name, curve = file["materials"][1]
    assert name == "S"
    assert curve[10:12] == pytest.approx((235e3, 235 / 210))
    assert file["limits"][:3] == (-25.0, -25.0, 25.0)
    assert skipped == [
        "B2 (V): the cross section has no shape with dimensions",
        "B3 (R): the material is neither concrete nor has a yield strength f_y",
    ]


def test_high_strength_concrete_and_invalid_input() -> None:
    script = _CONCRETE.replace("C30/37", "C90/105") + _L + _NODES + "beam B1 A B\n"
    (item,), _ = _prepare(script, {"My": 5})
    file = _read(inca2_file(item, _FACTOR_1))
    assert file["limits"][:2] == pytest.approx((-2.6, -2.6), abs=0.01)
    assert file["materials"][1][1][2] == pytest.approx(1.4)
    with pytest.raises(ValueError, match="load factor"):
        inca2_file(item, ConcreteDesign(load_factor=0))
    with pytest.raises(ValueError, match="alpha_cc"):
        inca2_file(item, ConcreteDesign(alpha_cc=0))
    assert _prepare(script, {"Vz": 5})[1] == [
        "B1 (L): no axial force or bending moment"
    ]


def test_limit_of_inca2_and_file_names() -> None:
    def polygon(count: int) -> str:
        angles = [math.tau * index / count for index in range(count)]
        points = ";".join(f"{math.cos(a):.6f},{math.sin(a):.6f}" for a in angles)
        return f"section P/{count} shape=polygon points={points}\n"

    script = _CONCRETE + polygon(99) + polygon(100) + _NODES + "node C x=8 z=0\n"
    items, skipped = _prepare(
        script + "beam B1 A B section=P/99\nbeam B2 B C section=P/100\n", {"My": 5}
    )
    assert file_names("a", items) == ["a_P_99.inc"]
    assert skipped == ["B2 (P/100): INCA2 allows at most 99 corners per polygon"]


@pytest.mark.parametrize(
    ("options", "message"),
    (
        ("bars=12 bar_d=0.02", "bar_distance"),
        ("bars=2 bar_d=0.02 bar_distance=0.05", "from 3"),
        ("bars=6.5 bar_d=0.02 bar_distance=0.05", "whole number"),
        ("bars=12 bar_d=0.02 bar_distance=0.005", "edge"),
        ("bars=12 bar_d=0.02 bar_distance=0.3", "edge"),
        ("bars=100 bar_d=0.02 bar_distance=0.05", "overlap"),
    ),
)
def test_impossible_bars_are_rejected(options: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        compile_commands(f"section K shape=circle d=0.5 {options}\n")


def test_bars_do_not_change_the_calculation() -> None:
    plain = {"type": "circle", "d": 0.5}
    bars = plain | {"bars": 12, "bar_d": 0.02, "bar_distance": 0.05}
    assert shape_properties(bars) == shape_properties(plain)
    with pytest.raises(ValueError, match="Unknown|bars"):
        compile_commands("section R shape=rectangle b=1 h=1 bars=4\n")


def test_bars_are_kept_in_scripts_and_in_the_editor() -> None:
    model = compile_commands(_CONCRETE + _CIRCLE + _NODES + "beam B1 A B\n")
    shape = model["sections"][0]["shape"]
    assert shape == {
        "type": "circle",
        "d": 0.5,
        "bars": 12,
        "bar_d": 0.02,
        "bar_distance": 0.05,
    }
    copy = compile_commands(model_to_commands(model))
    assert copy["sections"] == model["sections"]

    application = QApplication.instance() or QApplication([])
    assert application is not None
    editor = SectionShapeEditor("xz")
    editor.set_shape(shape)
    assert editor.options() == {
        "shape": "circle",
        "d": "0.5",
        "bars": "12",
        "bar_d": "0.02",
        "bar_distance": "0.05",
    }
    editor.set_shape({"type": "circle", "d": 0.4})
    assert editor.options() == {"shape": "circle", "d": "0.4"}


def test_gui_exports_and_asks_before_replacing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    application = QApplication.instance() or QApplication([])
    assert application is not None
    window = MainWindow()
    window.current_script = tmp_path / "beam.mfs"
    window.script_editor.setPlainText(
        "model 2D xz x=right z=down\n"
        + _CONCRETE
        + _CIRCLE
        + _NODES
        + "beam B1 A B\nsupport A DX=true DZ=true RY=true\n"
        + "load node B direction=FZ value=10000 case=default\n"
    )
    messages: list[str] = []
    monkeypatch.setattr(QDialog, "exec", lambda _: QDialog.DialogCode.Accepted)
    monkeypatch.setattr(QMessageBox, "critical", lambda *a: pytest.fail(a[-1]))
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_: str(tmp_path))
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: messages.append(a[-1]))
    assert window.export_inca2()
    path = tmp_path / "beam_K.inc"
    # Without partial factors in the model, the load factor is 1.4.
    ((_, moment, *_),) = _read(path.read_bytes())["cases"]
    assert moment == pytest.approx(-1.4 * 40)
    assert "LF 1: min My" in messages[-1]

    path.write_bytes(b"mine")
    monkeypatch.setattr(
        QMessageBox, "question", lambda *_: QMessageBox.StandardButton.No
    )
    assert not window.export_inca2()
    assert path.read_bytes() == b"mine"
    window.close()


def test_concrete_is_marked_and_bars_have_groups() -> None:
    """INCA2 designs groups of bars, but only if a material is marked as concrete."""
    script = _CONCRETE + _L + _NODES + "beam B1 A B\n"
    (item,), _ = _prepare(script, {"My": 18})
    bars = (Bar(0.0, 0.1, 1.0), Bar(0.0, -0.3, 2.0, 2))
    data = inca2_file(item, _FACTOR_1, bars)
    steel, concrete = (data.index(name) - 1 for name in (b"BSt 550", b"C30/37"))
    assert (data[steel + 41], data[concrete + 41]) == (0, 1)
    assert struct.pack("<3di", 0.0, -0.3, 2.0, 2) in data
    # The corners and two groups of bars
    assert struct.pack("<i3di", 3, 0, 0, 0, -1) in data


def test_inca2_file_with_the_materials_of_a_crack() -> None:
    case = (LoadCase("", 0, 135, 0),)
    item = Inca2Section("R", "C30/37", "B1", _RECTANGLE, "C30/37", 0, 0, case)
    design = ConcreteDesign(load_factor=1.0)
    data = inca2_file(item, design, (Bar(0, 0.2, 10.0),), cracked=True)
    concrete = data.index(b"C30/37, cracked") + 40
    assert data[concrete] == 1
    curves = struct.unpack_from("<16d", data, concrete + 6)
    assert curves[0] / curves[1] * 1000 == pytest.approx(mean_strengths(30)[1] * 1000)
    assert curves[10] == 0  # no tension
    steel = data.index(b"BSt 550, elastic") + 40
    curves = struct.unpack_from("<16d", data, steel + 6)
    assert curves[10] / curves[11] == pytest.approx(200e6 / 1000)
