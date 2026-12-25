# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 22:16 CET: Claude Opus 5.6: Checks the design of steel and timber by hand calculations

"""Design by EN 1993-1-1 and EN 1995-1-1 against tables and hand calculations."""

import math
from dataclasses import replace
from pathlib import Path

import pytest
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QLabel,
    QMessageBox,
    QPushButton,
)

from myfem import ec3, ec5
from myfem.beam_results import read_beam_results
from myfem.buckling_results import read_buckling_results
from myfem.catalogue import MATERIALS, PROFILE_NAMES, profile_values
from myfem.checks import Check
from myfem.gui.checks_dialog import ChecksDialog
from myfem.gui.main_window import MainWindow
from myfem.member_design import _Part, _steel_section, member_checks
from myfem.pynite_export import generate_and_run
from myfem.script import compile_commands, model_to_commands, write_model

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


def _checks(tmp_path: Path, text: str) -> list[Check]:
    script = tmp_path / "m.mfs"
    script.write_text(text, encoding="utf-8")
    write_model(script, tmp_path / "m.json")
    output = tmp_path / "m.out"
    generate_and_run(tmp_path / "m.json", tmp_path / "m.py", output)
    model = compile_commands(text)
    results = read_beam_results(output, model["view_plane"])
    return member_checks(model, results, read_buckling_results(output))


@pytest.mark.parametrize(
    ("curve", "expected"),
    # EN 1993-1-1, values of figure 6.4 at a slenderness of 1
    (("a0", 0.7253), ("a", 0.6656), ("b", 0.5970), ("c", 0.5399), ("d", 0.4671)),
)
def test_buckling_curves(curve: str, expected: float) -> None:
    assert ec3.reduction(1.0, curve) == pytest.approx(expected, abs=1e-4)
    assert ec3.reduction(0.2, curve) == 1


def _profile(name: str) -> ec3.SteelSection:
    model = compile_commands(f"{STEEL}section S profile={name}\n{SPAN}")
    (section,) = model["sections"]
    assert section["I_yy"] == profile_values(name)["I_yy"]
    return _steel_section(_Part("B1", 6.0, {}, section, False))[0]


@pytest.mark.parametrize(
    ("name", "strength", "compression", "bending"),
    # Classes of the usual steel tables, for N alone and My alone
    (
        ("HEB300", 235e6, 1, 1),
        ("IPE300", 235e6, 2, 1),
        ("IPE300", 355e6, 4, 1),
        ("IPE600", 355e6, 4, 1),
        ("HEA300", 235e6, 1, 1),
        ("HEA300", 355e6, 3, 3),
        ("HEA200", 235e6, 1, 1),
        ("HEA200", 355e6, 2, 2),
    ),
)
def test_classes(name: str, strength: float, compression: int, bending: int) -> None:
    section = _profile(name)
    axial = ec3.SteelForces(1e3, 0, 0, 0, 0)
    assert ec3.section_class(section, strength, axial) == compression
    moment = ec3.SteelForces(0, 0, 0, 1e3, 0)
    assert ec3.section_class(section, strength, moment) == bending
    # A low stress makes a section of class 4 usable, but not a slender member.
    assert ec3.section_class(section, strength, axial, stress=True) <= 3


def test_steel_section() -> None:
    section = _profile("HEB300")
    moment = 0.5 * section.plastic[0] * 235e6
    forces = ec3.SteelForces(-0.2 * section.area * 235e6, 0, 0, moment, 0)
    assert ec3.section_utilization(section, 235e6, 1.0, forces)[0] == pytest.approx(0.7)
    # A_v = 4743 mm² in the usual tables; three quarters of V_pl reduce f_y by 1/4.
    assert section.shear_areas[0] == pytest.approx(4.743e-3, rel=2e-3)
    shear = 0.75 * section.shear_areas[0] * 235e6 / math.sqrt(3)
    value, text = ec3.section_utilization(
        section, 235e6, 1.0, replace(forces, shear_web=shear)
    )
    assert value == pytest.approx(0.7 / 0.75)
    assert "reduced by V" in text
    value, text = ec3.section_utilization(
        section, 235e6, 1.0, replace(forces, shear_web=2 * shear)
    )
    assert (value, text) == (pytest.approx(1.5), "V, 6.2.6")


