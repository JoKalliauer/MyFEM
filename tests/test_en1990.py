# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 21:35 CET: Claude Opus 5.6: Checks the combinations of EN 1990 and their dialog

"""Load combinations by EN 1990, table A1.1 and equations 6.10 and 6.14b to 6.16b."""

import json
import random
from pathlib import Path

import pytest
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QMessageBox,
)

from myfem.beam_results import read_beam_results
from myfem.en1990 import (
    KINDS,
    Action,
    Gammas,
    action,
    combination_lines,
    count_combinations,
    cover_case,
    envelope_lines,
    guess_kind,
    make_combinations,
    make_envelopes,
    write_lines,
    written_actions,
)
from myfem.gui.combinations_dialog import CombinationsDialog
from myfem.gui.main_window import MainWindow, _crack_choices
from myfem.pynite_export import generate_and_run
from myfem.script import compile_commands

_BEAM = """model 2D xz x=right z=down
material C30/37 E=33E9 G=13.75E9 nu=0.2 rho=25000
section R shape=rectangle b=0.3 h=0.5
node A x=0 z=0
node B x=6 z=0
node C x=12 z=0
beam B1 A B
beam B2 B C
support A DX=true DZ=true RY=false
support B DX=false DZ=true RY=false
support C DX=false DZ=true RY=false
"""
_LOADS = """load distributed B1 direction=FZ value_start=20000 value_end=20000 case=G
load distributed B2 direction=FZ value_start=20000 value_end=20000 case=G
load distributed B1 direction=FZ value_start=10000 value_end=10000 case=Q1
load distributed B2 direction=FZ value_start=10000 value_end=10000 case=Q2
load distributed B2 direction=FZ value_start=5000 value_end=5000 case=S
load point B1 direction=FZ position=2 value=7000 case=W1
load point B1 direction=FZ position=4 value=-9000 case=W2
"""


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    return QApplication.instance() or QApplication([])


def _values(actions: list[Action], situation: str) -> list[dict[str, float]]:
    return list(make_combinations(actions, [situation], Gammas()).values())


def test_factors_of_a_leading_and_an_accompanying_action() -> None:
    actions = [action("G", "G"), action("Q", "B"), action("S", "S")]
    ultimate = _values(actions, "ULS")
    for cases in (
        {"G": 1.35},
        {"G": 1.35, "Q": 1.5},
        {"G": 1.35, "S": 1.5},
        {"G": 1.35, "Q": 1.5, "S": 0.75},
        {"G": 1.35, "Q": 1.05, "S": 1.5},
    ):
        assert cases in ultimate
        assert {**cases, "G": 1.0} in ultimate
    assert len(ultimate) == 10
    assert {"G": 1, "Q": 1, "S": 0.5} in _values(actions, "CH")
    assert {"G": 1, "Q": 0.7, "S": 1} in _values(actions, "CH")
    # Frequent: psi1 of the leading action, psi2 of the others.
    assert _values(actions, "FR") == [
        {"G": 1},
        {"G": 1, "S": 0.2},
        {"G": 1, "Q": 0.5},
        {"G": 1, "Q": 0.3, "S": 0.2},
    ]
    assert _values(actions, "QP") == [{"G": 1}, {"G": 1, "Q": 0.3}]


def test_table_a1_1() -> None:
    values = {kind: psi for kind, (_, psi) in KINDS.items() if psi}
    assert values["A"] == values["B"] == values["GV"] == (0.7, 0.5, 0.3)
    assert values["C"] == values["D"] == values["F"] == (0.7, 0.7, 0.6)
    assert values["E"] == (1.0, 0.9, 0.8)
    assert values["H"] == (0, 0, 0)
    assert (values["S"], values["SH"]) == ((0.5, 0.2, 0), (0.7, 0.5, 0.2))
    assert (values["W"], values["T"]) == ((0.6, 0.2, 0), (0.6, 0.5, 0))


