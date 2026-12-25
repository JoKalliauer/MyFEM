# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 04:31 CET: Claude Opus 5.6: Tests the IQ 100 import

"""Test the import of plane frames from IQ 100.

All files are written by the export of MyFEM, because files of others must not be in
the repository. Expected results of IQ 100 were calculated there on 2026-12-25.
"""

from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from myfem.beam_results import CombinationResult, read_beam_results
from myfem.gui.main_window import MainWindow
from myfem.iq100_export import iq100_file
from myfem.iq100_import import iq100_commands
from myfem.pynite_export import generate_and_run
from myfem.script import compile_commands, write_commands

_BEAM = (
    "material S E=210E9 G=80E9 nu=0.3 rho=0\n"
    "section Q A=5E-3 I_yy=2E-4 I_zz=2E-4 I_T=1E-6\n"
    "node A x=0 z=0\nnode B x=5 z=0\nbeam AB A B\n"
)
_CLAMPED = "support A DX=true DZ=true RY=true\n"
_SIMPLE = "support A DX=true DZ=true RY=false\nsupport B DX=false DZ=true RY=false\n"
_PUSH = "load node B direction=FX value=-100000 case=default\n"
_FRAME = """
material S E=210E9 G=80.7692307692E9 nu=0.3 rho=0
section R A=8e-3 I_yy=3e-4 I_zz=3e-4 I_T=1e-6
section Q A=5e-3 I_yy=2e-4 I_zz=2e-4 I_T=1e-6 A_Vz=2e-3
node A x=0 z=0
node B x=0 z=-4
node C x=4 z=-7
node D x=8 z=-5
node E x=8 z=0
node F x=12 z=-5
beam AB A B section=Q
beam BC B C section=R
beam CD C D section=R release_start=Ry
beam ED E D section=Q
beam DF D F section=Q
support A DX=true DZ=true RY=true
support E DX=true DZ=true RY=false k_RY=5e6
support F DX=false DZ=true RY=false u_DZ=0.01
load distributed BC direction=FZ value_start=5000 value_end=9000 position_start=1 position_end=4 case=G
load distributed CD direction=FX value_start=2000 value_end=2000 case=G
load distributed DF direction=Fz value_start=3000 value_end=3000 case=G
load point AB direction=FX value=12000 position=2.5 case=G
load point AB direction=MY value=7000 position=2.5 case=G
load point BC direction=FZ value=20000 position=1.5 case=G
load node C direction=FX value=9000 case=G
load node D direction=MY value=-6000 case=G
load node D direction=FZ value=30000 case=G
combination U G=1
"""


def _export(script: str, axial: float = 0.0, **changes: float) -> bytes:
    """Export a model; ``b6=1`` changes a value of the first beam, ``r9`` its end."""
    model = compile_commands(script)
    beam = model["beams"][0]["id"]
    diagram = {"N": [(0.0, axial), (5.0, axial)]}
    data = iq100_file(
        model,
        model["load_combinations"][0],
        CombinationResult(diagrams={item["id"]: diagram for item in model["beams"]}),
    )
    lines = data.decode("cp1252").split("\r\n")
    first = lines.index(f'"{beam:<8}"') - 18
    end = first + 83
    for _ in range(3):
        end += 1 + int(lines[end])
    for key, value in changes.items():
        start = first if key[0] == "b" else end - 1
        lines[start + int(key[1:])] = str(value)
    return "\r\n".join(lines).encode("cp1252")


def _calculate(script: str, folder: Path) -> CombinationResult:
    folder.mkdir()
    paths = [folder / f"m.{suffix}" for suffix in ("json", "py", "out")]
    write_commands(script, paths[0])
    generate_and_run(*paths)
    return next(iter(read_beam_results(paths[2]).values()))


def test_imported_frame_has_the_same_results(tmp_path: Path) -> None:
    text, notes = iq100_commands(_export(_FRAME), "frame.esw")
    assert not any(note.startswith("Not imported") for note in notes)
    assert "release_start=Ry" in text
    before = _calculate(_FRAME, tmp_path / "before")
    after = _calculate(text, tmp_path / "after")
    assert before.diagrams.keys() == after.diagrams.keys()
    for beam, diagrams in before.diagrams.items():
        for name in ("N", "Vz", "My"):
            for index in (0, -1):
                assert after.diagrams[beam][name][index][1] == pytest.approx(
                    diagrams[name][index][1], abs=0.011
                )
        assert after.deflections[beam][-1] == pytest.approx(
            before.deflections[beam][-1], abs=1e-3
        )


def test_loads_across_stay_local_and_others_become_global() -> None:
    script = (
        "node A x=0 z=0\nnode B x=4 z=-3\n"
        "section Q A=5E-3 I_yy=2E-4 I_zz=2E-4 I_T=1E-6\nbeam AB A B\n"
        f"{_CLAMPED}load distributed AB direction={{}} value_start=5000 "
        "value_end=10000 position_start=1 position_end=3 case=default\n"
    )
    for direction in ("Fz", "FZ"):
        text, _ = iq100_commands(_export(script.format(direction)), "a.esw")
        loads = compile_commands(text)["loads"]
        assert len(loads) == 1
        assert loads[0]["direction"] == direction
        assert (loads[0]["value_start"], loads[0]["value_end"]) == pytest.approx(
            (5000, 10000)
        )
        assert (loads[0]["position_start"], loads[0]["position_end"]) == (1, 3)


