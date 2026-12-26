# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 07:50 CET: Claude Opus 5.6: Checks the load combinations that are selected for second-order theory
# 2026-12-26 19:40 CET: Claude Opus 5.6: Selects the governing load combinations of each beam

"""Selection of the relevant load combinations for second-order theory."""

from pathlib import Path

import pytest
from test_envelopes import SIMPLE, SPATIAL, TWO_SPANS, _run

from myfem.beam_results import CombinationResult
from myfem.relevant import MAX_RELEVANT, relevant_script
from myfem.script import compile_commands

NO_TEMPERATURE = "\n".join(
    line
    for line in SPATIAL.split("\n")
    if "temperature" not in line and "prestress" not in line
)
FORCES = ("N", "Vy", "Vz", "T", "My", "Mz")


def _limits(results: dict[str, CombinationResult], force: str) -> tuple[float, float]:
    pairs = [
        extremes[force]
        for result in results.values()
        for extremes in result.extremes.values()
    ]
    return max(high for high, _ in pairs), min(low for _, low in pairs)


@pytest.mark.parametrize("convention", ["", "convention axial=compression\n"])
def test_selected_combinations_have_the_extremes_of_the_envelope(
    tmp_path: Path, convention: str
) -> None:
    commands = (
        f"{convention}{NO_TEMPERATURE}\n# My note\n"
        "train T path=B1,B2 axles=20E3,30E3 spacing=1.5 steps=20\n"
        "envelope E G=1..1.35 Q=0..1.5 W=-1.5..1.5 T=0..1.2\n"
    )
    results = _run(tmp_path, commands)
    script, _ = relevant_script(commands, results)
    model = compile_commands(script)
    assert model["analysis"] == {"order": 2}
    assert "envelopes" not in model
    assert "trains" not in model
    assert "# My note" in script
    assert 1 < len(model["load_combinations"]) <= MAX_RELEVANT
    # With first-order theory, the combinations must reach the limits exactly.
    linear = _run(tmp_path, script.replace("order=2", "order=1"))
    for force in FORCES:
        wanted = _limits(results, force)
        assert _limits(linear, force) == pytest.approx(
            wanted, abs=0.02 + 0.005 * max(map(abs, wanted))
        ), force
    _run(tmp_path, script)


def test_resultant_moment_and_section_forces_are_found(tmp_path: Path) -> None:
    """The resultant of 3 and 4 is larger than each single moment of 4.5."""
    fixed = SIMPLE.replace("RY=false", "RY=false RX=true RZ=false").replace(
        "DZ=true", "DZ=true DY=true"
    )
    middle = "load point B1 position=5 direction"
    commands = (
        f"{fixed}{middle}=FZ value=3000 case=A\n{middle}=FY value=4000 case=A\n"
        f"{middle}=FZ value=4500 case=B\n{middle}=FY value=4500 case=C\n"
        "load node N2 direction=FX value=1000 case=D\n"
        "envelope E A|B|C=0..1 D=-1..1\n"
    )
    governing = _run(tmp_path, commands)["E"].governing
    found = {item.label: item for item in governing}
    moment = found["largest resultant moment of section S"]
    assert moment.value.startswith("12.500 kNm in beam B1 at 5 m")
    assert moment.factors["A"] == 1
    assert found["largest My"].factors["B"] == 1
    assert found["largest compression of section S"].value.startswith(
        "1.000 kN in beam B1 at 0 m"
    )
    assert found["largest compression of section S"].factors["D"] == -1
    assert found["largest tension of section S"].factors["D"] == 1
    assert "largest torsion of section S" not in found


def test_combinations_without_an_envelope(tmp_path: Path) -> None:
    commands = f"{SIMPLE}load point B1 position=5 direction=FZ value=1000 case=Q\n"
    commands += "".join(f"combination C{n} Q={n}\n" for n in range(1, 6))
    script, _ = relevant_script(commands, _run(tmp_path, commands))
    model = compile_commands(script)
    assert [item["id"] for item in model["load_combinations"]] == ["C5"]
    assert model["analysis"] == {"order": 2}


