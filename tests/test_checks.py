# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 21:35 CET: Claude Opus 5.6: Tests stresses, deflections, and the command design
# 2026-12-25 22:23 CET: Claude Opus 5.6: Designs steel by EN 1993-1-1 and timber by EN 1995-1-1
# 2026-12-26 10:09 CET: Claude Opus 5.6: Moves the design by EN 1992 to EN 1995 to extensions, with National Annexes

"""Normal stresses and deflections against closed-form solutions."""

from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication, QDialog

from myfem.beam_results import CombinationResult, read_beam_results
from myfem.checks import (
    deflection_checks,
    edge_stresses,
    is_unfactored,
    service_combinations,
    stress_checks,
)
from myfem.condim_export import Forces
from myfem.design_options import design_members, with_design_options
from myfem.gui.main_window import MainWindow
from myfem.pynite_export import generate_and_run
from myfem.script import (
    compile_commands,
    delete_beam_from_script,
    model_to_commands,
    split_beams_at_node,
    write_model,
)
from myfem.section_shapes import shape_properties

E, I_YY, W_EL = 210e9, 8.356e-5, 5.571e-4
STEEL = f"material S235 E={E} G=80.77e9 nu=0.3 rho=78500 f_y=235e6\n"
IPE300 = (
    f"section IPE300 A=0.005381 I_yy={I_YY} I_zz=6.038e-6 I_T=2.012e-7 "
    f"W_el_y={W_EL} W_el_z=8.05e-5\n"
)
SUPPORTS = "support A DX=true DZ=true RY=false\nsupport B DX=false DZ=true RY=false\n"
LOAD, SPAN = 10e3, 6.0
PROPERTIES = "material=S235 section=IPE300"


def _run(tmp_path: Path, text: str) -> tuple[dict, dict[str, CombinationResult]]:
    script = tmp_path / "m.mfs"
    script.write_text(STEEL + IPE300 + text, encoding="utf-8")
    write_model(script, tmp_path / "m.json")
    generate_and_run(tmp_path / "m.json", tmp_path / "m.py", tmp_path / "m.out")
    return compile_commands(STEEL + IPE300 + text), read_beam_results(
        tmp_path / "m.out"
    )


def test_simple_beam(tmp_path: Path) -> None:
    model, results = _run(
        tmp_path,
        f"node A x=0 z=0\nnode B x={SPAN} z=0\nbeam B1 A B {PROPERTIES}\n{SUPPORTS}"
        f"load distributed B1 direction=FZ value_start={LOAD} value_end={LOAD}\n",
    )
    (stress,) = stress_checks(model, results)
    expected = LOAD * SPAN**2 / 8 / W_EL
    assert stress.utilization == pytest.approx(expected / 235e6, rel=1e-3)
    assert stress.place == pytest.approx(SPAN / 2)
    (deflection,) = deflection_checks(model, results, ["SLS"])
    size = 5 * LOAD * SPAN**4 / (384 * E * I_YY)
    assert deflection.utilization == pytest.approx(size / (SPAN / 300), rel=1e-3)
    assert deflection.place == pytest.approx(SPAN / 2)
    assert is_unfactored(model)


def test_divided_beam_is_one_member(tmp_path: Path) -> None:
    """The third beam runs backwards, and a hinged end does not matter."""
    third = SPAN / 3
    text = (
        f"node A x=0 z=0\nnode C x={third} z=0\nnode D x={2 * third} z=0\n"
        f"node B x={SPAN} z=0\nbeam B1 A C {PROPERTIES}\nbeam B2 C D {PROPERTIES}\n"
        f"beam B3 B D {PROPERTIES}\n{SUPPORTS}"
    ) + "".join(
        f"load distributed B{i} direction=FZ value_start={LOAD} value_end={LOAD}\n"
        for i in (1, 2, 3)
    )
    model, results = _run(tmp_path, text)
    (member,) = design_members(model)
    assert member.beams == ("B1", "B2", "B3")
    assert member.turned == (False, False, True)
    assert member.free == (False, False)
    (deflection,) = deflection_checks(model, results, ["SLS"])
    size = 5 * LOAD * SPAN**4 / (384 * E * I_YY)
    assert deflection.utilization == pytest.approx(size / (SPAN / 300), rel=2e-3)
    assert deflection.place == pytest.approx(SPAN / 2, abs=0.11)


