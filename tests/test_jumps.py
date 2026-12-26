# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-26

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-26 19:57 CET: Claude Opus 5.6: Checks jumps, kinks, and beam ends that slide across the axis

"""Jumps and kinks in beams, and the moment of the axial force where beams slide.

The references solve the differential equation of a beam on their own.
"""

from pathlib import Path

import numpy as np
import pytest
from scipy.linalg import expm

from myfem.beam_results import CombinationResult, read_beam_results
from myfem.iq100_export import iq100_file
from myfem.pynite_export import generate_and_run
from myfem.script import (
    compile_commands,
    model_to_commands,
    split_beams_at_node,
    write_commands,
)
from myfem.stiff_export import stiff_file
from myfem.transform import scale_objects

EI, LENGTH, LOAD = 210e9 * 1e-5, 5.0, 4000.0
PROPERTIES = (
    "material M E=210E9 G=81E9 nu=0.3 rho=0\n"
    "section S A=0.01 I_yy=1E-5 I_zz=2E-5 I_T=1E-5\n"
)
BEAM = (
    f"{PROPERTIES}node A x=0 z=0\nnode B x={LENGTH} z=0\nbeam AB A B {{ends}}\n"
    "support A DX=true DZ=true RY=true\nsupport B DX=false DZ=true RY=true\n"
    f"load distributed AB value_start={LOAD} value_end={LOAD}\n"
)
SPATIAL = (
    "material M E=210E9 G=81E9 nu=0.3 rho=0\n"
    "section S A=0.01 I_yy=2E-4 I_zz=1E-4 I_T=5E-5 A_Vy=0.004 A_Vz=0.003\n"
    "node A x=0 y=0 z=0\nnode B x=0 y=0 z=-4\nnode C x=5 y=1 z=-4\n"
    "node D x=5 y=4 z=0\n"
    "beam AB A B\nbeam BC B C {ends}\nbeam CD C D\n"
    "support A DX=true DY=true DZ=true RX=true RY=true RZ=true\n"
    "support D DX=true DY=true DZ=true RX=true RY=false RZ=true\n"
    "load point BC direction=FZ value=10000 position=2 case=P\n"
    "load distributed BC direction=FZ value_start=5000 value_end=9000 case=P\n"
)
JUMPS = "".join(
    f"load jump BC direction={dof} value={value} position={position} case=J\n"
    for dof, value, position in (
        ("Dx", 0.003, 1.7),
        ("Dy", 0.01, 1.7),
        ("Dz", 0.01, 3.1),
        ("Rx", 0.01, 1.7),
        ("Ry", 0.01, 1.7),
        ("Rz", -0.01, 2.6),
    )
)


def _calculate(folder: Path, commands: str) -> CombinationResult:
    folder.mkdir()
    paths = [folder / f"m.{suffix}" for suffix in ("json", "py", "out")]
    write_commands(commands, paths[0])
    generate_and_run(*paths)
    return next(iter(read_beam_results(paths[2]).values()))


def _end_moments(
    compression: float, jump: float = 0, kink: float = 0, *, slides: bool = False
) -> tuple[float, float]:
    """Return the moments in kNm at the ends of the loaded beam, clamped at both.

    The deflection w follows from -EI w'' = m + v x - q x^2 / 2 + P w. The values m and
    v make the right end horizontal, and keep it at its height or free of transverse
    force. The jump and the kink act at 2 m.
    """
    # The state is w, w', x^2 / 2, x, and 1.
    unknown, load = np.zeros((5, 5)), np.zeros((5, 5))
    unknown[0, 1] = unknown[2, 3] = unknown[3, 4] = 1
    unknown[1, 0], load[1, 2] = -compression / EI, LOAD / EI
    start = np.array([0, 0, 0, 0, 1.0])

    def end(m: float, v: float, q: float, step: float) -> np.ndarray:
        rates = unknown + q * load
        rates[1, 3], rates[1, 4] = -v / EI, -m / EI
        state = expm(2 * rates) @ start
        # A positive rotation about y lowers the slope of w.
        state[:2] += step * np.array([jump, -kink])
        return (expm((LENGTH - 2) * rates) @ state)[:2]

    if slides:
        v = LOAD * LENGTH
        m = -end(0, v, 1, 1)[1] / end(1, 0, 0, 0)[1]
        # The moment on the support does not contain P w, because the end can slide.
        return m / 1e3, (m + v * LENGTH - LOAD * LENGTH**2 / 2) / 1e3
    matrix = np.column_stack([end(1, 0, 0, 0), end(0, 1, 0, 0)])
    m, v = np.linalg.solve(matrix, -end(0, 0, 1, 1))
    return m / 1e3, (m + v * LENGTH - LOAD * LENGTH**2 / 2) / 1e3


