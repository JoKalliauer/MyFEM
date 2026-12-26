# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 01:49 CET: Claude Opus 5.6: Checks inclined supports against statics and turned frames
# 2026-12-22 02:21 CET: Claude Opus 5.6: Covers angles written with pi
# 2026-12-22 23:58 CET: Claude Opus 5.6: Tests sloping beams with the default section

"""Inclined supports against closed-form solutions and turned structures."""

import math
import re
from pathlib import Path

import pytest
from result_log import FORCE_TOLERANCE, parse_result_log

from myfem.buckling_results import (
    read_buckling_results,
    read_influence_lines,
    read_plastic_results,
)
from myfem.pynite_export import CalculationError, generate_and_run
from myfem.script import compile_commands, model_to_commands, write_model
from myfem.transform import Transformation, move_objects, support_axes

PROPERTIES = (
    "material steel E=210E9 G=80E9 nu=0.3 rho=0 f_y=235E6 alpha=1.2E-5\n"
    "section S A=0.01 I_yy=1E-4 I_zz=5E-5 I_T=1E-5 W_pl_y=1E-3\n"
)
ANGLE = math.radians(30)
SPAN, LOAD = 6.0, 10_000.0
ROLLER_BEAM = (
    f"{PROPERTIES}node N1 x=0 z=0\nnode N2 x={SPAN} z=0\nbeam B1 N1 N2\n"
    "support N1 DX=true DZ=true RY=false\n"
    f"support N2 DX=false DZ=true RY=false rotate_RY={ANGLE}\n"
)
UNIFORM = (
    f"load distributed B1 direction=FZ value_start={LOAD} value_end={LOAD} "
    f"position_start=0 position_end={SPAN} case=default\n"
)
FRAME = (
    f"{PROPERTIES}"
    "node N1 x=0 z=0\nnode N2 x=0 z=-4\nnode N3 x=5 z=-4\nnode N4 x=5 z=-1\n"
    "beam B1 N1 N2\nbeam B2 N2 N3\nbeam B3 N3 N4\n"
)


def _run(tmp_path: Path, commands: str, name: str = "model") -> Path:
    script = tmp_path / f"{name}.mfs"
    script.write_text(commands, encoding="utf-8")
    write_model(script, tmp_path / f"{name}.json")
    output = tmp_path / f"{name}.out"
    generate_and_run(tmp_path / f"{name}.json", tmp_path / f"{name}.py", output)
    return output


def _turned(commands: str, degrees: float = 25.0, axis: str = "y") -> str:
    beams = [beam["id"] for beam in compile_commands(commands)["beams"]]
    motion = Transformation.rotation(axis, degrees, (1.0, 0.0, 2.0))
    return move_objects(commands, [], beams, motion).text


def test_roller_on_a_slope_causes_the_axial_force_of_statics(tmp_path: Path) -> None:
    output = _run(tmp_path, ROLLER_BEAM + UNIFORM)
    results = parse_result_log(output)["SLS"]
    vertical = LOAD * SPAN / 2
    # The reaction acts along the support's z axis: (sin, 0, cos).
    horizontal = vertical * math.tan(ANGLE)
    right, left = results["reactions"]["N2"], results["reactions"]["N1"]
    assert right["FZ"] == pytest.approx(-vertical, abs=FORCE_TOLERANCE)
    assert right["FX"] == pytest.approx(-horizontal, abs=FORCE_TOLERANCE)
    assert left["FX"] == pytest.approx(horizontal, abs=FORCE_TOLERANCE)
    assert results["beams"]["B1"]["N_max"] == pytest.approx(
        -horizontal, abs=FORCE_TOLERANCE
    )
    line = re.search(
        r"^N2 along its inclined axes: (.*)$", output.read_text("utf-8"), re.MULTILINE
    )
    values = dict(part.split("=") for part in line[1].split(", "))
    assert float(values["fz"].split()[0]) == pytest.approx(
        -vertical / math.cos(ANGLE) / 1000, abs=0.006
    )
    assert values["fx"] == "0.000 kN"


