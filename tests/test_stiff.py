# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-26

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-26 11:45 CET: Claude Opus 5.6: Tests the export to STIFF and the import

"""Test the exchange of plane frames with STIFF 2D.

All files are written by the export of MyFEM, because files of others must not be in
the repository. STIFF calculated the reactions below from these files on 2026-12-26.
"""

import math

import pytest
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from myfem.analytic import solve
from myfem.distributed_loads import with_true_lengths
from myfem.gui.main_window import MainWindow
from myfem.node_hinges import with_node_hinges
from myfem.script import compile_commands
from myfem.stiff_export import stiff_file
from myfem.stiff_import import stiff_commands
from myfem.xlsx import read_xlsx, write_xlsx

_SHEETS = ("Knoten", "System", "L-V", "SetUp")
_PROPERTIES = (
    "material S E=210E9 G=80E9 nu=0.3 rho=7850 alpha=1.2E-5\n"
    # Stiff out of the plane, because STIFF is plane
    "section Q A=5E-3 I_yy=2E-4 I_zz=2E-2 I_T=2E-2\n"
)
_VIEW = "model 2D xz x=right z=down\n"
_COMBINATION = "combination C G=1.35\n"
_BEAM = "node A x=0 z=0\nnode B x=5 z=0\nbeam AB A B\n"
_CLAMPED = "support A DX=true DZ=true RY=true\n"
_FRAME = (
    "node A x=0 z=0\nnode B x=0 z=-4\nnode C x=4 z=-7\nnode D x=8 z=-5\nnode E x=8 z=0\n"
    "beam AB A B\nbeam BC B C\nbeam DC D C release_start=Ry\nbeam ED E D\n"
    f"{_CLAMPED}support E DX=true DZ=true RY=false k_RY=5e6\n"
)
_ROLLER = "support B DX=false DZ=true RY=false\n"
# Commands, and the reactions of STIFF in kN and kNm: node, right, down, moment
_CASES = {
    "frame": (
        (
            f"{_FRAME}load distributed BC direction=FZ value_start=5000 value_end=9000 "
            "position_start=1 position_end=4 case=G\n"
            "load distributed DC direction=Fz value_start=2000 value_end=4000 case=G\n"
            "load node B direction=FX value=7000 case=G\n"
            "load node C direction=MY value=3000 case=G\n"
            "load distributed AB direction=FX value_start=2000 value_end=2000 case=G\n"
            "load point BC direction=FZ value=4000 position=2 case=G\n"
            "load distributed DC direction=FZ value_start=1500 value_end=1500 "
            "reference=projected case=G\n"
        ),
        [(1, -25.46, -21.20, 78.42), (5, -2.89, -4.45, 14.44)],
    ),
    "second order": (
        (
            f"{_FRAME}load node C direction=FZ value=100000 case=G\n"
            "load node B direction=FX value=20000 case=G\nanalysis order=2\n"
        ),
        [(1, -17.89, -76.31, 135.36), (5, -9.11, -58.69, 48.99)],
    ),
    "inclined support": (
        (
            f"{_BEAM}{_CLAMPED}support B DX=false DZ=true RY=false rotate_RY=0.5\n"
            "load distributed AB direction=FZ value_start=5000 value_end=5000 case=G\n"
            "load node B direction=FX value=4000 case=G\n"
        ),
        [
            (1, 1.51, -21.10, 21.11),
            (2, -14.42 * math.sin(0.5), -14.42 * math.cos(0.5), 0.0),
        ],
    ),
    "settlement": (
        (
            f"{_BEAM}node C x=9 z=0\nbeam BC B C\n{_CLAMPED}"
            "support B DX=false DZ=true RY=false u_DZ=0.01\n"
            "support C DX=false DZ=true RY=true u_RY=0.002\n"
            "load node B direction=FX value=4000 case=G\n"
        ),
        [(1, -5.40, -42.28, 104.07), (2, 0, 86.47, 0), (3, 0, -44.19, -69.42)],
    ),
    "bedding": (
        (
            "node A x=0 z=0\nnode B x=5 z=-1\nnode C x=9 z=0\n"
            "beam AB A B bedding_Dz=2e7 release_end=Ry\nbeam BC B C\n"
            "support A DX=true DZ=true RY=false\nsupport C DX=false DZ=true RY=true\n"
            "load node B direction=FZ value=40000 case=G\n"
            "load distributed AB direction=FZ value_start=5000 value_end=5000 case=G\n"
        ),
        [(1, 15.82, -3.42, 0), (3, 0, -5.87, -23.48)],
    ),
    "shear strains": (
        (
            "section V A=5E-3 I_yy=2E-4 I_zz=2E-2 I_T=2E-2 A_Vz=1E-3\n"
            "node A x=0 z=0\nnode B x=2 z=0\nnode C x=5 z=0\n"
            "beam AB A B material=S section=V\nbeam BC B C material=S section=V\n"
            f"{_CLAMPED}{_ROLLER}support C DX=false DZ=true RY=true\n"
            "load distributed AB direction=FZ value_start=5000 value_end=5000 case=G\n"
        ),
        [(1, 0, -7.40, 2.34), (2, 0, -6.54, 0), (3, 0, 0.44, 0.29)],
    ),
    "temperature": (
        (
            f"{_BEAM}{_CLAMPED}support B DX=true DZ=true RY=true\n"
            "load temperature AB uniform=20 gradient_z=50 case=G\n"
        ),
        [(1, 340.20, 0, 34.02), (2, -340.20, 0, -34.02)],
    ),
    "from right to left": (
        (
            f"node A x=6 z=0\nnode B x=0 z=0\nbeam AB A B\n{_CLAMPED}{_ROLLER}"
            "load distributed AB direction=Fz value_start=2000 value_end=5000 case=G\n"
        ),
        [(1, 0, 15.59, 20.65), (2, 0, 12.76, 0)],
    ),
    "hinges": (
        (
            "node A x=0 z=0\nnode B x=4 z=0 hinge=true\nnode C x=8 z=0\n"
            "node D x=4 z=3 hinge=true\nbeam AB A B\nbeam BC B C\nbeam DB D B\n"
            f"{_CLAMPED}support C DX=false DZ=true RY=true\n"
            "support D DX=true DZ=true RY=false\n"
            "load node B direction=FZ value=10000 case=G\n"
            "load node B direction=FX value=3000 case=G\n"
        ),
        [(1, -4.05, -0.08, 0.30), (3, 0, -0.08, -0.30), (4, 0, -13.35, 0)],
    ),
}


