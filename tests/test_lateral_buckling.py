# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 00:06 CET: Claude Opus 5.6: Checks lateral-torsional and torsional buckling

"""Lateral-torsional buckling against closed-form and published solutions."""

import json
import math
from pathlib import Path

import pytest

from myfem.buckling_results import BucklingResult, read_buckling_results
from myfem.pynite_export import generate_and_run
from myfem.script import (
    compile_commands,
    model_to_commands,
    split_beams_at_node,
    write_model,
)

# IPE 300
E, G = 210e9, 80.77e9
A, I_YY, I_ZZ, I_T, I_W = 0.00538, 8.356e-5, 6.038e-6, 2.007e-7, 1.259e-7
MATERIAL = f"material steel E={E} G={G} nu=0.3 rho=78500\n"
IPE300 = f"{MATERIAL}section S A={A} I_yy={I_YY} I_zz={I_ZZ} I_T={I_T} I_w={I_W}\n"
LENGTH = 6.0
FORK = (
    f"node N1 x=0 z=0\nnode N2 x={LENGTH} z=0\nbeam B1 N1 N2\n"
    "support N1 DX=true DY=true DZ=true RX=true RY=false RZ=false\n"
    "support N2 DX=false DY=true DZ=true RX=true RY=false RZ=false\n"
)
EULER_WEAK = math.pi**2 * E * I_ZZ / LENGTH**2


def _run(tmp_path: Path, commands: str) -> BucklingResult:
    script = tmp_path / "model.mfs"
    script.write_text(commands, encoding="utf-8")
    write_model(script, tmp_path / "model.json")
    output = tmp_path / "model.out"
    generate_and_run(tmp_path / "model.json", tmp_path / "model.py", output)
    (result,) = read_buckling_results(output)
    return result


def _critical_moment(c1: float, c2_height: float = 0.0) -> float:
    """Return the usual three-factor formula for doubly symmetric sections."""
    root = math.sqrt(I_W / I_ZZ + G * I_T / EULER_WEAK + c2_height**2)
    return c1 * EULER_WEAK * (root - c2_height)


def test_constant_moment_matches_exact_solution(tmp_path: Path) -> None:
    result = _run(
        tmp_path,
        f"{IPE300}{FORK}load node N1 direction=MY value=-1 case=default\n"
        "load node N2 direction=MY value=1 case=default\nanalysis buckling=1\n",
    )
    assert result.modes[0].factor == pytest.approx(_critical_moment(1.0), rel=5e-4)
    assert result.modes[0].place == "DY at beam B1, with twist"


@pytest.mark.parametrize("height", (0.0, 0.15, -0.15))
@pytest.mark.parametrize(
    ("load", "moment", "c1", "c2"),
    (
        # Published factors are rounded and approximate, hence the tolerance.
        ("distributed B1 value_start=1 value_end=1", LENGTH**2 / 8, 1.13, 0.454),
        ("point B1 direction=FZ value=1 position=3", LENGTH / 4, 1.36, 0.553),
    ),
)
def test_transverse_load_and_its_height(
    tmp_path: Path, load: str, moment: float, c1: float, c2: float, height: float
) -> None:
    result = _run(
        tmp_path, f"{IPE300}{FORK}load {load} height={height}\nanalysis buckling=1\n"
    )
    expected = _critical_moment(c1, c2 * height) / moment
    assert result.modes[0].factor == pytest.approx(expected, rel=0.015)


def test_load_height_is_independent_of_the_beam_direction(tmp_path: Path) -> None:
    down = _run(
        tmp_path,
        f"{IPE300}{FORK}load distributed B1 value_start=1 value_end=1 height=0.15\n"
        "analysis buckling=1\n",
    )
    up = _run(
        tmp_path,
        f"{IPE300}{FORK}load distributed B1 value_start=-1 value_end=-1 height=0.15\n"
        "analysis buckling=1\n",
    )
    local = _run(
        tmp_path,
        f"{IPE300}{FORK}load distributed B1 direction=Fz value_start=1 value_end=1 "
        "height=0.15\nanalysis buckling=1\n",
    )
    vertical = _run(
        tmp_path,
        f"{IPE300}node N1 x=0 z=0\nnode N2 x=0 z={LENGTH}\nbeam B1 N2 N1\n"
        "support N1 DX=true DY=true DZ=true RX=false RY=false RZ=true\n"
        "support N2 DX=true DY=true DZ=false RX=false RY=false RZ=true\n"
        "load distributed B1 direction=FX value_start=1 value_end=1 height=0.15\n"
        "analysis buckling=1\n",
    )
    assert up.modes[0].factor == pytest.approx(down.modes[0].factor)
    assert local.modes[0].factor == pytest.approx(down.modes[0].factor)
    assert vertical.modes[0].factor == pytest.approx(down.modes[0].factor, rel=1e-4)


