# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-23

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-23 22:42 CET: Claude Opus 5.6: Checks profiles against published tables and statics
# 2026-12-25 21:36 CET: Claude Opus 5.6: Checks normal stresses and deflections
# 2026-12-25 22:23 CET: Claude Opus 5.6: Designs steel by EN 1993-1-1 and timber by EN 1995-1-1

"""Profiles, materials, generated structures, and changes of several beams."""

import math
from pathlib import Path

import pytest
from PySide6.QtCore import QSize
from PySide6.QtPrintSupport import QPrinter
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QLineEdit,
    QListWidget,
)
from result_log import FORCE_TOLERANCE, MOMENT_TOLERANCE, parse_result_log

from myfem.catalogue import MATERIALS, PROFILE_NAMES, profile_values
from myfem.generator import (
    add_structure,
    continuous_beam,
    frame,
    gable_frame,
    truss,
)
from myfem.gui.main_window import MainWindow
from myfem.gui.printing import print_model
from myfem.pynite_export import generate_and_run
from myfem.script import compile_commands, set_beam_properties, write_model

# Published values in cm², cm⁴, cm⁴, cm⁴, cm³, and cm³.
TABLES = {
    "IPE80": (7.64, 80.14, 8.489, 0.698, 23.22, 5.818),
    "IPE300": (53.81, 8356, 603.8, 20.12, 628.4, 125.2),
    "IPE550": (134.4, 67120, 2668, 123.2, 2787, 400.5),
    "IPE600": (156.0, 92080, 3387, 165.4, 3512, 485.6),
    "HEA200": (53.83, 3692, 1336, 20.98, 429.5, 203.8),
    "HEB200": (78.08, 5696, 2003, 59.28, 642.5, 305.8),
    "HEB300": (149.1, 25170, 8563, 185.0, 1869, 870.1),
    "HEM300": (303.1, 59200, 19400, 1408, 4078, 1913),
}
# Nominal masses in kg/m; a wrong dimension of any size would show up here.
MASSES = {
    "IPE": "6.0 8.1 10.4 12.9 15.8 18.8 22.4 26.2 30.7 36.1 42.2 49.1 57.1 66.3 77.6 "
    "90.7 106 122",
    "HEA": "16.7 19.9 24.7 30.4 35.5 42.3 50.5 60.3 68.2 76.4 88.3 97.6 105 112 125 "
    "140 155 166 178 190 204 224 252 272",
    "HEB": "20.4 26.7 33.7 42.6 51.2 61.3 71.5 83.2 93 103 117 127 134 142 155 171 187 "
    "199 212 225 241 262 291 314",
    "HEM": "41.8 52.1 63.2 76.2 88.9 103 117 157 172 189 238 245 248 250 256 263 270 "
    "278 285 293 301 317 333 349",
}


@pytest.mark.parametrize("name", TABLES)
def test_profiles_agree_with_published_tables(name: str) -> None:
    values = profile_values(name)
    keys = ("A", "I_yy", "I_zz", "I_T", "W_pl_y", "W_pl_z")
    for key, power, expected in zip(
        keys, (4, 8, 8, 8, 6, 6), TABLES[name], strict=True
    ):
        assert values[key] * 10**power == pytest.approx(expected, rel=0.005), key


@pytest.mark.parametrize("series", MASSES)
def test_masses_of_all_profiles(series: str) -> None:
    names = [name for name in PROFILE_NAMES if name.startswith(series)]
    masses = map(float, MASSES[series].split())
    for name, mass in zip(names, masses, strict=True):
        assert profile_values(name)["A"] * 7850 == pytest.approx(mass, rel=0.006), name


def test_the_web_lies_in_the_plane_of_both_views() -> None:
    first, second = profile_values("IPE300"), profile_values("IPE300", "xy")
    assert first["I_yy"] == second["I_zz"] > first["I_zz"] == second["I_yy"]
    assert first["W_pl_y"] == second["W_pl_z"]
    assert first["W_el_y"] == second["W_el_z"] == pytest.approx(557.1e-6, rel=1e-3)
    assert first["A"] == second["A"]


def test_materials_are_consistent() -> None:
    for name, values in MATERIALS.items():
        if "timber" in values:  # Timber is not isotropic.
            continue
        shear = values["E"] / (2 * (1 + values["nu"]))
        assert values["G"] == pytest.approx(shear, rel=1e-4), name


def _dialog_with(name: str, choice: str, identifier: str):
    def accept(dialog: QDialog) -> None:
        box = dialog.findChild(QComboBox, name)
        listed = dialog.findChild(QListWidget)
        listed.setCurrentRow(-1)
        dialog.findChild(QLineEdit, identifier).clear()
        box.setCurrentIndex(box.findData(choice))
        box.activated.emit(box.currentIndex())
        buttons = dialog.findChild(QDialogButtonBox).buttons()
        next(button for button in buttons if button.text() == "Save").click()

    return accept


