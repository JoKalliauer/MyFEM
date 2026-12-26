# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 08:16 CET: Claude Opus 5.6: Checks the analytical solver with closed solutions and PyNite
# 2026-12-25 18:19 CET: Claude Opus 5.6: Records solver=pynite too
# 2026-12-26 15:48 CET: Claude Opus 5.6: Compares second-order theory of both solvers
# 2026-12-26 16:31 CET: Claude Opus 5.6: Connects beams only at their ends, like the analytical solver
# 2026-12-26 20:59 CET: Claude Opus 5.6: Tests the equations of second-order axial forces

"""Analytical solver, compared with closed solutions and with PyNite."""

import math
import re
from pathlib import Path

import numpy as np
import pytest
from test_envelopes import _assert_same, _printed_reactions, _run

from myfem.analytic import solve
from myfem.beam_results import read_beam_results
from myfem.pynite_export import CalculationError, generate_and_run
from myfem.script import compile_commands, model_to_commands, write_commands

E, I, L = 210e9, 1e-4, 6.0
EI = E * I
PROPERTIES = (
    "material M E=210E9 G=81E9 nu=0.3 rho=78500 alpha=1.2E-5\n"
    "section S A=0.01 I_yy=1E-4 I_zz=1E-4 I_T=1E-5\n"
    "section V A=0.01 I_yy=2E-4 I_zz=1E-4 I_T=1E-5 A_Vy=0.005 A_Vz=0.004\n"
)
BEAM = (
    f"{PROPERTIES}node A x=0 z=0\nnode B x={L} z=0\nbeam AB A B material=M section=S\n"
)
SIMPLE = (
    f"{BEAM}support A DX=true DZ=true RY=false\nsupport B DX=false DZ=true RY=false\n"
)
FIXED = f"{BEAM}support A DX=true DZ=true RY=true\n"
Q = 1e4
UNIFORM = f"load distributed AB direction=FZ value_start={Q} value_end={Q}\n"
# Everything that both solvers support, also out of the plane
SPATIAL = (
    PROPERTIES + "node N1 x=0 y=0 z=0\nnode N2 x=0 y=0 z=-4\nnode N3 x=5 y=1 z=-4\n"
    "node N4 x=11 y=0 z=-3\nnode N5 x=5 y=1 z=0\n"
    "beam C1 N1 N2 material=M section=V\nbeam B1 N2 N3 material=M section=V\n"
    "beam B2 N3 N4 material=M section=S release_start=Ry,Rz\n"
    "beam C2 N5 N3 material=M section=S\n"
    "support N1 DX=true DY=true DZ=true RX=true RY=true RZ=true\n"
    "support N5 DX=true DY=true DZ=true RX=true RY=false RZ=true u_DZ=0.004\n"
    "support N4 DX=false DY=true DZ=true RX=true RY=false RZ=false rotate_RY=0.3 "
    "rotate_RX=0.2 k_RZ=3E5\n"
    "load self_weight\n"
    "load node N2 direction=FX value=20000 case=default\n"
    "load node N3 direction=MZ value=9000 case=default\n"
    "load distributed B1 direction=FZ reference=projected value_start=5000 "
    "value_end=20000 position_start=0.7 position_end=3.9\n"
    "load distributed C1 direction=Fz value_start=3000 value_end=1000\n"
    "load point B2 direction=FZ value=30000 position=2.3\n"
    "load point B2 direction=MX value=4000 position=4.1\n"
    "load point C1 direction=MY value=8000 position=1.3\n"
)
STRAINS = (
    "load temperature B1 uniform=20 gradient_z=30 gradient_y=10\n"
    "load prestress B2 value=50000\n"
)


def _solved(commands: str):
    return solve(compile_commands(commands), {"default": 1.0})


def test_simply_supported_beam_is_exact() -> None:
    frame = _solved(f"{SIMPLE}{UNIFORM}")
    middle = frame.state("AB", L / 2)
    assert middle[10] == pytest.approx(Q * L**2 / 8, rel=1e-10)
    assert middle[2] == pytest.approx(5 * Q * L**4 / (384 * EI), rel=1e-10)
    assert frame.extremes("AB", 10)[0] == pytest.approx(Q * L**2 / 8, rel=1e-10)
    assert frame.reaction("A")[2] == pytest.approx(-Q * L / 2)