@pytest.mark.parametrize("degrees", (10, 30, 45, 77))
def test_default_section_works_in_sloping_beams(tmp_path: Path, degrees: int) -> None:
    # An area of 1e12 m² made the stiffness matrix numerically singular.
    angle = math.radians(degrees)
    output = _run(
        tmp_path,
        "node N1 x=0 z=0\n"
        f"node N2 x={SPAN * math.cos(angle)} z={-SPAN * math.sin(angle)}\n"
        "beam B1 N1 N2\nsupport N1 DX=true DZ=true RY=true\n"
        f"load node N2 direction=FZ value={LOAD} case=default\n",
    )
    support = parse_result_log(output)["SLS"]["reactions"]["N1"]
    moment = LOAD * SPAN * math.cos(angle)
    assert support["FZ"] == pytest.approx(-LOAD, abs=FORCE_TOLERANCE)
    assert abs(support["MY"]) == pytest.approx(moment, abs=FORCE_TOLERANCE)


def test_inclined_spring_and_settlement(tmp_path: Path) -> None:
    """A bar that is pulled against a spring inclined by 90 degrees minus a bit."""
    stiffness, force = 1e6, 1000.0
    commands = ROLLER_BEAM.replace(
        "DX=false DZ=true RY=false rotate", "DX=false DZ=false RY=false rotate"
    )
    spring = commands.rstrip() + f" k_DZ={stiffness}\n"
    pull = f"load node N2 direction=FX value={force} case=default\n"
    results = parse_result_log(_run(tmp_path, spring + pull))["SLS"]
    # Without a vertical load the hinged bar can only take axial force, and the
    # spring reaction has no vertical part, so it must vanish.
    assert results["reactions"]["N2"]["FX"] == pytest.approx(0, abs=FORCE_TOLERANCE)
    assert results["beams"]["B1"]["N_max"] == pytest.approx(force, abs=FORCE_TOLERANCE)

    settled = ROLLER_BEAM.rstrip() + " u_DZ=0.01\n"
    settled = settled.replace(
        "support N1 DX=true DZ=true RY=false", "support N1 DX=true DZ=true RY=true"
    )
    output = _run(tmp_path, settled, "settled")
    results = parse_result_log(output)["SLS"]
    # The end moves by u along (sin, cos) plus freely along (cos, -sin).
    bending, axial = 3 * 210e9 * 1e-4 / SPAN**3, 210e9 * 0.01 / SPAN
    sine, cosine = math.sin(ANGLE), math.cos(ANGLE)
    normal = 0.01 / (sine**2 / axial + cosine**2 / bending)
    assert results["reactions"]["N2"]["FX"] == pytest.approx(
        normal * sine, abs=FORCE_TOLERANCE
    )
    assert results["reactions"]["N2"]["FZ"] == pytest.approx(
        normal * cosine, abs=FORCE_TOLERANCE
    )


SUPPORTS = (
    "support N1 DX=false DY=true DZ=true RX=true RY=false RZ=true k_DX=2E6\n"
    "support N4 DX=true DY=true DZ=true RX=true RY=false RZ=true u_DX=0.004\n"
)
ROLLERS = (
    "support N1 DX=true DZ=true RY=false\nsupport N4 DX=false DZ=true RY=false u_DZ=0\n"
)
LOADS = (
    "load node N2 direction=FX value=20000 case=default\n"
    "load distributed B2 direction=FZ value_start=30000 value_end=10000 "
    "position_start=1 position_end=5 case=default\n"
    "load node N4 direction=FX value=5000 case=default\n"
    "load node N4 direction=MY value=3000 case=default\n"
)


@pytest.mark.parametrize("supports", [SUPPORTS, ROLLERS])
@pytest.mark.parametrize("analysis", ["", "analysis order=2\n"])
def test_turned_frame_keeps_its_internal_forces(
    tmp_path: Path, supports: str, analysis: str
) -> None:
    commands = FRAME + supports + LOADS + analysis
    turned = _turned(commands)
    assert "rotate_RY=5*pi/36" in turned.split()
    first = parse_result_log(_run(tmp_path, commands, "first"))["SLS"]["beams"]
    second = parse_result_log(_run(tmp_path, turned, "second"))["SLS"]["beams"]
    # Rounding noise can add a load segment without length at the end of a turned
    # element. PyNite's second-order moment there differs by up to 0.2 %.
    tolerance = {"abs": 11, "rel": 2e-3 if analysis else 0}
    for beam, values in first.items():
        for name, value in values.items():
            if name != "dz_max":
                assert second[beam][name] == pytest.approx(value, **tolerance)


