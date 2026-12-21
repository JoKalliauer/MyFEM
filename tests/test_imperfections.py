# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 00:06 CET: Claude Opus 5.6: Checks sway, bow, and buckling-shape imperfections

"""Initial imperfections against closed-form beam-column solutions."""

import json
import math
from pathlib import Path

import pytest
from result_log import MOMENT_TOLERANCE, parse_result_log

from myfem.pynite_export import CalculationError, generate_and_run
from myfem.script import (
    compile_commands,
    delete_node_from_script,
    model_to_commands,
    split_beams_at_node,
    write_model,
)

E, I_YY = 210e9, 2.517e-4
PROPERTIES = (
    f"material steel E={E} G=80.77e9 nu=0.3 rho=78500\n"
    f"section HEB300 A=0.01491 I_yy={I_YY} I_zz=0.00008563 I_T=0.00000185\n"
)
LENGTH, FORCE, BOW = 8.0, 2e6, 0.02
COLUMN = (
    f"{PROPERTIES}node N1 x=0 z=0\nnode N2 x={LENGTH} z=0\nbeam B1 N1 N2\n"
    "support N1 DX=true DZ=true RY=false\nsupport N2 DX=false DZ=true RY=false\n"
    f"load node N2 direction=FX value={-FORCE} case=default\n"
)
K = math.sqrt(FORCE / (E * I_YY))


def _run(tmp_path: Path, commands: str) -> dict:
    script = tmp_path / "model.mfs"
    script.write_text(commands, encoding="utf-8")
    write_model(script, tmp_path / "model.json")
    output = tmp_path / "model.out"
    generate_and_run(tmp_path / "model.json", tmp_path / "model.py", output)
    return parse_result_log(output)


@pytest.mark.parametrize("sign", (-1, 1))
def test_bow_in_first_order_gives_force_times_bow(tmp_path: Path, sign: int) -> None:
    result = _run(
        tmp_path, f"{COLUMN}imperfection bow B1 direction=DZ value={sign * BOW}\n"
    )["SLS"]
    key = "My_max" if sign > 0 else "My_min"
    assert result["beams"]["B1"][key] == pytest.approx(
        sign * FORCE * BOW, abs=MOMENT_TOLERANCE
    )
    # Equivalent loads are in equilibrium and must not create support forces.
    assert result["reactions"]["N1"]["FZ"] == pytest.approx(0, abs=1)


def test_bow_in_second_order_matches_exact_solution(tmp_path: Path) -> None:
    result = _run(
        tmp_path,
        f"{COLUMN}imperfection bow B1 direction=DZ value={BOW}\nanalysis order=2\n",
    )["SLS"]["beams"]["B1"]
    # A parabolic bow acts like q = 8*N*e0/L^2 on a beam-column.
    load = 8 * FORCE * BOW / LENGTH**2
    exact = load / K**2 * (1 / math.cos(K * LENGTH / 2) - 1)
    assert result["My_max"] == pytest.approx(exact, rel=5e-3)


def test_buckling_shape_in_second_order_matches_exact_solution(tmp_path: Path) -> None:
    result = _run(
        tmp_path,
        f"{COLUMN}imperfection mode number=1 value={BOW}\nanalysis order=2\n",
    )["SLS"]["beams"]["B1"]
    critical = math.pi**2 * E * I_YY / LENGTH**2
    exact = FORCE * BOW / (1 - FORCE / critical)
    assert result["My_max"] == pytest.approx(exact, rel=5e-3)