@pytest.mark.parametrize("ends", ("A B", "B A"))
def test_cantilever_uses_twice_its_length(tmp_path: Path, ends: str) -> None:
    model, results = _run(
        tmp_path,
        f"node A x=0 z=0\nnode B x=2 z=0\nbeam B1 {ends} {PROPERTIES}\n"
        "support A DX=true DZ=true RY=true\n"
        f"load node B direction=FZ value={LOAD} case=default\n",
    )
    (deflection,) = deflection_checks(model, results, ["SLS"])
    size = LOAD * 2**3 / (3 * E * I_YY)
    assert deflection.utilization == pytest.approx(size / (4 / 300), rel=1e-3)
    assert deflection.limit.startswith("2L/300")


def test_settlement_is_no_deflection(tmp_path: Path) -> None:
    model, results = _run(
        tmp_path,
        f"node A x=0 z=0\nnode B x={SPAN} z=0\nbeam B1 A B {PROPERTIES}\n"
        "support A DX=true DZ=true RY=false u_DZ=0.05\n"
        "support B DX=false DZ=true RY=false\n"
        "load node B direction=FX value=0.001 case=default\n",
    )
    (deflection,) = deflection_checks(model, results, ["SLS"])
    assert deflection.utilization == pytest.approx(0, abs=1e-6)


def test_stresses_of_shapes() -> None:
    """My stretches the +z side and Mz the -y side."""
    shape = {"type": "polygon", "points": [[0, 0], [0.3, 0], [0, 0.6]]}
    section = {"shape": shape, **shape_properties(shape)}
    area, inertia = 0.09, 0.3 * 0.6**3 / 36
    largest, smallest = edge_stresses(section, Forces(90, 0, 0, 0, 100, 0))
    assert largest == pytest.approx((90e3 / area + 100e3 * 0.4 / inertia) / 1e6)
    assert smallest == pytest.approx((90e3 / area - 100e3 * 0.2 / inertia) / 1e6)
    across = 0.6 * 0.3**3 / 36
    largest, smallest = edge_stresses(section, Forces(0, 0, 0, 0, 0, 100))
    assert largest == pytest.approx(100e3 * 0.1 / across / 1e6)
    assert smallest == pytest.approx(-100e3 * 0.2 / across / 1e6)
    circle = {"type": "circle", "d": 0.4}
    section = {"shape": circle, **shape_properties(circle)}
    largest, _ = edge_stresses(section, Forces(0, 0, 0, 0, 30, 40))
    assert largest == pytest.approx(50e3 / (3.14159265 * 0.4**3 / 32) / 1e6)


def test_missing_values_are_named(tmp_path: Path) -> None:
    text = (
        "material M E=210e9 G=80e9 nu=0.3 rho=0\n"
        "section P A=0.01 I_yy=1e-4 I_zz=1e-5 I_T=1e-6\n"
        "node A x=0 z=0\nnode B x=6 z=0\nbeam B1 A B material=M section=P\n"
        f"beam B2 A B material=M section=IPE300\n{SUPPORTS}"
        "load distributed B1 direction=FZ value_start=1000 value_end=1000\n"
    )
    model, results = _run(tmp_path, text)
    first, second = stress_checks(model, results)
    assert first.utilization is None and "W_el_y" in first.note
    assert second.utilization is None and second.value and "f_y" in second.note