@pytest.mark.parametrize(
    ("supports", "change", "moments"),
    [(_SIMPLE, {"r14": 0.02}, (0, 2.01248)), (_CLAMPED, {"r13": 0.005}, (-2.55081, 0))],
)
def test_imperfections_agree_with_iq100(
    supports: str,
    change: dict[str, float],
    moments: tuple[float, float],
    tmp_path: Path,
) -> None:
    script = f"analysis order=2\n{_BEAM}{supports}{_PUSH}"
    text, notes = iq100_commands(_export(script, -100, **change), "a.esw")
    assert any("Initial rotations and bows" in note for note in notes)
    diagram = _calculate(text, tmp_path / "a").diagrams["AB"]["My"]
    assert diagram[0][1] == pytest.approx(moments[0], abs=0.006)
    if moments[1]:
        assert max(value for _, value in diagram) == pytest.approx(
            moments[1], abs=0.006
        )


def test_bedding_agrees_with_iq100(tmp_path: Path) -> None:
    script = f"{_BEAM}{_SIMPLE}load node B direction=MY value=-20000 case=default\n"
    text, _ = iq100_commands(_export(script, r3=5000), "a.esw")
    assert "bedding_DZ=5000000" in text
    shear = _calculate(text, tmp_path / "a").diagrams["AB"]["Vz"]
    assert shear[0][1] == pytest.approx(-0.84247, abs=0.01)
    assert shear[-1][1] == pytest.approx(-7.9493, abs=0.01)


def test_temperature(tmp_path: Path) -> None:
    clamped = _CLAMPED + _CLAMPED.replace(" A ", " B ")
    script = f"{_BEAM}{clamped}load node B direction=FZ value=1 case=default\n"
    # The difference between both faces belongs to the height of the section.
    data = _export(script, r11=0.001, r12=0.0006, b66=0.24)
    text, _ = iq100_commands(data, "a.esw")
    diagrams = _calculate(text, tmp_path / "a").diagrams["AB"]
    assert diagrams["N"][0][1] == pytest.approx(-1050, abs=0.01)
    assert diagrams["My"][0][1] == pytest.approx(-42000 * 0.0006 / 0.24, abs=0.01)
    _, notes = iq100_commands(_export(script, r12=0.0006), "a.esw")
    assert any("its height is missing" in note for note in notes)


def test_hinges_at_a_node() -> None:
    script = (
        f"{_BEAM}node C x=10 z=0\nbeam BC B C\n"
        "support A DX=true DZ=true RY=true\nsupport C DX=true DZ=true RY=true\n"
        "load node B direction=FZ value=1000 case=default\n"
    )
    lines = _export(script).decode("cp1252").split("\r\n")
    node = lines.index('"B       "')
    assert lines[node + 2 : node + 7] == ["2", "1", "1", "2", "1"]
    lines[node + 4] = lines[node + 6] = "0"
    text, _ = iq100_commands("\r\n".join(lines).encode("cp1252"), "a.esw")
    assert "node B x=5 z=0 hinge=true" in text
    assert "release" not in text


def test_huge_areas_can_be_calculated(tmp_path: Path) -> None:
    script = f"{_BEAM}{_SIMPLE}load point AB direction=FZ value=8000 position=2.5\n"
    text, notes = iq100_commands(_export(script, b55="1E20"), "a.esw")
    assert any("Very large areas" in note for note in notes)
    diagram = _calculate(text, tmp_path / "a").diagrams["AB"]["My"]
    assert max(value for _, value in diagram) == pytest.approx(10)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"b19": 3}, "varying or built-up cross section"),
        ({"b6": "abc"}, "must be a number"),
        ({"b10": 7}, "missing node 7"),
        ({"b44": 0}, "positive E, I, and A"),
    ],
)
def test_unreadable_files_are_explained(
    change: dict[str, object], message: str
) -> None:
    data = _export(f"{_BEAM}{_CLAMPED}{_PUSH}", **change)
    with pytest.raises(ValueError, match=message):
        iq100_commands(data, "a.esw")


def test_cut_and_foreign_files_are_rejected() -> None:
    data = _export(f"{_BEAM}{_CLAMPED}{_PUSH}")
    with pytest.raises(ValueError, match="ends too early"):
        iq100_commands(data[:300], "a.esw")
    with pytest.raises(ValueError, match="ends too early"):
        iq100_commands(b"", "a.esw")
    with pytest.raises(ValueError, match="must be a number"):
        iq100_commands(b"text\r\n" * 100, "a.esw")


def test_names_and_source_cannot_add_commands() -> None:
    data = _export(f"{_BEAM}{_CLAMPED}{_PUSH}")
    data = data.replace(b'"B       "', b'"x #=\'y  "').replace(
        b'"A       "', b'"        "'
    )
    text, _ = iq100_commands(data, "a\nnode Z x=9 z=9.esw")
    assert [node["id"] for node in compile_commands(text)["nodes"]] == ["1", "x_y"]


def test_gui_imports_as_a_new_model(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    application = QApplication.instance() or QApplication([])
    assert application is not None
    window = MainWindow()
    path = tmp_path / "beam.esw"
    path.write_bytes(_export(f"{_BEAM}{_CLAMPED}{_PUSH}"))
    messages = []
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *_: (str(path), ""))
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: messages.append(a[-1]))
    monkeypatch.setattr(QMessageBox, "critical", lambda *a: messages.append(a[-1]))
    assert window.import_iq100()
    assert "beam AB A B" in window.script_editor.toPlainText()
    assert window.current_script is None
    assert window.script_editor.document().isModified()
    assert "factor 1" in messages[-1]

    text = window.script_editor.toPlainText()
    window.script_editor.document().setModified(False)
    path.write_bytes(b"other")
    assert not window.import_iq100()
    assert window.script_editor.toPlainText() == text
    assert "ends too early" in messages[-1]
    window.script_editor.document().setModified(False)
    window.close()
