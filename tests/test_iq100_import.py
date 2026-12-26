# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 04:31 CET: Claude Opus 5.6: Tests the IQ 100 import
# 2026-12-25 04:45 CET: Claude Opus 5.6: Tests load combinations, jumps, and ring sections
# 2026-12-25 05:16 CET: Claude Opus 5.6: Imports bedding of sloping beams and against rotation
# 2026-12-25 05:25 CET: Claude Opus 5.6: Imports varying sections and uses the true axial force for initial rotations
# 2026-12-25 05:38 CET: Claude Opus 5.6: Imports optional and reversing loads as envelopes
# 2026-12-25 07:50 CET: Claude Opus 5.6: Uses first-order theory for more variable loads than the limit
# 2026-12-26 15:48 CET: Claude Opus 5.6: Imports temperature with second-order theory for the analytical solver
# 2026-12-26 16:22 CET: Claude Opus 5.6: Imports IQ 100 files as model IQ100 in the x-y plane
# 2026-12-26 16:31 CET: Claude Opus 5.6: Opens IQ 100 files (.esw)
# 2026-12-26 20:03 CET: Claude Opus 5.6: Imports jumps, kinks, and springs inside beams
# 2026-12-26 20:27 CET: Claude Opus 5.6: Names the different bedding against rotation of IQ 100
# 2026-12-26 20:37 CET: Claude Opus 5.6: Chooses varying sections that are right on average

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
    assert text.count("model IQ100") == 1
    assert "release_start=Rz" in text
    before = _calculate(_FRAME, tmp_path / "before")
    after = _calculate(text, tmp_path / "after")
    assert before.diagrams.keys() == after.diagrams.keys()
    for beam, diagrams in before.diagrams.items():
        # Local y points upwards, local z of the x-z plane downwards.
        for name, new, sign in (("N", "N", 1), ("Vz", "Vy", -1), ("My", "Mz", 1)):
            for index in (0, -1):
                assert after.diagrams[beam][new][index][1] == pytest.approx(
                    sign * diagrams[name][index][1], abs=0.011
                )
        place, along, _, across = before.deflections[beam][-1]
        assert after.deflections[beam][-1] == pytest.approx(
            (place, along, -across, 0), abs=1e-3
        )


def test_beams_in_all_directions_have_the_same_results(tmp_path: Path) -> None:
    """Local y changes its side with the direction of a beam in the x-y plane."""
    script = (
        "material S E=210E9 G=80E9 nu=0.3 rho=0\n"
        "section Q A=5E-3 I_yy=2E-4 I_zz=2E-4 I_T=1E-6\nnode M x=9 z=-9\n"
    )
    ends = [(4, 0), (4, 3), (0, 4), (-4, 3), (-4, 0), (-4, -3), (0, -4), (4, -3)]
    for index, (x, z) in enumerate(ends):
        script += (
            f"node N{index} x={9 + x} z={-9 + z}\nbeam B{index} M N{index}\n"
            f"support N{index} DX=true DZ=true RY=true\n"
            f"load distributed B{index} direction=Fz value_start={1000 * index + 1000} "
            "value_end=3000 case=default\n"
        )
    data = _export(script, r11=0.001, r12=0.0006, b82=2e-4 / 0.24)
    text, _ = iq100_commands(data, "a.esw")
    before = _calculate(script, tmp_path / "a")
    after = _calculate(text, tmp_path / "b")
    warm = _calculate(
        script.replace("rho=0", "rho=0 alpha=1.2E-5")
        + f"load temperature B0 uniform={0.001 / 1.2e-5} "
        f"gradient_z={0.0006 / 0.24 / 1.2e-5} case=default\n",
        tmp_path / "c",
    )
    assert before.diagrams["B0"]["My"] != warm.diagrams["B0"]["My"]
    for index, (x, _) in enumerate(ends):
        side = 1 if x < 0 else -1  # of the reference fiber along local y
        old, new = (item.diagrams[f"B{index}"] for item in (warm, after))
        for name, other, sign in (
            ("N", "N", 1),
            ("Vz", "Vy", side),
            ("My", "Mz", -side),
        ):
            assert [value for _, value in new[other]] == pytest.approx(
                [sign * value for _, value in old[name]], abs=0.011
            )


