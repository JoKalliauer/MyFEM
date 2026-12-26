# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 18:17 CET: Claude Opus 5.6: Checks the solver setting, extensions, and design places
# 2026-12-25 20:24 CET: Claude Opus 5.6: Calculates crack widths with INCA2 and offers its download
# 2026-12-25 20:41 CET: Claude Opus 5.6: Chooses the solver only in the settings, no longer in the menu Analysis
# 2026-12-26 10:09 CET: Claude Opus 5.6: Moves the design by EN 1992 to EN 1995 to extensions, with National Annexes

"""Extensions that use other programs, tested with small scripts instead of them."""

import json
from pathlib import Path

import pytest
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QLineEdit,
    QMessageBox,
    QPushButton,
)

from myfem.beam_results import read_beam_results
from myfem.checks import Check, read_checks, write_checks
from myfem.condim_export import Forces, concrete_grade, place_members
from myfem.config import UserConfig, load_user_config, save_user_config
from myfem.extensions import find_extensions
from myfem.gui.checks_dialog import ChecksDialog
from myfem.gui.extension_run import ExtensionError, run_extension
from myfem.gui.extensions_dialog import ExtensionsDialog
from myfem.gui.main_window import MainWindow, _crack_choices
from myfem.gui.reinforcement_dialog import CrackBox, ReinforcementDialog
from myfem.pynite_export import generate_and_run
from myfem.reinforcement import (
    CrackInput,
    Design,
    Required,
    design_places,
    governing,
    read_design,
    write_design,
)
from myfem.script import compile_commands

_BEAM = """model 2D xz x=right z=down
material C30/37 E=33E9 G=13.75E9 nu=0.2 rho=25000
section R shape=rectangle b=0.3 h=0.5
node A x=0 z=0
node B x=6 z=0
beam B1 A B
support A DX=true DZ=true RY=false
support B DX=false DZ=true RY=false
"""
_UNIFORM = (
    "load distributed B1 direction=FZ value_start=30000 value_end=30000 case=default\n"
)
# Writes what an extension would, and the arguments that it got.
_DESIGN = """import json, sys
from myfem.reinforcement import Design, Required, write_design
from pathlib import Path
Path(__file__).with_name("got.json").write_text(json.dumps(sys.argv[1:]))
design = json.loads(Path(sys.argv[sys.argv.index("--design") + 1]).read_text())
assert Path(sys.argv[sys.argv.index("--results") + 1]).is_file()
cracks = Path(sys.argv[sys.argv.index("--cracks") + 1])
Path(__file__).with_name("cracks.json").write_text(cracks.read_text())
write_design(
    Path(sys.argv[sys.argv.index("--output") + 1]),
    Design("Fake", (Required("B1", 0.5, design["load_factor"], 0.0),), (), ("Note",)),
)
"""
_FAILS = """import argparse, json, sys
from pathlib import Path
Path(__file__).with_name("got.json").write_text(json.dumps(sys.argv[1:]))
argparse.ArgumentParser().error("no license")
"""
# Fails for service class 3, like an extension that finds a wrong input.
_CHECKS = """import json, sys
from myfem.checks import Check, write_checks
from pathlib import Path
Path(__file__).with_name("got.json").write_text(json.dumps(sys.argv[1:]))
design = json.loads(Path(sys.argv[1]).read_text()).get("design", {})
assert Path(sys.argv[sys.argv.index("--results") + 1]).is_file()
if design.get("service_class") == 3:
    sys.exit("too wet")
annex = design.get("annex", "EN")
write_checks(
    Path(sys.argv[sys.argv.index("--output") + 1]),
    [Check("EC9 section", "B1", "SLS", 3.0, "M", "f", 0.5, annex)],
    [f"Annex {annex}."],
)
"""


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    return QApplication.instance() or QApplication([])


def _extension(folder: Path, name: str, kind: str, script: str, more: str = "") -> None:
    path = folder / name
    path.mkdir(parents=True)
    (path / "run.py").write_text(script, encoding="utf-8")
    (path / "extension.toml").write_text(
        f'id = "{name}"\nname = "{name.upper()}"\nkind = "{kind}"\nscript = "run.py"\n'
        f"program = 'C:\\usual.exe'\n{more}",
        encoding="utf-8",
    )