def test_load_cases_of_one_category() -> None:
    # Both spans with the same imposed load are one action: no psi0 between them.
    spans = _values([action("Q1", "A"), action("Q2", "A")], "ULS")
    assert spans == [{"Q1": 1.5}, {"Q2": 1.5}, {"Q1": 1.5, "Q2": 1.5}]
    # Wind blows only in one direction.
    winds = _values([action("W1", "W"), action("W2", "W")], "ULS")
    assert winds == [{"W1": 1.5}, {"W2": 1.5}]
    # Other loads are independent actions with safe factors.
    assert _values([action("X", "O"), action("Y", "O")], "CH")[-1] == {"X": 1, "Y": 1}


def test_roof_load_does_not_act_with_snow_or_wind() -> None:
    names = ["G", "H", "S", "W"]
    roof = Action("H", "H", (0.7, 0.5, 0.3))
    actions = [action("G", "G"), roof, action("S", "S"), action("W", "W")]
    for cases in _values(actions, "ULS"):
        assert not ("H" in cases and {"S", "W"} & set(cases)), names
    for terms in make_envelopes(actions, ["ULS"], Gammas()).values():
        assert not ("H" in terms and {"S", "W"} & set(terms))


def test_prestress_and_unused_load_cases() -> None:
    actions = [action("P", "P"), action("Q", "A"), action("A", "-")]
    assert _values(actions, "ULS") == [{"P": 1}, {"P": 1, "Q": 1.5}]
    with pytest.raises(ValueError, match="No load case"):
        make_combinations([action("A", "-")], ["ULS"], Gammas())
    with pytest.raises(ValueError, match="same factors"):
        make_combinations([Action("Q", "A"), action("R", "A")], ["ULS"], Gammas())
    with pytest.raises(ValueError, match="favourable"):
        make_combinations(actions, ["ULS"], Gammas(favourable=2))
    many = [action(f"Q{number}", "A") for number in range(30)]
    with pytest.raises(ValueError, match="more than 1000"):
        make_combinations(many, ["ULS"], Gammas())
    assert len(make_envelopes(many, ["ULS"], Gammas())) == 1


def _limits(influence: dict[str, float], found: list[dict[str, float]]) -> tuple:
    sums = [sum(influence[c] * f for c, f in cases.items()) for cases in found]
    return min(sums), max(sums)


def _term_limits(influence: dict[str, float], terms: dict) -> tuple[float, float]:
    low = high = 0.0
    for names, factors in terms.items():
        values = [influence[n] * f for n in names.split("|") for f in factors]
        low, high = low + min(values), high + max(values)
    return low, high


def test_envelopes_have_the_extremes_of_the_combinations() -> None:
    kinds = {"G": "G", "P": "P", "Q1": "A", "Q2": "A", "C": "C", "S1": "S", "S2": "S"}
    kinds |= {"W1": "W", "W2": "W", "H": "H", "X": "O"}
    actions = [action(case, kind) for case, kind in kinds.items()]
    numbers = random.Random(1)
    for situation in ("ULS", "CH", "FR", "QP"):
        found = make_combinations(actions, [situation], Gammas())
        envelopes = make_envelopes(actions, [situation], Gammas())
        for _ in range(50):
            influence = {case: numbers.uniform(-1, 1) for case in kinds}
            limits = [_term_limits(influence, t) for t in envelopes.values()]
            both = min(low for low, _ in limits), max(high for _, high in limits)
            assert _limits(influence, list(found.values())) == pytest.approx(both)


