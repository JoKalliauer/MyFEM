# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-26

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-26 11:50 CET: Claude Opus 5.6: Tests construction stages with both solvers

"""Test construction stages against hand calculations and other load paths."""

import json
from pathlib import Path

import pytest
from sofistik_converter import convert_model

from myfem.beam_results import CombinationResult, read_beam_results
from myfem.en1990 import cover_case
from myfem.iq100_export import iq100_file
from myfem.pynite_export import CalculationError, generate_and_run
from myfem.relevant import relevant_script
from myfem.script import (
    compile_commands,
    delete_beam_from_script,
    delete_support_from_script,
    model_to_commands,
    split_beams_at_node,
)
from myfem.stages import stage_warnings
from myfem.stiff_export import stiff_file

SOLVERS = ("pynite", "analytic")
_VIEW = "model 2D xz x=right z=down\n"
_PROPERTIES = (
    "material S E=210E9 G=80E9 nu=0.3 rho=78500 alpha=1.2E-5\n"
    "section Q A=5E-3 I_yy=2E-4 I_zz=2E-2 I_T=2E-2\n"
)
EI = 210e9 * 2e-4
_TWO_SPANS = (
    "node A x=0 z=0\nnode B x=8 z=0\nnode C x=16 z=0\n"
    "beam AB A B\nbeam BC B C\n"
    "support A DX=true DZ=true RY=false\nsupport B DX=false DZ=true RY=false\n"
    "support C DX=false DZ=true RY=false\n"
)


def _text(commands: str, solver: str = "pynite") -> str:
    lines = [
        f"{line} material=S section=Q"
        if line.startswith("beam ") and "section=" not in line
        else line
        for line in commands.splitlines()
    ]
    analysis = "" if solver == "pynite" else f"analysis solver={solver}\n"
    return _VIEW + _PROPERTIES + "\n".join(lines) + "\n" + analysis


def _run(
    folder: Path, commands: str, solver: str = "pynite"
) -> dict[str, CombinationResult]:
    model = compile_commands(_text(commands, solver))
    path = folder / "model.json"
    path.write_text(json.dumps(model), encoding="utf-8")
    generate_and_run(path, folder / "model.py", folder / "model.out")
    return read_beam_results(folder / "model.out")


def _same(
    one: CombinationResult, two: CombinationResult, tolerance: float = 0.011
) -> None:
    """Compare everything, by default except for rounding in the last digit."""
    assert one.diagrams.keys() == two.diagrams.keys()
    assert one.reactions.keys() == two.reactions.keys()
    for node, forces in one.reactions.items():
        assert forces == pytest.approx(two.reactions[node], abs=tolerance)
    for beam, diagrams in one.diagrams.items():
        for name, samples in diagrams.items():
            for one_sample, other in zip(
                samples, two.diagrams[beam][name], strict=True
            ):
                assert one_sample == pytest.approx(other, abs=tolerance), (beam, name)
        for name, limits in one.extremes[beam].items():
            size = max(map(abs, limits))
            assert limits == pytest.approx(
                two.extremes[beam][name], abs=tolerance + 2e-4 * size
            ), (beam, name)
        relative = 1e-4 if tolerance < 0.02 else 2e-3
        for first, second in zip(
            one.deflections[beam], two.deflections[beam], strict=True
        ):
            assert first == pytest.approx(second, abs=1e-3, rel=relative)


@pytest.mark.parametrize("solver", SOLVERS)
def test_a_beam_that_is_extended_later(tmp_path: Path, solver: str) -> None:
    """The first span carries its load alone; only the second one acts on both."""
    results = _run(
        tmp_path,
        f"{_TWO_SPANS}load distributed AB direction=FZ value_start=1000 value_end=1000 "
        "case=G\nload distributed BC direction=FZ value_start=1000 value_end=1000 "
        "case=G\nstage S1 G=1\nstage S2 beams=BC\n",
        solver,
    )
    first, second = results["S1"], results["S2"]
    assert set(first.diagrams) == {"AB"}
    assert set(first.reactions) == {"A", "B"}
    assert first.extremes["AB"]["My"] == pytest.approx((8.0, 0.0), abs=0.006)
    # Span 1 alone: q L / 2 = 4. Then q L²/16 = 4 kNm above the middle support.
    assert [second.reactions[n][1] for n in "ABC"] == pytest.approx([-3.5, -9.0, -3.5])
    assert second.diagrams["AB"]["My"][-1][1] == pytest.approx(-4.0)
    # At x = 3.5 m: 3.5²/2
    assert second.extremes["AB"]["My"][0] == pytest.approx(6.125, abs=0.006)