def test_beam_column_of_second_order_theory_is_exact() -> None:
    """Compression with a uniform load: M = q / k^2 * (1 / cos(k L / 2) - 1)."""
    force = 0.6 * math.pi**2 * EI / L**2
    commands = (
        f"{SIMPLE}{UNIFORM}load node B direction=FX value={-force} case=default\n"
    )
    frame = _solved(f"{commands}analysis order=2 solver=analytic\n")
    wave = math.sqrt(force / EI)
    wanted = Q / wave**2 * (1 / math.cos(wave * L / 2) - 1)
    assert frame.state("AB", L / 2)[10] == pytest.approx(wanted, rel=1e-9)
    assert frame.extremes("AB", 10)[0] == pytest.approx(wanted, rel=1e-9)
    # Tension reduces the moment: q / k^2 * (1 - 1 / cosh(k L / 2)).
    frame = _solved(
        f"{commands.replace(f'value={-force}', f'value={force}')}"
        "analysis order=2 solver=analytic\n"
    )
    wanted = Q / wave**2 * (1 - 1 / math.cosh(wave * L / 2))
    assert frame.state("AB", L / 2)[10] == pytest.approx(wanted, rel=1e-9)


@pytest.mark.parametrize(
    ("model", "factor"), [(SIMPLE, 1.0), (FIXED, 0.25)], ids=["pinned", "cantilever"]
)
def test_critical_load_is_found_exactly(model: str, factor: float) -> None:
    critical = factor * math.pi**2 * EI / L**2
    text = "{}load node B direction=FX value={} case=default\nanalysis order=2 {}\n"
    # The section is equal in both directions, so hold the other one.
    model = model.replace("DZ=true", "DY=true DZ=true RZ=true")
    model = model.replace("I_zz=1E-4", "I_zz=1E-2")
    _solved(text.format(model, -0.9999 * critical, "solver=analytic"))
    for load in (1.0001, 3.0, 6.0, 20.0):
        with pytest.raises(ValueError, match="critical load"):
            _solved(text.format(model, -load * critical, "solver=analytic"))


def test_shear_strains_lower_the_critical_load() -> None:
    """Engesser: P = P_E / (1 + P_E / (G A_V))."""
    model = SIMPLE.replace("section=S", "section=V").replace("A_Vz=0.004", "A_Vz=1E-5")
    model = model.replace("I_zz=1E-4", "I_zz=1E-2")
    euler = math.pi**2 * 2 * EI / L**2
    critical = euler / (1 + euler / (81e9 * 1e-5))
    text = "{}load node B direction=FX value={} case=default\n{}"
    order = "analysis order=2 solver=analytic\n"
    _solved(text.format(model, -0.9999 * critical, order))
    with pytest.raises(ValueError, match="critical load"):
        _solved(text.format(model, -1.0001 * critical, order))


def test_long_beam_on_elastic_bedding_is_exact() -> None:
    """Point load on an infinite beam: M = P / (4 b), w = P b / (2 k)."""
    bedding, force, length = 2e7, 1e5, 60
    model = (
        BEAM.replace(f"x={L}", f"x={length}")
        .replace("section=S", f"section=S bedding_DZ={bedding}")
        .replace("node B", "node C x=0 z=9\nnode B")
    ).replace("node C x=0 z=9\n", "")
    frame = _solved(
        f"{model}support A DX=true DZ=false RY=false\n"
        f"load point AB direction=FZ value={force} position={length / 2}\n"
    )
    root = (bedding / (4 * EI)) ** 0.25
    state = frame.state("AB", length / 2)
    assert state[10] == pytest.approx(force / (4 * root), rel=1e-9)
    assert state[2] == pytest.approx(force * root / (2 * bedding), rel=1e-9)
    place = 1.5
    wave = math.exp(-root * place) * (math.cos(root * place) - math.sin(root * place))
    assert frame.state("AB", length / 2 + place)[10] == pytest.approx(
        force / (4 * root) * wave, rel=1e-8
    )