def test_envelopes_use_all_their_limits(tmp_path: Path) -> None:
    model, results = _run(
        tmp_path,
        f"node A x=0 z=0\nnode B x={SPAN} z=0\nbeam B1 A B {PROPERTIES}\n{SUPPORTS}"
        f"load distributed B1 direction=FZ value_start={LOAD} value_end={LOAD} case=Q\n"
        "load node B direction=FX value=-50000 case=N\n"
        "envelope E Q=0..1.5 N=0..1.5\n",
    )
    (stress,) = stress_checks(model, results)
    expected = 1.5 * (LOAD * SPAN**2 / 8 / W_EL + 50e3 / 0.005381) / 235e6
    assert stress.utilization == pytest.approx(expected, rel=1e-3)
    assert stress.value.startswith("-")
    assert not is_unfactored(model)
    (deflection,) = deflection_checks(model, results, service_combinations(model))
    assert deflection.utilization is None and deflection.note


FRAME = (
    f"{STEEL}{IPE300}node A x=0 z=0\nnode B x=0 z=-4\nnode C x=3 z=-4\n"
    f"node D x=6 z=-4\nbeam S A B {PROPERTIES}\nbeam R1 B C {PROPERTIES}\n"
    f"beam R2 C D {PROPERTIES}\nsupport A DX=true DZ=true RY=true\n"
    "load node D direction=FZ value=1000 case=G\n"
    "combination ULS G=1.35\ncombination CH1 G=1\ncombination QP G=1\n"
)


def test_design_command() -> None:
    text = (
        f"{FRAME}design options deflection=250 service=QP,CH1\n"
        "design member path=R1,R2 deflection=200\n"
    )
    model = compile_commands(text)
    assert model["design"] == {
        "deflection": 250.0,
        "service": ["QP", "CH1"],
        "members": [{"path": ["R1", "R2"], "deflection": 200.0}],
    }
    assert compile_commands(model_to_commands(model))["design"] == model["design"]
    column, girder = design_members(model)
    assert column.beams == ("S",) and column.free == (False, False)
    assert girder.free == (False, True) and girder.options == {"deflection": 200.0}
    assert service_combinations(model) == ("QP", "CH1")
    assert service_combinations(compile_commands(FRAME)) == ("CH1",)
    changed = with_design_options(text, {"deflection": 300.0})
    assert compile_commands(changed)["design"]["deflection"] == 300
    assert "service" not in compile_commands(changed)["design"]
    assert "design" not in compile_commands(with_design_options(FRAME, {}))

    split = split_beams_at_node(text, "node N x=1 z=-4", ["R1"])
    (member,) = compile_commands(split)["design"]["members"]
    assert len(member["path"]) == 3
    assert "members" not in compile_commands(delete_beam_from_script(text, "R2")).get(
        "design", {}
    )


@pytest.mark.parametrize(
    ("command", "message"),
    (
        ("design options deflection=0", "positive"),
        ("design options service=XX", "XX"),
        ("design member path=S,R1", "not straight"),
        ("design member path=S,R2", "chain"),
        ("design member path=S\ndesign member path=S", "more than one"),
        ("design nonsense", "syntax"),
        ("design options", "at least one"),
    ),
)
def test_wrong_design_commands(command: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        compile_commands(f"{FRAME}{command}\n")


def test_dialog_changes_the_limit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    application = QApplication.instance() or QApplication([])
    assert application is not None
    script = tmp_path / "f.mfs"
    script.write_text(FRAME, encoding="utf-8")
    window = MainWindow(tmp_path / "config.toml")
    window.open_script_path(script)
    seen = []

    def use(dialog: QDialog) -> int:
        seen.append(dialog.table.item(0, 6).text())
        dialog.deflection.setValue(100)
        assert "ULS" not in dialog.note.text()
        seen.append(dialog.table.rowCount())
        return 0

    monkeypatch.setattr(QDialog, "exec", use)
    assert window.show_checks()
    assert seen[0].endswith("%") and seen[1] == 3 + 2
    assert window.script_editor.toPlainText().endswith("design options deflection=100")
    window.script_editor.document().setModified(False)
    window.close()
