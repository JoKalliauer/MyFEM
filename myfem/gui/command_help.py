# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-23

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-23 22:19 CET: Claude Opus 5.6: Shows the manual page of a command

"""Window with the manual page of an .mfs command."""

import re
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices, QTextCursor
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

MANUAL = Path(__file__).resolve().parents[2] / "docs" / "mfs"
_OVERVIEW = MANUAL / "README.md"


def help_page(line: str) -> Path:
    """Return the manual page of the command in a script line, or the overview."""
    words = line.split()
    if words and re.fullmatch(r"[a-z]+", words[0]):
        page = MANUAL / f"{words[0]}.md"
        if page.is_file():
            return page
    return _OVERVIEW


def _anchor(heading: str) -> str:
    """Return the name that GitHub gives to a heading."""
    return re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")


class CommandHelp(QDialog):
    """Manual that stays open next to the main window."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("command_help")
        self.resize(760, 640)
        self.browser = QTextBrowser(self)
        self.browser.setOpenLinks(False)
        self.browser.anchorClicked.connect(self._follow)
        self.page = _OVERVIEW
        self._visited: list[Path] = []
        self.back_button = QPushButton("Back", self)
        self.back_button.clicked.connect(self._back)
        overview = QPushButton("All commands", self)
        overview.clicked.connect(lambda: self.show_page(_OVERVIEW))
        close = QPushButton("Close", self)
        close.clicked.connect(self.close)
        for button in (self.back_button, overview, close):
            button.setAutoDefault(False)  # Enter must not leave the page.
        buttons = QHBoxLayout()
        buttons.addWidget(self.back_button)
        buttons.addWidget(overview)
        buttons.addStretch()
        buttons.addWidget(close)
        layout = QVBoxLayout(self)
        layout.addWidget(self.browser)
        layout.addLayout(buttons)
        self._load(_OVERVIEW)

    def show_page(self, page: Path, heading: str = "") -> None:
        """Show a page of the manual, at the heading with this link name."""
        if page != self.page:
            self._visited.append(self.page)
            self._load(page)
        if heading:
            self._scroll_to(heading)

    def _load(self, page: Path) -> None:
        text = page.read_text(encoding="utf-8")
        # The file header ends where the title starts.
        title = re.search(r"^# ", text, re.MULTILINE)
        self.browser.setMarkdown(text[title.start() :] if title else text)
        self._wrap_code()
        self.page = page
        name = "all commands" if page == _OVERVIEW else page.stem
        self.setWindowTitle(f"MyFEM help: {name}")
        self.back_button.setEnabled(bool(self._visited))

    def _wrap_code(self) -> None:
        """Break long command lines instead of scrolling sideways."""
        block = self.browser.document().begin()
        while block.isValid():
            block_format = block.blockFormat()
            if block_format.nonBreakableLines():
                block_format.setNonBreakableLines(False)
                QTextCursor(block).setBlockFormat(block_format)
            block = block.next()
        self.browser.moveCursor(QTextCursor.MoveOperation.Start)

    def _back(self) -> None:
        if self._visited:
            self._load(self._visited.pop())

    def _scroll_to(self, heading: str) -> None:
        block = self.browser.document().begin()
        while block.isValid():
            if block.blockFormat().headingLevel() and _anchor(block.text()) == heading:
                # From the end, the cursor moves the heading to the top.
                self.browser.moveCursor(QTextCursor.MoveOperation.End)
                self.browser.setTextCursor(QTextCursor(block))
                return
            block = block.next()

    def _follow(self, link: QUrl) -> None:
        if link.scheme() in ("http", "https"):
            QDesktopServices.openUrl(link)
            return
        page = (self.page.parent / link.path()).resolve() if link.path() else self.page
        if page.suffix == ".md" and page.is_file():
            self.show_page(page, link.fragment())
