# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 05:25 CET: Claude Opus 5.6: Checks beams with varying cross sections
# 2026-12-26 20:37 CET: Claude Opus 5.6: Adds a setting for the number of elements
# 2026-12-26 20:52 CET: Claude Opus 5.6: Tests when axial forces have settled

"""Beams with varying cross sections against closed-form and integrated solutions."""

import math
import runpy
from pathlib import Path

import numpy as np
import pytest
from result_log import FORCE_TOLERANCE, parse_result_log, read_diagram
from scipy.optimize import brentq

from myfem.beam_results import read_beam_results
from myfem.buckling_results import read_buckling_results
from myfem.condim_export import beam_groups, varying_beams
from myfem.pynite_export import generate_and_run
from myfem.script import (
    compile_commands,
    model_to_commands,
    set_beam_properties,
    split_beams_at_node,
    write_model,
)
from myfem.section_shapes import shape_properties
from myfem.varying_sections import interpolate, section_table

E, ALPHA, RHO = 30e9, 1e-5, 25000.0
LENGTH, B, H1, H2 = 8.0, 0.4, 0.3, 0.9
MATERIAL = f"material C E={E} G=12.5E9 nu=0.2 rho={RHO} alpha={ALPHA} f_y=3E7\n"
SECTIONS = f"section S1 shape=rectangle b={B} h={H1}\nsection S2 shape=rectangle b={B} h={H2}\n"
BEAM = (
    f"{MATERIAL}{SECTIONS}node N1 x=0 z=0\nnode N2 x={LENGTH} z=0\n"
    "beam B1 N1 N2 section=S1 section_end=S2\n"
)
CLAMPED_2 = "support N2 DX=true DZ=true RY=true\n"
CLAMPED_1 = "support N1 DX=true DZ=true RY=true\n"


def _run(tmp_path: Path, commands: str, name: str = "model") -> Path:
    script = tmp_path / f"{name}.mfs"
    script.write_text(commands, encoding="utf-8")
    write_model(script, tmp_path / f"{name}.json")
    output = tmp_path / f"{name}.out"
    generate_and_run(tmp_path / f"{name}.json", tmp_path / f"{name}.py", output)
    return output


def _integral(function) -> float:
    points, weights = np.polynomial.legendre.leggauss(60)
    x = (points + 1) * LENGTH / 2
    return float(np.sum(function(x) * weights) * LENGTH / 2)


def _height(x: np.ndarray) -> np.ndarray:
    return H1 + (H2 - H1) * x / LENGTH


def test_tapered_cantilever(tmp_path: Path) -> None:
    force = 50e3
    output = _run(
        tmp_path,
        f"{BEAM}{CLAMPED_2}load node N1 direction=FZ value={force} case=default\n",
    )
    tip = next(iter(read_beam_results(output).values())).deflections["B1"][0]
    expected = _integral(lambda x: force * x**2 / (E * B * _height(x) ** 3 / 12))
    assert tip[3] / 1000 == pytest.approx(expected, rel=1e-3)
    moment = read_diagram(output, "B1", "My")
    assert moment[-1] == pytest.approx(-force * LENGTH, abs=6)


def test_more_elements_come_closer_to_the_exact_deflection(tmp_path: Path) -> None:
    """The end of a tapered cantilever, with E * I that changes with the height."""
    force = 50e3
    output = _run(
        tmp_path,
        f"{BEAM}{CLAMPED_2}load node N1 direction=FZ value={force} case=default\n",
    )
    paths = [output.with_suffix(suffix) for suffix in (".json", ".py", ".out")]
    exact = 1000 * _integral(lambda x: force * x**2 / (E * B * _height(x) ** 3 / 12))
    errors = []
    for refinement in (1, 2, 4):
        generate_and_run(*paths, refinement=refinement)
        tip = next(iter(read_beam_results(output).values())).deflections["B1"][0]
        errors.append(abs(tip[3] - exact))
        note = f"{refinement} times as many elements"
        assert (note in output.read_text(encoding="utf-8")) == (refinement > 1)
    # Four times as many elements have about a sixteenth of the error.
    assert errors[1] < 0.4 * errors[0]
    assert errors[2] < 0.15 * errors[0]
    with pytest.raises(ValueError, match="refinement"):
        generate_and_run(*paths, refinement=3)


