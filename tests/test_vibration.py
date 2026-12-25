# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 22:10 CET: Claude Opus 5.6: Checks natural frequencies against closed forms

"""Natural frequencies and modal masses against closed-form solutions."""

import math
from pathlib import Path

import pytest
from scipy.optimize import brentq

from myfem.buckling_results import VibrationResult, read_vibrations
from myfem.pynite_export import CalculationError, generate_and_run
from myfem.script import compile_commands, model_to_commands, write_model

E, G, RHO, GRAVITY = 210e9, 80.77e9, 78500.0, 9.81
A, I_YY, I_ZZ, I_T = 0.01491, 0.0002517, 0.00008563, 0.00000185
PROPERTIES = (
    f"material S E={E} G={G} nu=0.3 rho={RHO}\n"
    f"section H A={A} I_yy={I_YY} I_zz={I_ZZ} I_T={I_T}\n"
)
LENGTH = 6.0
MASS = RHO / GRAVITY * A  # kg/m
SPAN = (
    f"node N1 x=0 z=0\nnode N2 x={LENGTH} z=0\nbeam B1 N1 N2\n"
    "support N1 DX=true DZ=true RY=false\nsupport N2 DX=false DZ=true RY=false\n"
)
CANTILEVER = (
    f"node N1 x=0 z=0\nnode N2 x={LENGTH} z=0\nbeam B1 N1 N2\n"
    "support N1 DX=true DZ=true RY=true\n"
)


def _run(tmp_path: Path, commands: str) -> VibrationResult:
    script = tmp_path / "model.mfs"
    script.write_text(PROPERTIES + commands, encoding="utf-8")
    write_model(script, tmp_path / "model.json")
    output = tmp_path / "model.out"
    generate_and_run(tmp_path / "model.json", tmp_path / "model.py", output)
    result = read_vibrations(output)
    assert result is not None
    return result


def _bending(number: int, inertia: float = I_YY, mass: float = MASS) -> float:
    """Return a frequency of a simply supported beam."""
    return (
        (number * math.pi / LENGTH) ** 2 * math.sqrt(E * inertia / mass) / 2 / math.pi
    )


def test_simply_supported_beam(tmp_path: Path) -> None:
    result = _run(tmp_path, SPAN + "analysis vibration=4\n")
    along = math.sqrt(E * GRAVITY / RHO) / 4 / LENGTH
    expected = sorted([*map(_bending, (1, 2, 3, 4)), along])[:4]
    assert [mode.frequency for mode in result.modes] == pytest.approx(
        expected, rel=2e-3
    )
    first = result.modes[0]
    assert first.masses == pytest.approx((0, 0, 800 / math.pi**2), abs=0.06)
    assert result.modes[1].masses[2] == pytest.approx(0, abs=0.06)
    assert max(abs(point[3]) for point in first.shape["B1"]) == pytest.approx(1)
    assert f"{MASS * LENGTH:.6g} kg" in result.notes[0]
    # Twist out of the plane is not hidden; the supports hold RZ by default.
    twist = math.sqrt(G * I_T * GRAVITY / RHO / (I_YY + I_ZZ)) / 2 / LENGTH
    assert f"{twist:.3g}" in result.notes[-1]


def test_spatial_model_lists_all_directions(tmp_path: Path) -> None:
    result = _run(
        tmp_path,
        SPAN.replace("DZ=true RY=false", "DZ=true RY=false RZ=false")
        + "load node N2 direction=FY value=1 case=default\nanalysis vibration=8\n",
    )
    twist = math.sqrt(G * I_T * GRAVITY / RHO / (I_YY + I_ZZ)) / 2 / LENGTH
    calculated = [mode.frequency for mode in result.modes]
    for expected in (_bending(1), _bending(1, I_ZZ), _bending(2, I_ZZ), twist):
        nearest = min(calculated, key=lambda value: abs(value - expected))
        assert nearest == pytest.approx(expected, rel=2e-3)


def test_loads_as_mass(tmp_path: Path) -> None:
    """Uniform, nodal, and upward loads, and self-weight that must not count twice."""
    result = _run(
        tmp_path,
        SPAN
        + "load self_weight case=G\nload distributed B1 value_start=5E3 value_end=5E3 case=Q\n"
        "load distributed B1 value_start=-9E3 value_end=-9E3 case=W\n"
        "load node N2 direction=FX value=9E3 case=G\n"
        "combination QP G=1 Q=0.3 W=1\nanalysis vibration=1 mass=QP\n",
    )
    mass = MASS + 0.3 * 5e3 / GRAVITY
    assert result.modes[0].frequency == pytest.approx(_bending(1, mass=mass), rel=1e-3)
    assert f"loads {0.3 * 5e3 / GRAVITY * LENGTH:.6g} kg" in result.notes[0]