def test_loads_across_stay_local_and_others_become_global() -> None:
    script = (
        "node A x=0 z=0\nnode B x=4 z=-3\n"
        "section Q A=5E-3 I_yy=2E-4 I_zz=2E-4 I_T=1E-6\nbeam AB A B\n"
        f"{_CLAMPED}load distributed AB direction={{}} value_start=5000 "
        "value_end=10000 position_start=1 position_end=3 case=default\n"
    )
    for direction, imported in (("Fz", "Fy"), ("FZ", "FY")):
        text, _ = iq100_commands(_export(script.format(direction)), "a.esw")
        loads = compile_commands(text)["loads"]
        assert len(loads) == 1
        assert loads[0]["direction"] == imported
        assert (loads[0]["value_start"], loads[0]["value_end"]) == pytest.approx(
            (-5000, -10000)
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
    diagram = _calculate(text, tmp_path / "a").diagrams["AB"]["Mz"]
    assert diagram[0][1] == pytest.approx(moments[0], abs=0.006)
    if moments[1]:
        assert max(value for _, value in diagram) == pytest.approx(
            moments[1], abs=0.006
        )


def test_bedding_agrees_with_iq100(tmp_path: Path) -> None:
    script = f"{_BEAM}{_SIMPLE}load node B direction=MY value=-20000 case=default\n"
    text, _ = iq100_commands(_export(script, r3=5000), "a.esw")
    assert "bedding_Dy=5000000" in text
    shear = _calculate(text, tmp_path / "a").diagrams["AB"]["Vy"]
    assert shear[0][1] == pytest.approx(0.84247, abs=0.01)
    assert shear[-1][1] == pytest.approx(7.9493, abs=0.01)


def test_bedding_of_a_sloping_beam_agrees_with_iq100(tmp_path: Path) -> None:
    script = (
        "node A x=0 z=0\nnode B x=8 z=-6\n"
        "section Q A=5E-3 I_yy=2E-4 I_zz=2E-4 I_T=1E-6\nbeam AB A B\n"
        "material S E=210E9 G=80E9 nu=0.3 rho=0\n"
        "support A DX=true DZ=true RY=false\n"
        "load node B direction=FZ value=20000 case=default\n"
        "load node B direction=MY value=30000 case=default\n"
        "load point AB direction=FZ value=50000 position=4 case=default\n"
    )
    text, notes = iq100_commands(_export(script, r3=2000, r5=5000), "a.esw")
    assert "bedding_Dy=2000000 bedding_Rz=5000000" in text
    assert not any("BEDDING" in note for note in notes)
    result = _calculate(text, tmp_path / "a")
    assert result.deflections["AB"][-1] == pytest.approx(
        (1, 0.98873, -1.69925, 0), abs=1e-3
    )
    moments = dict(result.diagrams["AB"]["Mz"])
    for place, value in {2: 4.13531, 6: 0.93999, 7: -1.00709, 9: 13.1741}.items():
        assert moments[place] == pytest.approx(value, abs=0.03)
    # IQ 100 prints dM/dx, MyFEM the force on the cross section.
    assert -result.diagrams["AB"]["Vy"][0][1] == pytest.approx(
        0.67587 + 5000 * 0.98316e-3, abs=0.02
    )


def test_temperature(tmp_path: Path) -> None:
    clamped = _CLAMPED + _CLAMPED.replace(" A ", " B ")
    script = f"{_BEAM}{clamped}load node B direction=FZ value=1 case=default\n"
    # The difference between both faces belongs to the height of the section.
    data = _export(script, r11=0.001, r12=0.0006, b82=2e-4 / 0.24)
    text, _ = iq100_commands(data, "a.esw")
    diagrams = _calculate(text, tmp_path / "a").diagrams["AB"]
    assert diagrams["N"][0][1] == pytest.approx(-1050, abs=0.01)
    assert diagrams["Mz"][0][1] == pytest.approx(-42000 * 0.0006 / 0.24, abs=0.01)
    with pytest.raises(ValueError, match="I/h is missing"):
        iq100_commands(_export(script, r12=0.0006), "a.esw")


def _with_combinations(
    data: bytes, combinations: dict[str, list[tuple[str, str, str, str]]]
) -> bytes:
    """Add combinations; each load has its keys, yes or no, type, and factor."""
    lines = ['"Vers2"', len(combinations), 1, 1, 0, 1]
    for name, loads in [("", next(iter(combinations.values()))), *combinations.items()]:
        size = len(loads)
        lines += [f'"{name}"', 0, size, 0, size, '""', *[0] * 5, *['""'] * 3, 0, 0, 0]
        for key, present, kind, factor in loads:
            text, *numbers = key.split()
            lines += [f'"{text}= 1 [kN]"', *numbers, 0, '"        -"']
            lines += [f'"{present:>7}"', f'"{kind}"', factor, 0, 0]
        lines += [0, 1, *[0] * 14]
    return data + "".join(f"{line}\r\n" for line in lines).encode("cp1252")


_TWO_LOADS = (
    f"{_BEAM}{_SIMPLE}"
    "load point AB direction=FZ value=8000 position=2.5 case=default\n"
    "load node B direction=FX value=3000 case=default\n"
)
_POINT, _NODE = "Py 2 1 7 1", "Px 1 2 4 0"


def _combinations(text: str) -> dict[str, tuple[float, float]]:
    """Return the factors of the point load and of the nodal load."""
    model = compile_commands(text)
    cases = {load["type"]: load["case"] for load in model["loads"]}
    return {
        item["id"]: (
            item["cases"][cases["beam_point"]],
            item["cases"][cases["node"]],
        )
        for item in model["load_combinations"]
    }


def test_load_combinations() -> None:
    data = _with_combinations(
        _export(_TWO_LOADS),
        {
            "ULS": [(_POINT, "ja", "ständig", "1.35"), (_NODE, "ja", "ständig", "1.5")],
            "SLS": [(_POINT, "ja", "ständig", "1"), (_NODE, "nein", "ständig", "1")],
        },
    )
    text, notes = iq100_commands(data, "a.esw")
    assert _combinations(text) == {"ULS": (1.35, 1.5), "SLS": (1, 0)}
    assert not any("IMPORTED" in note for note in notes)


def test_loads_that_can_be_absent_or_reversed_give_an_envelope() -> None:
    loads = {
        "A": [(_POINT, "ja", "eventuell", "1.5"), (_NODE, "ja", "Wechsellast", "2")],
        "B": [(_POINT, "ja", "eventuell", "-1"), (_NODE, "ja", "ständig", "1")],
        "C": [(_POINT, "ja", "ständig", "1"), (_NODE, "ja", "ständig", "1")],
    }
    text, notes = iq100_commands(
        _with_combinations(_export(_TWO_LOADS), loads), "a.esw"
    )
    model = compile_commands(text)
    cases = {load["type"]: load["case"] for load in model["loads"]}
    point, node = cases["beam_point"], cases["node"]
    assert model["load_combinations"] == [{"id": "C", "cases": {point: 1, node: 1}}]
    limits = {
        envelope["id"]: {
            term["cases"][0]: (term["min"], term["max"]) for term in envelope["terms"]
        }
        for envelope in model["envelopes"]
    }
    assert limits == {
        "A": {point: (0, 1.5), node: (-2, 2)},
        "B": {point: (-1, 0), node: (1, 1)},
    }
    assert any("envelope" in note for note in notes)


def test_loads_with_equal_limits_vary_on_their_own() -> None:
    loads = [(_POINT, "ja", "eventuell", "1.5"), (_NODE, "ja", "eventuell", "1.5")]
    text, _ = iq100_commands(
        _with_combinations(_export(_TWO_LOADS), {"1": loads}), "a.esw"
    )
    model = compile_commands(text)
    assert len({load["case"] for load in model["loads"]}) == 2
    assert len(model["envelopes"][0]["terms"]) == 2


def test_second_order_theory_needs_all_combinations() -> None:
    loads = [(_POINT, "ja", "eventuell", "1.5"), (_NODE, "ja", "Wechsellast", "2")]
    text, notes = iq100_commands(
        _with_combinations(_export(f"{_TWO_LOADS}analysis order=2\n"), {"1": loads}),
        "a.esw",
    )
    found = _combinations(text)
    assert len(found) == 4
    assert set(found.values()) == {(1.5, 2), (1.5, -2), (0, 2), (0, -2)}
    assert any("envelope" in note for note in notes)


def test_too_many_variable_loads_use_first_order_theory() -> None:
    loads = [(_POINT, "ja", "eventuell", "1.5"), (_NODE, "ja", "Wechsellast", "2")]
    data = _with_combinations(_export(f"{_TWO_LOADS}analysis order=2\n"), {"1": loads})
    text, notes = iq100_commands(data, "a.esw", variable_loads=1)
    model = compile_commands(text)
    assert "analysis" not in model
    limits = [(term["min"], term["max"]) for term in model["envelopes"][0]["terms"]]
    assert sorted(limits) == [(-2, 2), (0, 1.5)]
    assert notes[0].startswith("NOT IMPORTED: SECOND-ORDER THEORY")
    assert "analysis order=2" in iq100_commands(data, "a.esw", variable_loads=2)[0]


def test_unknown_combinations_are_not_hidden() -> None:
    known = (_NODE, "ja", "ständig", "1.5")
    for loads in (
        [known],
        [known, (_POINT, "ja", "unbekannt", "1.35")],
        [known, (_POINT, "ja", "ständig", "abc")],
    ):
        text, notes = iq100_commands(
            _with_combinations(_export(_TWO_LOADS), {"1": loads}), "a.esw"
        )
        assert _combinations(text) == {"IQ100": (1, 1)}
        assert any("THE LOAD COMBINATIONS could not be read" in note for note in notes)


def test_factors_of_prescribed_displacements_are_named() -> None:
    script = f"{_BEAM}{_SIMPLE}{_PUSH}".replace(
        "support B DX=false DZ=true RY=false",
        "support B DX=false DZ=true RY=false u_DZ=0.01",
    )
    loads = [(_NODE, "ja", "ständig", "1"), ("eing 1 2 2 0", "ja", "ständig", "2")]
    data = _with_combinations(_export(script), {"1": loads})
    _, notes = iq100_commands(data, "a.esw")
    assert any("FACTORS OF PRESCRIBED DISPLACEMENTS" in note for note in notes)


def test_exported_bedding_is_imported_and_its_difference_is_named() -> None:
    script = f"{_BEAM}{_CLAMPED}{_PUSH}".replace(
        "beam AB A B", "beam AB A B bedding_Dz=2E6 bedding_Ry=4E6"
    )
    text, notes = iq100_commands(_export(script), "a.esw")
    assert "bedding_Dy=2000000 bedding_Rz=4000000" in text
    assert not any("slope of the axis" in note for note in notes)
    script = script.replace("I_T=1E-6", "I_T=1E-6 A_Vz=2E-3")
    _, notes = iq100_commands(_export(script), "a.esw")
    assert any("slope of the axis" in note for note in notes)


def test_jump_along_a_beam_agrees_with_iq100(tmp_path: Path) -> None:
    clamped = _CLAMPED + _CLAMPED.replace(" A ", " B ")
    script = (
        f"{_BEAM}{clamped}"
        "load point AB direction=FX value=1000 position=1.25 case=default\n"
    )
    lines = _export(script).decode("cp1252").split("\r\n")
    point = lines.index("1.25") - 3
    assert lines[point + 5] == "-1"
    lines[point + 5], lines[point + 9] = "0", "0.001"
    text, _ = iq100_commands("\r\n".join(lines).encode("cp1252"), "a.esw")
    assert "load jump AB direction=Dx value=0.001 position=1.25" in text
    diagrams = _calculate(text, tmp_path / "a").diagrams["AB"]
    assert diagrams["N"][0][1] == pytest.approx(-210, abs=0.01)


def _with_entries(script: str, entries: dict[float, tuple[int, float]]) -> bytes:
    """Write entries inside beam AB: place, number of the value (from 0), and value."""
    for place in entries:
        script += f"load point AB direction=FX value=1 position={place} case=default\n"
    axial = -2000.0 if "order=2" in script else 0.0
    lines = _export(script, axial).decode("cp1252").split("\r\n")
    for place, (index, value) in entries.items():
        first = lines.index(str(place)) - 3
        lines[first : first + 17] = ["1", "1", "1", str(place), *["0"] * 13]
        lines[first + index] = str(value)
    return "\r\n".join(lines).encode("cp1252")


def test_kink_jump_and_springs_in_a_beam_agree_with_iq100(tmp_path: Path) -> None:
    script = f"{_BEAM}{_CLAMPED}{_CLAMPED.replace(' A ', ' B ')}"
    # A kink, a jump across the beam, a spring to the ground, and one against rotation
    entries = {1.25: (7, 0.01), 2.25: (8, 0.02), 3.25: (11, 3000), 4.25: (15, 20000)}
    text, notes = iq100_commands(_with_entries(script, entries), "a.esw")
    assert not any("not imported" in note.lower() for note in notes)
    first, middle, last = _calculate(text, tmp_path / "a").diagrams.values()
    assert first["Mz"][0][1] == pytest.approx(-31.9473, abs=0.011)
    assert last["Mz"][-1][1] == pytest.approx(-61.7688, abs=0.011)
    assert abs(first["Vy"][0][1]) == pytest.approx(11.8819, abs=0.011)
    assert abs(middle["Vy"][0][1]) == pytest.approx(5.02543, abs=0.011)


def test_kink_and_jump_with_second_order_theory_agree_with_iq100(
    tmp_path: Path,
) -> None:
    script = (
        f"{_BEAM}{_CLAMPED}support B DX=false DZ=true RY=true\n"
        "load node B direction=FX value=-2000000 case=default\n"
        "load distributed AB direction=FZ value_start=20000 value_end=20000 "
        "case=default\nanalysis order=2\n"
    )
    entries = {1.25: (7, 0.01), 2.25: (8, 0.02), 3.25: (11, 3000)}
    text, notes = iq100_commands(_with_entries(script, entries), "a.esw")
    assert "analysis order=2 solver=analytic" in text
    assert not any("not imported" in note.lower() for note in notes)
    first, last = _calculate(text, tmp_path / "a").diagrams.values()
    assert first["Mz"][0][1] == pytest.approx(-43.3951, abs=0.011)
    assert last["Mz"][-1][1] == pytest.approx(-195.779, abs=0.011)
    assert abs(first["Vy"][0][1]) == pytest.approx(13.4592, abs=0.011)
    assert abs(last["Vy"][-1][1]) == pytest.approx(69.2149, abs=0.011)


def test_springs_at_the_end_of_a_sloping_beam_are_imported(tmp_path: Path) -> None:
    """A spring to the ground along and across a beam needs an inclined support."""
    script = _BEAM.replace("node B x=5 z=0", "node B x=4 z=-3") + _CLAMPED
    script += "load node B direction=FZ value=10000 case=default\n"
    data = _with_entries(script, {1.25: (10, 4000), 2.5: (13, 1000)})
    text, _ = iq100_commands(data, "a.esw")
    support = next(line for line in text.split("\n") if line.startswith("support AB_1"))
    assert "k_DX=4000000" in support and "rotate_RZ=0.6435" in support
    assert "k_end_Dy=1000000" in text
    result = _calculate(text, tmp_path / "a")
    # The cantilever carries the load across its axis alone.
    first = next(iter(result.diagrams.values()))
    assert first["Mz"][0][1] == pytest.approx(-40, abs=0.011)


def test_ring_section_agrees_with_iq100(tmp_path: Path) -> None:
    # Outer diameter 0.3 m, wall 0.02 m; A and I follow the sizes in the file.
    data = _export(
        f"{_BEAM}{_CLAMPED}load node B direction=FZ value=10000 case=default\n",
        b19=5,
        b20=0.3,
        b24=0.3,
        b28=0.02,
        b44=0,
        b55=0,
        b78=1.7329025077201293e-4,
        b80=0.017592918860102832,
    )
    text, _ = iq100_commands(data, "a.esw")
    deflection = _calculate(text, tmp_path / "a").deflections["AB"][-1]
    assert deflection[2] == pytest.approx(-11.4497, abs=1e-3)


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
    assert "node B x=5 y=0 hinge=true" in text
    assert "release" not in text


def test_huge_areas_can_be_calculated(tmp_path: Path) -> None:
    script = f"{_BEAM}{_SIMPLE}load point AB direction=FZ value=8000 position=2.5\n"
    text, notes = iq100_commands(_export(script, b80="1E20"), "a.esw")
    assert any("Very large areas" in note for note in notes)
    diagram = _calculate(text, tmp_path / "a").diagrams["AB"]["Mz"]
    assert max(value for _, value in diagram) == pytest.approx(10)


def test_varying_section_agrees_with_iq100(tmp_path: Path) -> None:
    """An I-section whose web height changes with a parabola, as in a file of IQ 100."""
    # The file has the derivatives at the start of the beam, not the coefficients.
    values = (
        "3.098195728E-5 1.8787216E-5 2.94559733333333E-6 -2.7184E-6 1.864E-7 "
        "1.33333333333334E-7 -2.22222222222222E-8"
    )
    inertia = "\r\n".join(values.split())
    column = (
        "material S E=210E9 G=80E9 nu=0.3 rho=0\n"
        "section Q A=5E-3 I_yy=2E-4 I_zz=2E-4 I_T=1E-6\n"
        "node A x=0 z=0\nnode B x=0 z=-12\nbeam AB A B\nanalysis order=2\n"
        "support A DX=true DZ=true RY=false\nsupport B DX=true DZ=false RY=false\n"
        "load node B direction=FZ value=4E5 case=default\n"
        "load distributed AB direction=Fz value_start=1E4 value_end=1E4 case=default\n"
    )
    data = _export(
        column,
        -400,
        b77="6",
        b78=inertia,
        b79="2",
        b80="0.007596\r\n0.0004\r\n-6.66666666666667E-5",
        r14=0.048,
    )
    text, _ = iq100_commands(data, "a.esw")
    assert "sections_between" in text
    result = _calculate(text, tmp_path / "a")
    moments = dict(result.diagrams["AB"]["Mz"])
    assert abs(moments[5]) == pytest.approx(278.145, rel=3e-4)
    shape = {round(point[0], 3): point for point in result.deflections["AB"]}
    assert abs(shape[0.5][1]) == pytest.approx(197.364, rel=5e-4)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"b77": "1\r\n2E-4", "b78": "-1E-4"}, "positive I and A everywhere"),
        ({"b6": "abc"}, "must be a number"),
        ({"b10": 7}, "missing node 7"),
        ({"b78": 0}, "positive E, I, and A"),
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
    assert "placeholders" in messages[-1]

    text = window.script_editor.toPlainText()
    window.script_editor.document().setModified(False)
    path.write_bytes(b"other")
    assert not window.import_iq100()
    assert window.script_editor.toPlainText() == text
    assert "ends too early" in messages[-1]
    window.script_editor.document().setModified(False)
    window.close()


