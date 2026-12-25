# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 00:38 CET: Claude Opus 5.6: Checks temperature, prestress, bedding,
#   mechanisms, and influence lines
# 2026-12-25 05:16 CET: Claude Opus 5.6: Adds bedding along and about local axes

"""Imposed strains, bedding, mechanisms, and influence lines."""

import json
import math
import re
from pathlib import Path

import pytest
from result_log import FORCE_TOLERANCE, MOMENT_TOLERANCE, parse_result_log, read_diagram

from myfem.buckling_results import (
    read_buckling_results,
    read_influence_lines,
    read_motions,
)
from myfem.pynite_export import CalculationError, generate_and_run
from myfem.script import (
    compile_commands,
    delete_beam_from_script,
    delete_node_from_script,
    delete_support_from_script,
    model_to_commands,
    split_beams_at_node,
    write_model,
)

E, A, I_YY, I_ZZ, ALPHA = 210e9, 0.01491, 2.517e-4, 8.563e-5, 1.2e-5
PROPERTIES = (
    f"material steel E={E} G=80.77e9 nu=0.3 rho=78500 alpha={ALPHA}\n"
    f"section HEB300 A={A} I_yy={I_YY} I_zz={I_ZZ} I_T=0.00000185\n"
)
LENGTH = 6.0
BEAM = f"{PROPERTIES}node N1 x=0 z=0\nnode N2 x={LENGTH} z=0\nbeam B1 N1 N2\n"
SIMPLE = (
    f"{BEAM}support N1 DX=true DZ=true RY=false\nsupport N2 DX=false DZ=true RY=false\n"
)
CLAMPED = (
    f"{BEAM}support N1 DX=true DZ=true RY=true\nsupport N2 DX=true DZ=true RY=true\n"
)
FRAME = (
    f"{PROPERTIES}node N1 x=0 z=0\nnode N2 x=0 z=-4\nnode N3 x=5 z=-4\n"
    "node N4 x=11 z=-4\nnode N5 x=5 z=0\n"
    "beam C1 N1 N2\nbeam B1 N2 N3\nbeam B2 N3 N4 release_start=Ry\n"
    "beam C2 N5 N3 bedding_DX=2e6\n"
    "support N1 DX=true DZ=true RY=true\nsupport N5 DX=true DZ=true RY=false\n"
    "support N4 DX=false DZ=false RY=false k_DZ=5e6\n"
)


def _run(tmp_path: Path, commands: str) -> Path:
    script = tmp_path / "model.mfs"
    script.write_text(commands, encoding="utf-8")
    write_model(script, tmp_path / "model.json")
    output = tmp_path / "model.out"
    generate_and_run(tmp_path / "model.json", tmp_path / "model.py", output)
    return output


def test_restrained_temperature_gives_constant_force_and_moment(tmp_path: Path) -> None:
    output = _run(tmp_path, f"{CLAMPED}load temperature B1 uniform=30 gradient_z=50\n")
    # Heating a clamped beam compresses it.
    assert read_diagram(output, "B1", "N") == pytest.approx(
        [-E * A * ALPHA * 30] * 11, abs=FORCE_TOLERANCE
    )
    # The warmer +z side is compressed, which is a negative moment.
    assert read_diagram(output, "B1", "My") == pytest.approx(
        [-E * I_YY * ALPHA * 50] * 11, abs=MOMENT_TOLERANCE
    )


def test_free_temperature_strain_causes_no_forces(tmp_path: Path) -> None:
    output = _run(tmp_path, f"{SIMPLE}load temperature B1 uniform=30 gradient_z=50\n")
    beam = parse_result_log(output)["SLS"]["beams"]["B1"]
    assert read_diagram(output, "B1", "N") == pytest.approx([0] * 11, abs=1)
    assert read_diagram(output, "B1", "My") == pytest.approx([0] * 11, abs=1)
    assert (beam["My_max"], beam["My_min"]) == pytest.approx((0, 0), abs=1)
    assert beam["dz_max"] == pytest.approx(ALPHA * 50 * LENGTH**2 / 8, abs=6e-6)


def test_temperature_scales_with_the_combination(tmp_path: Path) -> None:
    output = _run(
        tmp_path,
        f"{CLAMPED}load temperature B1 uniform=10 case=T\ncombination ULS T=1.5\n",
    )
    assert parse_result_log(output)["ULS"]["reactions"]["N1"]["FX"] == pytest.approx(
        1.5 * E * A * ALPHA * 10, abs=FORCE_TOLERANCE
    )


def test_prestress_is_the_tension_of_a_rigidly_held_beam(tmp_path: Path) -> None:
    held = _run(tmp_path, f"{CLAMPED}load prestress B1 value=100000\n")
    assert read_diagram(held, "B1", "N") == pytest.approx([1e5] * 11, abs=1)
    released = _run(tmp_path, f"{SIMPLE}load prestress B1 value=100000\n")
    assert read_diagram(released, "B1", "N") == pytest.approx([0] * 11, abs=1)