@pytest.mark.parametrize("at_node", (True, False))
def test_cantilever_with_a_mass_at_its_end(tmp_path: Path, at_node: bool) -> None:
    load = (
        "load node N2 direction=FZ value=10E3 case=default\n"
        if at_node
        else f"load point B1 direction=FZ value=10E3 position={LENGTH}\n"
    )
    result = _run(tmp_path, CANTILEVER + load + "analysis vibration=2 mass=SLS\n")
    ratio = 10e3 / GRAVITY / MASS / LENGTH

    def equation(x: float) -> float:
        return (
            1
            + math.cos(x) * math.cosh(x)
            + ratio * x * (math.cos(x) * math.sinh(x) - math.sin(x) * math.cosh(x))
        )

    for mode, limits in zip(result.modes, ((0.5, 1.8), (3, 4.7)), strict=True):
        root = brentq(equation, *limits)
        expected = (root / LENGTH) ** 2 * math.sqrt(E * I_YY / MASS) / 2 / math.pi
        assert mode.frequency == pytest.approx(expected, rel=1e-3)


def test_axial_force_lowers_the_frequency(tmp_path: Path) -> None:
    critical = math.pi**2 * E * I_YY / LENGTH**2
    commands = (
        SPAN + f"load node N2 direction=FX value={-critical / 4} case=default\n"
        "analysis order={order} vibration=1 mass=SLS\n"
    )
    for order, factor in ((1, 1), (2, math.sqrt(0.75))):
        result = _run(tmp_path, commands.format(order=order))
        assert result.modes[0].frequency == pytest.approx(
            factor * _bending(1), rel=1e-3
        )


def test_mass_on_springs(tmp_path: Path) -> None:
    """A stiff short beam on a support spring, with a spring to a second mass."""
    stiffness, load = 1e6, 1e5
    result = _run(
        tmp_path,
        "section R A=1E-4 I_yy=1 I_zz=1 I_T=1\n"
        "node N1 x=0 z=0\nnode N2 x=1 z=0\nnode N3 x=1 z=1\nbeam B1 N1 N2 section=R\n"
        f"support N1 DX=true DZ=false RY=true k_DZ={stiffness}\n"
        "support N3 DX=true DZ=false RY=true\n"
        f"spring S1 N2 N3 k_DZ={stiffness}\n"
        f"load node N2 direction=FZ value={load} case=default\n"
        f"load node N3 direction=FZ value={load} case=default\n"
        "analysis vibration=2 mass=SLS\n",
    )
    for mode, sign in zip(result.modes, (-1, 1), strict=True):
        square = stiffness * GRAVITY / load * (3 + sign * math.sqrt(5)) / 2
        assert mode.frequency == pytest.approx(
            math.sqrt(square) / 2 / math.pi, rel=1e-3
        )
    assert sum(mode.masses[2] for mode in result.modes) == pytest.approx(100, abs=0.2)


def test_large_structure_uses_the_sparse_solver(tmp_path: Path) -> None:
    """Many beams in a row vibrate like one beam."""
    count = 20
    nodes = "".join(f"node N{i} x={i * LENGTH / count} z=0\n" for i in range(count + 1))
    beams = "".join(f"beam B{i} N{i} N{i + 1}\n" for i in range(count))
    result = _run(
        tmp_path,
        f"{nodes}{beams}support N0 DX=true DZ=true RY=false\n"
        f"support N{count} DX=false DZ=true RY=false\nanalysis vibration=2\n",
    )
    frequencies = [mode.frequency for mode in result.modes]
    assert frequencies == pytest.approx([_bending(1), _bending(2)], rel=1e-3)


def test_offset_and_hinge_spring_change_the_frequency(tmp_path: Path) -> None:
    """A soft spring lets the beam rotate: between clamped and simply supported."""
    clamped = CANTILEVER + "support N2 DX=true DZ=true RY=true\nanalysis vibration=1\n"
    values = [
        _run(tmp_path, clamped.replace("beam B1 N1 N2", f"beam B1 N1 N2 {option}"))
        .modes[0]
        .frequency
        for option in ("k_start_Ry=1 k_end_Ry=1", "k_start_Ry=1E7 k_end_Ry=1E7", "")
    ]
    assert values == sorted(values)
    assert values[0] == pytest.approx(_bending(1), rel=1e-3)
    root = 4.730040745
    expected = (root / LENGTH) ** 2 * math.sqrt(E * I_YY / MASS) / 2 / math.pi
    assert values[2] == pytest.approx(expected, rel=1e-3)


def test_options_and_errors(tmp_path: Path) -> None:
    text = (
        PROPERTIES
        + SPAN
        + "load node N2 direction=FX value=1 case=G\ncombination 7 G=1\n"
    )
    model = compile_commands(text + "analysis vibration=3 mass=7\n")
    assert model["analysis"] == {"order": 1, "vibration_modes": 3, "mass": "7"}
    assert compile_commands(model_to_commands(model))["analysis"] == model["analysis"]
    for options, message in (
        ("vibration=2 mass=X", "Unknown load combination"),
        ("mass=7", "needs vibration"),
        ("vibration=1.5", "integer"),
        ("vibration=99", "must be 0 to"),
        ("vibration=1 solver=analytic", "natural frequencies"),
    ):
        with pytest.raises(ValueError, match=message):
            compile_commands(f"{text}analysis {options}\n")
    with pytest.raises(CalculationError, match="no mass"):
        _run(
            tmp_path,
            "material L E=1E9 G=1E9 nu=0 rho=0\n"
            + SPAN.replace("N1 N2", "N1 N2 material=L")
            + "analysis vibration=1\n",
        )
