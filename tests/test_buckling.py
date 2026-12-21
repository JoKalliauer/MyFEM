# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-21

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-21 23:59 CET: Claude Opus 5.6: Checks buckling loads and shapes against theory
# 2026-12-22 00:06 CET: Claude Opus 5.6: Moves models that buckle laterally to test_lateral_buckling.py

"""Linear buckling analysis against closed-form solutions of Euler columns."""

import json
import math
from pathlib import Path

import pytest

from myfem.buckling_results import BucklingResult, read_buckling_results
from myfem.pynite_export import generate_and_run
from myfem.script import compile_commands, model_to_commands, write_model

E, G = 210e9, 80.77e9
A, I_YY, I_ZZ, I_T = 0.01491, 0.0002517, 0.00008563, 0.00000185
PROPERTIES = (
    f"material steel E={E} G={G} nu=0.3 rho=78500\n"
    f"section HEB300 A={A} I_yy={I_YY} I_zz={I_ZZ} I_T={I_T}\n"
)
LENGTH, FORCE = 12.0, 1e6
COLUMN = f"node N1 x=0 z=0\nnode N2 x={LENGTH} z=0\n"
COMPRESSION = f"load node N2 direction=FX value={-FORCE} case=default\n"
EULER_STRONG = math.pi**2 * E * I_YY / LENGTH**2 / FORCE
EULER_WEAK = EULER_STRONG * I_ZZ / I_YY


def _run(tmp_path: Path, commands: str) -> list[BucklingResult]:
    script = tmp_path / "model.mfs"
    script.write_text(PROPERTIES + commands, encoding="utf-8")
    write_model(script, tmp_path / "model.json")
    output = tmp_path / "model.out"
    generate_and_run(tmp_path / "model.json", tmp_path / "model.py", output)
    return read_buckling_results(output)


def _factors(result: BucklingResult) -> list[float]:
    return [mode.factor for mode in result.modes]


@pytest.mark.parametrize(
    ("releases", "start", "end", "expected"),
    (
        # Pinned about both axes: half waves in both directions.
        (
            "",
            "DX=true DZ=true RY=false RZ=false",
            "DX=false DZ=true RY=false RZ=false",
            (EULER_WEAK, EULER_STRONG, 4 * EULER_WEAK),
        ),
        # Cantilever: buckling length 2 L.
        (
            "",
            "DX=true DZ=true RY=true",
            None,
            (EULER_WEAK / 4, EULER_STRONG / 4, 9 / 4 * EULER_WEAK),
        ),
        # Clamped at both ends: buckling length L/2.
        (
            "",
            "DX=true DZ=true RY=true",
            "DX=false DZ=true RY=true",
            (4 * EULER_WEAK, 8.1830 * EULER_WEAK, 4 * EULER_STRONG),
        ),
        # Clamped-pinned through a beam release: 20.1907 E*I/L^2.
        (
            " release_end=Ry,Rz",
            "DX=true DZ=true RY=true",
            "DX=false DZ=true RY=true",
            (2.04575 * EULER_WEAK, 2.04575 * EULER_STRONG),
        ),
    ),
)
def test_euler_columns(
    tmp_path: Path,
    releases: str,
    start: str,
    end: str | None,
    expected: tuple[float, ...],
) -> None:
    supports = f"support N1 {start}\n" + (f"support N2 {end}\n" if end else "")
    (result,) = _run(
        tmp_path,
        f"{COLUMN}beam B1 N1 N2{releases}\n{supports}{COMPRESSION}"
        f"analysis buckling={len(expected)}\n",
    )
    # Eight elements per beam overestimate the higher modes by up to 0.2 %.
    assert _factors(result) == pytest.approx(expected, rel=3e-3)


PINNED = (
    f"{COLUMN}beam B1 N1 N2\nsupport N1 DX=true DZ=true RY=false\n"
    "support N2 DX=false DZ=true RY=false\n"
)


def test_shape_of_pinned_column_is_a_half_sine(tmp_path: Path) -> None:
    (result,) = _run(tmp_path, f"{PINNED}{COMPRESSION}analysis buckling=1\n")
    (mode,) = result.modes
    assert mode.factor == pytest.approx(EULER_STRONG, rel=1e-3)
    assert mode.place == "DZ at beam B1"
    points = mode.shape["B1"]
    assert len(points) == 9
    for position, dx, dy, dz in points:
        assert (dx, dy) == pytest.approx((0, 0), abs=1e-3)
        assert dz == pytest.approx(math.sin(math.pi * position), abs=1e-3)


def test_torsional_buckling_is_reported_separately(tmp_path: Path) -> None:
    (result,) = _run(tmp_path, f"{PINNED}{COMPRESSION}analysis buckling=3\n")
    critical = G * I_T * A / (I_YY + I_ZZ)
    assert result.torsional_factor == pytest.approx(critical / FORCE, rel=1e-4)
    # The many identical torsional modes must not hide the flexural ones.
    assert all("RX" not in mode.place for mode in result.modes)
    assert len(result.modes) == 3


