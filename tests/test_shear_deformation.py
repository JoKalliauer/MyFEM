# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 01:17 CET: Claude Opus 5.6: Checks shear-flexible beams against Timoshenko theory

"""Shear-flexible (Timoshenko) beams against closed-form solutions."""

import math
import re
from pathlib import Path

import pytest
from result_log import parse_result_log

from myfem.buckling_results import (
    read_buckling_results,
    read_influence_lines,
    read_plastic_results,
)
from myfem.pynite_export import CalculationError, generate_and_run
from myfem.script import compile_commands, model_to_commands, write_model
from myfem.stiffness import beam_stiffness, stiffness_labels

E, G, A = 210e9, 80e9, 0.06
I_YY, I_ZZ = 2e-4, 1e-4
A_VY, A_VZ = 1e-3, 2e-3
LENGTH, FORCE = 2.0, 1e6
EI, GA = E * I_YY, G * A_VZ
PROPERTIES = (
    f"material steel E={E} G={G} nu=0.3 rho=0 f_y=235E6 alpha=1.2E-5\n"
    f"section S A={A} I_yy={I_YY} I_zz={I_ZZ} I_T=1E-5 A_Vy={A_VY} A_Vz={A_VZ} "
    "W_pl_y=1E-3\n"
)
BEAM = f"{PROPERTIES}node N1 x=0 z=0\nnode N2 x={LENGTH} z=0\nbeam B1 N1 N2\n"
# Stiff out of the drawing plane, so that buckling happens in the plane.
PLANE = (
    BEAM.replace(f"I_zz={I_ZZ}", "I_zz=1E-2")
    .replace("I_T=1E-5", "I_T=1")
    .replace(f"A_Vy={A_VY} ", "")
)
CLAMP = "support N1 DX=true DY=true DZ=true RX=true RY=true RZ=true\n"
PIN = "support N1 DX=true DZ=true RY=false\n"
ROLLER = "support N2 DX=false DZ=true RY=false\n"


def _run(tmp_path: Path, commands: str) -> Path:
    script = tmp_path / "model.mfs"
    script.write_text(commands, encoding="utf-8")
    write_model(script, tmp_path / "model.json")
    output = tmp_path / "model.out"
    generate_and_run(tmp_path / "model.json", tmp_path / "model.py", output)
    return output


def _deflection(output: Path, axis: str = "dz", beam: str = "B1") -> float:
    """Return the largest deflection of a beam in m."""
    text = output.read_text(encoding="utf-8").split(f"\n{beam}:\n")[1]
    return float(re.search(rf"  {axis} max[^:]*: (-?[\d.]+)", text)[1]) / 1000


def test_cantilever_with_end_loads_about_both_axes(tmp_path: Path) -> None:
    loads = (
        f"load node N2 direction=FZ value={FORCE} case=default\n"
        f"load node N2 direction=FY value={FORCE} case=default\n"
    )
    output = _run(tmp_path, BEAM + CLAMP + loads)
    for axis, inertia, area in (("dz", I_YY, A_VZ), ("dy", I_ZZ, A_VY)):
        exact = FORCE * LENGTH**3 / (3 * E * inertia) + FORCE * LENGTH / (G * area)
        assert _deflection(output, axis) == pytest.approx(exact, abs=6e-6)


def test_simple_beam_deflects_between_its_nodes(tmp_path: Path) -> None:
    q = FORCE
    distributed = f"load distributed B1 value_start={q} value_end={q}\n"
    output = _run(tmp_path, BEAM + PIN + ROLLER + distributed)
    exact = 5 * q * LENGTH**4 / (384 * EI) + q * LENGTH**2 / (8 * GA)
    assert _deflection(output) == pytest.approx(exact, rel=2e-3)

    point = f"load point B1 direction=FZ value={FORCE} position={LENGTH / 2}\n"
    output = _run(tmp_path, BEAM + PIN + ROLLER + point)
    exact = FORCE * LENGTH**3 / (48 * EI) + FORCE * LENGTH / (4 * GA)
    # The extreme is searched at 100 places, and this curve has a kink.
    assert _deflection(output) == pytest.approx(exact, rel=1e-2)


