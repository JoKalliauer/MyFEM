# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-26

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-26 10:03 CET: Claude Opus 5.6: Tests the settings that the design extensions read

"""Profiles, timber, and design settings of the model, and the dialogs for them."""

import pytest
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QLabel,
    QMessageBox,
    QPushButton,
)

from myfem.catalogue import MATERIALS, PROFILE_NAMES
from myfem.gui.checks_dialog import ChecksDialog
from myfem.gui.main_window import MainWindow
from myfem.script import compile_commands, model_to_commands

STEEL = "material S235 E=210e9 G=80.77e9 nu=0.3 rho=78500 f_y=235e6\n"
C24 = "material C24 " + " ".join(f"{k}={v}" for k, v in MATERIALS["C24"].items()) + "\n"
HEB300 = "section H profile=HEB300\n"
# A simply supported beam in the plane x-z
SPAN = (
    "node A x=0 z=0\nnode B x=6 z=0\nbeam B1 A B\n"
    "support A DX=true DZ=true RY=false\nsupport B DX=false DZ=true RY=false\n"
)


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    return QApplication.instance() or QApplication([])


TIMBER = f"{C24}section T shape=rectangle b=0.1 h=0.24\n{SPAN}"
TIMBER_LOAD = (
    "load distributed B1 direction=FZ value_start=1E3 value_end=1E3 case=G\n"
    "load distributed B1 direction=FZ value_start=1E3 value_end=1E3 case=S\n"
    "load node B direction=FX value=-2E4 case=S\n"
    "combination ULS G=1.35 S=1.5\n"
)


@pytest.mark.parametrize(
    ("change", "message"),
    (
        (("profile=HEB300", "profile=HEB301"), "unknown profile"),
        (("profile=HEB300", "profile=HEB300 A=0.02"), "do not fit"),
        (("f_y=235e6", "timber=solid"), "timber also needs f_m_k"),
        (("G=1\n", "G=1\ndesign options durations=G:never\n"), "load duration"),
        (("G=1\n", "G=1\ndesign options durations=X:short\n"), "Unknown load case"),
        (("G=1\n", "G=1\ndesign options service_class=4\n"), "must be 1, 2, or 3"),
        (("G=1\n", "G=1\ndesign options annex=FR\n"), "EN, DE, AT"),
        (("G=1\n", "G=1\ndesign member path=B1 slab_b=2\n"), "slab_h"),
    ),
)
def test_wrong_settings(change: tuple[str, str], message: str) -> None:
    text = (
        f"{STEEL}{HEB300}{SPAN}load node B direction=FX value=1 case=G\n"
        "combination ULS G=1\n"
    )
    with pytest.raises(ValueError, match=message):
        compile_commands(text.replace(*change))


def test_all_settings_survive_the_way_through_json() -> None:
    text = (
        TIMBER
        + TIMBER_LOAD
        + (
            "section P profile=IPE300 A_Vz=0.002\n"
            "design options gamma_M0=1.05 gamma_M=1.2 service_class=2 annex=AT "
            "service=ULS "
            "durations=G:permanent,S:short\n"
            "design member path=B1 L_y=3 L_LT=1 slab_b=2 slab_h=0.1 slab_f_ck=25E6 "
            "studs=20 stud_d=0.019 stud_h=0.1\n"
        )
    )
    model = compile_commands(text)
    commands = model_to_commands(model)
    assert "profile=IPE300 A_Vz=0.002" in commands
    assert compile_commands(commands) == model


def test_all_profiles_are_known() -> None:
    for name in PROFILE_NAMES:
        compile_commands(f"model 2D xy x=right y=up\nsection S profile={name}\n")


def test_dialogs(qapp: QApplication, monkeypatch: pytest.MonkeyPatch) -> None:
    """The dialogs write profiles and timber grades, and choose the load duration."""
    window = MainWindow()
    window.script_editor.setPlainText("node A x=0 z=0")

    def choose(name: str, entry: str) -> None:
        def fill(dialog: QDialog) -> int:
            box = dialog.findChild(QComboBox, name)
            box.setCurrentIndex(box.findData(entry))
            box.activated.emit(box.currentIndex())
            save = next(
                button
                for button in dialog.findChildren(QPushButton)
                if "save" in button.text().lower() or "add" in button.text().lower()
            )
            save.click()
            return 1

        monkeypatch.setattr(QDialog, "exec", fill)

    def refuse(_parent: object, title: str, text: str) -> None:
        pytest.fail(f"{title}: {text}")

    monkeypatch.setattr(QMessageBox, "warning", refuse)
    choose("section_catalogue", "HEB300")
    window.manage_sections()
    choose("material_catalogue", "GL24h")
    window.manage_materials()
    text = window.script_editor.toPlainText()
    assert "section HEB300 profile=HEB300\n" in text + "\n"
    model = compile_commands(text)
    for key, value in MATERIALS["GL24h"].items():
        expected = value if key == "timber" else pytest.approx(value)
        assert model["materials"][0][key] == expected

    def add_another(dialog: QDialog) -> int:
        """A new material after one of timber is not timber."""
        label = dialog.findChild(QLabel, "material_timber")
        assert "f_m_k" in label.text()
        buttons = {button.text(): button for button in dialog.findChildren(QPushButton)}
        buttons["New"].click()
        assert not label.text()
        return 0

    monkeypatch.setattr(QDialog, "exec", add_another)
    window.manage_materials()
    window.script_editor.document().setModified(False)
    window.close()

    asked = []
    dialog = ChecksDialog(
        None,
        {},
        None,
        lambda design: (asked.append(design) or [], ""),
        ["G", "S"],
        True,
    )
    assert dialog.design() == {}
    dialog.annex.setCurrentIndex(dialog.annex.findData("AT"))
    assert asked[-1] == {"annex": "AT"}
    dialog.findChild(QComboBox, "duration_case").setCurrentText("S")
    duration = dialog.findChild(QComboBox, "duration")
    duration.setCurrentText("short")
    duration.activated.emit(duration.currentIndex())
    dialog.findChild(QComboBox, "service_class").setCurrentIndex(1)
    assert asked[-1] == {
        "annex": "AT",
        "service_class": 2,
        "durations": {"S": "short"},
    }
