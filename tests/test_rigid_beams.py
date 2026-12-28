# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-28

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-28 23:47 CET: Claude Opus 5.6: Checks rigid beams with closed solutions

"""Beams with infinite EA, GA, EI, or GI_T, compared with closed solutions."""

import math
from pathlib import Path

import pytest
from test_analytic import BEAM, EI, FIXED, PROPERTIES, SIMPLE, UNIFORM, L, Q, _solved

from myfem.abaqus_export import abaqus_text
from myfem.analytic import AnalyticError
from myfem.beam_results import read_beam_results
from myfem.iq100_export import held_in_plane
from myfem.pynite_export import generate_and_run
from myfem.script import compile_commands, model_to_commands, write_commands
from myfem.stiff_export import stiff_file
from myfem.stiffness import beam_stiffness

ALL = "EA,GA,EI,GI_T"
CLAMPED = f"{FIXED}support B DX=true DZ=true RY=true\n"
# A frame with clamped columns AB and DC of 4 m and a beam BC of 6 m
FRAME = (
    PROPERTIES + "node A x=0 z=0\nnode B x=0 z=-4\nnode C x=6 z=-4\nnode D x=6 z=0\n"
    "beam AB A B material=M section=S rigid=EA\n"
    "beam BC B C material=M section=S rigid=EA,EI\n"
    "beam DC D C material=M section=S rigid=EA\n"
    "support A DX=true DZ=true RY=true\nsupport D DX=true DZ=true RY=true\n"
    "load node B direction=FX value=20000 case=default\n"
)


def _rigid(script: str, parts: str) -> str:
    return script.replace("section=S\n", f"section=S rigid={parts}\n")


def test_rigid_beam_does_not_deform() -> None:
    frame = _solved(
        f"{_rigid(FIXED, ALL)}{UNIFORM}"
        "load node B direction=FX value=5000 case=default\n"
        "load node B direction=MX value=7000 case=default\n"
    )
    flexible = _solved(f"{FIXED}{UNIFORM}")
    assert abs(frame.state("AB", L)[:6]).max() < 2e-6 * flexible.state("AB", L)[2]
    assert frame.state("AB", 0)[[6, 8, 9, 10]] == pytest.approx(
        [5000, Q * L, 7000, -Q * L**2 / 2]
    )


def test_each_stiffness_is_separate() -> None:
    script = f"{FIXED}load node B direction=FX value=5000 case=default\n{UNIFORM}"
    script = script.replace("section=S\n", "section=V\n")
    free = _solved(script).state("AB", L)
    bending = Q * L**4 / (8 * 210e9 * 2e-4)
    shear = Q * L**2 / 2 / (81e9 * 0.004)
    assert free[2] == pytest.approx(bending + shear)
    for part, along, across in (
        ("EA", 0, bending + shear),
        ("GA", free[0], bending),
        ("EI", free[0], shear),
        ("GA,EI", free[0], 0),
    ):
        moved = _solved(script.replace("section=V\n", f"section=V rigid={part}\n"))
        state = moved.state("AB", L)
        assert state[0] == pytest.approx(along, abs=1e-10)
        assert state[2] == pytest.approx(across, rel=2e-5, abs=1e-7)


@pytest.mark.parametrize("parts", ["EA", "EI", "EA,EI", ALL])
def test_forces_of_a_rigid_beam_held_at_both_ends(parts: str) -> None:
    # The limit of large stiffnesses, although equilibrium alone does not give it
    frame = _solved(
        f"{_rigid(CLAMPED, parts)}{UNIFORM}"
        "load point AB direction=FX value=9000 position=2 case=default\n"
    )
    assert frame.state("AB", 0)[[6, 10]] == pytest.approx([6000, -Q * L**2 / 12])
    assert frame.state("AB", L / 2)[10] == pytest.approx(Q * L**2 / 24)


def test_frame_with_rigid_beam() -> None:
    frame = _solved(FRAME)
    assert frame.displacement("B")[0] == pytest.approx(2e4 * 4**3 / (24 * EI), rel=1e-5)
    assert frame.displacement("C")[0] == pytest.approx(frame.displacement("B")[0])
    assert frame.reaction("A")[[0, 2, 4]] == pytest.approx(
        [-1e4, 2e4 / 3, 2e4], rel=1e-5
    )


def test_example_in_the_documentation() -> None:
    path = Path(__file__).parents[1] / "docs" / "examples" / "rigid_beam.mfs"
    frame = _solved(path.read_text(encoding="utf-8"))
    assert frame.displacement("C")[0] == pytest.approx(2.54e-3, rel=1e-3)


def test_frame_with_rigid_beam_in_second_order_theory() -> None:
    push = "".join(
        f"load node {node} direction=FZ value=300000 case=default\n" for node in "BC"
    )
    frame = _solved(f"{FRAME}{push}analysis order=2\n")
    # Both columns together: the horizontal load changes their axial forces oppositely.
    argument = 4 * math.sqrt(3e5 / EI)
    sway = 1e4 * (2 * math.tan(argument / 2) / argument - 1) * 4 / 3e5
    assert frame.displacement("B")[0] == pytest.approx(sway, rel=1e-4)