def test_combinations_scale_the_factor_and_warn(tmp_path: Path) -> None:
    combinations = "combination C1 default=1\ncombination C2 default=5\n"
    single, fivefold = _run(
        tmp_path, f"{PINNED}{COMPRESSION}{combinations}analysis buckling=1\n"
    )
    assert single.modes[0].factor == pytest.approx(5 * fivefold.modes[0].factor)
    assert not single.warnings
    assert "loads of C2 exceed the critical" in fivefold.warnings[0]


@pytest.mark.parametrize(
    "load",
    (
        (
            f"load node N2 direction=FX value={0.8 * FORCE} case=default\n"
            f"load node N2 direction=FZ value={0.6 * FORCE} case=default\n"
        ),
        "",
    ),
)
def test_no_buckling_without_compression(tmp_path: Path, load: str) -> None:
    # The inclined beam produces rounding errors in the axial force.
    (result,) = _run(
        tmp_path,
        "node N1 x=0 z=0\nnode N2 x=4 z=3\nbeam B1 N1 N2\n"
        "support N1 DX=true DZ=true RY=true\n"
        f"{load}analysis buckling=2\n",
    )
    assert result.modes == []
    assert result.torsional_factor is None


def _propped_cantilever(option: str, value: float) -> str:
    return (
        "node N1 x=0 z=0\nnode N2 x=4 z=0\nnode N3 x=0 z=8\nbeam B1 N1 N2\n"
        f"beam B2 N3 N2 release_start=Ry,Rz release_end=Ry,Rz{option}\n"
        "support N1 DX=true DZ=true RY=true\nsupport N3 DX=true DZ=true RY=true\n"
        f"load node N2 direction=FZ value={value} case=default\nanalysis buckling=2\n"
    )


def test_compression_only_strut_buckles_like_a_regular_one(tmp_path: Path) -> None:
    (regular,) = _run(tmp_path, _propped_cantilever("", FORCE))
    (one_sided,) = _run(tmp_path, _propped_cantilever(" compression_only=true", FORCE))
    assert _factors(one_sided) == pytest.approx(_factors(regular))
    (slack,) = _run(tmp_path, _propped_cantilever(" compression_only=true", -FORCE))
    # Without its strut, the cantilever carries the whole load and tips over.
    tie = _run(tmp_path, _propped_cantilever("", -FORCE))[0]
    assert "with twist" in slack.modes[0].place
    assert slack.modes[0].factor < 0.5 * tie.modes[0].factor


def test_large_and_small_models_use_equivalent_solvers(tmp_path: Path) -> None:
    # Independent pinned columns: every factor occurs once per column.
    columns = 20  # Enough unknowns for the sparse solver.
    commands = "".join(
        f"node A{i} x=0 z={i}\nnode B{i} x={LENGTH} z={i}\nbeam C{i} A{i} B{i}\n"
        f"support A{i} DX=true DZ=true RY=false\n"
        f"support B{i} DX=false DZ=true RY=false\n"
        f"load node B{i} direction=FX value={-FORCE * (1 + i / 100)} case=default\n"
        for i in range(columns)
    )
    (result,) = _run(tmp_path, f"{commands}analysis buckling=4\n")
    expected = [EULER_STRONG / (1 + i / 100) for i in range(columns)][::-1][:4]
    assert _factors(result) == pytest.approx(expected, rel=1e-3)


def test_buckling_combines_with_second_order_analysis(tmp_path: Path) -> None:
    (result,) = _run(tmp_path, f"{PINNED}{COMPRESSION}analysis order=2 buckling=1\n")
    assert _factors(result) == pytest.approx([EULER_STRONG], rel=1e-3)


@pytest.mark.parametrize(
    ("command", "expected"),
    (
        ("analysis buckling=3", {"order": 1, "buckling_modes": 3}),
        ("analysis order=2 buckling=1", {"order": 2, "buckling_modes": 1}),
        ("analysis order=2 buckling=0", {"order": 2}),
        ("analysis buckling=0", None),
    ),
)
def test_analysis_command_round_trip(
    command: str, expected: dict[str, int] | None
) -> None:
    model = compile_commands(f"{PROPERTIES}{PINNED}{command}\n")
    assert model.get("analysis") == expected
    restored = compile_commands(model_to_commands(json.loads(json.dumps(model))))
    assert restored.get("analysis") == expected


@pytest.mark.parametrize(
    ("command", "message"),
    (
        ("analysis", "needs order"),
        ("analysis buckling=1.5", "integer"),
        ("analysis buckling=-1", "0 to 20"),
        ("analysis buckling=21", "0 to 20"),
        ("analysis modes=2", "Unknown option"),
    ),
)
def test_invalid_analysis_commands_are_rejected(command: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        compile_commands(f"{PROPERTIES}{PINNED}{command}\n")


def test_assumed_default_section_is_rejected() -> None:
    with pytest.raises(ValueError, match="Buckling analysis needs a defined"):
        compile_commands(f"{PINNED}analysis buckling=1\n")