def test_find_extensions_skips_unusable_folders(tmp_path: Path) -> None:
    _extension(tmp_path, "b", "solver", "")
    _extension(tmp_path, "a", "reinforcement", "", 'platform = "here"\n')
    _extension(tmp_path, "c", "reinforcement", "", 'platform = "elsewhere"\n')
    _extension(tmp_path, "d", "unknown", "")
    (tmp_path / "e").mkdir()
    (tmp_path / "e" / "extension.toml").write_text("id = ", encoding="utf-8")
    assert [item.id for item in find_extensions(tmp_path, "here")] == ["a", "b"]
    assert find_extensions(tmp_path, "here")[0].program == "C:\\usual.exe"
    assert find_extensions(tmp_path / "missing") == []


def test_config_keeps_solver_and_programs(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    config = UserConfig(
        solver="iq100",
        extensions_folder="D:\\Ä",
        programs={"iq100": "C:\\Program Files (x86)\\IQ100\\iq100_32_v_6.exe"},
    )
    assert save_user_config(path, config)
    assert load_user_config(path) == config
    path.write_text(
        '[analysis]\nsolver = "other"\n[extensions]\nprograms = 3\n', encoding="utf-8"
    )
    assert load_user_config(path) == UserConfig()


def _places(tmp_path: Path, commands: str) -> list:
    model = compile_commands(commands)
    source, output = tmp_path / "m.json", tmp_path / "m.out"
    source.write_text(json.dumps(model), encoding="utf-8")
    generate_and_run(source, tmp_path / "m.py", output)
    return design_places(model, read_beam_results(output), "B1")


def test_simple_beam_is_designed_at_three_places(tmp_path: Path) -> None:
    places = _places(tmp_path, _BEAM + _UNIFORM)
    assert [place.place for place in places] == [0.0, 0.5, 1.0]
    ((name, state),) = places[1].states
    assert name == "SLS"
    assert state.My == pytest.approx(30 * 6**2 / 8, abs=0.01)


def test_place_of_a_point_load_has_both_shear_forces(tmp_path: Path) -> None:
    load = "load point B1 direction=FZ position=2 value=30000 case=default\n"
    places = _places(tmp_path, _BEAM + load)
    assert [place.place for place in places] == pytest.approx([0, 1 / 3, 1])
    shear = {round(state.Vz, 1) for _, state in places[1].states}
    assert shear == {20.0, -10.0}


def test_members_for_condim_keep_every_state() -> None:
    states = [Forces(-5, 0, 7, 0, 40, 0), Forces(0, 0, -3, 0, -20, 0)]
    section = compile_commands(_BEAM)["sections"][0]
    (member,) = place_members("M", section, concrete_grade("C30/37"), states)
    assert [(p.name, p.moment, p.axial, p.shear) for p in member.positions] == [
        ("0", 40, -5, 7),
        ("1", -20, 0, -3),
    ]
    # Bending about z: the lower side is local -y.
    (member,) = place_members("M", section, None, [Forces(0, 6, 0, 0, 0, 9)])
    assert (member.positions[0].moment, member.positions[0].shear) == (9, -6)
    circle = {"id": "O", "shape": {"type": "circle", "d": 0.4}}
    (member,) = place_members("M", circle, None, [Forces(0, 3, 4, 9, 6, 8)])
    position = member.positions[0]
    assert (position.moment, position.shear, position.torsion) == (10, 5, 0)


def test_governing_areas_and_file(tmp_path: Path) -> None:
    single = [
        ("U1", Required("", 0, 4.0, 0.0, stirrups=1.0)),
        ("U2", Required("", 0, 1.0, 2.0, stirrups=3.0)),
    ]
    found = governing("B1", 0.5, single)
    assert found == Required("B1", 0.5, 4.0, 2.0, None, 3.0, "U1")
    # One impossible combination makes the place impossible.
    failed = governing("B1", 1.0, [*single, ("U3", Required("", 0, note="too small"))])
    assert failed == Required("B1", 1.0, note="too small")
    design = Design("ConDim", (found, failed), ("B2: steel",), ("Note",))
    write_design(tmp_path / "design.json", design)
    assert read_design(tmp_path / "design.json") == design
    (tmp_path / "design.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="invalid"):
        read_design(tmp_path / "design.json")


def _window(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, **config) -> MainWindow:
    path = tmp_path / "config.toml"
    folder = str(tmp_path / "extensions")
    save_user_config(path, UserConfig(extensions_folder=folder, **config))
    monkeypatch.setattr(QMessageBox, "warning", lambda *_: None)
    window = MainWindow(config_path=path)
    window.current_script = tmp_path / "beam.mfs"
    window.script_editor.setPlainText(_BEAM + _UNIFORM)
    return window


def _close(window: MainWindow) -> None:
    window.script_editor.document().setModified(False)
    window.close()


def test_preferred_solver_is_used_unless_the_script_names_one(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = _window(tmp_path, monkeypatch, solver="analytic")
    output = tmp_path / "beam.out"
    assert window.calculate()
    assert (
        "M(x)" in output.read_text(encoding="utf-8")
        or "analytic" in output.read_text(encoding="utf-8").casefold()
    )
    window.script_editor.appendPlainText("analysis solver=pynite")
    assert window.calculate()
    assert "analytic" not in output.read_text(encoding="utf-8").casefold()
    _close(window)


def test_iq100_is_offered_and_needs_its_extension(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = _window(tmp_path, monkeypatch, solver="iq100")
    names: list[str] = []

    def look(dialog: QDialog) -> QDialog.DialogCode:
        solver = dialog.findChild(QComboBox, "solver")
        names[:] = [solver.itemText(index) for index in range(solver.count())]
        assert solver.currentData() == "iq100"
        return QDialog.DialogCode.Rejected

    monkeypatch.setattr(QDialog, "exec", look)
    window.show_preferences()
    assert names == ["PyNiteFEA", "Analytical MyFEM", "IQ100 (Addon-required)"]
    problems: list[str] = []
    monkeypatch.setattr(QMessageBox, "critical", lambda *a: problems.append(a[-1]))
    assert not window.calculate()
    assert "Settings > Extensions" in problems[0]

    # The fake solver copies the results of PyNite.
    script = (
        "import sys, subprocess\nfrom pathlib import Path\n"
        "assert sys.argv[-1] == 'C:\\\\usual.exe'\n"
        "subprocess.run([sys.executable, Path(sys.argv[1]).with_suffix('.py')])\n"
    )
    _extension(tmp_path / "extensions", "iq100", "solver", script)
    window.show_preferences()
    assert names[-1] == "IQ100 (IQ100 required)"
    assert window.calculate(), problems
    assert (tmp_path / "beam.out").is_file()
    _close(window)


def test_reinforcement_from_the_extensions_menu(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = tmp_path / "extensions"
    _extension(folder, "inca2", "reinforcement", _DESIGN, "cracks = true\n")
    _extension(folder, "condim", "reinforcement", _FAILS)
    window = _window(tmp_path, monkeypatch, programs={"inca2": "D:/INCA2.exe"})
    titles = [action.text().replace("&", "") for action in window.menuBar().actions()]
    assert titles[-3:] == ["Settings", "Extensions", "Help"]
    entries = [action.text() for action in window.programs_menu.actions()]
    assert entries == ["CONDIM", "INCA2", "", "&Manage extensions..."]

    monkeypatch.setattr(QDialog, "exec", lambda _: QDialog.DialogCode.Accepted)
    problems: list[str] = []
    monkeypatch.setattr(QMessageBox, "critical", lambda *a: problems.append(a[-1]))
    condim, inca2 = find_extensions(folder)
    assert window.determine_reinforcement(inca2), problems
    got = json.loads((folder / "inca2" / "got.json").read_text())
    assert got[got.index("--program") + 1] == "D:/INCA2.exe"
    dialog = window.findChild(ReinforcementDialog)
    # The model has no partial factors, so the proposed load factor is 1.4.
    assert [dialog.table.item(0, c).text() for c in range(4)] == [
        "B1",
        "3.000",
        "1.40",
        "0.00",
    ]
    assert not dialog.plot.grab().isNull()
    assert dialog.table.columnCount() == 8
    # Crack widths are proposed for SLS, which has no factor above 1.
    cracks = json.loads(Path(folder / "inca2" / "cracks.json").read_text())
    assert cracks == {
        "combinations": ["SLS"],
        "diameter": 16.0,
        "spacing": 0.0,
        "area": 0.0,
    }
    assert not window.determine_reinforcement(condim)
    assert "--cracks" not in json.loads((folder / "condim" / "got.json").read_text())
    assert problems == ["CONDIM: no license"]
    _close(window)


def test_crack_input_and_results(qapp: QApplication) -> None:
    combinations = [
        {"id": "U", "cases": {"G": 1.35}},
        {"id": "S1", "cases": {"G": 1, "Q": 0.3}},
        {"id": "S2", "cases": {"G": 1}},
    ]
    choices = _crack_choices({"load_combinations": combinations})
    assert choices == [
        ("All without a factor above 1", ("S1", "S2")),
        ("S1", ("S1",)),
        ("S2", ("S2",)),
        ("U (with a factor above 1)", ("U",)),
    ]
    box = CrackBox(choices)
    assert box.crack_input() is None
    assert not box.diameter.isEnabled()
    box.combination.setCurrentIndex(1)
    box.diameter.setValue(12)
    assert box.crack_input() == CrackInput(("S1", "S2"), 12.0)
    box.bars.setCurrentIndex(1)
    assert box.crack_input() == CrackInput(("S1", "S2"), 12.0, spacing=150.0)
    box.bars.setCurrentIndex(2)
    assert box.crack_input() == CrackInput(("S1", "S2"), 12.0, area=10.0)

    found = Required("B1", 0.5, 9.6, 0.0, None, None, "U", "", 0.338, 327.0, "5 Ø16")
    dialog = ReinforcementDialog(None, Design("INCA2", (found,)), {"B1": 6.0})
    texts = [dialog.table.item(0, column).text() for column in (8, 9, 10)]
    assert texts == ["327", "0.338", "5 Ø16"]
    assert not dialog.plot.grab().isNull()


def test_free_program_has_a_get_button(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder, site = tmp_path / "extensions", "https://example.org/inca2"
    _extension(folder, "inca2", "reinforcement", "", f'website = "{site}"\n')
    _extension(folder, "condim", "reinforcement", "", 'website = "file:///C:/x"\n')
    assert [item.website for item in find_extensions(folder)] == ["", site]
    opened: list[str] = []
    monkeypatch.setattr(
        QDesktopServices, "openUrl", lambda url: opened.append(url.toString()) or True
    )
    dialog = ExtensionsDialog(None, tmp_path, str(folder))
    assert dialog.findChild(QPushButton, "get_condim") is None
    dialog.findChild(QPushButton, "get_inca2").click()
    window = _window(tmp_path, monkeypatch)
    menus = {a.text(): a.menu() for a in window.programs_menu.actions() if a.menu()}
    assert len(menus["CONDIM"].actions()) == 1
    menus["INCA2"].actions()[1].trigger()
    assert opened == [site, site]
    _close(window)


def test_missing_script_and_program_fields(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = tmp_path / "extensions"
    _extension(folder, "iq100", "solver", "import nothing_like_this")
    window = _window(tmp_path, monkeypatch)
    with pytest.raises(ExtensionError, match="IQ100"):
        run_extension(window, find_extensions(folder)[0], [], "")
    assert not window.programs_menu.actions()[0].isEnabled()

    def fill(dialog: QDialog) -> QDialog.DialogCode:
        field = dialog.findChild(QLineEdit, "program_iq100")
        assert field.text() == "C:\\usual.exe"
        field.setText("D:\\iq100.exe")
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", fill)
    window.show_extensions()
    saved = load_user_config(tmp_path / "config.toml")
    assert saved.programs == {"iq100": "D:\\iq100.exe"}
    assert saved.extensions_folder == str(folder)
    _close(window)


def _without_program(
    folder: Path, name: str, kind: str, script: str, more: str
) -> None:
    _extension(folder, name, kind, script, more)
    path = folder / name / "extension.toml"
    text = path.read_text(encoding="utf-8").replace("program = 'C:\\usual.exe'\n", "")
    path.write_text(text, encoding="utf-8")


def test_checks_file(tmp_path: Path) -> None:
    path = tmp_path / "checks.json"
    checks = [Check("EC9", "B1", "U", 1.5, "N", "R", 0.8, "§"), Check("EC9", "B2")]
    write_checks(path, checks, ["Note"])
    assert read_checks(path) == (checks, ["Note"])
    for text in ("{}", "[]", '{"checks": [{"x": 1}], "notes": []}', "no"):
        path.write_text(text, encoding="utf-8")
        with pytest.raises(ValueError, match="invalid"):
            read_checks(path)


def test_design_checks_of_an_extension(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = tmp_path / "extensions"
    options = 'material = "timber"\nannex = true\n'
    _without_program(folder, "ec9", "checks", _CHECKS, options)
    window = _window(tmp_path, monkeypatch)
    (extension,) = find_extensions(folder)
    assert (extension.program, extension.material) == ("", "timber")
    menus = {a.text(): a.menu() for a in window.programs_menu.actions() if a.menu()}
    assert [a.text() for a in menus["EC9"].actions()] == ["Design &checks..."]
    problems: list[str] = []
    monkeypatch.setattr(QMessageBox, "critical", lambda *a: problems.append(a[-1]))
    seen = []

    def use(dialog: ChecksDialog) -> int:
        seen.append((dialog.table.rowCount(), dialog.note.text()))
        dialog.annex.setCurrentIndex(dialog.annex.findData("DE"))
        seen.append((dialog.table.rowCount(), dialog.note.text()))
        return 0

    monkeypatch.setattr(QDialog, "exec", use)
    menus["EC9"].actions()[0].trigger()
    assert not problems
    assert [rows for rows, _ in seen] == [1, 1]
    assert "Annex EN." in seen[0][1] and "Annex DE." in seen[1][1]
    assert window.script_editor.toPlainText().endswith("design options annex=DE")
    got = json.loads((folder / "ec9" / "got.json").read_text())
    assert "--program" not in got
    # An error of the extension is shown, and there is no dialog.
    seen.clear()
    window.script_editor.appendPlainText("")
    text = window.script_editor.toPlainText().strip() + " service_class=3"
    window.script_editor.setPlainText(text)
    assert not window.show_design_checks(extension)
    assert "too wet" in problems[0] and not seen
    _close(window)


def test_reinforcement_with_an_annex_and_without_a_program(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = tmp_path / "extensions"
    script = _DESIGN.replace(
        'cracks = Path(sys.argv[sys.argv.index("--cracks") + 1])\n'
        'Path(__file__).with_name("cracks.json").write_text(cracks.read_text())\n',
        'Path(__file__).with_name("design.json").write_text(json.dumps(design))\n'
        'Path(__file__).with_name("model.json").write_text(Path(sys.argv[1]).read_text())\n',
    )
    assert "cracks" not in script
    _without_program(folder, "ec8", "reinforcement", script, "annex = true\n")
    window = _window(tmp_path, monkeypatch)

    def choose(dialog: QDialog) -> QDialog.DialogCode:
        if (annex := dialog.findChild(QComboBox, "annex")) is not None:
            assert annex.currentData() == "EN"
            annex.setCurrentIndex(annex.findData("DE"))
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", choose)
    problems: list[str] = []
    monkeypatch.setattr(QMessageBox, "critical", lambda *a: problems.append(a[-1]))
    (extension,) = find_extensions(folder)
    assert window.determine_reinforcement(extension), problems
    place = folder / "ec8"
    assert "--program" not in json.loads((place / "got.json").read_text())
    assert json.loads((place / "design.json").read_text())["alpha_cc"] == 0.85
    assert json.loads((place / "model.json").read_text())["design"] == {"annex": "DE"}
    assert window.script_editor.toPlainText().endswith("design options annex=DE")
    dialog = ExtensionsDialog(None, tmp_path, str(folder))
    assert dialog.findChild(QLineEdit, "program_ec8") is None
    _close(window)
