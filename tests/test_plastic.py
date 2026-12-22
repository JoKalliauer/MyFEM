# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 00:59 CET: Claude Opus 5.6: Checks plastic hinges against textbook collapse loads
# 2026-12-22 01:09 CET: Claude Opus 5.6: Checks the reduction by axial forces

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
    # Equilibrium with forces inside the limit curve is a safe load factor.
    text = output.read_text(encoding="utf-8")
    area = float(re.search(r"section S A=(\S+)", commands)[1])
    lines = re.findall(r"  N My Mz in kN, kNm .+?: (.+)", text)
    assert lines or result.factor is None
    for point in (point for line in lines for point in line.split("; ")):
        _, axial, moment, _ = map(float, point.split())
        n, m = abs(axial) * 1000 / (F_Y * area), abs(moment) * 1000 / M_PL
        assert n <= 1 + 1e-4
        assert m <= (1 - n if "A_web" not in commands else 1 - n**2) + 1e-4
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
    # The textbook values neglect axial forces, so the area is made very large.
    commands = (
        f"{PROPERTIES.replace('A=0.02', 'A=200')}"
        "node N1 x=0 z=0\nnode N2 x=0 z=-4\nnode N3 x=8 z=-4\n"
        "node N4 x=8 z=0\nbeam C1 N1 N2\nbeam B1 N2 N3\nbeam C2 N3 N4\n"
        + FIXED.format("N1")
        + FIXED.format("N4")
        + f"load node N2 direction=FX value={horizontal * 1000} case=default\n"
        f"load point B1 direction=FZ value={vertical * 1000} position=4\n"
    )
    result = _run(tmp_path, commands + PLASTIC)
    assert result.factor == pytest.approx(expected * M_PL / 1000, rel=1e-4)
    if horizontal == vertical:
        # Both beams at the right corner can share its hinge.
        corner = {("C2", 4.0): ("B1", 8.0)}
        assert len({corner.get(hinge, hinge) for hinge in result.hinges}) == 4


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


def _reduction(web: float, axis: str, n: float) -> float:
    """M / M_pl of an I-section with thin flanges, or of a rectangle (web = 1)."""
    if web == 1:
        return 1 - n**2
    if axis == "z":
        return 1 - max(0.0, (n - web) / (1 - web)) ** 2
    if n <= web:
        return 1 - n**2 / (web * (2 - web))
    return (1 - n) / (1 - web / 2)


@pytest.mark.parametrize(
    ("web", "axis", "n"),
    (
        (None, "y", 0.3),
        (None, "z", 0.3),
        (1, "y", 0.35),
        (1, "z", 0.5),
        (0.25, "y", 0.12),
        (0.25, "y", 0.6),
        (0.25, "z", 0.2),
        (0.25, "z", 0.6),
    ),
)
@pytest.mark.parametrize("sign", (1, -1))
def test_axial_force_reduces_the_plastic_moment(
    tmp_path: Path, web: float | None, axis: str, n: float, sign: int
) -> None:
    # A cantilever with an end load: M = P * L, and N in a fixed ratio to M.
    share = 1 - n if web is None else _reduction(web, axis, n)
    ratio = n * F_Y * 0.02 / (share * M_PL / L)
    properties = PROPERTIES.replace("W_pl_y", f"W_pl_{axis}")
    if web is not None:
        properties = properties.replace("A=0.02", f"A=0.02 A_web={0.02 * web}")
    direction = "FZ" if axis == "y" else "FY"
    script = tmp_path / "model.mfs"
    script.write_text(
        f"{properties}node N1 x=0 z=0\nnode N2 x={L} z=0\nbeam B1 N1 N2\n"
        "support N1 DX=true DY=true DZ=true RX=true RY=true RZ=true\n"
        f"load node N2 direction={direction} value=1000 case=default\n"
        f"load node N2 direction=FX value={sign * ratio * 1000} case=default\n"
        + PLASTIC,
        encoding="utf-8",
    )
    write_model(script, tmp_path / "model.json")
    output = tmp_path / "model.out"
    generate_and_run(tmp_path / "model.json", tmp_path / "model.py", output)
    [result] = read_plastic_results(output)
    exact = share * M_PL / L / 1000
    # The straight sides stay inside the exact curve, by at most 0.5 %.
    assert exact * 0.995 <= result.factor <= exact * (1 + 1e-4)
    assert result.hinges == [("B1", 0)]
    text = output.read_text(encoding="utf-8")
    printed = re.search(rf"M{axis} of beam B1 at 0 m \((\S+) of M_pl\)", text)
    assert float(printed[1]) == pytest.approx(share, abs=6e-3)


def test_tie_yields_without_bending(tmp_path: Path) -> None:
    supports = HINGED.format("N1", "true") + HINGED.format("N2", "false")
    load = "load node N2 direction=FX value=1000 case=default\n"
    result = _run(tmp_path, BEAM + supports + load + PLASTIC)
    assert result.factor == pytest.approx(F_Y * 0.02 / 1000, rel=1e-4)
    text = (tmp_path / "model.out").read_text(encoding="utf-8")
    assert "Hinge 1: load factor 4700, N of beam B1 at" in text
    assert result.place == "DX at node N2"


def test_clamped_beam_with_axial_force_at_midspan(tmp_path: Path) -> None:
    # Only the left half carries an axial force, N = P. The hinges at the left end
    # and at midspan are reduced by it, the one at the right end is not:
    # P*L/2 = 3*M_pl*(1 - n) + M_pl with n = P / N_pl.
    commands = BEAM.replace(
        "beam B1 N1 N2\n",
        f"node N3 x={L / 2} z=0\nbeam B1 N1 N3\nbeam B2 N3 N2\n",
    )
    supports = FIXED.format("N1") + FIXED.format("N2").replace("DX=true", "DX=false")
    loads = (
        "load node N3 direction=FZ value=1000 case=default\n"
        "load node N3 direction=FX value=1000 case=default\n"
    )
    result = _run(tmp_path, commands + supports + loads + PLASTIC)
    exact = 4 * M_PL / (L / 2 + 3 * M_PL / (F_Y * 0.02))
    assert result.factor == pytest.approx(exact / 1000, rel=1e-4)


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
    source = BEAM.replace(f"W_pl_y={W_PL}", f"W_pl_y={W_PL} W_pl_z=2E-4 A_web=5E-3")
    model = compile_commands(f"{source}combination SLS default=1\n{PLASTIC}")
    assert model["analysis"] == {"order": 1, "plastic": True}
    assert compile_commands(model_to_commands(model)) == model
    for commands, message in (
        (BEAM.replace(f" f_y={F_Y}", "") + PLASTIC, "needs f_y="),
        (BEAM.replace(f" W_pl_y={W_PL}", "") + PLASTIC, "needs W_pl_y="),
        (f"{BEAM}analysis order=2 plastic=true\n", "first-order"),
        (BEAM.replace("N1 N2", "N1 N2 tension_only=true") + PLASTIC, "tension"),
        (BEAM.replace(f"f_y={F_Y}", "f_y=0"), "f_y must be positive"),
        (BEAM.replace("A=0.02", "A=0.02 A_web=0"), "A_web must be positive"),
        (BEAM.replace("A=0.02", "A=0.02 A_web=0.018"), "A_web must be at most"),
        (BEAM.replace("A=0.02", "A=0.02 A_web=0.03"), "A_web must be at most"),
    ):
        with pytest.raises(ValueError, match=message):
            compile_commands(commands)