def test_restrained_heating_causes_buckling(tmp_path: Path) -> None:
    supports = CLAMPED.replace("RY=true", "RY=false")
    output = _run(
        tmp_path, f"{supports}load temperature B1 uniform=10\nanalysis buckling=1\n"
    )
    critical = math.pi**2 * E * I_YY / LENGTH**2
    [result] = read_buckling_results(output)
    assert result.modes[0].factor == pytest.approx(
        critical / (E * A * ALPHA * 10), rel=2e-3
    )


def test_bedded_beam_matches_the_infinite_beam(tmp_path: Path) -> None:
    stiffness, force = 1e7, 1e5
    output = _run(
        tmp_path,
        f"{PROPERTIES}node N1 x=0 z=0\nnode N2 x=30 z=0\n"
        f"beam B1 N1 N2 bedding_DZ={stiffness}\n"
        "support N1 DX=true DZ=false RY=false\n"
        f"load point B1 direction=FZ value={force} position=15\n",
    )
    result = parse_result_log(output)["SLS"]
    decay = (stiffness / (4 * E * I_YY)) ** 0.25
    assert result["beams"]["B1"]["My_max"] == pytest.approx(
        force / (4 * decay), rel=5e-3
    )
    pressure = re.search(
        r"Bedding pressure DZ max/min: (\S+)", output.read_text(encoding="utf-8")
    )
    assert pressure is not None
    assert 1000 * float(pressure[1]) == pytest.approx(force * decay / 2, rel=5e-3)
    # The bedding is no support, so its share is not a support reaction.
    assert result["reactions"]["N1"]["FZ"] == pytest.approx(0, abs=1)


@pytest.mark.parametrize("stiffness", [5e6, 5e7])
def test_bedding_against_rotation(tmp_path: Path, stiffness: float) -> None:
    output = _run(
        tmp_path,
        SIMPLE.replace("beam B1 N1 N2", f"beam B1 N1 N2 bedding_Ry={stiffness}")
        + "load distributed B1 value_start=1E4 value_end=1E4\n",
    )
    result = parse_result_log(output)["SLS"]
    # Like a beam in tension: E * I * w(4) - k * w(2) = q
    u = LENGTH / 2 * math.sqrt(stiffness / (E * I_YY))
    moment = 1e4 * LENGTH**2 / 8 * 2 * (math.cosh(u) - 1) / (u**2 * math.cosh(u))
    assert result["beams"]["B1"]["My_max"] == pytest.approx(moment, rel=2e-3)
    # The hinged end has no moment, and the cross section carries the reaction.
    assert read_diagram(output, "B1", "My")[0] == pytest.approx(0, abs=20)
    assert read_diagram(output, "B1", "Vz")[0] == pytest.approx(3e4, rel=1e-3)
    assert result["reactions"]["N1"]["FZ"] == pytest.approx(-3e4, abs=FORCE_TOLERANCE)


@pytest.mark.parametrize("order", [1, 2])
def test_bedding_across_a_sloping_beam(tmp_path: Path, order: int) -> None:
    """A beam with a slope of 3:4 behaves like a horizontal one."""
    frame = (
        f"{PROPERTIES}analysis order={order}\nnode N1 x=0 z=0\nnode N2 x={{}} z={{}}\n"
        "beam B1 N1 N2 {}\nsupport N1 DX=true DZ=true RY=false\n"
    )
    level = frame.format(10, 0, "bedding_DZ=2E6 bedding_DX=2E6") + (
        "load point B1 direction=FZ value=1E5 position=4\n"
    )
    loads = (
        "load point B1 direction=FZ value=8E4 position=4\n"
        "load point B1 direction=FX value=6E4 position=4\n"
    )
    expected = parse_result_log(_run(tmp_path, level))["SLS"]["beams"]["B1"]
    for bedding in ("bedding_Dz=2E6 bedding_Dx=2E6", "bedding_DZ=2E6 bedding_DX=2E6"):
        result = parse_result_log(_run(tmp_path, frame.format(8, -6, bedding) + loads))[
            "SLS"
        ]["beams"]["B1"]
        for name in ("My_max", "My_min", "Vz_max", "Vz_min"):
            assert result[name] == pytest.approx(expected[name], abs=11)


def test_influence_line_with_bedding_against_rotation(tmp_path: Path) -> None:
    beam = SIMPLE.replace("beam B1 N1 N2", "beam B1 N1 N2 bedding_Ry=2E8")
    output = _run(
        tmp_path,
        f"{beam}load point B1 direction=FZ value=1E5 position=3\n"
        "influence section B1 component=My position=1.8\n",
    )
    points = read_influence_lines(output)[0].values["B1"]
    value = next(point[1] for point in points if abs(point[0] - 0.5) < 1e-6)
    assert 1e5 * value == pytest.approx(read_diagram(output, "B1", "My")[3], rel=0.01)
    model = compile_commands(beam)
    assert compile_commands(model_to_commands(model))["beams"] == model["beams"]