def _column_by_hand(axial: float, moment: float) -> tuple[float, float]:
    """Return (6.61) and (6.62) of an HEB300 with 6 m, written out."""
    v = profile_values("HEB300")
    squash = v["A"] * 235e6
    chi = []
    for inertia, alpha in ((v["I_yy"], 0.34), (v["I_zz"], 0.49)):
        slender = math.sqrt(squash / (math.pi**2 * 210e9 * inertia / 36))
        phi = 0.5 * (1 + alpha * (slender - 0.2) + slender**2)
        chi.append(1 / (phi + math.sqrt(phi**2 - slender**2)))
        if len(chi) == 1:
            k_yy = 1 + (slender - 0.2) * axial / chi[0] / squash
    weak = math.pi**2 * 210e9 * v["I_zz"] / 36
    root = v["I_w"] / v["I_zz"] + 80.77e9 * v["I_T"] / weak
    critical = min(
        weak * math.sqrt(root),
        1.127 * weak * (math.sqrt(root + 0.0681**2) - 0.0681),
    )
    capacity = v["W_pl_y"] * 235e6
    slender = math.sqrt(capacity / critical)
    phi = 0.5 * (1 + 0.21 * (slender - 0.2) + slender**2)
    lateral = 1 / (phi + math.sqrt(phi**2 - slender**2))
    bending = moment / lateral / capacity
    return axial / chi[0] / squash + k_yy * bending, axial / chi[1] / squash + bending


def test_steel_member(tmp_path: Path) -> None:
    load = (
        "load node B direction=FX value=-1E6 case=G\n"
        "load distributed B1 direction=FZ value_start=20E3 value_end=20E3 case=G\n"
        "combination ULS G=1.35\n"
    )
    section, member = _checks(tmp_path, STEEL + HEB300 + SPAN + load)
    assert (section.kind, member.kind) == ("EC3 section", "EC3 stability")
    axial, moment = 1.35e6, 1.35 * 20e3 * 36 / 8
    values = profile_values("HEB300")
    expected = axial / values["A"] / 235e6 + moment / values["W_pl_y"] / 235e6
    assert section.utilization == pytest.approx(expected, rel=1e-3)
    assert section.place == pytest.approx(3)
    assert member.utilization == pytest.approx(
        max(_column_by_hand(axial, moment)), rel=1e-3
    )
    assert "L of the member" in member.note

    # Partial factors, buckling lengths, and M_cr of the script
    options = (
        "design options gamma_M0=1.1 gamma_M1=1.1\n"
        "design member path=B1 L_y=1 L_z=1 L_LT=1 M_cr=1E9\n"
    )
    section, member = _checks(tmp_path, STEEL + HEB300 + SPAN + load + options)
    assert section.utilization == pytest.approx(1.1 * expected, rel=1e-3)
    assert member.utilization == pytest.approx(1.1 * expected, rel=0.01)
    assert "given" in member.note


def test_plane_x_y_turns_the_profile(tmp_path: Path) -> None:
    load = (
        "load distributed B1 direction={} value_start={} value_end={} case=G\n"
        "load node B direction=FX value=-5E5 case=G\ncombination ULS G=1\n"
    )
    first = _checks(tmp_path, STEEL + HEB300 + SPAN + load.format("FZ", "4E4", "4E4"))
    turned = SPAN.replace("z=0", "y=0").replace("DZ", "DY").replace("RY", "RZ")
    second = _checks(
        tmp_path,
        f"model 2D xy x=right y=up\n{STEEL}{HEB300}{turned}"
        + load.format("FY", "-4E4", "-4E4"),
    )
    for one, other in zip(first, second, strict=True):
        assert other.utilization == pytest.approx(one.utilization, rel=1e-4)


def test_buckling_lengths_of_the_analysis(tmp_path: Path) -> None:
    """The column of a sway frame, held out of its plane, is longer than itself."""
    text = (
        f"{STEEL}{HEB300}node A x=0 z=0\nnode B x=0 z=-4\nnode C x=6 z=-4\n"
        "node D x=6 z=0\nbeam B1 A B\nbeam B2 B C\nbeam B3 C D\n"
        "support A DX=true DZ=true RY=false\nsupport D DX=true DZ=true RY=false\n"
        "load node B direction=FZ value=1E6 case=G\n"
        "load node C direction=FZ value=1E6 case=G\ncombination ULS G=1\n"
    )
    plain = {check.beams: check for check in _checks(tmp_path, text)[3:]}
    buckled = {
        check.beams: check
        for check in _checks(tmp_path, text + "analysis buckling=4\n")[3:]
    }
    assert "Lcr,y 4 m" in plain["B1"].limit
    assert "buckling analysis" in buckled["B1"].note
    length = float(buckled["B1"].limit.split()[1])
    assert length > 2 * 4
    assert buckled["B1"].utilization > plain["B1"].utilization


def test_what_is_not_covered(tmp_path: Path) -> None:
    cantilever = SPAN.replace("RY=false\nsupport B DX=false DZ=true", "RY=true\n#")
    load = "load node B direction=FZ value=1E4 case=G\ncombination ULS G=1\n"
    _, member = _checks(tmp_path, STEEL + HEB300 + cantilever + load)
    assert member.utilization is None
    assert "M_cr=" in member.note
    _, member = _checks(
        tmp_path,
        STEEL + HEB300 + cantilever + load + "design member path=B1 M_cr=5E5\n",
    )
    assert member.utilization > 0
    plain = "section H A=0.01 I_yy=1E-4 I_zz=1E-4 I_T=1E-5\n"
    checks = _checks(tmp_path, STEEL + plain + cantilever + load)
    assert all("profile=" in check.note for check in checks)
    assert all(check.utilization is None for check in checks)
    # Concrete has no check.
    concrete = "material C E=33E9 G=13E9 nu=0.2 rho=25000\n"
    assert not _checks(tmp_path, concrete + plain + cantilever + load)