@pytest.mark.parametrize("release", (False, True))
def test_propped_cantilever_redistributes_its_forces(
    tmp_path: Path, release: bool
) -> None:
    # The roller, or a clamped end behind a hinge, gives the same structure.
    commands = BEAM + CLAMP + ROLLER
    if release:
        commands = BEAM.replace("N1 N2\n", "N1 N2 release_end=Ry\n") + CLAMP
        commands += ROLLER.replace("RY=false", "RY=true")
    load = f"load distributed B1 value_start={FORCE} value_end={FORCE}\n"
    results = parse_result_log(_run(tmp_path, commands + load))["SLS"]
    free = FORCE * LENGTH**4 / (8 * EI) + FORCE * LENGTH**2 / (2 * GA)
    reaction = free / (LENGTH**3 / (3 * EI) + LENGTH / GA)
    assert results["reactions"]["N2"]["FZ"] == pytest.approx(-reaction, abs=6)
    moment = reaction * LENGTH - FORCE * LENGTH**2 / 2
    assert results["beams"]["B1"]["My_min"] == pytest.approx(moment, abs=6)


def test_inner_nodes_do_not_change_the_result(tmp_path: Path) -> None:
    # Fixed-end reactions of all load types against elements without inner loads.
    loads = (
        "load point {0} direction=FZ value=4E5 position={1}\n"
        "load point {0} direction=MY value=3E5 position={1}\n"
        "load point {0} direction=FY value=2E5 position={1}\n"
        "load point {0} direction=MZ value=-1E5 position={1}\n"
        "load node N3 direction=FZ value=1E5 case=default\n"
    )
    nodes = f"node N3 x={LENGTH} z=-1\nbeam C1 N2 N3\n"
    ends = CLAMP + CLAMP.replace("N1", "N3").replace("DX=true", "DX=false")
    whole = _run(tmp_path, BEAM + nodes + ends + loads.format("B1", 0.7))
    first = parse_result_log(whole)["SLS"]
    split = BEAM.replace(
        "beam B1 N1 N2", "node M x=0.7 z=0\nbeam B1 N1 M\nbeam B2 M N2"
    )
    second = parse_result_log(
        _run(tmp_path, split + nodes + ends + loads.format("B2", 0))
    )["SLS"]
    for node, reactions in first["reactions"].items():
        assert second["reactions"][node] == pytest.approx(reactions, abs=11)
    for key, value in first["beams"]["C1"].items():
        assert second["beams"]["C1"][key] == pytest.approx(value, abs=11)


def test_restrained_temperature_gradient(tmp_path: Path) -> None:
    gradient = "load temperature B1 gradient_z=50\n"
    results = parse_result_log(_run(tmp_path, BEAM + CLAMP + ROLLER + gradient))["SLS"]
    free = 1.2e-5 * 50 * LENGTH**2 / 2
    reaction = free / (LENGTH**3 / (3 * EI) + LENGTH / GA)
    assert abs(results["reactions"]["N2"]["FZ"]) == pytest.approx(reaction, abs=6)


@pytest.mark.parametrize(
    ("supports", "factor"),
    ((PIN + ROLLER, 1.0), (CLAMP, 0.25)),
    ids=("pinned", "fixed"),
)
def test_buckling_load_after_engesser(
    tmp_path: Path, supports: str, factor: float
) -> None:
    # In the drawing plane: 1 / P = 1 / P_Euler + 1 / (G * A_V).
    euler = factor * math.pi**2 * EI / LENGTH**2
    out_of_plane = "support N2 DX=false DY=true DZ=false RX=true RY=false RZ=true\n"
    if factor == 1.0:
        supports = supports.replace("DZ=true", "DY=true DZ=true RX=true RZ=true")
    else:
        supports += out_of_plane
    load = f"load node N2 direction=FX value={-FORCE} case=default\n"
    output = _run(tmp_path, f"{PLANE}{supports}{load}analysis buckling=1\n")
    [result] = read_buckling_results(output)
    exact = euler / (1 + euler / GA) / FORCE
    assert result.modes[0].factor == pytest.approx(exact, rel=4e-3)
    assert "DZ" in result.modes[0].place


