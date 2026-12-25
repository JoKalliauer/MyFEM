# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 05:34 CET: Claude Opus 5.6: Checks envelopes of load cases and trains of moving loads

"""Extreme superposition of load cases, and trains of moving loads."""

import json
from itertools import product
from pathlib import Path

import pytest

from myfem.beam_results import CombinationResult, envelope, read_beam_results
from myfem.envelopes import beam_chain, envelope_warnings, train_positions
from myfem.pynite_export import CalculationError, generate_and_run
from myfem.script import (
    compile_commands,
    delete_beam_from_script,
    delete_node_from_script,
    model_to_commands,
    split_beams_at_node,
    write_model,
)

PROPERTIES = (
    "material steel E=210E9 G=80.77E9 nu=0.3 rho=78500 alpha=1.2E-5\n"
    "section S A=0.01491 I_yy=2.517E-4 I_zz=8.563E-5 I_T=1.85E-6 "
    "A_Vy=0.0114 A_Vz=0.0047\n"
    "section H A=0.02 I_yy=6E-4 I_zz=1E-4 I_T=3E-6 A_Vy=0.0114 A_Vz=0.007\n"
)
SPAN = 10.0
SIMPLE = (
    f"{PROPERTIES}node N1 x=0 z=0\nnode N2 x={SPAN} z=0\nbeam B1 N1 N2\n"
    "support N1 DX=true DZ=true RY=false\nsupport N2 DX=false DZ=true RY=false\n"
)
TWO_SPANS = (
    f"{PROPERTIES}node A x=0 z=0\nnode B x=8 z=0\nnode C x=16 z=0\n"
    "beam B1 A B\nbeam B2 C B\n"
    "support A DX=true DZ=true RY=false\nsupport B DX=false DZ=true RY=false\n"
    "support C DX=false DZ=true RY=false\n"
)
# Everything that a linear model can have, also out of the plane.
SPATIAL = (
    PROPERTIES + "node N1 x=0 y=0 z=0\nnode N2 x=0 y=0 z=-4\nnode N3 x=5 y=1 z=-4\n"
    "node N4 x=11 y=0 z=-3\nnode N5 x=5 y=1 z=0\n"
    "beam C1 N1 N2 section=S\nbeam B1 N2 N3 section=S section_end=H\n"
    "beam B2 N3 N4 section=H release_start=Ry,Rz\n"
    "beam C2 N5 N3 section=S bedding_DX=2E6 bedding_Ry=1E5\n"
    "support N1 DX=true DY=true DZ=true RX=true RY=true RZ=true\n"
    "support N5 DX=true DY=true DZ=true RX=true RY=false RZ=true u_DZ=0.004\n"
    "support N4 DX=false DY=true DZ=true RX=true RY=false RZ=false rotate_RY=0.3 "
    "k_RZ=3E5\n"
    "load self_weight case=G\n"
    "load node N2 direction=FX value=20000 case=W\n"
    "load node N3 direction=MZ value=9000 case=W\n"
    "load node N4 direction=FX value=7000 case=W\n"
    "load distributed B1 direction=FZ value_start=5000 value_end=20000 "
    "position_start=0.7 position_end=3.9 case=Q\n"
    "load distributed C1 direction=Fz value_start=3000 value_end=1000 case=Q\n"
    "load point B2 direction=FZ value=30000 position=2.3 case=Q\n"
    "load point B2 direction=MX value=4000 position=4.1 case=Q\n"
    "load point C1 direction=MY value=8000 position=1.3 case=Q\n"
    "load temperature B1 uniform=20 gradient_z=30 gradient_y=10 case=T\n"
    "load prestress B2 value=50000 case=T\n"
)
AXLE = 1e5


def _run(tmp_path: Path, commands: str) -> dict[str, CombinationResult]:
    script = tmp_path / "model.mfs"
    script.write_text(commands, encoding="utf-8")
    write_model(script, tmp_path / "model.json")
    output = tmp_path / "model.out"
    generate_and_run(tmp_path / "model.json", tmp_path / "model.py", output)
    return read_beam_results(output)


def _assert_same(
    given: CombinationResult, wanted: CombinationResult, tolerance: float = 0.02
) -> None:
    lower = wanted.diagrams if wanted.lower is None else wanted.lower
    for found, expected in (
        (given.diagrams, wanted.diagrams),
        (given.lower, lower),
    ):
        assert found.keys() == expected.keys()
        for beam, diagrams in expected.items():
            for name, samples in diagrams.items():
                assert [x for x, _ in found[beam][name]] == [x for x, _ in samples]
                assert [y for _, y in found[beam][name]] == pytest.approx(
                    [y for _, y in samples], abs=tolerance
                ), (beam, name)


