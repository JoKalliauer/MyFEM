# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 00:59 CET: Claude Opus 5.6: Checks plastic hinges against textbook collapse loads

"""Plastic hinge analysis against textbook collapse loads."""

import math
import re
from pathlib import Path

import pytest

from myfem.buckling_results import (
    PlasticResult,
    read_buckling_results,
    read_plastic_results,
)
from myfem.pynite_export import generate_and_run
from myfem.script import compile_commands, model_to_commands, write_model

F_Y, W_PL = 235e6, 1e-3
M_PL = F_Y * W_PL
PROPERTIES = (
    f"material steel E=210E9 G=80E9 nu=0.3 rho=0 f_y={F_Y}\n"
    f"section S A=0.02 I_yy=2E-4 I_zz=1E-4 I_T=1E-5 W_pl_y={W_PL}\n"
)
L = 6.0
BEAM = f"{PROPERTIES}node N1 x=0 z=0\nnode N2 x={L} z=0\nbeam B1 N1 N2\n"
FIXED = "support {} DX=true DZ=true RY=true\n"
HINGED = "support {} DX={} DZ=true RY=false\n"
PLASTIC = "analysis plastic=true\n"


def _run(tmp_path: Path, commands: str) -> PlasticResult:
    script = tmp_path / "model.mfs"
    script.write_text(commands, encoding="utf-8")
    write_model(script, tmp_path / "model.json")
    output = tmp_path / "model.out"
    generate_and_run(tmp_path / "model.json", tmp_path / "model.py", output)
    [result] = read_plastic_results(output)
    # Equilibrium with moments below the plastic moment is a safe load factor.
    text = output.read_text(encoding="utf-8")
    for line in re.findall(r"  My Mz in kNm .+?: (.+)", text):
        for point in line.split("; "):
            assert abs(float(point.split()[1])) <= M_PL / 1000 + 0.01
    return result


def test_simple_beam_collapses_with_its_first_hinge(tmp_path: Path) -> None:
    supports = HINGED.format("N1", "true") + HINGED.format("N2", "false")
    load = "load point B1 direction=FZ value=1000 position=2.5\n"
    result = _run(tmp_path, BEAM + supports + load + PLASTIC)
    exact = M_PL * L / (2.5 * 3.5) / 1000
    assert result.factor == pytest.approx(exact, rel=1e-4)
    assert result.hinges == [("B1", 2.5)]
    assert result.place == "DZ at beam B1"
    assert max(point[3] for point in result.shape["B1"]) == pytest.approx(1)


def test_propped_cantilever_with_central_load(tmp_path: Path) -> None:
    supports = FIXED.format("N1") + HINGED.format("N2", "false")
    load = f"load point B1 direction=FZ value=1000 position={L / 2}\n"
    result = _run(tmp_path, BEAM + supports + load + PLASTIC)
    first, second = (factor for factor, _ in result.history)
    assert first == pytest.approx(16 * M_PL / (3 * L) / 1000, rel=1e-4)
    assert second == result.factor == pytest.approx(6 * M_PL / L / 1000, rel=1e-4)
    assert sorted(result.hinges) == [("B1", 0), ("B1", L / 2)]


@pytest.mark.parametrize(
    ("right", "factor"),
    ((FIXED.format("N2"), 16.0), (HINGED.format("N2", "false"), 6 + 4 * math.sqrt(2))),
)
def test_distributed_load(tmp_path: Path, right: str, factor: float) -> None:
    load = "load distributed B1 value_start=1000 value_end=1000\n"
    result = _run(tmp_path, BEAM + FIXED.format("N1") + right + load + PLASTIC)
    assert result.factor == pytest.approx(factor * M_PL / L**2 / 1000, rel=2e-3)