def test_self_weight_and_restrained_temperature(tmp_path: Path) -> None:
    output = _run(
        tmp_path,
        f"{BEAM}{CLAMPED_1}{CLAMPED_2}load self_weight case=G\n"
        "load temperature B1 uniform=20 case=T\ncombination G G=1\ncombination T T=1\n",
    )
    results = parse_result_log(output)
    weight = RHO * B * (H1 + H2) / 2 * LENGTH
    reactions = results["G"]["reactions"]
    assert reactions["N1"]["FZ"] + reactions["N2"]["FZ"] == pytest.approx(
        -weight, abs=2 * FORCE_TOLERANCE
    )
    axial = ALPHA * 20 * LENGTH / _integral(lambda x: 1 / (E * B * _height(x)))
    beam = results["T"]["beams"]["B1"]
    for name in ("N_max", "N_min"):
        assert beam[name] == pytest.approx(-axial, rel=1e-3)


def test_restrained_temperature_gradient(tmp_path: Path) -> None:
    """The curvature alpha * gradient bends a beam that is held at both ends."""
    output = _run(
        tmp_path,
        f"{BEAM}{CLAMPED_1}{CLAMPED_2}load temperature B1 gradient_z=30\n",
    )
    # Two unknowns, end moment m and shear force v: no rotation, no deflection.
    flexibility = [
        _integral(lambda x, n=n: x**n / (E * B * _height(x) ** 3 / 12))
        for n in range(3)
    ]
    matrix = [flexibility[:2], flexibility[1:]]
    curvature = ALPHA * 30
    m, v = np.linalg.solve(matrix, [-curvature * LENGTH, -curvature * LENGTH**2 / 2])
    moment = read_diagram(output, "B1", "My")
    assert moment[0] == pytest.approx(m, rel=3e-3)
    assert moment[-1] == pytest.approx(m + v * LENGTH, rel=3e-3)


def test_buckling_of_a_tapered_column(tmp_path: Path) -> None:
    """E * I grows with the square of the distance from a point above the column."""
    small, large, height = 1e-5, 9e-5, 6.0
    output = _run(
        tmp_path,
        f"material S E=210E9 G=80E9 nu=0.3 rho=0\n"
        f"section T A=0.01 I_yy={small} I_zz={100 * small} I_T=1E-4\n"
        f"section F A=0.01 I_yy={large} I_zz={100 * large} I_T=1E-4\n"
        f"node N1 x=0 z=0\nnode N2 x=0 z={-height}\n"
        "beam B1 N1 N2 section=F section_end=T\n"
        "support N1 DX=true DZ=true RY=true\n"
        "support N2 DX=false DZ=false RY=false\n"
        "load node N2 direction=FZ value=1000 case=default\nanalysis buckling=1\n",
    )
    ratio = math.sqrt(large / small)
    bottom = height * ratio / (ratio - 1)
    # y = sqrt(z) * sin(beta * ln(z / top)), with a horizontal tangent at the bottom.
    beta = brentq(
        lambda b: math.tan(b * math.log(ratio)) + 2 * b,
        (math.pi / 2 + 1e-9) / math.log(ratio),
        math.pi / math.log(ratio),
    )
    critical = (beta**2 + 0.25) * 210e9 * large / bottom**2
    factor = read_buckling_results(output)[0].modes[0].factor
    assert 1000 * factor == pytest.approx(critical, rel=2e-3)


def test_haunches_of_a_fixed_beam_and_the_second_order(tmp_path: Path) -> None:
    beam = BEAM.replace(
        "section=S1 section_end", "section=S2 sections_between=S1 section_end"
    )
    loads = f"{CLAMPED_1}{CLAMPED_2}load distributed B1 value_start=1E4 value_end=1E4\n"
    output = _run(tmp_path, beam + loads)

    def flexibility(x: np.ndarray) -> np.ndarray:
        height = H1 + (H2 - H1) * np.abs(2 * x / LENGTH - 1)
        return 1 / height**3

    half = np.linspace(0, LENGTH / 2, 20001)
    free = 1e4 * half * (LENGTH - half) / 2
    moment = -np.trapezoid(free * flexibility(half), half) / np.trapezoid(
        flexibility(half), half
    )
    diagram = read_diagram(output, "B1", "My")
    assert diagram[0] == pytest.approx(moment, rel=2e-3)
    assert diagram[-1] == pytest.approx(moment, rel=2e-3)
    second = _run(tmp_path, f"{beam}{loads}analysis order=2\n", "second")
    assert read_diagram(second, "B1", "My") == pytest.approx(diagram, abs=11)