def _printed_reactions(tmp_path: Path, name: str) -> dict[str, list[float]]:
    """Return FX, FZ, FY, MX, MY, MZ by node; envelopes have max and min of each."""
    text = (tmp_path / "model.out").read_text(encoding="utf-8")
    block = text.split(f"=== RESULTS: {name} ===")[1].split("--- Beam results")[0]
    result = {}
    for line in block.splitlines():
        node, separator, values = line.partition(": ")
        if separator:
            words = values.replace("=", " ").replace(",", " ").split()
            result[node] = [float(w) for w in words if w[-1].isdigit()]
    return result


def test_fixed_factors_give_the_results_of_the_combination(tmp_path: Path) -> None:
    results = _run(
        tmp_path,
        f"{SPATIAL}combination C G=1.35 Q=1.5 W=-0.9 T=1\n"
        "envelope E G=1.35 Q=1.5 W=-0.9 T=1\n",
    )
    _assert_same(results["E"], results["C"])
    combination = _printed_reactions(tmp_path, "C")
    limits = _printed_reactions(tmp_path, "E")
    assert combination.keys() == limits.keys()
    for node, values in combination.items():
        assert limits[node][::2] == pytest.approx(values, abs=0.02), node
        assert limits[node][1::2] == pytest.approx(values, abs=0.02), node
    for beam, extremes in results["C"].extremes.items():
        for name, wanted in extremes.items():
            size = max(map(abs, wanted))
            assert results["E"].extremes[beam][name] == pytest.approx(
                wanted, abs=0.02 + 0.005 * size
            )


def test_envelope_equals_all_combinations_together(tmp_path: Path) -> None:
    factors = {"G": (1.0, 1.35), "Q": (0.0, 1.5), "W": (-1.5, 1.5), "T": (0.0, 1.0)}
    combinations = "".join(
        f"combination C{number} "
        + " ".join(
            f"{case}={value}" for case, value in zip(factors, values, strict=True)
        )
        + "\n"
        for number, values in enumerate(product(*factors.values()))
    )
    results = _run(
        tmp_path,
        f"{SPATIAL}{combinations}envelope E G=1..1.35 Q=0..1.5 W=-1.5..1.5 T=0..1\n",
    )
    found = results.pop("E")
    _assert_same(found, envelope(results))


def test_exclusive_cases_never_act_together(tmp_path: Path) -> None:
    results = _run(
        tmp_path,
        f"{SIMPLE}load point B1 direction=FZ value=10000 position=5 case=Q1\n"
        "load point B1 direction=FZ value=30000 position=5 case=Q2\n"
        "envelope BOTH Q1=0..1 Q2=0..1\nenvelope ONE Q1|Q2=0..1\n"
        "envelope ALWAYS Q1|Q2=1\n",
    )
    extremes = {name: item.extremes["B1"]["My"] for name, item in results.items()}
    assert extremes["BOTH"] == pytest.approx((100, 0))
    assert extremes["ONE"] == pytest.approx((75, 0))
    assert extremes["ALWAYS"] == pytest.approx((75, 0))
    lowest = dict(results["ALWAYS"].lower["B1"]["My"])
    assert min(value for x, value in lowest.items() if abs(x - 5) < 0.01) == (
        pytest.approx(25, abs=0.01)
    )


def test_two_axles_on_a_simple_span(tmp_path: Path) -> None:
    """The largest moment is 2 P / L * (L / 2 - a / 4)^2, off the middle."""
    distance = 1.2
    results = _run(
        tmp_path,
        f"{SIMPLE}train T path=B1 axles={AXLE},{AXLE} spacing={distance} steps=1000\n"
        "envelope E T=0..1\n",
    )
    largest = 2 * AXLE / SPAN * (SPAN / 2 - distance / 4) ** 2 / 1000
    found = results["E"].extremes["B1"]
    assert found["My"] == pytest.approx((largest, 0), rel=2e-3)
    # One axle on the support and the other one behind it.
    shear = AXLE * (1 + (SPAN - distance) / SPAN) / 1000
    assert found["Vz"] == pytest.approx((shear, -shear), rel=2e-3)