@pytest.mark.parametrize("solver", SOLVERS)
def test_a_removed_prop_leaves_its_force(tmp_path: Path, solver: str) -> None:
    load = (
        "load distributed AB direction=FZ value_start=1000 value_end=1000 case=G\n"
        "load distributed BC direction=FZ value_start=1000 value_end=1000 case=G\n"
    )
    results = _run(
        tmp_path,
        f"{_TWO_SPANS}{load}stage propped G=1\nstage free removed_supports=B\n",
        solver,
    )
    assert results["propped"].reactions["B"][1] == pytest.approx(-10.0)
    free = results["free"]
    assert set(free.reactions) == {"A", "C"}
    assert free.reactions["A"][1] == pytest.approx(-8.0)
    # Like a beam that was never propped: q L²/8 and 5 q L^4 / (384 EI)
    assert free.diagrams["AB"]["My"][-1][1] == pytest.approx(32.0)
    deflection = 5 * 1000 * 16**4 / (384 * EI) * 1000
    assert free.deflections["AB"][-1][3] == pytest.approx(deflection, rel=1e-4)


@pytest.mark.parametrize("solver", SOLVERS)
def test_a_new_beam_joins_the_displaced_one(tmp_path: Path, solver: str) -> None:
    """The cantilever is bent when the new beam comes; the far end starts at 0."""
    results = _run(
        tmp_path,
        "node A x=0 z=0\nnode B x=4 z=0\nnode C x=6 z=0\nbeam AB A B\nbeam BC B C\n"
        "support A DX=true DZ=true RY=true\n"
        "load node B direction=FZ value=10000 case=P\n"
        "load node C direction=FZ value=3000 case=Q\n"
        "stage S1 P=1\nstage S2 beams=BC\nstage S3 Q=1\nstage S4 Q=0\n",
        solver,
    )
    before = 10000 * 4**3 / (3 * EI) * 1000
    second = results["S2"]
    assert second.deflections["AB"][-1][3] == pytest.approx(before, rel=1e-4)
    assert second.deflections["BC"][0][3] == pytest.approx(before, rel=1e-4)
    assert second.deflections["BC"][10][3] == pytest.approx(before / 2, rel=1e-4)
    assert second.deflections["BC"][-1][3] == pytest.approx(0.0, abs=1e-6)
    assert second.extremes["BC"]["My"] == (0.0, 0.0)
    third = results["S3"]
    tip = 3000 * 6**3 / (3 * EI) * 1000
    assert third.deflections["BC"][-1][3] == pytest.approx(tip, rel=1e-4)
    assert third.diagrams["AB"]["My"][0][1] == pytest.approx(-40 - 18)
    _same(results["S4"], second)  # A load that goes leaves nothing.


@pytest.mark.parametrize("solver", SOLVERS)
def test_loads_follow_the_beams(tmp_path: Path, solver: str) -> None:
    """Self-weight acts on later beams, too, and goes with removed ones."""
    weight = 78500 * 5e-3 / 1000
    results = _run(
        tmp_path,
        f"{_TWO_SPANS}load self_weight case=G\n"
        "stage S1 G=1\nstage S2 beams=BC G=1.35\nstage S3 removed_beams=BC\n",
        solver,
    )
    totals = [
        -sum(forces[1] for forces in results[name].reactions.values())
        for name in ("S1", "S2", "S3")
    ]
    assert totals == pytest.approx(
        [8 * weight, 16 * 1.35 * weight, 8 * 1.35 * weight], abs=0.016
    )
    assert results["S3"].extremes["AB"]["My"][0] == pytest.approx(
        1.35 * weight * 8, abs=0.011
    )


@pytest.mark.parametrize("solver", SOLVERS)
def test_a_support_that_is_jacked_later(tmp_path: Path, solver: str) -> None:
    results = _run(
        tmp_path,
        "node A x=0 z=0\nnode B x=4 z=0\nbeam AB A B\n"
        "support A DX=true DZ=true RY=true\n"
        "support B DX=false DZ=true RY=false u_DZ=-0.01\n"
        "load node B direction=FZ value=10000 case=P\nstage S1 P=1\n"
        "stage S2 supports=B\nstage S3\n",
        solver,
    )
    assert set(results["S1"].reactions) == {"A"}
    lift = 3 * EI * 0.01 / 4**3 / 1000
    assert results["S2"].reactions["B"][1] == pytest.approx(-lift, abs=0.006)
    before = 10000 * 4**3 / (3 * EI) * 1000
    assert results["S2"].deflections["AB"][-1][3] == pytest.approx(
        before - 10, rel=1e-4
    )
    _same(results["S3"], results["S2"])