def test_second_order_removes_what_is_nowhere_extreme(tmp_path: Path) -> None:
    commands = (
        f"{TWO_SPANS}load point B1 position=4 direction=FZ value=1000 case=Q1\n"
        "load point B2 position=4 direction=FZ value=1000 case=Q2\n"
        "combination LEFT Q1=1\ncombination HALF Q1=0.5 Q2=0.5  # weak\n"
        "combination RIGHT Q2=1\ncombination BOTH Q1=1 Q2=1\nanalysis order=2\n"
    )
    script, notes = relevant_script(commands, _run(tmp_path, commands))
    kept = [item["id"] for item in compile_commands(script)["load_combinations"]]
    assert kept == ["LEFT", "RIGHT", "BOTH"]
    assert "Removed 1: HALF" in notes


def test_names_do_not_collide_and_the_limit_is_kept(tmp_path: Path) -> None:
    commands = (
        f"{SIMPLE}load node N2 direction=FX value=1000 case=T_10\n"
        "train T path=B1 axles=1E4 steps=20\n"
        "envelope E T=0..1 T_10=0..1\ncombination E_1 T_10=1\n"
    )
    results = _run(tmp_path, commands)
    script, _ = relevant_script(commands, results)
    model = compile_commands(script)
    assert {"T_10", "T_10_"} <= {load["case"] for load in model["loads"]}
    names = [item["id"] for item in model["load_combinations"]]
    assert names[:2] == ["E_1", "E_1_"]
    first = results["E"].governing[0]
    results["E"].governing = [
        type(first)(f"largest {n}", "1 kN", {"T_10": float(n)}) for n in range(1, 16)
    ]
    script, notes = relevant_script(commands, results)
    assert len(compile_commands(script)["load_combinations"]) == 1 + MAX_RELEVANT
    assert any("largest 15" in note for note in notes)


def test_temperature_cannot_be_exported(tmp_path: Path) -> None:
    commands = f"{SPATIAL}envelope E G=1 T=0..1\n"
    with pytest.raises(ValueError, match="first-order"):
        relevant_script(commands, _run(tmp_path, commands))


def test_the_other_sway_direction_is_selected(tmp_path: Path) -> None:
    """Beams can have their extremes where the whole structure has none."""
    frame = (
        "material M E=210E9 G=81E9 nu=0.3 rho=0\n"
        "section S A=0.01 I_yy=1E-4 I_zz=1E-4 I_T=1E-5\n"
        "node A x=0 z=0\nnode B x=0 z=-4\nnode C x=6 z=-4\nnode D x=6 z=0\n"
        "beam AB A B\nbeam BC B C\nbeam CD C D\n"
        "support A DX=true DZ=true RY=false\nsupport D DX=true DZ=true RY=false\n"
        "load node B direction=FX value=20000 case=W1\n"
        "load node C direction=FX value=-15000 case=W2\n"
        "load node B direction=FZ value=50000 case=G\n"
        "load node C direction=FZ value=50000 case=G\n"
    )
    envelope = f"{frame}envelope E G=1 W1|W2=0..1\n"
    sways = "combination L G=1 W2=1\ncombination R G=1 W1=1\ncombination N G=1\n"
    for commands in (envelope, frame + sways):
        results = _run(tmp_path, commands)
        script, _ = relevant_script(commands, results)
        linear = _run(tmp_path, script.replace("order=2", "order=1"))
        for beam in ("AB", "BC", "CD"):
            for force in ("N", "Vz", "My"):
                wanted = [
                    choose(r.extremes[beam][force][side] for r in results.values())
                    for side, choose in enumerate((max, min))
                ]
                found = [
                    choose(r.extremes[beam][force][side] for r in linear.values())
                    for side, choose in enumerate((max, min))
                ]
                # A combination without a force is not governing.
                for value, limit in zip(found, wanted, strict=True):
                    if abs(limit) >= 0.01:
                        assert value == pytest.approx(limit, abs=0.011), (beam, force)