def test_second_order_deflection(tmp_path: Path) -> None:
    # Cantilever with axial force N and lateral force H; the shear strain
    # (H + N * w') / (G * A_V) follows the deflected axis:
    # w = H / N * (tan(k * L) / (k * (1 - N / S)) - L), k^2 = N / (EI * (1 - N / S)).
    euler = math.pi**2 * EI / (4 * LENGTH**2)
    axial, lateral = 0.5 / (1 / euler + 1 / GA), 1e5
    loads = (
        f"load node N2 direction=FX value={-axial} case=default\n"
        f"load node N2 direction=FZ value={lateral} case=default\n"
    )
    output = _run(tmp_path, f"{PLANE}{CLAMP}{loads}analysis order=2\n")
    soft = 1 - axial / GA
    k = math.sqrt(axial / (EI * soft))
    exact = lateral / axial * (math.tan(k * LENGTH) / (k * soft) - LENGTH)
    assert _deflection(output) == pytest.approx(exact, rel=2e-3)

    # A beam that is rigid in shear would still carry this load.
    high = 1.05 / (1 / euler + 1 / GA)
    assert high < 0.95 * euler
    with pytest.raises(CalculationError, match="critical"):
        _run(
            tmp_path,
            f"{PLANE}{CLAMP}{loads.replace(str(axial), str(high))}analysis order=2\n",
        )


def test_influence_line_equals_a_moved_load(tmp_path: Path) -> None:
    commands = BEAM + CLAMP + ROLLER
    line = "influence reaction N2 component=FZ\n"
    output = _run(tmp_path, commands + line)
    [influence] = read_influence_lines(output)
    values = dict(influence.values["B1"])
    position = 0.6 * LENGTH
    load = f"load point B1 direction=FZ value={FORCE} position={position}\n"
    results = parse_result_log(_run(tmp_path, commands + load))["SLS"]
    value = min(values.items(), key=lambda point: abs(point[0] - 0.6))[1]
    reaction = results["reactions"]["N2"]["FZ"] / FORCE
    assert value == pytest.approx(reaction, abs=1e-5)


def test_collapse_load_does_not_depend_on_shear_deformation(tmp_path: Path) -> None:
    load = f"load point B1 direction=FZ value=1000 position={LENGTH / 2}\n"
    commands = BEAM + CLAMP + ROLLER + load + "analysis plastic=true\n"
    [soft] = read_plastic_results(_run(tmp_path, commands))
    [rigid] = read_plastic_results(
        _run(tmp_path, commands.replace(f"A_Vy={A_VY} A_Vz={A_VZ} ", ""))
    )
    exact = 6 * 235e6 * 1e-3 / LENGTH / 1000
    assert soft.factor == pytest.approx(exact, rel=1e-4)
    assert rigid.factor == pytest.approx(exact, rel=1e-4)
    # Shear deformation shifts moment from the clamped end to midspan.
    assert abs(soft.history[0][0] / rigid.history[0][0] - 1) > 0.01


def test_stiffness_matrix_has_the_textbook_coefficients() -> None:
    labels = stiffness_labels("local")
    shear, start, end = (labels.index(x) for x in ("Dz start", "Ry start", "Ry end"))
    ratio = 12 * EI / (GA * LENGTH**2)
    matrix = beam_stiffness(compile_commands(BEAM), "B1", "local")
    assert matrix == pytest.approx(matrix.T)
    for row, column, value in (
        (shear, shear, 12 * EI / LENGTH**3),
        (start, start, (4 + ratio) * EI / LENGTH),
        (start, end, (2 - ratio) * EI / LENGTH),
    ):
        assert matrix[row, column] == pytest.approx(value / (1 + ratio))
    hinged = BEAM.replace("N1 N2\n", "N1 N2 release_end=Ry\n")
    matrix = beam_stiffness(compile_commands(hinged), "B1", "local")
    exact = 1 / (LENGTH**3 / (3 * EI) + LENGTH / GA)
    assert matrix[shear, shear] == pytest.approx(exact)


def test_round_trip_and_validation() -> None:
    model = compile_commands(f"{BEAM}combination SLS default=1\n")
    assert model["sections"][0]["A_Vz"] == A_VZ
    assert compile_commands(model_to_commands(model)) == model
    for value in ("0", "-1", "0.07"):
        with pytest.raises(ValueError, match="A_Vz must be positive and at most A"):
            compile_commands(BEAM.replace(f"A_Vz={A_VZ}", f"A_Vz={value}"))
