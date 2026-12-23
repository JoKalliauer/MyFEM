# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-23

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-23 22:19 CET: Claude Opus 5.6: Tests the help on commands and redo

"""F1 shows the manual page of the command being edited."""

import re
from pathlib import Path

import pytest
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QTextCursor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from myfem.gui.command_help import MANUAL, CommandHelp, _anchor, help_page
from myfem.gui.main_window import MainWindow


@pytest.fixture
def window(tmp_path: Path) -> MainWindow:
    application = QApplication.instance() or QApplication([])
    assert application is not None
    result = MainWindow(tmp_path / "config.toml")
    result.show()
    result.activateWindow()
    QApplication.processEvents()
    yield result
    result.script_editor.document().setModified(False)
    result.close()


def test_every_command_has_a_page() -> None:
    source = (MANUAL.parents[1] / "myfem" / "script.py").read_text(encoding="utf-8")
    commands = re.findall(r'if command == "(\w+)"', source)
    assert len(commands) > 10
    for command in commands:
        assert help_page(f"  {command} X a=1").stem == command
    for line in ("", "# load", "nonsense", "../README", "README", 'node "N 1'):
        expected = "node" if line.startswith("node") else "README"
        assert help_page(line) == MANUAL / f"{expected}.md"


def test_f1_follows_the_cursor(window: MainWindow) -> None:
    editor = window.script_editor
    editor.setPlainText("model 2D xz x=right z=down\nnode N1 x=0 z=0\n# comment")
    editor.setFocus()
    for line, page in enumerate(("model", "node", "README")):
        editor.setTextCursor(QTextCursor(editor.document().findBlockByNumber(line)))
        QTest.keyClick(editor, Qt.Key.Key_F1)
        assert window._command_help.page.stem == page
    window.command_input.setFocus()
    window.command_input.setText("support N1")
    QTest.keyClick(window.command_input, Qt.Key.Key_F1)
    help_window = window._command_help
    assert help_window.isVisible() and not help_window.isModal()
    assert help_window.page.stem == "support"
    text = help_window.browser.toPlainText()
    assert text.startswith("support") and "Last Changes" not in text


def test_links_and_back_button(window: MainWindow) -> None:
    help_window = CommandHelp(window)
    help_window._follow(QUrl("load.md#load-height"))
    assert help_window.page.stem == "load"
    cursor = help_window.browser.textCursor()
    assert _anchor(cursor.block().text()) == "load-height"
    help_window._follow(QUrl("missing.md"))
    assert help_window.page.stem == "load"
    help_window.back_button.click()
    assert help_window.page.stem == "README"
    assert not help_window.back_button.isEnabled()


def test_all_links_of_the_manual_have_a_target() -> None:
    for page in MANUAL.glob("*.md"):
        for path, name in re.findall(
            r"\]\(([^)#:]*)(?:#([^)]*))?\)", page.read_text(encoding="utf-8")
        ):
            target = (page.parent / path).resolve() if path else page
            assert target.is_file(), f"{page.name}: {path}"
            if name:
                text = target.read_text(encoding="utf-8")
                headings = re.findall(r"^#+ (.*)$", text, re.MULTILINE)
                assert name in map(_anchor, headings), f"{page.name}: {path}#{name}"


def test_redo_restores_an_undone_command(window: MainWindow) -> None:
    window.script_editor.setPlainText("model 2D xz x=right z=down")
    assert not window.redo_action.isEnabled()
    assert window._append_model_command("node N1 x=0 z=0", "Could not add node")
    text = window.script_editor.toPlainText()
    window.canvas_2d.setFocus()
    QTest.keyClick(window.canvas_2d, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    assert "node" not in window.script_editor.toPlainText()
    assert window.redo_action.isEnabled()
    window.redo_action.trigger()
    assert window.script_editor.toPlainText() == text
    assert not window.redo_action.isEnabled()