def test_heavy_column_buckles_under_its_own_weight() -> None:
    """The axial force varies: q L = 7.8373 E I / L^2 (Greenhill)."""
    length = 40.0
    weight = 7.83735 * EI / length**3
    model = (
        PROPERTIES.replace("I_zz=1E-4", "I_zz=1E-2") + f"node A x=0 z=0\n"
        f"node B x=0 z={-length}\nbeam AB A B material=M section=S\n"
        "support A DX=true DZ=true RY=true\n"
        "load distributed AB direction=FZ value_start={0} value_end={0}\n"
        "analysis order=2 solver=analytic\n"
    )
    _solved(model.format(0.9995 * weight))
    with pytest.raises(ValueError, match="critical load"):
        _solved(model.format(1.0005 * weight))


@pytest.mark.parametrize(
    "bedding", ["", " bedding_DX=2E5 bedding_Dy=1E5 bedding_Ry=1E5"]
)
def test_agrees_with_pynite(tmp_path: Path, bedding: str) -> None:
    commands = SPATIAL.replace("beam C2 N5 N3", f"beam C2 N5 N3{bedding}") + STRAINS
    pynite = _run(tmp_path, commands)["SLS"]
    reactions = _printed_reactions(tmp_path, "SLS")
    analytic = _run(tmp_path, f"{commands}analysis solver=analytic\n")["SLS"]
    pynite.lower, analytic.lower = pynite.diagrams, analytic.diagrams
    # With bedding, PyNite approximates the beam by short elements.
    _assert_same(analytic, pynite, 0.1 if bedding else 0.011)
    found = _printed_reactions(tmp_path, "SLS")
    assert found.keys() == reactions.keys()
    for node, values in reactions.items():
        assert found[node] == pytest.approx(values, abs=0.1 if bedding else 0.011), node
    for beam, points in pynite.deflections.items():
        assert np.array(analytic.deflections[beam]) == pytest.approx(
            np.array(points), abs=0.02
        )


def test_second_order_agrees_with_pynite(tmp_path: Path) -> None:
    commands = SPATIAL.replace("value=20000", "value=100000").replace(
        "load self_weight\n",
        "load node N3 direction=FZ value=500000 case=default\nload self_weight\n",
    )
    results = [
        _run(tmp_path, f"{commands}analysis order=2 solver={solver}\n")["SLS"]
        for solver in ("pynite", "analytic")
    ]
    for beam, forces in results[0].extremes.items():
        for name, wanted in forces.items():
            size = max(1.0, *map(abs, wanted))
            assert results[1].extremes[beam][name] == pytest.approx(
                wanted, abs=0.02 * size
            ), (beam, name)


def _values(text: str, beam: str) -> list[tuple[float, float, dict[str, str]]]:
    """Return the start, end, and formulas of all parts of a beam."""
    parts = []
    for line in text.split("=== FORMULAS")[1].splitlines():
        if match := re.match(rf"{beam}, x = (\S+) to ([^:,]+)", line):
            parts.append((float(match[1]), float(match[2]), {}))
        elif line.startswith("  ") and parts and " = " in line:
            name, formula = line.strip().split(" = ")
            parts[-1][2][name] = formula
        elif not line.startswith("  ") and parts:
            break
    return parts


@pytest.mark.parametrize(
    "case",
    [
        UNIFORM,
        "load distributed AB direction=FZ value_start=0 value_end=9E3\n",
        f"{UNIFORM}load node B direction=FX value=-3E6 case=default\n",
        f"{UNIFORM}load node B direction=FX value=2E6 case=default\n",
        f"{UNIFORM}load node B direction=FX value=-1E4 case=default\n",
        "bedding",
    ],
)
def test_formulas_describe_the_results(tmp_path: Path, case: str) -> None:
    commands = f"{SIMPLE}{UNIFORM if case == 'bedding' else case}"
    if case == "bedding":
        commands = commands.replace("section=S", "section=S bedding_DZ=5E6")
    order = 2 if "FX" in case else 1
    commands = commands.replace("I_zz=1E-4", "I_zz=1E-2")
    result = _run(tmp_path, f"{commands}analysis order={order} solver=analytic\n")[
        "SLS"
    ]
    parts = _values((tmp_path / "model.out").read_text(encoding="utf-8"), "AB")
    functions = {name: getattr(math, name) for name in ("sin", "cos", "exp")}
    for name in ("My", "Vz"):
        assert all(name in formulas for *_, formulas in parts)
        for tenth, value in result.diagrams["AB"][name]:
            place = tenth / 10 * L
            start, _, formulas = next(p for p in parts if place <= p[1] + 1e-6)
            text = formulas[name].replace("^", "**")
            found = eval(text, {"__builtins__": {}}, {**functions, "s": place - start})
            assert found == pytest.approx(value, abs=0.01)