def test_turned_space_frame_keeps_its_reactions(tmp_path: Path) -> None:
    """Turn about an axis outside the drawing plane; equal I_yy and I_zz are needed."""
    commands = (FRAME + SUPPORTS + LOADS).replace("I_zz=5E-5", "I_zz=1E-4")
    commands += "load node N3 direction=FY value=4000 case=default\n"
    turned = _turned(_turned(commands), 40.0, "z")
    supports = compile_commands(turned)["supports"]
    assert set(supports[0]["rotation"]) == {"RX", "RY", "RZ"}
    first = parse_result_log(_run(tmp_path, commands, "first"))["SLS"]["reactions"]
    second = parse_result_log(_run(tmp_path, turned, "second"))["SLS"]["reactions"]
    motion = Transformation.rotation("z", 40.0, (0, 0, 0)).after(
        Transformation.rotation("y", 25.0, (0, 0, 0))
    )
    for node, values in first.items():
        for kind in "FM":
            keys = [f"{kind}{axis}" for axis in "XYZ"]
            expected = motion.turned(values[key] for key in keys)
            assert [second[node][key] for key in keys] == pytest.approx(
                list(expected), abs=15
            )


def test_turned_frame_keeps_buckling_and_collapse_loads(tmp_path: Path) -> None:
    commands = (
        FRAME
        + ROLLERS
        + "load node N2 direction=FZ value=100000 case=default\n"
        + "load node N3 direction=FZ value=100000 case=default\n"
        + "load node N2 direction=FX value=20000 case=default\n"
        + "analysis order=1 buckling=2 plastic=true\n"
    )
    first = _run(tmp_path, commands, "first")
    second = _run(tmp_path, _turned(commands), "second")
    motion = Transformation.rotation("y", 25.0, (0, 0, 0))
    modes, turned_modes = (
        read_buckling_results(out)[0].modes for out in (first, second)
    )
    assert len(modes) == 2
    for one, other in zip(modes, turned_modes, strict=True):
        assert other.factor == pytest.approx(one.factor, rel=1e-3)
        expected = motion.turned(one.shape["B3"][-1][1:])
        moved = other.shape["B3"][-1][1:]
        # The sign of a mode is arbitrary, and its size depends on the largest value.
        sign = math.copysign(1, math.sumprod(expected, moved))
        assert [sign * value for value in moved] == pytest.approx(expected, abs=2e-3)
    collapse, turned_collapse = (
        read_plastic_results(out)[0] for out in (first, second)
    )
    assert collapse.factor is not None
    assert turned_collapse.factor == pytest.approx(collapse.factor, rel=1e-3)


def test_influence_line_of_an_inclined_reaction(tmp_path: Path) -> None:
    """The reaction component of an inclined support acts along its own axis."""
    commands = ROLLER_BEAM + (
        "influence reaction N2 component=FZ direction=FZ factor=1 path=B1\n"
    )
    (line,) = read_influence_lines(_run(tmp_path, commands + UNIFORM))
    for position, value in line.values["B1"]:
        assert value == pytest.approx(-position / math.cos(ANGLE), abs=1e-3)


def test_a_mechanism_moves_along_the_slope(tmp_path: Path) -> None:
    commands = ROLLER_BEAM.replace(
        "support N1 DX=true", f"support N1 rotate_RY={ANGLE} DX=false"
    )
    with pytest.raises(CalculationError, match="unstable"):
        _run(tmp_path, commands + UNIFORM)
    text = (tmp_path / "model.out").read_text(encoding="utf-8")
    first = re.search(r"shape B1: (\S+) (\S+) (\S+) (\S+);", text)
    x, z = float(first[2]), float(first[4])
    assert z / x == pytest.approx(-math.tan(ANGLE), abs=1e-3)


def test_bedding_at_an_inclined_support(tmp_path: Path) -> None:
    # A bedding that is hardly there changes nothing, a very stiff one unloads the ends.
    plain, soft, stiff = (
        parse_result_log(
            _run(tmp_path, ROLLER_BEAM.replace("beam B1 N1 N2", beam) + UNIFORM)
        )["SLS"]["reactions"]["N2"]
        for beam in (
            "beam B1 N1 N2",
            "beam B1 N1 N2 bedding_DZ=1",
            "beam B1 N1 N2 bedding_DZ=1E12",
        )
    )
    for direction, force in plain.items():
        assert soft[direction] == pytest.approx(force, abs=11)
        assert abs(stiff[direction]) <= 0.05 * abs(plain["FZ"])


