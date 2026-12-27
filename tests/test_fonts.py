# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 03:17 CET: Claude Opus 5.6: Tests the script font and the installation of fonts

"""Tests of the font of the script window; no test uses the network."""

import dataclasses
import hashlib
import io
import tarfile
import zipfile
from pathlib import Path

import pytest
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QMessageBox,
    QPushButton,
    QSpinBox,
)

from myfem.config import UserConfig, load_user_config, save_user_config
from myfem.fonts import (
    FREE_FONTS,
    SCRIPT_FONTS,
    FontError,
    available_font,
    install_font,
    installed_files,
)
from myfem.gui import extensions_dialog, main_window
from myfem.gui.main_window import MainWindow


def _archive(names: tuple[str, ...], kind: str) -> bytes:
    stream = io.BytesIO()
    if kind == "zip":
        with zipfile.ZipFile(stream, "w") as target:
            for name in names:
                target.writestr(f"../font/{name}", name)
    else:
        with tarfile.open(fileobj=stream, mode="w:gz") as target:
            for name in names:
                entry = tarfile.TarInfo(f"../font/{name}")
                entry.size = len(name)
                target.addfile(entry, io.BytesIO(name.encode()))
    return stream.getvalue()


@pytest.mark.parametrize("kind", ("zip", "tar"))
def test_install_writes_only_the_font_and_its_license(
    tmp_path: Path, kind: str
) -> None:
    font = FREE_FONTS[0]
    content = _archive((*font.files, "LICENSE", "Other.ttf"), kind)
    font = dataclasses.replace(font, sha256=hashlib.sha256(content).hexdigest())
    files = install_font(font, tmp_path / "fonts", lambda _: content)
    assert installed_files(tmp_path / "fonts") == files
    written = {path.name for path in tmp_path.rglob("*") if path.is_file()}
    assert written == {*font.files, "LICENSE"}


def test_a_changed_download_is_not_installed(tmp_path: Path) -> None:
    with pytest.raises(FontError, match="not the expected file"):
        install_font(FREE_FONTS[0], tmp_path, lambda _: b"something else")

    def offline(_: str) -> bytes:
        raise OSError("no network")

    with pytest.raises(FontError, match="no network"):
        install_font(FREE_FONTS[0], tmp_path, offline)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    ("families", "expected"),
    (
        ({"Liberation Mono", "Courier New"}, "Liberation Mono"),
        ({"Courier New", "DejaVu Sans Mono"}, "Courier New"),
        ({"DejaVu Sans Mono", "Arial"}, "DejaVu Sans Mono"),
        ({"Courier New [Monotype]"}, "Courier New"),
        ({"Arial"}, "System Mono"),
    ),
)
def test_replacement_of_a_missing_font(families: set[str], expected: str) -> None:
    assert available_font("Liberation Mono", families, "System Mono") == expected


def test_configuration_keeps_the_font(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    config = UserConfig(script_font="DejaVu Sans Mono", script_font_size=14)
    assert save_user_config(path, config)
    assert load_user_config(path) == config
    path.write_text('[view]\nscript_font = "Wingdings"\nscript_font_size = 900\n')
    assert load_user_config(path) == UserConfig()


@pytest.fixture
def window(tmp_path: Path) -> MainWindow:
    application = QApplication.instance() or QApplication([])
    assert application is not None
    window = MainWindow(tmp_path / "config.toml")
    yield window
    window.script_editor.document().setModified(False)
    window.close()


def test_preferences_show_the_real_font(
    window: MainWindow, monkeypatch: pytest.MonkeyPatch
) -> None:
    def only_courier(wanted: str) -> str:
        return available_font(wanted, {"Courier New"}, "System Mono")

    monkeypatch.setattr(main_window, "script_font_family", only_courier)
    texts = []

    def accept(dialog: QDialog) -> int:
        box = dialog.findChild(QComboBox, "script_font")
        texts.extend(box.itemText(index) for index in range(box.count()))
        box.setCurrentIndex(box.findData("Liberation Mono"))
        dialog.findChild(QSpinBox, "script_font_size").setValue(17)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", accept)
    before = window.script_editor.toPlainText()
    window.show_preferences()
    # Every system offers the same fonts.
    assert len(texts) == 1 + len(SCRIPT_FONTS)
    assert texts[1:3] == [
        "Liberation Mono (missing, shows Courier New)",
        "Courier New",
    ]
    font = window.script_editor.font()
    assert (font.family(), font.pointSize()) == ("Courier New", 17)
    assert window.script_editor.toPlainText() == before
    stored = load_user_config(window._config_path)
    assert (stored.script_font, stored.script_font_size) == ("Liberation Mono", 17)


def test_extensions_dialog(
    window: MainWindow, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    present: set[str] = set()
    monkeypatch.setattr(
        extensions_dialog,
        "script_font_family",
        lambda wanted: available_font(wanted, present, "System Mono"),
    )

    def install(font, folder: Path) -> list[Path]:
        if font.family != "Liberation Mono":
            raise FontError("no network")
        present.add(font.family)
        return []

    monkeypatch.setattr(extensions_dialog, "install_font", install)
    messages = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: messages.append(args[-1]))
    dialog = extensions_dialog.ExtensionsDialog(window, tmp_path / "fonts")
    liberation = dialog.findChild(QPushButton, "install_LiberationMono")
    dejavu = dialog.findChild(QPushButton, "install_DejaVuSansMono")
    liberation.click()
    dejavu.click()
    assert (liberation.isEnabled(), dejavu.isEnabled()) == (False, True)
    assert messages == ["no network"]
    fonts = dialog.tree.topLevelItem(0)
    groups = [
        dialog.tree.topLevelItem(index).text(0)
        for index in range(dialog.tree.topLevelItemCount())
    ]
    assert groups == ["Fonts", "Calculator"]
    children = [fonts.child(index) for index in range(fonts.childCount())]
    assert [(item.text(0), item.text(2)) for item in children] == [
        ("Liberation Mono", "Installed on this computer"),
        ("DejaVu Sans Mono", "Not installed"),
    ]
    assert QApplication.overrideCursor() is None