def test_temperature_with_second_order_theory_uses_the_analytical_solver(
    tmp_path: Path,
) -> None:
    clamped = _CLAMPED + _CLAMPED.replace(" A ", " B ")
    script = f"{_BEAM}{clamped}load node B direction=FZ value=1 case=default\n"
    data = _export(f"{script}analysis order=2\n", r11=0.001)
    text, notes = iq100_commands(data, "a.esw")
    assert "analysis order=2 solver=analytic" in text
    assert "alpha=1.2e-05" in text
    assert not any("NOT IMPORTED" in note.upper() for note in notes)
    diagrams = _calculate(text, tmp_path / "a").diagrams["AB"]
    assert diagrams["N"][0][1] == pytest.approx(-1050, abs=0.01)
    # Without temperature, the user's solver stays.
    data = _export(f"{script}analysis order=2\n")
    assert "solver" not in iq100_commands(data, "a.esw")[0]


def test_gui_opens_iq100_files_directly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    application = QApplication.instance() or QApplication([])
    assert application is not None
    window = MainWindow()
    path = tmp_path / "beam.ESW"
    data = _export(f"{_BEAM}{_CLAMPED}{_PUSH}")
    path.write_bytes(data)
    monkeypatch.setattr(QMessageBox, "warning", lambda *_: None)
    assert window.open_script_path(path)
    assert "model IQ100" in window.script_editor.toPlainText()
    # Saving asks for a new name, so the file of IQ 100 stays as it is.
    assert window.current_script is None
    assert path.read_bytes() == data
    window.script_editor.document().setModified(False)
    window.close()