def test_temperature_works_with_second_order_theory() -> None:
    """A heated beam between fixed supports has N = -E A alpha T."""
    model = SIMPLE.replace("DX=false", "DX=true").replace("I_zz=1E-4", "I_zz=1E-2")
    frame = _solved(
        f"{model}{UNIFORM}load temperature AB uniform=100\n"
        "analysis order=2 solver=analytic\n"
    )
    force = E * 0.01 * 1.2e-5 * 100
    wave = math.sqrt(force / EI)
    assert frame.state("AB", 0)[6] == pytest.approx(-force)
    assert frame.state("AB", L / 2)[10] == pytest.approx(
        Q / wave**2 * (1 / math.cos(wave * L / 2) - 1), rel=1e-9
    )


def test_mechanisms_are_rejected(tmp_path: Path) -> None:
    loose = (
        f"{SIMPLE.replace('DX=true', 'DX=false')}{UNIFORM}analysis solver=analytic\n"
    )
    with pytest.raises(CalculationError, match="can move freely"):
        _run(tmp_path, loose)


def test_round_trip_and_unsupported_features() -> None:
    commands = f"{SIMPLE}{UNIFORM}analysis order=2 solver=analytic\n"
    model = compile_commands(commands)
    assert model["analysis"] == {"order": 2, "solver": "analytic"}
    again = compile_commands(model_to_commands(model))
    assert again["analysis"] == model["analysis"]
    plain = compile_commands(f"{SIMPLE}{UNIFORM}analysis solver=pynite\n")
    # Named solvers stay in the file, because the GUI may prefer another one.
    assert plain["analysis"] == {"order": 1, "solver": "pynite"}
    for extra, message in (
        ("envelope X default=1\nanalysis solver=analytic", "envelopes"),
        ("analysis buckling=2 solver=analytic", "buckling modes"),
        ("analysis solver=other", "pynite or analytic"),
    ):
        with pytest.raises(ValueError, match=message):
            compile_commands(f"{SIMPLE}{UNIFORM}{extra}\n")


# A frame whose horizontal load moves the axial forces from one column to the other.
SWAY = (
    PROPERTIES + "node A x=0 z=0\nnode B x=0 z=-6\nnode C x=5 z=-6\nnode D x=5 z=0\n"
    "beam AB A B material=M section=S\nbeam BC B C material=M section=S\n"
    "beam DC D C material=M section=S\n"
    "support A DX=true DZ=true RY=true\nsupport D DX=true DZ=true RY=true\n"
    "load node B direction=FZ value=600000 case=default\n"
    "load node C direction=FZ value=600000 case=default\n"
    "load point AB direction=FX value=40000 position=4.1 case=default\n"
    "analysis order=2 solver={}\n"
)


def _diagrams(commands: str, folder: Path) -> dict[str, dict[str, list[float]]]:
    folder.mkdir()
    paths = [folder / f"m.{suffix}" for suffix in ("json", "py", "out")]
    write_commands(commands, paths[0])
    generate_and_run(*paths)
    result = next(iter(read_beam_results(paths[2]).values()))
    return {
        beam: {
            name: [value for _, value in diagrams[name]] for name in ("N", "Vz", "My")
        }
        | {f"{name} limits": list(result.extremes[beam][name]) for name in ("N", "My")}
        for beam, diagrams in result.diagrams.items()
    }


def test_pynite_repeats_second_order_theory_like_the_analytical_solver(
    tmp_path: Path,
) -> None:
    """Also behind the point load, where PyNite's own moments would jump."""
    exact = _diagrams(SWAY.format("analytic"), tmp_path / "a")
    found = _diagrams(SWAY.format("pynite"), tmp_path / "p")
    for beam, rows in exact.items():
        for name, values in rows.items():
            assert found[beam][name] == pytest.approx(values, abs=0.15), (beam, name)


