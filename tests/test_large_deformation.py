# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-26

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes

"""Third-order theory against exact solutions, benchmarks, and first-order theory."""

import copy
import json
import math
from pathlib import Path

import numpy as np
import pytest
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
from test_analytic import SPATIAL, STRAINS

from myfem.analytic import Frame, solve
from myfem.iq100_export import iq100_file
from myfem.pynite_export import generate_and_run
from myfem.script import compile_commands, model_to_commands

EI, L = 210e9 * 1e-4, 6.0
CANTILEVER = (
    "material M E=210E9 G=81E9 nu=0.3 rho=0\n"
    "section S A=100 I_yy=1E-4 I_zz=1E-2 I_T=1E-2\n"
    f"node A x=0 z=0\nnode B x={L} z=0\nbeam AB A B material=M section=S\n"
    "support A DX=true DZ=true RY=true\n"
)
LARGE = "analysis order=3\n"


def _solved(commands: str):
    return solve(compile_commands(commands), {"default": 1.0})


@pytest.mark.parametrize("turns", [0.25, 1.0, 1.5])
def test_end_moment_rolls_a_cantilever_into_a_circle(turns: float) -> None:
    angle = 2 * math.pi * turns
    moment, radius = EI * angle / L, L / angle
    frame = _solved(
        f"{CANTILEVER}load node B direction=MY value={moment} case=default\n{LARGE}"
    )
    moved = frame.displacement("B")
    assert L + moved[0] == pytest.approx(radius * math.sin(angle), abs=2e-5)
    assert moved[2] == pytest.approx(-radius * (1 - math.cos(angle)), abs=2e-5)
    assert frame.extremes("AB", 10) == pytest.approx((moment, moment))
    assert frame.reaction("A")[4] == pytest.approx(-moment)


def _elastica(across: float, along: float, moment: float) -> np.ndarray:
    """Return x and z of the end of the cantilever; ``moment`` is near the exact one."""

    def ends(curvature: float) -> np.ndarray:
        def change(_: float, state: np.ndarray) -> list[float]:
            turn, bend = state[:2]
            force = across * math.cos(turn) - along * math.sin(turn)
            return [bend, -force / EI, math.cos(turn), math.sin(turn)]

        start = [0, curvature, 0, 0]
        return solve_ivp(change, (0, L), start, rtol=1e-10, atol=1e-12).y[:, -1]

    guess = abs(moment) / EI
    return ends(brentq(lambda k: ends(k)[1], 0.98 * guess, 1.02 * guess))[2:]


@pytest.mark.parametrize(("across", "along"), [(5.0, 0.0), (0.03, -1.152)])
def test_cantilever_agrees_with_the_elastica(across: float, along: float) -> None:
    """A large side load, and a state far beyond the critical load."""
    across *= EI / L**2
    along *= math.pi**2 * EI / (4 * L**2)
    frame = _solved(
        f"{CANTILEVER}load node B direction=FZ value={across} case=default\n"
        f"load node B direction=FX value={along} case=default\n{LARGE}"
    )
    x, z = _elastica(across, along, frame.state("AB", 0)[10])
    moved = frame.displacement("B")
    assert (L + moved[0], moved[2]) == pytest.approx((x, z), rel=1e-5)
    # Equilibrium of the deformed beam
    moment = across * (L + moved[0]) - along * moved[2]
    assert abs(frame.state("AB", 0)[10]) == pytest.approx(moment, rel=1e-8)


def test_critical_load_stops_the_calculation() -> None:
    critical = math.pi**2 * EI / (4 * L**2)
    text = f"{CANTILEVER}load node B direction=FX value={{}} case=default\n{LARGE}"
    _solved(text.format(-0.99 * critical))
    with pytest.raises(ValueError, match="critical load.* gives way mainly in DZ"):
        _solved(text.format(-1.05 * critical))


