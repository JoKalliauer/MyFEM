# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-29

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-29 01:14 CET: Claude Opus 5.6: Tests the import of nodes and beams from tables

"""Test the import of nodes and beams from text files."""

from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from myfem.gui.main_window import MainWindow
from myfem.ruckzuck_export import ruckzuck_text
from myfem.script import compile_commands
from myfem.table_import import table_commands

_FRAME = """node N1 x=0 z=0
node N2 x=0 z=-3
node N3 x=5.5 z=-4.25
node N4 x=8 z=1/3
beam B1 N1 N2
beam B2 N2 N3
beam B3 N3 N4"""


def _model(text: str) -> dict[str, object]:
    return compile_commands(table_commands(text.encode(), "f.csv")[0])


def _shape(model: dict[str, object]) -> tuple[list, list]:
    return (
        [(n["id"], n["x"], n["y"], n["z"]) for n in model["nodes"]],
        [(b["id"], b["node_start"], b["node_end"]) for b in model["beams"]],
    )


def test_reads_back_the_export_for_ruckzuck() -> None:
    model = compile_commands(_FRAME)
    text = ruckzuck_text(model)
    nodes, beams = _shape(_model(text))
    expected_nodes, expected_beams = _shape(model)
    assert beams == expected_beams
    for node, expected in zip(nodes, expected_nodes, strict=True):
        assert node[0] == expected[0]
        assert node[1:] == pytest.approx(expected[1:], abs=1e-9)
    assert ruckzuck_text(_model(text)) == text


@pytest.mark.parametrize(
    "text",
    (
        "Nodes\nname;x;z\nA;0;0\nB m;1,5;-2\nBeams\nname;start;end\n1;A;B m",
        "Nodes;2;\nA;0;0\nB m;1.5;-2\n;;\nMembers;1;\n1;A;B m",
        "# survey\nKnoten\nz\tID\tx\n0\tA\t0\n-2\tB m\t1,5\n\nStäbe:\n1\tA\tB m",
        'nodes\nA, 0, 0\n"B m", 1.5, -2\nbeams\nend,start,name\nB m,A,1',
        "A;0;0\r\nB m;1,5;-2,0\r\nBEAMS\r\n1;A;B m\r\n",
    ),
)
def test_forms_of_the_tables(text: str) -> None:
    assert _shape(_model(text)) == (
        [("A", 0, 0, 0), ("B m", 1.5, 0, -2)],
        [("1", "A", "B m")],
    )


def test_columns_divided_by_spaces() -> None:
    nodes, beams = _shape(_model("0   0\n  1.5 -2\nbeams\n1 2"))
    assert nodes == [("N1", 0, 0, 0), ("N2", 1.5, 0, -2)]
    assert beams == [("B1", "N1", "N2")]


def test_planes() -> None:
    assert table_commands(b"x;y\n0;0\n1;2", "f")[0].split("\n")[1:] == [
        "model 2D xy x=right y=up",
        "node N1 x=0 y=0 z=0",
        "node N2 x=1 y=2 z=0",
    ]
    assert "model 2D xz" in table_commands(b"A;0;0;0\nB;1;0;1", "f")[0]
    assert "model 3D xz" in table_commands(b"A;0;1;0\nB;1;2;0", "f")[0]


def test_text_of_a_spreadsheet_on_windows() -> None:
    script, _ = table_commands("Träger;0;0\nStäbe".encode("cp1252"), "f\n g")
    assert script.startswith("# Imported from f g\n")
    assert "node 'Träger' x=0 z=0" in script
    assert "node 'Träger'" in table_commands("Träger;0;0".encode("utf-8-sig"), "f")[0]


def test_nodes_at_the_same_place_are_named() -> None:
    _, notes = table_commands(b"A;0;0\nB;1;0\nC;1;0,0000001", "f")
    assert "NOT connected: B and C." in notes[-1]
    assert "3 nodes and 0 beams" in notes[0]


@pytest.mark.parametrize(
    ("text", "message"),
    (
        ("", "no nodes"),
        ("Beams\n1;2", "no nodes"),
        ("Nodes;3\n0;0\n1;1", "announces 3 nodes, but has 2"),
        ("Nodes;x\n0;0", "not a number of rows"),
        ("0;0\n1;1\nNodes\n2;2", "second table"),
        ("A;0;0\nB;1", "Line 2: expected the columns name, x, z"),
        ("A;0;0\nB;;1", "Line 2: expected the columns"),
        ("A;0;0\nA;1;1", "Line 2: the name 'A' occurs twice"),
        ("A;0;0\nB;1.5;1,5", "points and commas"),
        ("A;0;0\nB;1.234.5;1", "Line 2: x = '1.234.5' is not a number"),
        ("A;0;0\nB;nan;1", "is not a number"),
        ("A;0;0\nB;1;2 m", "Line 2: z = '2 m' is not a number"),
        ("5,5 -4,25\n0,0 1,0", "is not a number|expected the columns"),
        ("1;2;3;4;5", "5 columns need titles"),
        ("x;x\n0;0", "the titles of the nodes must be"),
        ("0;0\n1;1\nBeams\n1;3", "Line 4: beam 'B1' has no node '3'"),
        ("A;0;0\nB;1;1\nBeams\n1;2", "beam 'B1' has no node '1'"),
        ("0;0\n1;1\nBeams\n1;1", "starts and ends at one node"),
        ("0;0\n1;1\nBeams\nstart;name\n1;1", "titles of the beams must be"),
    ),
)
def test_unclear_files_are_rejected(text: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        table_commands(text.encode(), "f.csv")


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    return QApplication.instance() or QApplication([])


def test_menu_and_open_import_a_new_model(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    messages = []
    for kind in ("information", "warning", "critical"):
        monkeypatch.setattr(
            QMessageBox, kind, lambda *args, **_: messages.append(args[2])
        )
    path = tmp_path / "frame.csv"
    path.write_text(
        ruckzuck_text(compile_commands(_FRAME)), encoding="ascii", newline=""
    )
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *_: (str(path), ""))
    window = MainWindow(tmp_path / "config.toml")
    action = next(a for a in window.import_menu.actions() if ".csv" in a.text())
    action.trigger()
    assert "beam B3 N3 N4" in window.script_editor.toPlainText()
    assert window.current_script is None
    assert window.script_editor.document().isModified()
    assert "4 nodes and 3 beams" in messages[-1]
    assert "Compare the results" not in messages[-1]

    window.script_editor.setPlainText("")
    assert window.open_script_path(path)
    assert "beam B3 N3 N4" in window.script_editor.toPlainText()
    path.write_text("A;0;x", encoding="utf-8")
    before = window.script_editor.toPlainText()
    assert not window.open_script_path(path)
    assert "is not a number" in messages[-1]
    assert window.script_editor.toPlainText() == before
    window.script_editor.document().setModified(False)
    window.close()
