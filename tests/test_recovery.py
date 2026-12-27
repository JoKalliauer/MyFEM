# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-27

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-27 11:20 CET: Claude Opus 5.6: Tests restoring unsaved scripts after a crash

"""Tests of the copies of unsaved scripts."""

import subprocess
import sys
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication, QMessageBox

from myfem.gui.main_window import MainWindow
from myfem.gui.recovery import RecoveryFile, read_copy

_BUTTONS = QMessageBox.StandardButton
# Ends without closing the window, like a crash.
_CRASH = """
import os, sys
from pathlib import Path
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from myfem.gui.main_window import MainWindow
application = QApplication([])
window = MainWindow(Path(sys.argv[1]))
if len(sys.argv) > 2:
    window.open_script_path(Path(sys.argv[2]))
window._append_model_command("node Ü x=1 z=2", "")
QTest.qWait(900)
os._exit(1)
"""


@pytest.fixture
def config(tmp_path: Path) -> Path:
    assert QApplication.instance() or QApplication([])
    return tmp_path / "config" / "config.toml"


def _copies(config: Path) -> list[Path]:
    return sorted((config.parent / "recovery").glob("*"))


def _crash(config: Path, *arguments: Path) -> None:
    command = [sys.executable, "-c", _CRASH, str(config), *map(str, arguments)]
    assert subprocess.run(command, check=False, timeout=60).returncode == 1


def _window(
    config: Path, monkeypatch: pytest.MonkeyPatch, answer: QMessageBox.StandardButton
) -> tuple[MainWindow, list]:
    window, asked = MainWindow(config), []
    monkeypatch.setattr(
        window, "_ask_recovery", lambda unsaved: asked.append(unsaved) or answer
    )
    return window, asked


def test_crash_leaves_a_script_that_can_be_restored(
    config: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    script = tmp_path / "bridge.mfs"
    script.write_text("node A x=0 z=0\n", encoding="utf-8")
    _crash(config, script)
    assert script.read_text(encoding="utf-8") == "node A x=0 z=0\n"

    window, asked = _window(config, monkeypatch, _BUTTONS.Cancel)
    assert not window.offer_recovery() and len(asked) == 1
    window.close()

    window, asked = _window(config, monkeypatch, _BUTTONS.Yes)
    assert window.offer_recovery()
    assert window.script_editor.toPlainText() == "node A x=0 z=0\nnode Ü x=1 z=2"
    assert window.current_script == script and not window._new_model
    assert window.script_editor.document().isModified()
    # The new copy protects against another crash, until the script is saved.
    assert len([file for file in _copies(config) if file.suffix == ".json"]) == 1
    assert window.save_script()
    assert not _copies(config)
    assert "node Ü" in script.read_text(encoding="utf-8")
    window.close()


def test_crash_of_a_new_model_can_be_forgotten(
    config: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _crash(config)
    window, asked = _window(config, monkeypatch, _BUTTONS.Discard)
    assert not window.offer_recovery()
    assert asked[0].script is None and asked[0].new_model
    assert not _copies(config) and not window.offer_recovery() and len(asked) == 1
    window.close()


def test_open_windows_are_not_offered(
    config: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    first = MainWindow(config)
    first.script_editor.setPlainText("node A x=0 z=0")
    first.script_editor.document().setModified(True)
    assert first._write_recovery() and len(_copies(config)) == 2
    second, asked = _window(config, monkeypatch, _BUTTONS.Yes)
    assert not second.offer_recovery() and not asked
    second.close()

    monkeypatch.setattr(QMessageBox, "question", lambda *_: _BUTTONS.Cancel)
    assert not first.close() and _copies(config)
    monkeypatch.setattr(QMessageBox, "question", lambda *_: _BUTTONS.Discard)
    assert first.close() and not _copies(config)


def test_undo_to_the_saved_state_needs_no_copy(config: Path) -> None:
    window = MainWindow(config)
    assert not _copies(config)
    window._append_model_command("node A x=0 z=0", "")
    assert window._recovery_timer.isActive() and window._write_recovery()
    window.script_editor.undo()
    assert not window._recovery_timer.isActive() and not _copies(config)
    window.close()


def test_unreadable_copies_are_skipped(
    config: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = config.parent / "recovery"
    folder.mkdir(parents=True)
    (folder / "broken.json").write_text("{", encoding="utf-8")
    assert RecoveryFile(folder).left_behind() == [folder / "broken.json"]
    assert read_copy(folder / "broken.json") is None
    window, asked = _window(config, monkeypatch, _BUTTONS.Yes)
    assert not window.offer_recovery() and not asked
    window.close()


def test_question_names_the_script(
    config: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _crash(config)
    window, texts = MainWindow(config), []

    def answer(box: QMessageBox) -> int:
        texts.append(box.text())
        return _BUTTONS.Yes.value

    monkeypatch.setattr(QMessageBox, "exec", answer)
    assert window.offer_recovery() and "a new model" in texts[0]
    window.script_editor.document().setModified(False)
    window.close()