def test_both_outputs_give_the_same_moments(tmp_path: Path) -> None:
    kinds = {"G": "G", "Q1": "A", "Q2": "A", "S": "S", "W1": "W", "W2": "W"}
    actions = [action(case, kind) for case, kind in kinds.items()]
    found = {}
    for name, lines in (
        ("c", combination_lines(make_combinations(actions, ["ULS"], Gammas()))),
        ("e", envelope_lines(make_envelopes(actions, ["ULS"], Gammas()))),
    ):
        text = write_lines(_BEAM + _LOADS, lines, actions, True)
        source, output = tmp_path / f"{name}.json", tmp_path / f"{name}.out"
        source.write_text(json.dumps(compile_commands(text)), encoding="utf-8")
        generate_and_run(source, tmp_path / f"{name}.py", output)
        results = read_beam_results(output).values()
        largest = [value for r in results for _, value in r.diagrams["B2"]["My"]]
        smallest = [
            value for r in results for _, value in (r.lower or r.diagrams)["B2"]["My"]
        ]
        found[name] = min(smallest), max(largest)
    assert found["c"] == pytest.approx(found["e"], abs=0.02)
    # Support moment by hand: -(q1 + q2) L²/16 and a 7 kN load at L/3 of the first span.
    wind = 7 * 2 * (36 - 4) / (4 * 36) * 1.5 * 0.6
    hand = -(2 * 1.35 * 20 + 2 * 1.5 * 10 + 0.75 * 5) * 36 / 16 - wind
    assert found["c"][0] == pytest.approx(hand, abs=0.02)


def test_script_keeps_the_choice() -> None:
    text = f"{_BEAM}{_LOADS}combination ULS G=1 Q1=1\nenvelope E G=1..2 # x"
    assert count_combinations(text) == 2
    actions = [
        action("G", "G"), Action("Q1", "A", (0.6, 0.5, 0.3)), action("my wind", "W")
    ]  # fmt: skip
    lines = combination_lines(make_combinations(actions, ["ULS"], Gammas()))
    written = write_lines(text, lines, actions, True)
    assert written.startswith(_BEAM + _LOADS.rstrip())
    assert count_combinations(written) == len(lines)
    assert list(written_actions(written).values()) == actions
    model = compile_commands(written.replace("case=W1", "case='my wind'"))
    assert {"G": 1.35, "Q1": 0.9, "my wind": 1.5} in [
        item["cases"] for item in model["load_combinations"]
    ]
    # Again: neither the comment nor the commands are doubled.
    assert write_lines(written, lines, actions, True) == written
    assert count_combinations(write_lines(text, lines, actions, False)) == 2 + len(
        lines
    )
    assert written_actions("# EN 1990: G Q=A:x:1 'broken") == {}


def test_guessed_categories() -> None:
    loads = [
        {"type": "self_weight", "case": "one"},
        {"type": "beam_temperature", "case": "two"},
        {"type": "beam_prestress", "case": "three"},
    ]
    names = ("one", "two", "three", "G1", "Eigengewicht", "Schnee", "W_2", "Q", "sofa")
    kinds = [guess_kind(name, loads) for name in names]
    assert kinds == ["G", "T", "P", "G", "G", "S", "W", "A", "A"]


def test_new_load_case_gets_a_plain_combination() -> None:
    text = "load node A direction=FZ value=1 case={}"
    assert cover_case(text.format("default"), "default") == (
        text.format("default"), True,
    )  # fmt: skip
    first, covered = cover_case(text.format("G"), "G")
    assert covered
    assert first.endswith("\ncombination SLS G=1")
    second, covered = cover_case(f"{first}\n{text.format('Q')}", "Q")
    assert covered
    assert "combination SLS G=1 Q=1" in second.split("\n")
    # Combinations with other factors are up to the user.
    own = "combination ULS G=1.35"
    assert cover_case(own, "Q") == (own, False)
    assert cover_case("envelope E W1|W2=0..1", "W2")[1]


def _window(tmp_path: Path, text: str) -> MainWindow:
    window = MainWindow(config_path=tmp_path / "config.toml")
    window.script_editor.setPlainText(text)
    return window


def _close(window: MainWindow) -> None:
    window.script_editor.document().setModified(False)
    window.close()