def _model(commands: str) -> dict:
    lines = [
        f"{line} material=S section=Q"
        if line.startswith("beam ") and "section=" not in line
        else line
        for line in commands.splitlines()
    ]
    return compile_commands(
        _VIEW + _PROPERTIES + "\n".join(lines) + "\n" + _COMBINATION
    )


def _export(commands: str) -> bytes:
    model = _model(commands)
    return stiff_file(model, model["load_combinations"][0])


def _reactions(model: dict) -> list[tuple[float, ...]]:
    """Return the reactions of the supported nodes in kN and kNm."""
    model = with_node_hinges(with_true_lengths(model))
    frame = solve(model, model["load_combinations"][0]["cases"])
    found = []
    for support in model["supports"]:
        right, _, down, _, moment, _ = frame.reaction(support["node"]) / 1000
        found.append((right, down, moment))
    return found


@pytest.mark.parametrize("name", _CASES)
def test_myfem_and_the_imported_file_agree_with_stiff(name: str) -> None:
    commands, expected = _CASES[name]
    text, notes = stiff_commands(_export(commands), "frame.xlsx")
    assert not any("ot imported" in note or "NOT IMPORTED" in note for note in notes)
    for model in (_model(commands), compile_commands(text)):
        found = _reactions(model)
        for (_, *forces), values in zip(expected, found, strict=True):
            assert values == pytest.approx(forces, abs=0.011)


def test_the_xy_view_is_mirrored() -> None:
    model = compile_commands(
        "model 2D xy x=right y=up\n"
        f"{_PROPERTIES}node A x=0 y=0\nnode B x=6 y=2\n"
        "beam AB A B material=S section=Q\nsupport A DX=true DY=true RZ=true\n"
        f"load node B direction=FY value=-1000 case=G\n{_COMBINATION}"
    )
    sheets = read_xlsx(stiff_file(model, model["load_combinations"][0]), _SHEETS)
    nodes = sheets["Knoten"]
    assert nodes["D", 4] == -2
    assert nodes["I", 4] == pytest.approx(1.35)


def test_the_file_has_what_stiff_needs_to_draw() -> None:
    sheets = read_xlsx(
        _export(f"{_BEAM}{_CLAMPED}load node B direction=FZ value=1 case=G\n"), _SHEETS
    )
    setup = {sheets["SetUp"]["A", row]: row for row in range(3, 39)}
    for name in ("Xmin", "Xmax", "Zmin", "Zmax", "Ax", "Bx", "Az", "Bz"):
        assert isinstance(sheets["SetUp"]["B", setup[name]], float), name


