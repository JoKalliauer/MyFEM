# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 03:55 CET: Claude Opus 5.6: Tests the RuckZuck export

"""Test the export of nodes and beams to RuckZuck.

The demo version of RuckZuck 6.0 imported the file of ``_FRAME`` on 2026-12-25 and drew
all three beams at the right places, with negative z upwards.
"""

from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from myfem.gui.main_window import MainWindow
from myfem.ruckzuck_export import ruckzuck_text
from myfem.script import compile_commands

_FRAME = """node A x=0 z=0
node unused x=1 z=1
node B x=0 z=-3
node C x=5.5 z=-4.25
node D x=8 z=0
beam 1 A B
beam 2 B C
beam 3 C D"""
_EXPECTED = (
    "Nodes;4\r\n0;0\r\n0;-3\r\n5,5;-4,25\r\n8;0\r\nMembers;3\r\n1;2\r\n2;3\r\n3;4\r\n"
)


def test_format_of_the_manual() -> None:
    assert ruckzuck_text(compile_commands(_FRAME)) == _EXPECTED


def test_height_in_the_xy_plane_points_up() -> None:
    script = "model 2D xy x=right y=up\n" + _FRAME.replace("z=-", "y=").replace(
        "z=", "y="
    )
    assert ruckzuck_text(compile_commands(script)) == _EXPECTED


def test_numbers_have_no_exponent() -> None:
    script = "node A x=1e-12 z=1/3\nnode B x=1e6 z=-0.00001\nbeam 1 A B"
    lines = ruckzuck_text(compile_commands(script)).split()
    assert lines[1:3] == ["0;0,333333333", "1000000;-0,00001"]


@pytest.mark.parametrize(
    ("script", "message"),
    (
        ("node A x=0 z=0", "no beams"),
        ("node A x=0 z=0\nnode B x=1 y=2 z=0\nbeam 1 A B", "different y"),
    ),
)
def test_impossible_exports(script: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        ruckzuck_text(compile_commands(script))


def test_menu_writes_the_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    application = QApplication.instance() or QApplication([])
    assert application is not None
    window = MainWindow(tmp_path / "config.toml")
    window.current_script = tmp_path / "frame.mfs"
    window.script_editor.setPlainText(_FRAME)
    suggested = []

    def choose(_parent, _title: str, name: str, _filter: str) -> tuple[str, str]:
        suggested.append(name)
        return name, ""

    errors = []
    monkeypatch.setattr(QFileDialog, "getSaveFileName", choose)
    monkeypatch.setattr(QMessageBox, "information", lambda *_: None)
    monkeypatch.setattr(QMessageBox, "critical", lambda *args: errors.append(args[-1]))
    assert window.export_ruckzuck()
    assert suggested == [str(tmp_path / "frame_RuckZuck.csv")]
    assert Path(suggested[0]).read_bytes() == _EXPECTED.encode()
    window.script_editor.setPlainText("node A x=0 z=0")
    assert not window.export_ruckzuck()
    assert errors == ["The model has no beams"]
    window.script_editor.document().setModified(False)
    window.close()