@pytest.fixture(scope="session")
def qapp() -> QApplication:
    return QApplication.instance() or QApplication([])


@pytest.fixture
def window(qapp: QApplication, tmp_path: Path) -> MainWindow:
    window = MainWindow(tmp_path / "config.toml")
    yield window
    window.script_editor.document().setModified(False)
    window.close()


def test_dialogs_use_the_catalogue(
    window: MainWindow, monkeypatch: pytest.MonkeyPatch
) -> None:
    window.script_editor.setPlainText("node N1 x=0 z=0")
    choose = _dialog_with("section_catalogue", "IPE80", "section_id")
    monkeypatch.setattr(QDialog, "exec", choose)
    window.manage_sections()
    choose = _dialog_with("material_catalogue", "S355", "material_id")
    monkeypatch.setattr(QDialog, "exec", choose)
    window.manage_materials()
    model = compile_commands(window.script_editor.toPlainText())
    (section,), (material,) = model["sections"], model["materials"]
    assert section.pop("id") == "IPE80"
    for key, value in profile_values("IPE80").items():
        assert section[key] == pytest.approx(value, rel=0.005), key
    assert material == {"id": "S355", **MATERIALS["S355"]}


def test_a_profile_renames_the_only_default(
    window: MainWindow, monkeypatch: pytest.MonkeyPatch
) -> None:
    window.script_editor.setPlainText("node A x=0 z=0\nnode B x=1 z=0\nbeam B1 A B")

    def accept(dialog: QDialog) -> None:
        box = dialog.findChild(QComboBox, "section_catalogue")
        box.setCurrentIndex(box.findData("HEB300"))
        box.activated.emit(box.currentIndex())
        buttons = dialog.findChild(QDialogButtonBox).buttons()
        next(button for button in buttons if button.text() == "Save").click()

    monkeypatch.setattr(QDialog, "exec", accept)
    window.manage_sections()
    model = compile_commands(window.script_editor.toPlainText())
    assert model["beams"][0]["section"] == "HEB300"


def _run(tmp_path: Path, commands: str) -> dict:
    script = tmp_path / "model.mfs"
    script.write_text(commands, encoding="utf-8", newline="\n")
    write_model(script, tmp_path / "model.json")
    output = tmp_path / "model.out"
    generate_and_run(tmp_path / "model.json", tmp_path / "model.py", output)
    return parse_result_log(output)["SLS"]


def _uniform(beams: list[str], value: float) -> str:
    return "".join(
        f"\nload distributed {name} value_start={value} value_end={value}"
        for name in beams
    )


def test_generated_two_span_beam(tmp_path: Path) -> None:
    text, nodes, beams = add_structure("", continuous_beam([5, 5]))
    result = _run(tmp_path, text + _uniform(beams, 1000))
    # q L^2 / 8 above the middle support; its reaction is 1.25 q L.
    assert result["beams"]["B1"]["My_min"] == pytest.approx(
        -1000 * 25 / 8, abs=MOMENT_TOLERANCE
    )
    assert result["reactions"][nodes[1]]["FZ"] == pytest.approx(
        -6250, abs=FORCE_TOLERANCE
    )


def test_generated_truss(tmp_path: Path) -> None:
    text, nodes, beams = add_structure("", truss(6, 1.5, 4))
    model = compile_commands(text)
    assert (len(nodes), len(beams)) == (9, 15)
    assert sum(bool(beam.get("releases_start")) for beam in model["beams"]) == 8
    middle = f"\nload node {nodes[2]} direction=FZ value=10000 case=default"
    result = _run(tmp_path, text + middle)
    for name in (nodes[0], nodes[4]):
        assert result["reactions"][name]["FZ"] == pytest.approx(
            -5000, abs=FORCE_TOLERANCE
        )
    # The diagonals at the support carry the reaction: 5 / sin(angle).
    diagonal = 5000 * math.hypot(0.75, 1.5) / 1.5
    first = model["beams"][7]
    assert abs(result["beams"][first["id"]]["N_min"]) == pytest.approx(
        diagonal, rel=0.02
    )


@pytest.mark.parametrize("plane", ("xz x=right z=down", "xy x=right y=up"))
@pytest.mark.parametrize("base", ("fixed", "pinned"))
def test_frames_in_both_views(plane: str, base: str) -> None:
    text, nodes, beams = add_structure(f"model 2D {plane}", frame([6, 5], [4, 3], base))
    model = compile_commands(text)
    assert (len(nodes), len(beams), len(model["supports"])) == (9, 10, 3)
    height = "z" if plane.startswith("xz") else "y"
    sign = -1 if height == "z" else 1
    top = {node["id"]: node for node in model["nodes"]}[nodes[-1]]
    assert (top["x"], top[height]) == (11, sign * 7)
    rotation = "RY" if height == "z" else "RZ"
    assert all(s[rotation] == (base == "fixed") for s in model["supports"])


