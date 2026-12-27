# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-27

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-27 11:20 CET: Claude Opus 5.6: Tests finding a calculator and installing Qalculate!

"""Tests of the calculator; nothing is downloaded and no program is started."""

import hashlib
import io
import zipfile
from pathlib import Path

import pytest
from PySide6.QtCore import QProcess
from PySide6.QtWidgets import QApplication, QMessageBox

from myfem import calculator
from myfem.gui import extensions_dialog, main_window


@pytest.fixture
def programs(monkeypatch: pytest.MonkeyPatch) -> set[str]:
    """Return the names of the programs that exist, at first none."""
    names: set[str] = set()
    monkeypatch.setattr(
        calculator.shutil,
        "which",
        lambda name, path=None: f"/bin/{name}" if name in names else None,
    )
    monkeypatch.setattr(calculator, "_usual_places", list)
    return names


@pytest.fixture
def archive(monkeypatch: pytest.MonkeyPatch) -> bytes:
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as target:
        target.writestr("qalculate/COPYING", "GPL")
        target.writestr("qalculate/qalculate-qt.exe", "program")
    content = stream.getvalue()
    monkeypatch.setattr(calculator, "_SHA256", hashlib.sha256(content).hexdigest())
    return content


@pytest.mark.parametrize(
    ("platform", "existing", "expected"),
    [
        ("linux", {"kcalc", "gnome-calculator", "qalculate-qt"}, "Qalculate!"),
        ("linux", {"kcalc", "gnome-calculator"}, "gnome-calculator"),
        ("linux", {"calc.exe"}, "calc"),
        ("linux", set(), None),
        ("win32", {"calc.exe"}, "calc"),
        ("win32", {"calc.exe", "qalculate-gtk"}, "Qalculate!"),
        ("darwin", set(), "Calculator"),
    ],
)
def test_qalculate_is_preferred(
    programs: set[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    platform: str,
    existing: set[str],
    expected: str | None,
) -> None:
    monkeypatch.setattr(calculator.sys, "platform", platform)
    programs.update(existing)
    found = calculator.find_calculator(tmp_path)
    assert (found and found.name) == expected


def test_install_makes_qalculate_the_calculator(
    programs: set[str], archive: bytes, tmp_path: Path
) -> None:
    programs.update({"calc.exe", "kcalc", "qalculate-qt"})
    program = calculator.install_qalculate(
        tmp_path, lambda _done, _total: None, lambda _address, _progress: archive
    )
    assert program.read_text() == "program"
    assert (program.parent / "COPYING").is_file()
    assert calculator.find_calculator(tmp_path).command == (str(program),)
    assert [entry.name for entry in tmp_path.iterdir()] == ["qalculate"]


def test_wrong_or_canceled_download_installs_nothing(
    archive: bytes, tmp_path: Path
) -> None:
    def cancel(_done: int, _total: int) -> None:
        raise KeyError

    with pytest.raises(calculator.CalculatorError, match="not the expected file"):
        calculator.install_qalculate(tmp_path, cancel, lambda *_: b"other")
    with pytest.raises(KeyError):
        calculator.install_qalculate(tmp_path, cancel, lambda *_: archive)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    ("platform", "existing", "start"),
    [
        ("linux", {"apt-get", "flatpak"}, ("pkexec", "apt-get", "install")),
        ("linux", {"flatpak"}, ("flatpak", "install", "--user")),
        ("darwin", {"brew"}, ("brew", "install", "qalculate-qt")),
        ("darwin", set(), None),
        ("win32", {"brew"}, None),
    ],
)
def test_package_managers(
    programs: set[str],
    monkeypatch: pytest.MonkeyPatch,
    platform: str,
    existing: set[str],
    start: tuple[str, ...] | None,
) -> None:
    monkeypatch.setattr(calculator.sys, "platform", platform)
    programs.update(existing)
    command = calculator.package_command()
    assert (command and command[:3]) == start


def test_toolbar_opens_the_calculator(
    programs: set[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    assert QApplication.instance() or QApplication([])
    monkeypatch.setattr(calculator.sys, "platform", "linux")
    window = main_window.MainWindow(tmp_path / "config.toml")
    assert not window.calculator_action.isEnabled()
    programs.add("kcalc")
    window._find_calculator()
    assert window.calculator_action.isEnabled()
    started = []
    monkeypatch.setattr(
        QProcess,
        "startDetached",
        staticmethod(lambda *command: started.append(command[:2]) or (True, 1)),
    )
    window.calculator_action.trigger()
    assert started == [("/bin/kcalc", [])]
    window.close()


def test_dialog_installs_qalculate(
    programs: set[str],
    archive: bytes,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    assert QApplication.instance() or QApplication([])
    monkeypatch.setattr(extensions_dialog.sys, "platform", "win32")

    def download(_address: str, progress: calculator.Progress) -> bytes:
        progress(1, 2)
        return archive

    monkeypatch.setattr(calculator, "_download", download)
    dialog = extensions_dialog.ExtensionsDialog(
        None, tmp_path / "fonts", calculator_folder=tmp_path
    )
    assert dialog._qalculate.text(2) == "Not installed"
    dialog._qalculate_button.click()
    assert dialog._qalculate.text(2) == "Installed for MyFEM"
    assert not dialog._qalculate_button.isEnabled()


def test_dialog_names_the_command_if_the_package_manager_fails(
    programs: set[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    assert QApplication.instance() or QApplication([])
    monkeypatch.setattr(extensions_dialog.sys, "platform", "linux")
    monkeypatch.setattr(
        extensions_dialog,
        "package_command",
        lambda: ("pkexec", "apt-get", "install", "-y", "qalculate-qt"),
    )
    monkeypatch.setattr(
        extensions_dialog.QProcess,
        "start",
        lambda self, _program, _arguments: self.errorOccurred.emit(
            QProcess.ProcessError.FailedToStart
        ),
    )
    monkeypatch.setattr(
        extensions_dialog.QProcess,
        "error",
        lambda self: QProcess.ProcessError.FailedToStart,
    )
    messages = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: messages.append(args[2]))
    dialog = extensions_dialog.ExtensionsDialog(None, tmp_path / "fonts")
    dialog._qalculate_button.click()
    assert "sudo apt-get install -y qalculate-qt" in messages[0]