def test_dialog_writes_combinations(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The script has no combination yet, so the model is not valid.
    window = _window(tmp_path, _BEAM + _LOADS)
    seen = []

    def use(dialog: CombinationsDialog) -> QDialog.DialogCode:
        seen.append([item.kind for item in dialog.actions])
        kind = dialog.table.cellWidget(1, 1)
        kind.setCurrentIndex(kind.findData("C"))
        assert dialog.actions[1].psi == (0.7, 0.7, 0.6)
        kind = dialog.table.cellWidget(2, 1)
        kind.setCurrentIndex(kind.findData("C"))
        # A changed factor counts for the whole category.
        dialog.table.cellWidget(2, 2).setValue(0.8)
        assert dialog.actions[1].psi[0] == 0.8
        for name in ("ULS", "CH"):
            dialog.findChild(QCheckBox, f"situation_{name}").setChecked(False)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", use)
    window.combinations_action.trigger()
    assert seen == [["G", "A", "A", "S", "W", "W"]]
    model = compile_commands(window.script_editor.toPlainText())
    assert [item["cases"] for item in model["load_combinations"]] == [
        {"G": 1}, {"G": 1, "Q1": 0.6}, {"G": 1, "Q2": 0.6},
        {"G": 1, "Q1": 0.6, "Q2": 0.6},
    ]  # fmt: skip
    choices = _crack_choices(model)
    assert choices[0] == ("Quasi-permanent, all QP", ("QP1", "QP2", "QP3", "QP4"))

    # The next time, the choice is still there; envelopes replace the combinations.
    def again(dialog: CombinationsDialog) -> QDialog.DialogCode:
        seen.append([item.kind for item in dialog.actions])
        assert dialog.actions[1].psi[0] == 0.8
        dialog.findChild(QComboBox, "combination_output").setCurrentIndex(1)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", again)
    window.combinations_action.trigger()
    assert seen[-1] == ["G", "C", "C", "S", "W", "W"]
    model = compile_commands(window.script_editor.toPlainText())
    assert model["load_combinations"] == []
    assert [item["id"] for item in model["envelopes"]][:3] == [
        "ULS_C",
        "ULS_S",
        "ULS_W",
    ]
    window.script_editor.undo()
    assert "combination QP1" in window.script_editor.toPlainText()
    _close(window)


def test_dialog_of_a_nonlinear_model_offers_no_envelopes(qapp: QApplication) -> None:
    dialog = CombinationsDialog(None, "", ["G"], [], [], 0, False)
    assert not dialog.output.isEnabled()
    assert dialog.output.currentIndex() == 0
    # Trains need envelopes.
    dialog = CombinationsDialog(None, "", ["G"], [], ["T1"], 0, True)
    assert dialog.output.currentIndex() == 1
    assert "T1=0..1.5" in dialog.script()


def test_load_dialogs_know_load_cases(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = _window(tmp_path, _BEAM.rstrip())
    case = ["G"]

    def choose(dialog: QDialog) -> QDialog.DialogCode:
        box = dialog.findChild(QComboBox, "load_case")
        if case[0]:
            box.setCurrentText(case[0])
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", choose)
    told: list[str] = []
    monkeypatch.setattr(QMessageBox, "information", lambda *a: told.append(a[-1]))
    window.add_load()
    case[0] = "Q"
    window.add_load()
    text = window.script_editor.toPlainText()
    assert text.count("case=G") == text.count("case=Q") == 1
    assert "combination SLS G=1 Q=1" in text
    # Editing a load keeps its load case.
    case[0] = ""
    window.edit_load(1)
    assert (
        compile_commands(window.script_editor.toPlainText())["loads"][1]["case"] == "Q"
    )
    for load in (
        "load node A direction=MY value=1 case=S",
        "load point B1 direction=FZ position=1 value=1 case=S",
    ):
        window.script_editor.setPlainText(f"{_BEAM}{load}\ncombination C S=1.5")
        window.edit_load(0)
        assert "case=S" in window.script_editor.toPlainText()
    assert not told
    case[0] = "W"
    window.edit_load(0)
    assert "load case W" in told[0]
    _close(window)