@pytest.mark.parametrize(
    "beams",
    (
        "beam BC B C material=M section=S\n",
        "beam BC B C material=M section=S release_start=Dz\n",
        "beam BC B C material=M section=S\nload jump BC direction=Dz value=0.01 position=2 case=default\n",
        "beam BC B C material=M section=S bedding_DX=1E6 bedding_DZ=1E6\n",
    ),
)
def test_newtons_method_fulfils_the_equations_of_the_axial_forces(beams: str) -> None:
    """Each step squares the relative error, so few steps are enough."""
    frame = _solved(
        f"{PROPERTIES}node A x=0 z=0\nnode B x=0 z=-5\nnode C x=6 z=-6\nbeam AB A B material=M section=S\n"
        f"{beams}support A DX=true DZ=true RY=true\n"
        "support C DX=true DZ=true RY=false\n"
        "load node B direction=FX value=20E3 case=default\n"
        "load distributed BC direction=FZ value_start=20E3 value_end=5E3 case=default\n"
        "analysis order=2 solver=analytic\n"
    )
    assert 2 <= len(frame.residuals) <= 5
    assert frame.residuals[0] > 1.0  # N
    assert frame.residuals[-1] < 1e-4  # N


def test_second_order_theory_without_forces_settles(tmp_path: Path) -> None:
    """Rounding errors of nearly rigid beams shall not look like axial forces."""
    text = SWAY.replace("section S A=0.01", "section S A=300000")
    text = "\n".join(line for line in text.splitlines() if not line.startswith("load"))
    text = text.replace(
        "support A DX=true DZ=true RY=true",
        "support A DX=true DZ=true RY=false u_DZ=0.1",
    )
    text = text.replace(
        "support D DX=true DZ=true RY=true", "support D DX=true DZ=true RY=false"
    )
    for solver in ("pynite", "analytic"):
        rows = _diagrams(text.format(solver) + "\n", tmp_path / solver)
        assert max(abs(v) for v in rows["AB"]["My"]) < 0.02


def test_cable_with_little_bending_stiffness() -> None:
    """A slender beam in strong tension carries its load like a cable: N = q l^2 / 8 f."""
    length, tension, load = 100.0, 5e6, 1000.0
    frame = _solved(
        f"{SIMPLE}{UNIFORM}".replace(f"x={L}", f"x={length}")
        .replace("I_yy=1E-4", "I_yy=1E-8")
        .replace(
            f"value_start={Q} value_end={Q}", f"value_start={load} value_end={load}"
        )
        + f"load node B direction=FX value={tension} case=default\n"
        "analysis order=2 solver=analytic\n"
    )
    assert frame.state("AB", length / 2)[2] == pytest.approx(
        load * length**2 / (8 * tension), rel=1e-4
    )
    # Far from the ends, the curvature is that of the cable.
    assert frame.state("AB", length / 2)[10] == pytest.approx(
        load * 210e9 * 1e-8 / tension, rel=1e-6
    )


@pytest.mark.parametrize("solver", ["pynite", "analytic"])
def test_node_on_a_beam_gives_a_warning(tmp_path: Path, solver: str) -> None:
    text = f"{SIMPLE}{UNIFORM}node C x={L / 2} z=0\nsupport C DX=true DZ=true RY=true\n"
    text += f"node D x={L / 2} z=1\nsupport D DX=true DZ=true RY=true\n"
    moments = _diagrams(f"{text}analysis order=1 solver={solver}\n", tmp_path / "m")
    printed = (tmp_path / "m" / "m.out").read_text(encoding="utf-8")
    assert "Node C lies on beam AB" in printed
    assert "Node D lies" not in printed
    assert "NOT connected" in printed
    # The support below the middle does not hold the beam.
    assert max(moments["AB"]["My"]) == pytest.approx(Q * L**2 / 8000, abs=0.01)


@pytest.mark.parametrize("solver", ["pynite", "analytic"])
def test_loose_node_on_a_beam_explains_the_failure(tmp_path: Path, solver: str) -> None:
    text = f"{SIMPLE}node C x={L / 2} z=0\n"
    text += "load node C direction=FZ value=1000 case=default\n"
    with pytest.raises(CalculationError, match="(?s)unstable.*Node C lies on beam AB"):
        _diagrams(f"{text}analysis order=1 solver={solver}\n", tmp_path / "m")
