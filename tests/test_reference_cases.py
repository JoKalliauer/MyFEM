# AI created the file
# Author: Claude Opus 5.5
# Copyright, License: GPLv3
# Created: 2026-12-06

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-06 12:00 CET: Claude Opus 5.5: Checks reference beams against analytical solutions

"""Solver results of reference models against closed-form beam theory.

All cases are geometrically and materially linear Euler-Bernoulli beams
(no shear deformation). Global axes: x right, z down; loads in +FZ act
downward. Positive MY follows the right-hand rule about global y, so a
positive end moment rotates the beam end from +z toward +x.
"""

import json
import math
from pathlib import Path

import pytest
from result_log import (
    FORCE_TOLERANCE,
    LENGTH_TOLERANCE,
    MOMENT_TOLERANCE,
    parse_result_log,
)

from myfem.pynite_export import generate_and_run
from myfem.script import write_model

REFERENCE_DIRECTORY = Path(__file__).parent / "reference"


def _solve(
    tmp_path: Path, relative_script: str
) -> tuple[dict[str, object], dict[str, dict[str, dict[str, dict[str, float]]]]]:
    """Compile a reference ``.mfs``, check it matches its stored JSON, and solve it."""
    script = REFERENCE_DIRECTORY / relative_script
    model_path = tmp_path / "model.json"
    write_model(script, model_path)
    assert model_path.read_text(encoding="utf-8") == script.with_suffix(
        ".json"
    ).read_text(encoding="utf-8")

    log_path = tmp_path / "model.out"
    generate_and_run(model_path, tmp_path / "model.py", log_path)
    model = json.loads(model_path.read_text(encoding="utf-8"))
    return model, parse_result_log(log_path)


def _bending_stiffness(model: dict[str, object]) -> float:
    """Return E*I_yy of the model's single material and section."""
    (material,) = model["materials"]
    (section,) = model["sections"]
    return material["E"] * section["I_yy"]


def _span(model: dict[str, object], beam_id: str) -> float:
    return next(beam["length"] for beam in model["beams"] if beam["id"] == beam_id)


def _load_value(model: dict[str, object], case: str, key: str = "value") -> float:
    return next(load[key] for load in model["loads"] if load["case"] == case)


def test_simply_supported_beam_matches_beam_theory(tmp_path: Path) -> None:
    model, results = _solve(
        tmp_path, "simply_supported_beam/simply_supported_beam_heb300.mfs"
    )
    ei = _bending_stiffness(model)
    length = _span(model, "M1")
    q = _load_value(model, "G", "value_start")
    sls = results["SLS"]

    for node in ("N1", "N2"):
        assert sls["reactions"][node]["FZ"] == pytest.approx(
            -q * length / 2, abs=FORCE_TOLERANCE
        )
    beam = sls["beams"]["M1"]
    assert beam["My_max"] == pytest.approx(q * length**2 / 8, abs=MOMENT_TOLERANCE)
    assert beam["dz_max"] == pytest.approx(
        5 * q * length**4 / (384 * ei), abs=LENGTH_TOLERANCE
    )


def test_cantilever_with_tip_force_matches_beam_theory(tmp_path: Path) -> None:
    model, results = _solve(tmp_path, "cantilever/cantilever_heb300.mfs")
    ei = _bending_stiffness(model)
    length = _span(model, "M1")
    force = _load_value(model, "P")
    result = results["TIP_FORCE"]

    reaction = result["reactions"]["N1"]
    assert reaction["FZ"] == pytest.approx(-force, abs=FORCE_TOLERANCE)
    # Load in +z at x = L: r x F has y-component -L*P, so the clamp reacts +P*L.
    assert reaction["MY"] == pytest.approx(force * length, abs=MOMENT_TOLERANCE)
    beam = result["beams"]["M1"]
    # Hogging moment at the clamp is negative in the beam's local My.
    assert beam["My_min"] == pytest.approx(-force * length, abs=MOMENT_TOLERANCE)
    assert beam["dz_max"] == pytest.approx(
        force * length**3 / (3 * ei), abs=LENGTH_TOLERANCE
    )


def test_cantilever_with_tip_moment_matches_beam_theory(tmp_path: Path) -> None:
    model, results = _solve(tmp_path, "cantilever/cantilever_heb300.mfs")
    ei = _bending_stiffness(model)
    length = _span(model, "M1")
    moment = _load_value(model, "M")
    assert moment < 0, "the reference applies a negative MY to deflect toward +z"
    result = results["TIP_MOMENT"]

    reaction = result["reactions"]["N1"]
    assert reaction["FZ"] == pytest.approx(0.0, abs=FORCE_TOLERANCE)
    assert reaction["MY"] == pytest.approx(-moment, abs=MOMENT_TOLERANCE)
    beam = result["beams"]["M1"]
    assert beam["My_max"] == pytest.approx(moment, abs=MOMENT_TOLERANCE)
    assert beam["My_min"] == pytest.approx(moment, abs=MOMENT_TOLERANCE)
    # A positive MY rotates +z toward +x, lifting the tip (dz < 0); the
    # negative reference moment therefore deflects the tip toward +z.
    assert beam["dz_max"] == pytest.approx(
        -moment * length**2 / (2 * ei), abs=LENGTH_TOLERANCE
    )


def test_two_span_continuous_beam_matches_beam_theory(tmp_path: Path) -> None:
    model, results = _solve(tmp_path, "two_span_beam/two_span_beam_heb300.mfs")
    ei = _bending_stiffness(model)
    length = _span(model, "M1")
    assert _span(model, "M2") == length
    q = _load_value(model, "G", "value_start")
    sls = results["SLS"]

    reactions = sls["reactions"]
    assert reactions["N1"]["FZ"] == pytest.approx(
        -3 * q * length / 8, abs=FORCE_TOLERANCE
    )
    assert reactions["N2"]["FZ"] == pytest.approx(
        -5 * q * length / 4, abs=FORCE_TOLERANCE
    )
    assert reactions["N3"]["FZ"] == pytest.approx(
        -3 * q * length / 8, abs=FORCE_TOLERANCE
    )

    # Each span behaves like a propped cantilever clamped at the middle support:
    # delta(x) = q*x*(L^3 - 3*L*x^2 + 2*x^3) / (48*E*I), maximal at
    # x = L*(1 + sqrt(33))/16.
    x_max = length * (1 + math.sqrt(33)) / 16
    delta_max = (
        q * x_max * (length**3 - 3 * length * x_max**2 + 2 * x_max**3) / (48 * ei)
    )
    for beam_id in ("M1", "M2"):
        beam = sls["beams"][beam_id]
        assert beam["My_min"] == pytest.approx(-q * length**2 / 8, abs=MOMENT_TOLERANCE)
        assert beam["My_max"] == pytest.approx(
            9 * q * length**2 / 128, abs=MOMENT_TOLERANCE
        )
        assert beam["dz_max"] == pytest.approx(delta_max, abs=LENGTH_TOLERANCE)