def test_curved_beam_in_space_agrees_with_the_benchmark() -> None:
    """45 degree bend of Bathe and Bolourchi; end by Simo and Vu-Quoc."""
    count, radius = 8, 100.0
    text = (
        "model 3D xz x=right z=down\nmaterial M E=1E7 G=5E6 nu=0 rho=0\n"
        f"section S A=1 I_yy={1 / 12} I_zz={1 / 12} I_T={1 / 6}\n"
    )
    for i in range(count + 1):
        angle = math.pi / 4 * i / count
        x, y = radius * (1 - math.cos(angle)), radius * math.sin(angle)
        text += f"node N{i} x={x} y={y} z=0\n"
    for i in range(count):
        text += f"beam B{i} N{i} N{i + 1} material=M section=S\n"
    frame = _solved(
        f"{text}support N0 DX=true DY=true DZ=true RX=true RY=true RZ=true\n"
        f"load node N{count} direction=FZ value=600 case=default\n{LARGE}"
    )
    place = frame.displacement(f"N{count}")[:3] + [
        radius * (1 - math.cos(math.pi / 4)),
        radius * math.sin(math.pi / 4),
        0,
    ]
    assert place == pytest.approx([15.79, 47.23, 53.37], rel=4e-3)


@pytest.mark.parametrize("bedding", ["", " bedding_DZ=2E5 bedding_Dy=1E5"])
def test_small_loads_agree_with_first_order_theory(bedding: str) -> None:
    """Hinges, springs, inclined supports, settlements, temperature, and bedding."""
    beam = "beam B1 N2 N3 material=M section=V"
    data = compile_commands(f"{SPATIAL}{STRAINS}".replace(beam, beam + bedding))
    small = 1e-5
    data = copy.deepcopy(data)
    for support in data["supports"]:
        for dof in support.get("displacements", {}):
            support["displacements"][dof] *= small
    factors = {load["case"]: small for load in data["loads"]}
    first = Frame(data, factors)
    large = solve({**data, "analysis": {"order": 3}}, factors)
    for beam in first.parts:
        places = [share * first.length(beam) for share in (0.05, 0.33, 0.61, 0.95)]
        wanted = np.array([first.state(beam, x) for x in places])
        found = np.array([large.state(beam, x) for x in places])
        for start in (0, 3, 6, 9):
            part = slice(start, start + 3)
            size = np.abs(wanted[:, part]).max()
            assert found[:, part] == pytest.approx(wanted[:, part], abs=1e-6 * size)
    for support in data["supports"]:
        node = support["node"]
        assert large.reaction(node) == pytest.approx(first.reaction(node), abs=1e-5)


def test_plane_frame_that_gives_way_sideways_gets_a_warning(tmp_path: Path) -> None:
    text = CANTILEVER.replace("I_zz=1E-2 I_T=1E-2", "I_zz=1E-6 I_T=1E-6")
    text += "load node B direction=FZ value=60000 case=default\n"
    assert "WARNING" not in _run(f"{CANTILEVER}{text.splitlines()[-1]}\n", tmp_path)
    log = _run(text, tmp_path)
    assert "Third-order theory" in log
    assert "WARNING: SLS: The results are only valid if the structure is held" in log
    assert "FORMULAS" not in log


def _run(commands: str, folder: Path) -> str:
    model = folder / "model.json"
    model.write_text(json.dumps(compile_commands(commands + LARGE)), encoding="utf-8")
    generate_and_run(model, model.with_suffix(".py"), model.with_suffix(".out"))
    return model.with_suffix(".out").read_text(encoding="utf-8")


def test_round_trip_and_limits() -> None:
    model = compile_commands(CANTILEVER + LARGE)
    assert model["analysis"] == {"order": 3}
    again = compile_commands(model_to_commands(model))
    assert again["analysis"] == {"order": 3}
    with pytest.raises(ValueError, match="PyNite has no third-order theory"):
        compile_commands(f"{CANTILEVER}analysis order=3 solver=pynite\n")
    with pytest.raises(ValueError, match="does not support buckling modes"):
        compile_commands(f"{CANTILEVER}analysis order=3 buckling=2\n")
    with pytest.raises(ValueError, match="IQ 100 has no third-order theory"):
        iq100_file(model, model["load_combinations"][0])