def test_train_equals_single_cases_at_its_positions(tmp_path: Path) -> None:
    """Every position is as good as an own load case, over a support as well."""
    train = "train T path=B1,B2 axles=100E3,60E3 spacing=2 steps=9 direction=FZ\n"
    model = compile_commands(TWO_SPANS + train)
    positions = train_positions(model, model["trains"][0])
    assert len(positions) == 10
    loads, cases = "", []
    for number, axles in enumerate(positions):
        for beam, position, value in axles:
            loads += (
                f"load point {beam} direction=FZ value={value} position={position!r} "
                f"case=P{number}\n"
            )
        cases.append(f"P{number}")
    permanent = (
        "load distributed B2 direction=FZ value_start=4E3 value_end=4E3 case=G\n"
    )
    moving = _run(
        tmp_path, f"{TWO_SPANS}{permanent}{train}envelope E G=1..1.35 T=0..1.5\n"
    )
    single = _run(
        tmp_path,
        f"{TWO_SPANS}{permanent}{loads}envelope E G=1..1.35 {'|'.join(cases)}=0..1.5\n",
    )
    for beam, diagrams in moving["E"].diagrams.items():
        for name, samples in diagrams.items():
            # The single cases have samples on both sides of their loads.
            wanted: dict[float, float] = {}
            for place, value in single["E"].diagrams[beam][name]:
                wanted[place] = max(value, wanted.get(place, value))
            for place, value in samples:
                assert value == pytest.approx(wanted[place], abs=0.02)
            assert moving["E"].extremes[beam][name] == pytest.approx(
                single["E"].extremes[beam][name], abs=0.3
            )


def test_train_enters_and_leaves_the_path_in_its_direction() -> None:
    model = compile_commands(
        f"{TWO_SPANS}train T path=B1,B2 axles=1,2 spacing=2 steps=9\n"
        "train BACK path=B2,B1 axles=1,2 spacing=2 steps=9\n"
    )
    forward, back = (train_positions(model, train) for train in model["trains"])
    assert forward[0] == [("B1", 0.0, 1.0)]
    assert forward[1] == [("B1", 2.0, 1.0), ("B1", 0.0, 2.0)]
    # Beam B2 runs against the path.
    assert forward[5] == [("B2", 6.0, 1.0), ("B1", 8.0, 2.0)]
    assert forward[-1] == [("B2", 0.0, 2.0)]
    assert back[0] == [("B2", 0.0, 1.0)]


def test_chain_does_not_depend_on_the_order_of_the_names() -> None:
    beams = {
        name: {"node_start": start, "node_end": end}
        for name, start, end in (("a", 1, 2), ("b", 3, 2), ("c", 3, 4), ("d", 2, 9))
    }
    wanted = [("a", False), ("b", True), ("c", False)]
    assert beam_chain(beams, ["a", "b", "c"]) == wanted
    assert beam_chain(beams, ["a", "c", "b"]) == wanted
    assert beam_chain(beams, ["c", "b", "a"]) == [
        ("c", True),
        ("b", False),
        ("a", True),
    ]
    for path in (["a", "c"], ["a", "b", "d"], ["a", "a"], ["x"], []):
        with pytest.raises(ValueError, match=r"chain|more than once|Unknown|at least"):
            beam_chain(beams, path)


def test_round_trip_of_trains_and_envelopes() -> None:
    commands = (
        f"{TWO_SPANS}load self_weight case=G\n"
        "train T path=B1,B2 axles=80E3,120E3,120E3 spacing=3,1.2\n"
        "train S path=B1 axles=5E3 steps=20 direction=FX\n"
        "envelope ULS G=1.0..1.35 T|S=0..1.5\n"
    )
    model = compile_commands(commands)
    assert model["load_combinations"] == []
    assert model["trains"][0] == {
        "id": "T",
        "path": ["B1", "B2"],
        "axles": [80e3, 120e3, 120e3],
        "spacing": [3.0, 1.2],
        "steps": 100,
        "direction": "FZ",
    }
    assert model["envelopes"][0]["terms"][1] == {
        "cases": ["T", "S"],
        "min": 0.0,
        "max": 1.5,
    }
    assert compile_commands(model_to_commands(json.loads(json.dumps(model)))) == model