def test_bedding_at_a_support_spring_is_not_part_of_the_reaction(
    tmp_path: Path,
) -> None:
    # A rigid settlement: springs and bedding share the load by stiffness.
    output = _run(
        tmp_path,
        BEAM.replace("beam B1 N1 N2", "beam B1 N1 N2 bedding_DZ=1000")
        + "support N1 DX=true DZ=false RY=false k_DZ=3000\n"
        "support N2 DX=false DZ=false RY=false k_DZ=3000\n"
        "load distributed B1 value_start=1000 value_end=1000\n",
    )
    reactions = parse_result_log(output)["SLS"]["reactions"]
    assert reactions["N1"]["FZ"] == pytest.approx(-3000 * 6000 / 12000, rel=5e-3)


@pytest.mark.parametrize(
    ("commands", "count", "place"),
    (
        (f"{BEAM}support N1 DX=true DZ=true RY=false\n", 1, "DZ at node N2"),
        (
            (
                PROPERTIES + "node N1 x=0 z=0\nnode N2 x=3 z=0\nnode N3 x=6 z=0\n"
                "beam B1 N1 N2 release_end=Ry\nbeam B2 N2 N3\n"
                "support N1 DX=true DZ=true RY=false\n"
                "support N3 DX=true DZ=true RY=false\n"
            ),
            1,
            "DZ at node N2",
        ),
        (BEAM, 6, ""),
    ),
)
def test_mechanisms_are_reported_with_their_motion(
    tmp_path: Path, commands: str, count: int, place: str
) -> None:
    load = "load point B1 direction=FZ value=1000 position=1\n"
    with pytest.raises(CalculationError, match="can move freely"):
        _run(tmp_path, commands + load)
    motions = read_motions(tmp_path / "model.out")
    assert len(motions) == count
    assert place in motions[0].place
    largest = max(
        abs(value)
        for points in motions[0].shape.values()
        for point in points
        for value in point[1:]
    )
    assert largest == pytest.approx(1, abs=1e-3)


def test_soft_but_stable_structures_are_no_mechanism(tmp_path: Path) -> None:
    output = _run(
        tmp_path,
        f"{BEAM}support N1 DX=true DZ=true RY=false\n"
        "support N2 DX=false DZ=false RY=false k_DZ=1\n"
        "load point B1 direction=FZ value=1 position=3\n",
    )
    assert read_motions(output) == []


def test_influence_lines_of_a_simple_beam(tmp_path: Path) -> None:
    output = _run(
        tmp_path,
        f"{SIMPLE}influence section B1 component=My position=2\n"
        "influence section B1 component=Fz position=2\n"
        "influence reaction N1 component=FZ\n",
    )
    moment, shear, reaction = read_influence_lines(output)
    assert (moment.maximum, moment.minimum) == pytest.approx((4 / 3, 0), abs=1e-5)
    assert (shear.maximum, shear.minimum) == pytest.approx((2 / 3, -1 / 3), abs=1e-5)
    assert reaction.values["B1"][0] == pytest.approx((0, -1))
    # Ordinates are drawn in the direction of the load, scaled to 1.
    assert max(point[3] for point in moment.shape()["B1"]) == pytest.approx(1)


@pytest.mark.parametrize(("loaded", "position"), (("B1", 4.0), ("B2", 1.5)))
def test_influence_lines_equal_the_effect_of_a_real_load(
    tmp_path: Path, loaded: str, position: float
) -> None:
    unit = 1e6
    output = _run(
        tmp_path,
        f"{FRAME}load point {loaded} direction=FZ value={unit} position={position}\n"
        "influence section B1 component=My position=1.5\n"
        "influence section B1 component=Vz position=1.5\n"
        "influence section B1 component=N position=1.5\n"
        "influence section C1 component=My position=0\n"
        "influence section C2 component=My position=4\n"
        "influence reaction N1 component=MY\n"
        "influence reaction N5 component=FX\n"
        "influence reaction N4 component=FZ\n",
    )
    reactions = parse_result_log(output)["SLS"]["reactions"]
    expected = [
        read_diagram(output, "B1", "My")[3],
        read_diagram(output, "B1", "Vz")[3],
        read_diagram(output, "B1", "N")[3],
        read_diagram(output, "C1", "My")[0],
        read_diagram(output, "C2", "My")[10],
        reactions["N1"]["MY"],
        reactions["N5"]["FX"],
        reactions["N4"]["FZ"],
    ]
    relative = position / {"B1": 5.0, "B2": 6.0}[loaded]
    lines = read_influence_lines(output)
    assert set(lines[0].values) == {"B1", "B2"}
    for line, value in zip(lines, expected, strict=True):
        ordinate = min(line.values[loaded], key=lambda p: abs(p[0] - relative))
        assert ordinate[0] == pytest.approx(relative)
        assert unit * ordinate[1] == pytest.approx(value, abs=20), line.title