def test_script_and_json_keep_the_rotation() -> None:
    model = compile_commands(ROLLER_BEAM)
    assert model["supports"][1]["rotation"] == {"RY": ANGLE}
    again = compile_commands(model_to_commands(model))
    assert again["supports"] == model["supports"]
    with pytest.raises(ValueError, match="rotated about RX, RY, and RZ"):
        compile_commands(ROLLER_BEAM.replace("rotate_RY", "rotate_DY"))


def test_support_axes_turn_right_handed() -> None:
    x, y, z = support_axes({"rotation": {"RY": ANGLE}})
    assert x == pytest.approx((math.cos(ANGLE), 0, -math.sin(ANGLE)))
    assert y == pytest.approx((0, 1, 0))
    assert z == pytest.approx((math.sin(ANGLE), 0, math.cos(ANGLE)))


@pytest.mark.parametrize("normal", ["x", "z"])
def test_mirrored_support_leans_the_other_way(normal: str) -> None:
    commands = ROLLER_BEAM.rstrip() + " u_DZ=0.01\n"
    motion = Transformation.reflection(normal, 0.0)
    mirrored = move_objects(commands, [], ["B1"], motion).text
    support = compile_commands(mirrored)["supports"][1]
    assert support["rotation"] == pytest.approx({"RY": -ANGLE})
    old = compile_commands(commands)["supports"][1]
    moved = [
        sum(
            record["displacements"].get(dof, 0.0) * axis[index]
            for dof, axis in zip(("DX", "DY", "DZ"), support_axes(record), strict=True)
        )
        for record in (support, old)
        for index in range(3)
    ]
    assert moved[:3] == pytest.approx(motion.turned(moved[3:]))


def test_turning_back_restores_a_global_support() -> None:
    commands = FRAME + ROLLERS + LOADS
    motion = Transformation.rotation("y", -25.0, (1.0, 0.0, 2.0))
    beams = ["B1", "B2", "B3"]
    back = move_objects(_turned(commands), [], beams, motion).text
    supports = compile_commands(back)["supports"]
    assert all("rotation" not in support for support in supports)
    assert supports[1]["DX"] is False and supports[1]["DZ"] is True


@pytest.mark.parametrize(
    ("text", "angle", "written"),
    [
        ("pi", math.pi, "pi"),
        ("3.14159265358979", math.pi, "pi"),
        ("-3*pi/4", -3 * math.pi / 4, "-3*pi/4"),
        ("rad(30)", math.pi / 6, "pi/6"),
        ("0.4", 0.4, "0.4"),
    ],
)
def test_angles_in_scripts_can_be_multiples_of_pi(
    text: str, angle: float, written: str
) -> None:
    script = (
        "model 2D xz x=right z=down\nnode N1 x=0 z=0\n"
        f"support N1 DX=false DZ=true RY=false rotate_RY={text}"
    )
    model = compile_commands(script)
    assert model["supports"][0]["rotation"]["RY"] == pytest.approx(angle, abs=1e-14)
    commands = model_to_commands(model)
    assert f"rotate_RY={written}" in commands.split()
    assert compile_commands(commands)["supports"][0]["rotation"]["RY"] == pytest.approx(
        angle, abs=1e-14
    )


def test_turned_supports_are_written_with_pi_and_without_quotes() -> None:
    script = (
        "model 2D xz x=right z=down\nnode N1 x=1 z=2\nnode N2 x=5 z=2\n"
        "beam B1 N1 N2\nsupport N2 DX=false DZ=true RY=false rotate_RY=pi/2"
    )
    # A roller acts alike if it is turned by half a turn: 3*pi/4 equals -pi/4.
    assert "rotate_RY=-pi/4" in _turned(script, 45.0).split()


def test_invalid_angle_formula_is_reported() -> None:
    with pytest.raises(ValueError, match="rotate_RY"):
        compile_commands(ROLLER_BEAM.replace(str(ANGLE), "2*foo"))