@pytest.mark.parametrize(
    ("direction", "value", "loads"),
    [("Dz", 0.02, {"jump": 0.02}), ("Ry", 0.01, {"kink": 0.01})],
)
@pytest.mark.parametrize("compression", [0.0, 3e5, -3e5])
def test_jump_agrees_with_the_differential_equation(
    tmp_path: Path, direction: str, value: float, loads: dict, compression: float
) -> None:
    commands = (
        f"{BEAM.format(ends='')}load jump AB direction={direction} value={value} "
        f"position=2\nload node B direction=FX value={-compression} case=default\n"
    )
    expected = _end_moments(compression, **loads)
    solvers = ["analytic"] if compression else ["analytic", "pynite"]
    for solver in solvers:
        order = 2 if compression else 1
        text = f"{commands}analysis order={order} solver={solver}\n"
        moments = _calculate(tmp_path / solver, text).diagrams["AB"]["My"]
        assert (moments[0][1], moments[-1][1]) == pytest.approx(expected, abs=0.011)


@pytest.mark.parametrize("compression", [3e5, -3e5])
def test_axial_force_turns_the_support_of_a_sliding_end(
    tmp_path: Path, compression: float
) -> None:
    text = (
        f"{BEAM.format(ends='release_end=Dz')}"
        f"load node B direction=FX value={-compression} case=default\n"
        "analysis order=2 solver=analytic\n"
    )
    left, right = _end_moments(compression, slides=True)
    result = _calculate(tmp_path / "a", text)
    moments = result.diagrams["AB"]["My"]
    down = result.deflections["AB"][-1][3] / 1000
    assert moments[0][1] == pytest.approx(left, abs=0.011)
    # Inside the beam, the moment also contains the axial force times the deflection.
    assert moments[-1][1] == pytest.approx(right + compression * down / 1e3, abs=0.011)


def test_sliding_end_agrees_with_large_deformation(tmp_path: Path) -> None:
    text = (
        f"{PROPERTIES}node A x=0 z=0\nnode B x=2.5 z=0\nnode C x=5 z=0\n"
        "beam AB A B release_end=Dz\nbeam BC B C\n"
        "support A DX=true DZ=true RY=true\nsupport C DX=false DZ=true RY=true\n"
        "load distributed AB value_start=100 value_end=100\n"
        "load node C direction=FX value=-50000 case=default\n"
    )
    second, third = (
        _calculate(
            tmp_path / str(order), f"{text}analysis order={order} solver=analytic\n"
        )
        for order in (2, 3)
    )
    for beam in ("AB", "BC"):
        for index in (0, -1):
            assert second.diagrams[beam]["My"][index][1] == pytest.approx(
                third.diagrams[beam]["My"][index][1], abs=0.011
            )


@pytest.mark.parametrize("ends", ["", "release_end=Ry", "k_end_Ry=5E6 k_start_Dz=2E7"])
def test_all_solvers_agree_about_jumps_in_space(tmp_path: Path, ends: str) -> None:
    model = SPATIAL.format(ends=ends) + JUMPS
    outputs = [
        _calculate(tmp_path / name, model + end)
        for name, end in (
            ("pynite", "combination 1 P=1 J=1.5\n"),
            ("analytic", "combination 1 P=1 J=1.5\nanalysis solver=analytic\n"),
            ("envelope", "envelope 1 P=1 J=1.5\n"),
        )
    ]
    pynite, analytic, envelope = outputs
    for beam, diagrams in pynite.diagrams.items():
        for name in diagrams:
            for other in (analytic, envelope):
                # At a jump, a file can hold one or both sides.
                assert pynite.extremes[beam][name] == pytest.approx(
                    other.extremes[beam][name], abs=0.03
                ), (beam, name)
        for one, other in zip(
            pynite.deflections[beam], analytic.deflections[beam], strict=True
        ):
            assert one == pytest.approx(other, abs=5e-3)
    assert pynite.extremes["BC"]["My"] != pytest.approx((0, 0), abs=1)