def test_new_commands_survive_the_json_round_trip() -> None:
    commands = (
        f"{FRAME}load temperature B1 uniform=20 gradient_y=5\n"
        "load prestress C1 value=1000 case=default\n"
        "influence section B1 component=My position=2 path=B2\n"
        "influence reaction N1 component=FZ direction=FX\n"
        "combination SLS default=1\n"
    )
    model = compile_commands(commands)
    assert model["influence_lines"][1]["path"] == ["C1", "C2"]
    assert compile_commands(model_to_commands(model)) == model


@pytest.mark.parametrize(
    ("commands", "message"),
    (
        ("load temperature B1 uniform=1\nanalysis order=2\n", "first-order"),
        ("load temperature B1\n", "needs uniform"),
        ("load prestress B9 value=1\n", "Unknown beam"),
        ("influence section B1 component=My position=7\n", "between 0 and"),
        ("influence section B1 component=MY position=1\n", "component must be"),
        ("influence reaction N2 component=FX\n", "no support reaction FX"),
        ("influence section B1 component=My position=1 path=B9\n", "Unknown beam"),
        ("influence section B1 component=My position=1 direction=FX\n", "perpendic"),
        ("influence reaction N1 component=FZ\nanalysis order=2\n", "first-order"),
    ),
)
def test_invalid_commands_are_rejected(commands: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        compile_commands(SIMPLE + commands)


@pytest.mark.parametrize(
    ("old", "new", "load", "message"),
    (
        (f" alpha={ALPHA}", "", "load temperature B1 uniform=1\n", "needs alpha"),
        ("beam B1 N1 N2", "beam B1 N1 N2 bedding_DZ=-1", "", "positive"),
        (
            "beam B1 N1 N2",
            "beam B1 N1 N2 bedding_DZ=1 tension_only=true",
            "",
            "cannot have a bedding",
        ),
        (
            "beam B1 N1 N2",
            "beam B1 N1 N2 tension_only=true",
            "load prestress B1 value=1\n",
            "cannot have a prestress",
        ),
    ),
)
def test_invalid_beams_are_rejected(
    old: str, new: str, load: str, message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        compile_commands(SIMPLE.replace(old, new) + load)


def test_edited_json_is_held_to_the_same_rules(tmp_path: Path) -> None:
    model = compile_commands(f"{SIMPLE}influence reaction N1 component=FZ\n")
    model["influence_lines"][0]["path"] = []
    path = tmp_path / "model.json"
    path.write_text(json.dumps(model), encoding="utf-8")
    with pytest.raises(ValueError, match="path"):
        generate_and_run(path, tmp_path / "model.py", tmp_path / "model.out")


def test_splitting_a_beam_keeps_strains_and_influence_lines() -> None:
    commands = (
        f"{SIMPLE}load temperature B1 uniform=20\n"
        "influence section B1 component=My position=5 path=B1\n"
        "influence reaction N1 component=FZ\n"
    )
    model = compile_commands(split_beams_at_node(commands, "node N3 x=2 z=0", ["B1"]))
    left, right = (beam["id"] for beam in model["beams"])
    assert [load["beam"] for load in model["loads"]] == [left, right]
    section, reaction = model["influence_lines"]
    assert (section["beam"], section["position"]) == (right, 3)
    assert section["path"] == reaction["path"] == [left, right]


def test_deleting_parts_removes_what_refers_to_them() -> None:
    commands = (
        f"{FRAME}load temperature B2 uniform=20\nload prestress B1 value=1\n"
        "influence section B2 component=My position=2\n"
        "influence section B1 component=My position=2 path=B1,B2\n"
        "influence reaction N4 component=FZ path=B1\n"
    )
    model = compile_commands(delete_beam_from_script(commands, "B2"))
    assert [load["beam"] for load in model["loads"]] == ["B1"]
    assert [line["path"] for line in model["influence_lines"]] == [["B1"], ["B1"]]
    model = compile_commands(delete_node_from_script(commands, "N4"))
    assert [line["type"] for line in model["influence_lines"]] == ["section"]


def test_influence_lines_do_not_block_deletion() -> None:
    commands = f"{SIMPLE}influence reaction N1 component=FZ\n"
    without_beam = compile_commands(delete_beam_from_script(commands, "B1"))
    assert "influence_lines" not in without_beam
    without_support = compile_commands(delete_support_from_script(commands, "N1"))
    assert "influence_lines" not in without_support