# Bedding, an inclined support, a hinge, temperature, and all kinds of loads
_FRAME = (
    "node A x=0 z=0\nnode B x=0 z=-4\nnode C x=5 z=-5\nnode D x=9 z=-4\nnode E x=9 z=0\n"
    "beam AB A B bedding_Dz=1e6\nbeam BC B C\nbeam CD C D release_end=Ry\nbeam ED E D\n"
    "beam BD B D\nsupport A DX=true DZ=true RY=true\n"
    "support E DX=false DZ=true RY=true rotate_RY=0.2\n"
    "load distributed BC direction=FZ value_start=2000 value_end=9000 position_start=1 "
    "position_end=4 case=G\nload point CD direction=FX value=7000 position=1.5 case=G\n"
    "load node B direction=FX value=6000 case=G\n"
    "load temperature BD uniform=20 gradient_z=40 case=T\n"
    "load distributed ED direction=Fz value_start=1000 value_end=3000 case=G\n"
)


def test_removal_does_not_depend_on_the_path(tmp_path: Path) -> None:
    """All at once and one beam removed: the same as without it from the start."""
    for solver in SOLVERS:
        staged = _run(
            tmp_path, f"{_FRAME}stage S1 G=1.2 T=1\nstage S2 removed_beams=BD\n", solver
        )
        without = "\n".join(line for line in _FRAME.splitlines() if " BD" not in line)
        direct = _run(tmp_path, f"{without}\ncombination C G=1.2\n", solver)
        _same(staged["S2"], direct["C"])


@pytest.mark.parametrize("bedded", (False, True))
def test_both_solvers_agree(tmp_path: Path, bedded: bool) -> None:
    """Exactly without bedding.

    PyNite represents bedding by springs at the nodes of short elements. With and
    without stages, its error falls to a quarter whenever the elements are halved,
    towards the analytical value. It is 0.046 here, plus rounding.
    """
    frame = _FRAME if bedded else _FRAME.replace(" bedding_Dz=1e6", "")
    commands = (
        f"{frame}stage S1 G=1\nstage S2 beams=CD,ED supports=E T=0.5\n"
        "stage S3 beams=BD G=1.35 T=1\nstage S4 removed_beams=BD\n"
    )
    results = [_run(tmp_path, commands, solver) for solver in SOLVERS]
    assert list(results[0]) == ["S1", "S2", "S3", "S4"]
    for name in results[0]:
        _same(results[0][name], results[1][name], 0.06 if bedded else 0.011)


def test_one_stage_is_a_combination(tmp_path: Path) -> None:
    """With what only PyNite supports: springs, offsets, and varying sections."""
    results = _run(
        tmp_path,
        "section R A=9E-3 I_yy=5E-4 I_zz=2E-2 I_T=2E-2\n"
        "node A x=0 z=0\nnode B x=4 z=0\nnode C x=4.2 z=0\nnode D x=9 z=0\n"
        "beam AB A B section_end=R offset_end=0,0,0.3\n"
        "beam CD C D k_start_Ry=4e6\nspring S1 B C k_DX=5e7 k_DZ=4e7 k_RY=3e7\n"
        "support A DX=true DZ=true RY=true\nsupport D DX=true DZ=true RY=false k_RY=2e6\n"
        "load self_weight case=G\nload point AB direction=FZ value=9000 position=1 case=G\n"
        "load prestress AB value=20000 case=G\n"
        "combination C G=1.35\nstage S G=1.35\n",
    )
    _same(results["S"], results["C"])


def test_an_offset_beam_can_be_removed(tmp_path: Path) -> None:
    beams = (
        "node A x=0 z=0\nnode B x=6 z=0\nbeam AB A B\n"
        "support A DX=true DZ=true RY=true\nsupport B DX=true DZ=true RY=false\n"
        "load distributed AB direction=FZ value_start=5000 value_end=5000 case=G\n"
    )
    staged = _run(
        tmp_path,
        f"{beams}node C x=6 z=3\nbeam CB C B offset_end=-0.4,0,0.2\n"
        "support C DX=true DZ=true RY=true\n"
        "load point CB direction=FX value=8000 position=1 case=G\n"
        "stage S1 G=1\nstage S2 removed_beams=CB\n",
    )
    direct = _run(tmp_path, f"{beams}combination C G=1\n")
    _same(staged["S2"], direct["C"])