@pytest.mark.parametrize(
    ("horizontal", "vertical", "expected"),
    # Sway: H*h = 4*M, beam: V*L/2 = 4*M, combined: H*h + V*L/2 = 6*M (h = L/2 = 4 m).
    ((1.0, 0.2, 1.0), (0.2, 1.0, 1.0), (1.0, 1.0, 0.75)),
)
def test_portal_frame_finds_the_governing_mechanism(
    tmp_path: Path, horizontal: float, vertical: float, expected: float
) -> None:
    commands = (
        f"{PROPERTIES}node N1 x=0 z=0\nnode N2 x=0 z=-4\nnode N3 x=8 z=-4\n"
        "node N4 x=8 z=0\nbeam C1 N1 N2\nbeam B1 N2 N3\nbeam C2 N3 N4\n"
        + FIXED.format("N1")
        + FIXED.format("N4")
        + f"load node N2 direction=FX value={horizontal * 1000} case=default\n"
        f"load point B1 direction=FZ value={vertical * 1000} position=4\n"
    )
    result = _run(tmp_path, commands + PLASTIC)
    assert result.factor == pytest.approx(expected * M_PL / 1000, rel=1e-4)
    if horizontal == vertical:
        assert len(result.hinges) == 4


def test_temperature_does_not_change_the_collapse_load(tmp_path: Path) -> None:
    commands = (BEAM + FIXED.format("N1") + FIXED.format("N2")).replace(
        f"f_y={F_Y}", f"f_y={F_Y} alpha=1.2E-5"
    )
    load = f"load point B1 direction=FZ value=1000 position={L / 2}\n"
    warm = "load temperature B1 gradient_z=0.05\n"
    result = _run(tmp_path, commands + load + warm + PLASTIC)
    assert result.factor == pytest.approx(8 * M_PL / L / 1000, rel=1e-4)
    # Per load factor: load moment P*L/8 at the ends plus the restrained strain.
    restrained = 210e9 * 2e-4 * 1.2e-5 * 0.05
    first = M_PL / (1000 * L / 8 + restrained)
    assert result.history[0][0] == pytest.approx(first, rel=1e-4)


def test_bedding_prevents_the_collapse(tmp_path: Path) -> None:
    commands = BEAM.replace("beam B1 N1 N2", "beam B1 N1 N2 bedding_DZ=1E7")
    supports = HINGED.format("N1", "true") + HINGED.format("N2", "false")
    load = f"load point B1 direction=FZ value=1000 position={L / 2}\n"
    result = _run(tmp_path, commands + supports + load + PLASTIC)
    assert result.factor is None
    assert result.history


def test_neglected_effects_and_overload_are_reported(tmp_path: Path) -> None:
    supports = HINGED.format("N1", "true") + HINGED.format("N2", "false")
    loads = (
        f"load point B1 direction=FZ value=1E6 position={L / 2}\n"
        f"load point B1 direction=FY value=1E5 position={L / 2}\n"
        "load node N2 direction=FX value=-1E7 case=default\n"
    )
    result = _run(tmp_path, BEAM + supports + loads + PLASTIC + "")
    text = " ".join(result.warnings)
    assert "axial force reduces the plastic moment" in text
    assert "W_pl_z missing" in text
    assert "exceed the plastic collapse load" in text


def test_shapes_are_not_mixed_with_buckling(tmp_path: Path) -> None:
    supports = HINGED.format("N1", "true") + HINGED.format("N2", "false")
    loads = (
        "load point B1 direction=FZ value=1000 position=2\n"
        "load node N2 direction=FX value=-1000 case=default\n"
    )
    _run(tmp_path, f"{BEAM}{supports}{loads}analysis buckling=1 plastic=true\n")
    [buckling] = read_buckling_results(tmp_path / "model.out")
    assert len(buckling.modes[0].shape["B1"]) == 9


def test_round_trip_and_validation() -> None:
    source = BEAM.replace(f"W_pl_y={W_PL}", f"W_pl_y={W_PL} W_pl_z=2E-4")
    model = compile_commands(f"{source}combination SLS default=1\n{PLASTIC}")
    assert model["analysis"] == {"order": 1, "plastic": True}
    assert compile_commands(model_to_commands(model)) == model
    for commands, message in (
        (BEAM.replace(f" f_y={F_Y}", "") + PLASTIC, "needs f_y="),
        (BEAM.replace(f" W_pl_y={W_PL}", "") + PLASTIC, "needs W_pl_y="),
        (f"{BEAM}analysis order=2 plastic=true\n", "first-order"),
        (BEAM.replace("N1 N2", "N1 N2 tension_only=true") + PLASTIC, "tension"),
        (BEAM.replace(f"f_y={F_Y}", "f_y=0"), "f_y must be positive"),
    ):
        with pytest.raises(ValueError, match=message):
            compile_commands(commands)