def test_rigid_column_on_a_spring_buckles_at_its_critical_load() -> None:
    height, spring = 4.0, 4e5
    script = (
        f"{PROPERTIES}node A x=0 z=0\nnode B x=0 z=-{height}\n"
        f"beam AB A B material=M section=S rigid={ALL}\n"
        f"support A DX=true DZ=true RY=false k_RY={spring}\nanalysis order=2\n"
        "load node B direction=FX value=1000 case=default\n"
        "load node B direction=FZ value={} case=default\n"
    )
    critical = spring / height
    moved = _solved(script.format(critical / 2)).displacement("B")[0]
    assert moved == pytest.approx(1000 * height**2 / (spring / 2), rel=1e-5)
    with pytest.raises(AnalyticError, match="critical load"):
        _solved(script.format(1.001 * critical))


@pytest.mark.parametrize("factor", [0.999, 1.001, 2.25, 4.5])
def test_critical_load_of_a_beam_that_keeps_its_length(factor: float) -> None:
    load = factor * math.pi**2 * EI / L**2
    script = (
        f"{_rigid(SIMPLE, 'EA')}analysis order=2\n"
        f"load node B direction=FX value=-{load} case=default\n"
    )
    if factor < 1:
        assert _solved(script).state("AB", 1)[6] == pytest.approx(-load)
    else:
        with pytest.raises(AnalyticError, match="critical load"):
            _solved(script)


@pytest.mark.parametrize("factor", [0.2, 1.0, 2.25, 3.0, 3.99, 4.01])
def test_clamped_beam_that_keeps_its_length(factor: float) -> None:
    # It buckles at four times the load of a hinged beam.
    load = factor * math.pi**2 * EI / L**2
    script = (
        f"{_rigid(CLAMPED, 'EA')}analysis order=2\n".replace("B DX=true", "B DX=false")
        + f"{UNIFORM}load node B direction=FX value=-{load} case=default\n"
    )
    if factor > 4:
        with pytest.raises(AnalyticError, match="critical load"):
            _solved(script)
        return
    half = L / 2 * math.sqrt(load / EI)
    expected = -Q * L**2 / 4 * (1 - half / math.tan(half)) / half**2
    assert _solved(script).state("AB", 0)[10] == pytest.approx(expected, rel=1e-4)


@pytest.mark.parametrize(
    ("script", "possible"),
    [
        (f"{_rigid(FIXED, 'EA')}load temperature AB uniform=20 case=default\n", True),
        (
            f"{_rigid(CLAMPED, 'EA')}load temperature AB uniform=20 case=default\n",
            False,
        ),
        (_rigid(SIMPLE, ALL).replace("B DX=false", "B u_DZ=0.01 DX=false"), True),
        (_rigid(CLAMPED, "EI").replace("B DX=true", "B u_DZ=0.01 DX=true"), False),
        (_rigid(CLAMPED, "EA").replace("B DX=true", "B u_DZ=0.01 DX=true"), True),
    ],
)
def test_imposed_displacements_must_be_possible(script: str, possible: bool) -> None:
    if possible:
        _solved(f"{script}{UNIFORM}")
    else:
        with pytest.raises(AnalyticError, match="is rigid, but"):
            _solved(f"{script}{UNIFORM}")


@pytest.mark.parametrize("order", [1, 2])
def test_mechanisms_of_rigid_beams_are_rejected(order: int) -> None:
    script = f"{_rigid(BEAM, ALL)}support A DX=true DZ=true RY=false\n"
    with pytest.raises(AnalyticError, match="can move freely"):
        _solved(f"{script}{UNIFORM}analysis order={order}\n")


def test_calculate_chooses_the_analytical_solver(tmp_path: Path) -> None:
    paths = [tmp_path / f"m.{suffix}" for suffix in ("json", "py", "out")]
    write_commands(FRAME, paths[0])
    generate_and_run(*paths)
    result = next(iter(read_beam_results(paths[2]).values()))
    assert dict(result.diagrams["AB"]["My"])[0] == pytest.approx(-20, abs=1e-3)


def test_option_is_checked_and_kept() -> None:
    model = compile_commands(_rigid(SIMPLE, "EI,EA"))
    assert model["beams"][0]["rigid"] == ["EA", "EI"]
    assert compile_commands(model_to_commands(model))["beams"] == model["beams"]
    for extra, message in (
        ("rigid=EA,EA", "once"),
        ("rigid=E", "accepts each of EA, GA, EI, GI_T"),
        ("rigid=EA\nanalysis solver=pynite", "PyNite does not support"),
        ("rigid=EA\nanalysis order=3", "does not support rigid beams"),
        ("rigid=EA\nanalysis buckling=1", "buckling"),
    ):
        with pytest.raises(ValueError, match=message):
            compile_commands(SIMPLE.replace("section=S\n", f"section=S {extra}\n"))


def test_exports_do_not_lose_rigid_beams() -> None:
    model = compile_commands(f"{_rigid(SIMPLE, 'EA')}{UNIFORM}")
    with pytest.raises(ValueError, match="rigid of beam 'AB'"):
        held_in_plane(model)
    with pytest.raises(ValueError, match="rigid beams"):
        beam_stiffness(model, "AB", "local")
    with pytest.raises(ValueError, match="rigid is not exported"):
        abaqus_text(model)
    with pytest.raises(ValueError, match="rigid is not exported"):
        stiff_file(model, model["load_combinations"][0])