def test_plastic_hinge_forms_where_the_section_is_too_small(tmp_path: Path) -> None:
    output = _run(
        tmp_path,
        f"{BEAM}{CLAMPED_2}load node N1 direction=FZ value=1000 case=default\n"
        "analysis plastic=true\n",
    )
    # M / M_pl = P * x / (f_y * b * h(x)^2 / 4) is largest at x = L * h1 / (h2 - h1)
    place = LENGTH * H1 / (H2 - H1)
    factor = 3e7 * B * float(_height(np.array(place))) ** 2 / 4 / (1000 * place)
    text = output.read_text(encoding="utf-8")
    line = next(line for line in text.splitlines() if line.startswith("Collapse:"))
    assert float(line.split()[3].rstrip(",")) == pytest.approx(factor, rel=2e-3)


def test_table_uses_the_dimensions_of_equal_shapes() -> None:
    circle = [
        {
            "shape": {"type": "circle", "d": d},
            **shape_properties({"type": "circle", "d": d}),
        }
        for d in (0.2, 0.6)
    ]
    table = section_table(circle)
    assert table[3]["I_yy"] == pytest.approx(math.pi * 0.4**4 / 64)
    # Without dimensions, a rectangle is still exact.
    first, last = (
        shape_properties({"type": "rectangle", "b": B, "h": h}) for h in (H1, H2)
    )
    middle = shape_properties({"type": "rectangle", "b": B, "h": (H1 + H2) / 2})
    result = interpolate(first, last, 0.5)
    for key in ("A", "I_yy", "I_zz", "W_pl_y", "W_pl_z"):
        assert result[key] == pytest.approx(middle[key])


def test_script_round_trip_and_rejections() -> None:
    text = BEAM.replace("section_end=S2", "sections_between=S2,S1 section_end=S2")
    model = compile_commands(text)
    beam = model["beams"][0]
    assert (beam["sections_between"], beam["section_end"]) == (["S2", "S1"], "S2")
    assert compile_commands(model_to_commands(model))["beams"] == model["beams"]
    assert beam_groups(model) == {}
    assert varying_beams(model)[0].startswith("B1 (S1 to S2)")
    uniform = compile_commands(set_beam_properties(text, ["B1"], {"section": "S2"}))
    assert "section_end" not in uniform["beams"][0]
    with pytest.raises(ValueError, match="cannot be split"):
        split_beams_at_node(text, "node N3 x=4 z=0", ["B1"])
    for old, new, message in (
        ("section_end=S2", "section_end=X", "unknown section 'X'"),
        ("section_end=S2", "sections_between=S2", "no section_end"),
        ("section_end=S2", "section_end=S2 tension_only=true", "tension or compr"),
        ("h=0.9", "h=0.9 A_Vz=0.1", "either all or none"),
    ):
        with pytest.raises(ValueError, match=message):
            compile_commands(BEAM.replace(old, new))


def test_axial_forces_settle_within_rounding_errors(tmp_path: Path) -> None:
    script = tmp_path / "model.mfs"
    clamped = "support N1 DX=true DZ=true RY=true\n"
    script.write_text(BEAM + clamped, encoding="utf-8")
    write_model(script, tmp_path / "model.json")
    paths = [tmp_path / f"model.{suffix}" for suffix in ("json", "py", "out")]
    generate_and_run(*paths)
    has_settled = runpy.run_path(str(paths[1]))["_has_settled"]
    # Measured with 50 MN: many elements let the axial forces vary by about 25 N.
    assert not has_settled(4570.0, math.inf, 50e6, 0.04)
    assert not has_settled(24.0, 59.6, 50e6, 0.04)
    assert has_settled(34.6, 24.0, 50e6, 0.04)
    # A larger change is never accepted, even if it grows.
    assert not has_settled(60.0, 50.0, 50e6, 0.04)