def test_timber_factors() -> None:
    # EN 1995-1-1, (6.25) to (6.29) at a relative slenderness of 1
    assert ec5.buckling_factor(1.0, "solid") == pytest.approx(
        1 / (1.07 + math.sqrt(1.07**2 - 1))
    )
    assert ec5.buckling_factor(0.3, "glulam") == 1
    assert ec5.lateral_factor(1.0) == pytest.approx(0.81)
    assert ec5.lateral_factor(1.4) == pytest.approx(1 / 1.4**2, rel=2e-3)
    assert ec5.modification(1, "medium") == 0.8
    assert ec5.modification(3, "permanent") == 0.5


TIMBER = f"{C24}section T shape=rectangle b=0.1 h=0.24\n{SPAN}"
TIMBER_LOAD = (
    "load distributed B1 direction=FZ value_start=1E3 value_end=1E3 case=G\n"
    "load distributed B1 direction=FZ value_start=1E3 value_end=1E3 case=S\n"
    "load node B direction=FX value=-2E4 case=S\n"
    "combination ULS G=1.35 S=1.5\n"
)


@pytest.mark.parametrize(
    ("options", "factor"),
    (
        ("", 0.6 / 1.3),
        ("design options durations=S:short\n", 0.9 / 1.3),
        ("design options service_class=3 gamma_M=1.2 durations=S:short\n", 0.7 / 1.2),
    ),
)
def test_timber_beam(tmp_path: Path, options: str, factor: float) -> None:
    section, member = _checks(tmp_path, TIMBER + TIMBER_LOAD + options)
    load, axial = 1350 + 1500, 1.5 * 2e4
    bending = load * 36 / 8 / (0.1 * 0.24**2 / 6) / (24e6 * factor)
    pressure = axial / 0.024 / (21e6 * factor)
    assert section.utilization == pytest.approx(pressure**2 + bending, rel=1e-3)
    slender = 6 / (0.1 / math.sqrt(12)) / math.pi * math.sqrt(21 / 7400)
    k = 0.5 * (1 + 0.2 * (slender - 0.3) + slender**2)
    k_c = 1 / (k + math.sqrt(k**2 - slender**2))
    critical = 0.78 * 0.1**2 * 7.4e9 / (0.24 * (6 + 0.48))
    k_crit = 1.56 - 0.75 * math.sqrt(24e6 / critical)
    assert 0.5 < k_crit < 1
    expected = max(
        pressure / k_c + 0.7 * bending, (bending / k_crit) ** 2 + pressure / k_c
    )
    assert member.utilization == pytest.approx(expected, rel=1e-3)


def test_timber_shear_and_glulam(tmp_path: Path) -> None:
    text = TIMBER.replace("x=6", "x=0.5") + (
        "load distributed B1 direction=FZ value_start=1E5 value_end=1E5 case=G\n"
        "combination ULS G=1\n"
    )
    section, _ = _checks(tmp_path, text)
    expected = 1.5 * 25e3 / (0.67 * 0.024) / (4e6 * 0.6 / 1.3)
    assert section.utilization == pytest.approx(expected, rel=1e-3)
    assert "(6.13)" in section.note
    section, _ = _checks(tmp_path, text.replace("timber=solid", "timber=glulam"))
    assert section.utilization == pytest.approx(expected * 1.25 / 1.3, rel=1e-3)


@pytest.mark.parametrize(
    ("change", "message"),
    (
        (("profile=HEB300", "profile=HEB301"), "unknown profile"),
        (("profile=HEB300", "profile=HEB300 A=0.02"), "do not fit"),
        (("f_y=235e6", "timber=solid"), "timber also needs f_m_k"),
        (("G=1\n", "G=1\ndesign options durations=G:never\n"), "load duration"),
        (("G=1\n", "G=1\ndesign options durations=X:short\n"), "Unknown load case"),
        (("G=1\n", "G=1\ndesign options service_class=4\n"), "must be 1, 2, or 3"),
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
            "design options gamma_M0=1.05 gamma_M=1.2 service_class=2 service=ULS "
            "durations=G:permanent,S:short\n"
            "design member path=B1 L_y=3 L_LT=1\n"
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
        None, {}, ["ULS"], lambda design: (asked.append(design) or [], ""), ["G", "S"]
    )
    assert dialog.design() == {}
    dialog.findChild(QComboBox, "duration_case").setCurrentText("S")
    duration = dialog.findChild(QComboBox, "duration")
    duration.setCurrentText("short")
    duration.activated.emit(duration.currentIndex())
    dialog.findChild(QComboBox, "service_class").setCurrentIndex(1)
    assert asked[-1] == {"service_class": 2, "durations": {"S": "short"}}