def test_structures_connect_to_existing_nodes() -> None:
    text, *_ = add_structure("# my frame", gable_frame(10, 4, 6, "fixed"))
    assert text.startswith("# my frame\n")
    again, _, beams = add_structure(text, gable_frame(10, 4, 6, "fixed"))
    assert (again, beams) == (text, [])
    text, _, beams = add_structure(text, gable_frame(10, 4, 6, "fixed"), (10, 0))
    model = compile_commands(text)
    # The column between both halls is shared.
    assert (len(model["nodes"]), len(beams), len(model["supports"])) == (8, 3, 3)


@pytest.mark.parametrize(
    ("make", "message"),
    (
        (lambda: continuous_beam([]), "Spans"),
        (lambda: frame([5, 0], [3], "fixed"), "Bay"),
        (lambda: gable_frame(10, 4, 4, "fixed"), "ridge"),
        (lambda: truss(10, 1, 1), "panels"),
    ),
)
def test_impossible_structures(make, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        make()


def test_generator_dialog(window: MainWindow, monkeypatch: pytest.MonkeyPatch) -> None:
    def accept(dialog: QDialog) -> None:
        kind = dialog.findChild(QComboBox, "generator_kind")
        kind.setCurrentIndex(kind.findData("frame"))
        dialog.findChild(QLineEdit, "generator_bays").setText("6; 2*4.5")
        dialog._apply()

    monkeypatch.setattr(QDialog, "exec", accept)
    window.generate_structure()
    model = compile_commands(window.script_editor.toPlainText())
    assert sorted({node["x"] for node in model["nodes"]}) == [0, 6, 10.5, 15]
    assert len(window.canvas_2d.selected_nodes_and_beams()[1]) == 14
    window.script_editor.undo()
    assert "beam" not in window.script_editor.toPlainText()


BEAMS = (
    "material S E=210E9 G=80E9 nu=0.3 rho=0\n"
    "node N1 x=0 z=0\nnode N2 x=sin(pi/2) z=0\nnode N3 x=2 z=0\n"
    "beam B1 N1 N2 section=Q release_end=Ry # keep\nbeam B2 N2 N3\n"
    "section P A=1 I_yy=1 I_zz=1 I_T=1\nsection Q A=2 I_yy=1 I_zz=1 I_T=1"
)


def test_properties_of_several_beams() -> None:
    text = set_beam_properties(BEAMS, ["B1", "B2"], {"section": "Q", "material": "S"})
    assert "beam B1 N1 N2 section=Q material=S release_end=Ry # keep" in text
    assert "beam B2 N2 N3 section=Q material=S" in text
    text = set_beam_properties(
        text, ["B1"], {"section": "default", "material": "default"}
    )
    assert "beam B1 N1 N2 release_end=Ry # keep" in text
    assert set_beam_properties(BEAMS, ["B1"], {"section": "Q"}) == BEAMS
    with pytest.raises(ValueError, match="section"):
        set_beam_properties(BEAMS, ["B1"], {"section": "missing"})


@pytest.mark.parametrize("selected", ([], ["B2"]))
def test_properties_dialog(
    window: MainWindow, monkeypatch: pytest.MonkeyPatch, selected: list[str]
) -> None:
    window.script_editor.setPlainText(BEAMS)
    window.canvas_2d.set_model(compile_commands(BEAMS))
    window.canvas_2d.select_nodes_and_beams([], selected)

    def accept(dialog: QDialog) -> QDialog.DialogCode:
        box = dialog.findChild(QComboBox, "beams_section")
        box.setCurrentIndex(box.findData("P"))
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", accept)
    window.edit_beam_properties()
    beams = compile_commands(window.script_editor.toPlainText())["beams"]
    sections = {beam["id"]: beam["section"] for beam in beams}
    assert sections == {"B1": "Q" if selected else "P", "B2": "P"}


def test_printing_to_pdf(window: MainWindow, tmp_path: Path) -> None:
    window.resize(QSize(900, 600))
    window.script_editor.setPlainText(BEAMS)
    window.canvas_2d.set_model(compile_commands(BEAMS))
    printer = QPrinter(QPrinter.PrinterMode.HighResolution)
    printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
    path = tmp_path / "model.pdf"
    printer.setOutputFileName(str(path))
    script = "\n".join([BEAMS, *("# " + "long " * 60 for _ in range(40))])
    view = window.canvas_2d.transform()
    widths = [i.pen().widthF() for i in window.canvas_2d.items() if hasattr(i, "pen")]
    pages = print_model(printer, window.canvas_2d, "model.mfs", "Results: SLS", script)
    assert pages > 1
    assert path.read_bytes().startswith(b"%PDF")
    assert window.canvas_2d.transform() == view
    items = window.canvas_2d.items()
    assert [i.pen().widthF() for i in items if hasattr(i, "pen")] == widths