def test_split_beam_keeps_warping_continuous(tmp_path: Path) -> None:
    load = "load distributed B1 value_start=1 value_end=1"
    whole = f"{IPE300}{FORK}{load} height=0.15\nanalysis buckling=1\n"
    split = split_beams_at_node(
        whole.replace(
            load,
            f"{load} direction=FZ position_start=0 position_end={LENGTH} case=default",
        ),
        "node N3 x=2 z=0",
        ["B1"],
    )
    assert split.count("height=0.15") == 2
    first, second = _run(tmp_path, whole), _run(tmp_path, split)
    assert second.modes[0].factor == pytest.approx(first.modes[0].factor, rel=1e-3)


def test_column_with_warping_stiffness_lists_torsional_mode(tmp_path: Path) -> None:
    result = _run(
        tmp_path,
        f"{IPE300}{FORK}load node N2 direction=FX value=-1 case=default\n"
        "analysis buckling=3\n",
    )
    torsional = (G * I_T + math.pi**2 * E * I_W / LENGTH**2) * A / (I_YY + I_ZZ)
    twist = next(mode for mode in result.modes if mode.place.startswith("twist"))
    assert twist.factor == pytest.approx(torsional, rel=1e-3)
    assert result.modes[0].factor == pytest.approx(EULER_WEAK, rel=1e-3)
    assert result.torsional_factor is None


# Argyris' right-angle frames made of a thin strip; units are N and mm there.
STRIP = (
    "material strip E=71240 G=27191 nu=0.31 rho=1\n"
    f"section S A={30 * 0.6} I_yy={0.6 * 30**3 / 12} I_zz={30 * 0.6**3 / 12} "
    f"I_T={30 * 0.6**3 / 3}\n"
)


@pytest.mark.parametrize(("sign", "expected"), ((-1, 1.088), (1, 0.680)))
def test_right_angle_cantilever_frame(
    tmp_path: Path, sign: int, expected: float
) -> None:
    result = _run(
        tmp_path,
        f"{STRIP}node N1 x=0 z=0\nnode N2 x=0 z=-240\nnode N3 x=240 z=-240\n"
        "beam B1 N1 N2\nbeam B2 N2 N3\nsupport N1 DX=true DZ=true RY=true\n"
        f"load node N3 direction=FZ value={sign} case=default\nanalysis buckling=1\n",
    )
    assert result.modes[0].factor == pytest.approx(expected, rel=2e-3)


@pytest.mark.parametrize("sign", (-1, 1))
def test_right_angle_frame_with_end_moments(tmp_path: Path, sign: int) -> None:
    # The moment at the corner must act semitangentially to give the exact value
    # pi * sqrt(E*I_zz * G*I_T) / L = 622.2 for both load directions.
    side = 240 / math.sqrt(2)
    result = _run(
        tmp_path,
        f"{STRIP}node N1 x=0 z=0\nnode N2 x={side} z={-side}\nnode N3 x={2 * side} z=0\n"
        "beam B1 N1 N2\nbeam B2 N2 N3\n"
        "support N1 DX=true DY=true DZ=true RX=true RY=false RZ=true\n"
        "support N3 DX=false DY=true DZ=true RX=true RY=false RZ=true\n"
        f"load node N1 direction=MY value={sign} case=default\n"
        f"load node N3 direction=MY value={-sign} case=default\nanalysis buckling=1\n",
    )
    exact = (
        math.pi * math.sqrt(71240 * 30 * 0.6**3 / 12 * 27191 * 30 * 0.6**3 / 3) / 240
    )
    assert result.modes[0].factor == pytest.approx(exact, rel=1e-3)


def test_warping_constant_and_height_round_trip() -> None:
    model = compile_commands(
        f"{IPE300}{FORK}load distributed B1 value_start=1 value_end=1 height=0.15\n"
        "load point B1 direction=FZ value=1 position=3 height=-0.1\n"
    )
    assert model["sections"][0]["I_w"] == I_W
    assert [load["height"] for load in model["loads"]] == [0.15, -0.1]
    restored = compile_commands(model_to_commands(json.loads(json.dumps(model))))
    assert restored["sections"] == model["sections"]
    assert restored["loads"] == model["loads"]


@pytest.mark.parametrize(
    ("command", "message"),
    (
        ("section T A=1 I_yy=1 I_zz=1 I_T=1 I_w=-1", "I_w"),
        ("load point B1 direction=MY value=1 position=1 height=0.1", "height"),
        ("load node N1 direction=FZ value=1 case=default height=0.1", "Unknown option"),
    ),
)
def test_invalid_options_are_rejected(command: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        compile_commands(f"{IPE300}{FORK}{command}\n")