@pytest.mark.parametrize(
    ("commands", "message"),
    [
        ("envelope E Q=1.5..0", "smaller factor"),
        ("envelope E Q=1 Q|G=1", "more than once"),
        ("envelope E", "syntax"),
        ("envelope E Q=a..2", "must be a number"),
        ("combination E Q=1\nenvelope E Q=1", "name of a load combination"),
        ("analysis order=2\nenvelope E Q=1", "first-order"),
        ("analysis buckling=2\nenvelope E Q=1", "need a load combination"),
        ("combination C T=1", "use an envelope"),
        ("train Q path=B1 axles=1", "name of a load case"),
        ("train U path=B1 axles=1,2", "one distance"),
        ("train U path=B1 axles=1 steps=0", "between 1"),
        ("train U path=B9 axles=1", "Unknown beam"),
        ("train U path=B1 axles=1 direction=MY", "FX, FY, or FZ"),
    ],
)
def test_wrong_input_is_explained(commands: str, message: str) -> None:
    model = (
        f"{SIMPLE}load node N2 direction=FX value=1 case=Q\ntrain T path=B1 axles=1\n"
    )
    if "envelope" not in commands and "combination" not in commands:
        commands += "\nenvelope X Q=1"
    with pytest.raises(ValueError, match=message):
        compile_commands(f"{model}{commands}\n")


def test_assumed_sections_and_one_sided_beams_are_rejected() -> None:
    bare = SIMPLE.removeprefix(PROPERTIES)
    with pytest.raises(ValueError, match="defined cross section"):
        compile_commands(f"{bare}envelope E default=1\n")
    one_sided = SIMPLE.replace("beam B1 N1 N2", "beam B1 N1 N2 tension_only=true")
    with pytest.raises(ValueError, match="linear structure"):
        compile_commands(f"{one_sided}envelope E default=1\n")


def test_names_without_loads_give_a_warning(tmp_path: Path) -> None:
    commands = (
        f"{SIMPLE}load node N2 direction=FX value=1000 case=Q\n"
        "train T path=B1 axles=1\nenvelope E Q=1 Qx=0..1.5\n"
    )
    warnings = envelope_warnings(compile_commands(commands))
    assert len(warnings) == 2
    _run(tmp_path, commands)
    text = (tmp_path / "model.out").read_text(encoding="utf-8")
    assert all(f"WARNING: {warning}" in text for warning in warnings)


def test_mechanism_is_still_rejected(tmp_path: Path) -> None:
    loose = SIMPLE.replace("DX=true", "DX=false")
    with pytest.raises(CalculationError):
        _run(
            tmp_path,
            f"{loose}load node N2 direction=FZ value=1 case=Q\nenvelope E Q=1\n",
        )


def test_splitting_and_deleting_beams_keeps_the_path() -> None:
    commands = (
        f"{TWO_SPANS}train T path=B1,B2 axles=1\ntrain S path=B2 axles=1\n"
        "envelope E T=0..1 S=0..1\n"
    )
    split = split_beams_at_node(commands, "node M x=12 z=0", ["B2"])
    model = compile_commands(split)
    chain = beam_chain({b["id"]: b for b in model["beams"]}, model["trains"][0]["path"])
    assert chain[0] == ("B1", False)
    assert [backwards for _, backwards in chain] == [False, True, True]
    # Without the beam in the middle, the path would be broken.
    middle = chain[1][0]
    remaining = compile_commands(delete_beam_from_script(split, middle))
    assert "trains" not in remaining or all(
        middle not in train["path"] for train in remaining["trains"]
    )
    remaining = compile_commands(delete_beam_from_script(commands, "B2"))
    assert [train["path"] for train in remaining["trains"]] == [["B1"]]
    assert "trains" not in compile_commands(delete_node_from_script(commands, "B"))


def test_envelope_of_all_results_uses_the_lower_limits() -> None:
    first = CombinationResult(
        diagrams={"B": {"My": [(0.0, 5.0)]}},
        extremes={"B": {"My": (6.0, -3.0)}},
        lower={"B": {"My": [(0.0, -2.0)]}},
    )
    second = CombinationResult(
        diagrams={"B": {"My": [(0.0, 1.0)]}}, extremes={"B": {"My": (1.0, 1.0)}}
    )
    for results in ({"a": first, "b": second}, {"b": second, "a": first}):
        combined = envelope(results)
        assert combined.diagrams["B"]["My"] == [(0.0, 5.0)]
        assert combined.lower["B"]["My"] == [(0.0, -2.0)]
        assert combined.extremes["B"]["My"] == (6.0, -3.0)