def test_free_beam_moves_without_forces(tmp_path: Path) -> None:
    text = (
        f"{PROPERTIES}node A x=0 z=0\nnode B x=5 z=0\nbeam AB A B\n"
        "support A DX=true DZ=true RY=true\n"
        "load jump AB direction=Dz value=0.02 position=2\n"
        "load jump AB direction=Ry value=0.01 position=3\n"
    )
    result = _calculate(tmp_path / "a", text)
    assert result.extremes["AB"]["My"] == pytest.approx((0, 0), abs=0.001)
    # The kink about y raises the part behind it, because z points down.
    assert result.deflections["AB"][-1][3] == pytest.approx(20 - 10 * 2, abs=1e-3)
    assert result.deflections["AB"][0][3] == pytest.approx(0, abs=1e-3)


def test_scaled_beams_move_their_jumps() -> None:
    commands = (
        f"{BEAM.format(ends='')}load jump AB direction=Dz value=0.02 position=2\n"
    )
    text = scale_objects(commands, [], ["AB"], (3.0, 1.0, 1.0), (0, 0, 0)).text
    jump = compile_commands(text)["loads"][-1]
    assert (jump["position"], jump["value"]) == (6, 0.02)


def test_commands_and_divided_beams_keep_jumps() -> None:
    commands = (
        f"{BEAM.format(ends='')}load jump AB direction=Dz value=0.02 position=2\n"
        "combination C default=1\n"
    )
    model = compile_commands(commands)
    assert compile_commands(model_to_commands(model)) == model
    for place, beam, position in ((1, -1, 1), (4, 0, 2)):
        text = split_beams_at_node(commands, f"node C x={place} z=0", ["AB"])
        parts = compile_commands(text)
        jump = next(load for load in parts["loads"] if load["type"] == "beam_jump")
        assert (jump["beam"], jump["position"]) == (
            parts["beams"][beam]["id"],
            position,
        )


@pytest.mark.parametrize(
    ("ends", "more", "message"),
    [
        ("", "load jump AB direction=FZ value=1 position=1", "direction from Dx"),
        ("", "load jump AB direction=Dz value=1 position=9", "length|position|outside"),
        ("", "load jump AB direction=Dz value=1", "position"),
        ("", "load jump XX direction=Dz value=1 position=1", "Unknown beam"),
        ("tension_only=true", "{jump}", "cannot have a jump"),
        ("section_end=T", "{jump}", "varying cross section"),
        ("bedding_DZ=1E6", "{jump}", "solver=analytic"),
        ("", "{jump}\nanalysis order=2", "solver=analytic"),
        ("", "{jump}\nanalysis order=3", "jumps in beams"),
        ("release_end=Dz", "analysis order=2", "solver=analytic"),
        ("k_end_Dz=1E6", "analysis order=2", "solver=analytic"),
        ("k_end_Dz=1E6", "analysis buckling=1", "critical loads could be too large"),
    ],
)
def test_impossible_jumps_are_explained(ends: str, more: str, message: str) -> None:
    jump = "load jump AB direction=Dz value=0.01 position=2"
    text = (
        "section T A=0.02 I_yy=2E-5 I_zz=3E-5 I_T=2E-5\n"
        + BEAM.format(ends=f"material=M section=S {ends}")
        + more.format(jump=jump)
    )
    with pytest.raises(ValueError, match=f"(?i){message}"):
        compile_commands(text)


def test_exports_refuse_jumps() -> None:
    model = compile_commands(
        f"{BEAM.format(ends='')}load jump AB direction=Dz value=0.02 position=2\n"
    )
    combination = model["load_combinations"][0]
    with pytest.raises(ValueError, match="jump of beam 'AB'"):
        iq100_file(model, combination)
    with pytest.raises(ValueError, match="(?i)jumps and kinks"):
        stiff_file(model, combination)