@pytest.mark.parametrize("solver", SOLVERS)
def test_an_unstable_stage_is_reported(tmp_path: Path, solver: str) -> None:
    with pytest.raises(CalculationError, match="Stage S2.*unstable"):
        _run(
            tmp_path,
            f"{_TWO_SPANS}load self_weight case=G\nstage S1 G=1\n"
            "stage S2 removed_supports=B,C\n",
            solver,
        )


def test_combinations_are_still_calculated_and_marked(tmp_path: Path) -> None:
    commands = (
        f"{_TWO_SPANS}load self_weight case=G\nload node B direction=FX value=1 case=W\n"
        "combination C G=1\nstage S1 G=1 X=2\nstage S2 beams=BC\n"
    )
    assert list(_run(tmp_path, commands)) == ["C", "S1", "S2"]
    warnings = stage_warnings(compile_commands(_text(commands)))
    assert [text.split(":")[0].split(",")[0] for text in warnings] == [
        "The stages contain X",
        "The load case W acts in no stage.",
        "C",
    ]


@pytest.mark.parametrize(
    ("commands", "message"),
    [
        ("stage S1 beams=XY", "unknown beam 'XY'"),
        ("stage S1 supports=X", "unknown support 'X'"),
        ("stage S1\nstage S1", "Duplicate|another stage|S1"),
        ("stage S1 beams=AB\nstage S2 beams=AB", "built more than once"),
        ("stage S1 removed_beams=AB", "not built before"),
        (
            "stage S1\nstage S2 beams=BC\nstage S3 beams=AB removed_beams=AB",
            "not built",
        ),
        (
            "stage S1 beams=AB\nstage S2 beams=BC\nstage S3 removed_beams=AB,BC",
            "no beams",
        ),
        ("stage S1 supports=C\nstage S2 beams=BC", "no beam reaches it"),
        ("combination S1 default=1\nstage S1 default=1", "has the name"),
        ("stage S1\nanalysis order=2", "first-order analysis"),
        ("stage S1\nanalysis buckling=2", "need a load combination"),
        ("stage", "stage syntax"),
        ("stage S1 G=a", "G"),
    ],
)
def test_wrong_stages_are_explained(commands: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        compile_commands(_text(f"{_TWO_SPANS}{commands}\n"))


def test_scripts_keep_their_stages() -> None:
    text = _text(
        f"{_TWO_SPANS}load self_weight case=G\n"
        "stage S1 G=1  # first\nstage S2 beams=BC supports=C G=1.35\n"
        "stage S3 removed_supports=B\n"
    )
    model = compile_commands(text)
    assert compile_commands(model_to_commands(model))["stages"] == model["stages"]
    split = split_beams_at_node(text, "node M x=12 z=0", ["BC"])
    built = compile_commands(split)["stages"][1]["beams"]
    assert len(built) == 2
    assert set(built) < {beam["id"] for beam in compile_commands(split)["beams"]}
    assert (
        "beams"
        not in compile_commands(
            delete_beam_from_script(text.replace("supports=C ", ""), "BC")
        )["stages"][1]
    )
    without = compile_commands(delete_support_from_script(text, "B"))["stages"]
    assert "removed_supports" not in without[2]


def test_second_order_export_needs_a_combination() -> None:
    script = _text(
        f"{_TWO_SPANS}load node B direction=FX value=1 case=G\nstage S G=1\n"
    )
    with pytest.raises(ValueError, match="stages"):
        relevant_script(script, {})


def test_a_new_load_adds_no_combination_to_stages() -> None:
    script = "load node B direction=FX value=1 case=G\nstage S G=1"
    assert cover_case(script, "G") == (script, True)
    assert cover_case(script, "Q") == (script, False)


def test_other_programs_get_no_stages() -> None:
    """Their files would silently contain the complete structure."""
    commands = f"{_TWO_SPANS}load node B direction=FZ value=1 case=G\n"
    combined = compile_commands(_text(f"{commands}combination C G=1\nstage S G=1\n"))
    for export in (
        lambda: iq100_file(combined, combined["load_combinations"][0]),
        lambda: stiff_file(combined, combined["load_combinations"][0]),
        lambda: convert_model(combined),
    ):
        with pytest.raises(ValueError, match="(?i)construction stages"):
            export()