@pytest.mark.parametrize(
    ("commands", "message"),
    [
        (f"{_BEAM}{_CLAMPED}imperfection sway direction=DX value=0.005\n", "Imperf"),
        ("node A x=0 z=0\nnode B x=5 z=0\nbeam AB A B tension_only=true\n", "tension"),
        (
            (
                f"{_BEAM}{_CLAMPED}analysis order=2\nload distributed AB direction=FZ "
                "value_start=0 value_end=9 case=G\n"
            ),
            "ignores loads that vary",
        ),
        (
            (
                f"{_BEAM}{_CLAMPED}load distributed AB direction=FY value_start=9 "
                "value_end=9 case=G\n"
            ),
            "plane",
        ),
        (
            f"{_BEAM}{_CLAMPED}"
            + "".join(
                f"load point AB direction=FZ value=1 position={i / 10} case=G\n"
                for i in range(1, 45)
            ),
            "room for 40",
        ),
    ],
)
def test_the_export_refuses_what_would_be_lost(commands: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        _export(commands)


def _changed(commands: str, cells: dict[tuple[str, str, int], float | str]) -> bytes:
    """Return an exported file with other cells."""
    sheets = read_xlsx(_export(commands), _SHEETS)
    for (sheet, column, row), value in cells.items():
        sheets[sheet][column, row] = value
    return write_xlsx(sheets)


_PUSHED = f"{_BEAM}{_CLAMPED}load node B direction=FZ value=1000 case=G\n"


def test_loads_of_stiff_that_myfem_does_not_write() -> None:
    data = _changed(
        _PUSHED,
        {
            ("System", "AM", 4): 1.0,  # dead
            ("System", "AN", 4): 2.0,  # snow
            ("System", "AO", 4): 3.0,  # wind
            ("System", "L", 4): 4.0,  # along the beam
        },
    )
    model = compile_commands(stiff_commands(data, "x.xlsx")[0])
    ((right, down, moment),) = _reactions(model)
    assert right == pytest.approx(-4 * 5)
    assert down == pytest.approx(-(1.35 + 6 * 5))
    assert moment == pytest.approx(1.35 * 5 + 6 * 5**2 / 2)


def test_nodes_with_common_numbers_become_a_hinge() -> None:
    """Node 3 is at node 2 and moves with it, but turns on its own."""
    commands = (
        f"node A x=0 z=0\nnode B x=2 z=0\nnode D x=2 z=0.5\nnode C x=5 z=0\n"
        f"beam AB A B\nbeam DC D C\n{_CLAMPED}support C DX=true DZ=true RY=true\n"
        "load distributed DC direction=FZ value_start=1000 value_end=1000 case=G\n"
    )
    cells = {("Knoten", "D", 5): 0.0, ("Knoten", "E", 5): 4.0, ("Knoten", "F", 5): 5.0}
    text, _ = stiff_commands(_changed(commands, cells), "x.xlsx")
    model = compile_commands(text)
    assert len(model["nodes"]) == 3
    # Both cantilevers have the same deflection where they meet.
    q, a, b = 1.35, 2.0, 3.0
    force = q * b**4 / 8 / (a**3 / 3 + b**3 / 3)
    first, last = _reactions(model)
    assert first[2] == pytest.approx(force * a, rel=1e-3)
    assert last[2] == pytest.approx(-(q * b**2 / 2 - force * b), rel=1e-3)


def test_partly_common_numbers_become_a_stiff_spring() -> None:
    """Only the vertical movement is common, so MyFEM needs a spring."""
    commands = (
        f"node A x=0 z=0\nnode B x=2 z=0\nnode D x=2 z=0.5\nnode C x=5 z=0\n"
        f"beam AB A B\nbeam DC D C\n{_CLAMPED}support C DX=true DZ=true RY=true\n"
        "load node B direction=FZ value=1000 case=G\n"
    )
    cells = {("Knoten", "D", 5): 0.0, ("Knoten", "F", 5): 5.0}
    text, notes = stiff_commands(_changed(commands, cells), "x.xlsx")
    assert "spring C1 2 3 k_DZ=" in text
    assert any("stiff springs" in note for note in notes)


def test_rigid_elements_and_the_initial_bow() -> None:
    data = _changed(
        f"{_PUSHED}analysis order=2\n",
        {("System", "H", 4): -1.0, ("System", "AF", 4): 0.02},
    )
    text, notes = stiff_commands(data, "x.xlsx")
    assert any("Rigid elements" in note for note in notes)
    assert "imperfection bow 1 direction=DZ value=0.02" in text
    assert "analysis order=2" in text


def test_what_is_not_imported_is_named() -> None:
    data = _changed(
        f"{_PUSHED}analysis order=2\n",
        {
            ("System", "X", 4): 100.0,
            ("System", "AG", 4): 0.005,
            ("System", "AR", 4): 5.0,
            ("System", "AC", 4): 10.0,
            ("System", "AD", 4): 1e-5,
            ("SetUp", "B", 11): 3.0,
        },
    )
    text, notes = stiff_commands(data, "x.xlsx")
    for words in ("TENDON", "psi0", "plastic", "temperature", "Third-order"):
        assert any(words in note for note in notes), words
        assert words in text


def test_old_files_have_the_given_displacements_further_left() -> None:
    data = _changed(
        _PUSHED,
        {
            ("Knoten", "AA", 2): "u0",
            ("Knoten", "AB", 2): "w0",
            ("Knoten", "AC", 2): "j0",
            ("Knoten", "AD", 2): "Wert",
            ("Knoten", "AB", 3): 0.01,
        },
    )
    assert "u_DZ=0.01" in stiff_commands(data, "x.xlsx")[0]


@pytest.mark.parametrize(
    ("cells", "message"),
    [
        ({("Knoten", "C", 2): "y"}, "no input file of STIFF"),
        ({("System", "D", 4): 7.0}, "node that is missing"),
        ({("System", "J", 4): "4"}, "unknown type"),
        ({("System", "G", 4): 0.0}, "needs EA and EI"),
        ({("Knoten", "C", 4): 0.0}, "no length"),
        ({("Knoten", "E", 3): 4.0}, "different places"),
    ],
)
def test_wrong_files_are_explained(cells: dict, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        stiff_commands(_changed(_PUSHED, cells), "x.xlsx")


@pytest.mark.parametrize("data", [b"", b"other", b"PK\x03\x04 cut"])
def test_foreign_files_are_rejected(data: bytes) -> None:
    with pytest.raises(ValueError):
        stiff_commands(data, "x.xlsx")


def test_other_workbooks_are_rejected() -> None:
    with pytest.raises(ValueError, match="no input file of STIFF"):
        stiff_commands(write_xlsx({"Sheet1": {("A", 1): "text"}}), "x.xlsx")


def test_text_survives_the_file() -> None:
    sheet = {("A", 1): "a & <b>\n  Knoten-θ", ("AB", 12): -1.5e-7}
    assert read_xlsx(write_xlsx({"S": sheet}), ("S",)) == {"S": sheet}


def test_gui_exports_and_imports(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    application = QApplication.instance() or QApplication([])
    assert application is not None
    window = MainWindow()
    window.current_script = tmp_path / "beam.mfs"
    window.script_editor.setPlainText(
        f"{_VIEW}{_PROPERTIES}{_PUSHED.replace('AB A B', 'AB A B material=S section=Q')}"
        "combination U1 G=1\ncombination U2 G=1.35\n"
    )
    messages = []
    monkeypatch.setattr(QMessageBox, "critical", lambda *a: messages.append(a[-1]))
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: messages.append(a[-1]))
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_: str(tmp_path))
    assert window.export_stiff(), messages
    assert (tmp_path / "beam_U1.xlsx").exists()
    path = tmp_path / "beam_U2.xlsx"
    assert "load factor to 1" in messages[-1]

    window.script_editor.document().setModified(False)
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *_: (str(path), ""))
    assert window.import_stiff(), messages
    text = window.script_editor.toPlainText()
    assert "load node 2 direction=FZ value=1350" in text
    assert window.current_script is None

    window.script_editor.document().setModified(False)
    path.write_bytes(b"other")
    assert not window.import_stiff()
    assert window.script_editor.toPlainText() == text

    path = tmp_path / "beam_STIFF.xlsx"
    path.write_bytes(b"mine")
    monkeypatch.setattr(
        QMessageBox, "question", lambda *_: QMessageBox.StandardButton.No
    )
    window.current_script = tmp_path / "beam.mfs"
    assert not window.export_stiff()
    assert path.read_bytes() == b"mine"
    window.script_editor.document().setModified(False)
    window.close()
