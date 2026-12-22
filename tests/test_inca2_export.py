# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 23:58 CET: Claude Opus 5.6: Tests the INCA2 export

"""Test the export of cross sections to INCA2."""

import math
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from myfem.gui.main_window import MainWindow
from myfem.inca2_export import file_names, section_dxf, section_files
from myfem.script import compile_commands
from myfem.section_shapes import shape_properties

_L_SHAPE = {
    "type": "rectangles",
    "rectangles": [
        {"b": 0.1, "h": 0.5, "y": 0.05, "z": 0.25},
        {"b": 0.3, "h": 0.1, "y": 0.25, "z": 0.45},
    ],
}
_BEAM = "node A x=0 z=0\nnode B x=5 z=0\nbeam B1 A B section=L\n"


def _polylines(text: str) -> list[list[tuple[float, float]]]:
    """Read the polylines of a DXF file, which has a code and a value per line pair."""
    lines = text.split("\r\n")
    polylines: list[list[tuple[float, float]]] = []
    for code, value in zip(lines[::2], lines[1::2]):
        if value == "LWPOLYLINE":
            polylines.append([])
        elif code == " 10":
            x = float(value)
        elif code == " 20":
            polylines[-1].append((x, float(value)))
    return polylines


def _polygon(count: int) -> dict[str, object]:
    angles = [math.tau * index / count for index in range(count)]
    return {"type": "polygon", "points": [[math.cos(a), math.sin(a)] for a in angles]}


def _exported_properties(text: str) -> tuple[float, float, float, float, float]:
    """Return A, both static moments, I_yy, and I_zz of all polylines."""
    sums = [0.0] * 5
    for points in _polylines(text):
        values = [0.0] * 5
        for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
            cross = x1 * y2 - x2 * y1
            values[0] += cross / 2
            values[1] += cross * (x1 + x2) / 6
            values[2] += cross * (y1 + y2) / 6
            values[3] += cross * (y1**2 + y1 * y2 + y2**2) / 12
            values[4] += cross * (x1**2 + x1 * x2 + x2**2) / 12
        sign = math.copysign(1, values[0])
        sums = [total + sign * value for total, value in zip(sums, values)]
    return tuple(sums)


def test_axes_and_origin() -> None:
    text = section_dxf(_L_SHAPE)
    assert text.startswith("  0\r\nSECTION\r\n  2\r\nENTITIES\r\n")
    assert text.endswith("  0\r\nENDSEC\r\n  0\r\nEOF\r\n")
    web, flange = _polylines(text)
    # The centroid is at y = 0.125 and z = 0.325. INCA2 shows y left and z down.
    assert web == [(0.125, 0.325), (0.025, 0.325), (0.025, -0.175), (0.125, -0.175)]
    assert min(x for x, _ in flange) == -0.275
    assert min(y for _, y in flange) == -0.175


@pytest.mark.parametrize(
    "shape",
    (
        _L_SHAPE,
        {"type": "rectangle", "b": 0.3, "h": 0.5},
        {"type": "polygon", "points": [[0, 0], [0.4, 0], [0, 0.9]]},
    ),
)
def test_section_properties_are_kept(shape: dict[str, object]) -> None:
    expected = shape_properties(shape)
    area, first_x, first_y, i_yy, i_zz = _exported_properties(section_dxf(shape))
    assert area == pytest.approx(expected["A"])
    assert (first_x, first_y) == pytest.approx((0, 0), abs=1e-9)
    assert i_yy == pytest.approx(expected["I_yy"], rel=1e-6)
    assert i_zz == pytest.approx(expected["I_zz"], rel=1e-6)


def test_circle_keeps_its_area() -> None:
    shape = {"type": "circle", "d": 0.5}
    area, _, _, i_yy, _ = _exported_properties(section_dxf(shape))
    assert area == pytest.approx(math.pi * 0.5**2 / 4, rel=1e-7)
    assert i_yy == pytest.approx(math.pi * 0.5**4 / 64, rel=1e-5)


def test_limit_of_inca2() -> None:
    assert len(_polylines(section_dxf(_polygon(99)))[0]) == 99
    with pytest.raises(ValueError, match="99 points"):
        section_dxf(_polygon(100))


def test_sections_without_shape_are_named() -> None:
    model = compile_commands(
        _BEAM + "section L shape=rectangle b=0.3 h=0.5\n"
        "section H A=0.01 I_yy=1e-4 I_zz=1e-4 I_T=1e-6\n"
    )
    files, skipped = section_files(model)
    assert list(files) == ["L"]
    assert skipped == ["H: no shape with dimensions"]


def test_file_names_are_valid_and_different() -> None:
    assert file_names("beam", ["30/50", "30:50", "Träger"]) == {
        "30/50": "beam_30_50.dxf",
        "30:50": "beam_30_50_2.dxf",
        "Träger": "beam_Träger.dxf",
    }


def test_gui_exports_and_asks_before_replacing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    application = QApplication.instance() or QApplication([])
    assert application is not None
    window = MainWindow()
    window.current_script = tmp_path / "beam.mfs"
    window.script_editor.setPlainText(_BEAM + "section L shape=rectangle b=0.3 h=0.5\n")
    messages: list[str] = []
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_: str(tmp_path))
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: messages.append(a[-1]))
    assert window.export_inca2()
    path = tmp_path / "beam_L.dxf"
    assert len(_polylines(path.read_bytes().decode("ascii"))) == 1
    assert "Automatisch zentrieren" in messages[-1]

    path.write_text("mine", encoding="ascii")
    monkeypatch.setattr(
        QMessageBox, "question", lambda *_: QMessageBox.StandardButton.No
    )
    assert not window.export_inca2()
    assert path.read_text(encoding="ascii") == "mine"
    window.close()