@pytest.mark.parametrize("plane", ("xz", "xy"))
def test_sway_of_cantilever_column(tmp_path: Path, plane: str) -> None:
    height, angle, force = 5.0, 0.005, 1e6
    top, down, restraint, model = (
        (f"z={-height}", "FZ value=", "DZ=true RY=true", "model 3D xz x=right z=down")
        if plane == "xz"
        else (
            f"y={height} z=0",
            "FY value=-",
            "DY=true RZ=true",
            "model 3D xy x=right y=up",
        )
    )
    commands = (
        f"{model}\n{PROPERTIES}node N1 x=0 y=0 z=0\nnode N2 x=0 {top}\nbeam B1 N1 N2\n"
        f"support N1 DX=true {restraint}\n"
        f"load node N2 direction={down}{force} case=default\n"
        f"imperfection sway direction=DX value={angle}\n"
    )
    axis = "MY" if plane == "xz" else "MZ"
    first = _run(tmp_path, commands)["SLS"]["reactions"]["N1"]
    assert abs(first[axis]) == pytest.approx(force * angle * height, rel=1e-3)
    assert first["FX"] == pytest.approx(0, abs=1)
    if plane == "xz":
        # The load leans towards +x: the support resists with a positive MY.
        assert first["MY"] > 0
        second = _run(tmp_path, f"{commands}analysis order=2\n")["SLS"]["reactions"]
        k = math.sqrt(force / (E * I_YY))
        exact = force * angle * math.tan(k * height) / k
        assert second["N1"]["MY"] == pytest.approx(exact, rel=2e-3)


def test_imperfection_of_one_combination(tmp_path: Path) -> None:
    result = _run(
        tmp_path,
        f"{COLUMN}combination C1 default=1\ncombination C2 default=1\n"
        f"imperfection bow B1 direction=DZ value={BOW} combination=C2\n",
    )
    assert result["C1"]["beams"]["B1"]["My_max"] == pytest.approx(0, abs=1)
    assert result["C2"]["beams"]["B1"]["My_max"] == pytest.approx(FORCE * BOW, rel=1e-3)


def test_missing_buckling_mode_is_reported(tmp_path: Path) -> None:
    tension = COLUMN.replace(f"value={-FORCE}", f"value={FORCE}")
    with pytest.raises(CalculationError, match="has no buckling mode 1"):
        _run(tmp_path, f"{tension}imperfection mode number=1 value={BOW}\n")


IMPERFECT = (
    f"{COLUMN}imperfection sway direction=DY value=-0.005\n"
    "imperfection bow B1 direction=DZ value=0.02 combination=SLS\n"
    "imperfection mode number=2 value=0.01\n"
)


def test_imperfections_round_trip() -> None:
    model = compile_commands(IMPERFECT)
    assert model["imperfections"] == [
        {"type": "sway", "direction": "DY", "value": -0.005},
        {
            "type": "bow",
            "beam": "B1",
            "direction": "DZ",
            "value": 0.02,
            "combination": "SLS",
        },
        {"type": "mode", "number": 2, "value": 0.01},
    ]
    restored = compile_commands(model_to_commands(json.loads(json.dumps(model))))
    assert restored["imperfections"] == model["imperfections"]
    assert "imperfections" not in compile_commands(COLUMN)


@pytest.mark.parametrize(
    ("command", "message"),
    (
        ("imperfection", "syntax"),
        ("imperfection sway direction=DZ value=0.005", "horizontal"),
        ("imperfection sway direction=DX value=0", "other than 0"),
        ("imperfection sway direction=DX value=0.5", "0.1 rad"),
        ("imperfection bow B2 direction=DZ value=0.02", "Unknown beam"),
        ("imperfection bow B1 direction=DX value=0.02", "perpendicular"),
        ("imperfection bow B1 direction=DZ value=2", "tenth"),
        ("imperfection mode number=1.5 value=0.02", "integer"),
        ("imperfection mode number=0 value=0.02", "1 to 20"),
        ("imperfection mode number=1 value=1 combination=X", "Unknown load comb"),
    ),
)
def test_invalid_imperfections_are_rejected(command: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        compile_commands(f"{COLUMN}{command}\n")


def test_beam_changes_respect_bow_imperfections() -> None:
    with pytest.raises(ValueError, match="bow imperfection"):
        split_beams_at_node(IMPERFECT, "node N3 x=4 z=0", ["B1"])
    remaining = delete_node_from_script(IMPERFECT, "N2")
    assert "bow" not in remaining
    assert "imperfection sway" in remaining
