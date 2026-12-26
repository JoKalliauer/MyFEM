# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 01:25 CET: Claude Opus 5.6: Checks copying, moving, rotating, mirroring, and formulas
# 2026-12-22 01:49 CET: Claude Opus 5.6: Expects inclined supports after a rotation
# 2026-12-26 20:03 CET: Claude Opus 5.6: Adds jumps and kinks in beams

"""Copying, moving, rotating, and mirroring in scripts, and formulas."""

import math
import random
from pathlib import Path

import pytest
from result_log import parse_result_log

from myfem.formula import evaluate_formula
from myfem.pynite_export import generate_and_run
from myfem.script import compile_commands, write_model
from myfem.transform import Transformation, copy_objects, local_axes, move_objects

PROPERTIES = (
    "material steel E=210E9 G=80E9 nu=0.3 rho=0 alpha=1.2E-5\n"
    "section S A=0.01 I_yy=2E-4 I_zz=5E-5 I_T=1E-6 A_Vz=0.003\n"
)
FRAME = (
    PROPERTIES + "node N1 x=0 z=0  # base\nnode N2 x=0 z=-4\nnode N3 x=6 z=-5\n"
    "node N4 x=6 z=0\n"
    "beam C1 N1 N2 bedding_DX=1E5\nbeam B1 N2 N3 release_end=Ry\nbeam C2 N3 N4\n"
    "support N1 DX=true DZ=true RY=true\n"
    "support N4 DX=false DZ=true RY=false k_DX=2E6 u_DZ=0.01\n"
    "load node N2 direction=FX value=2E4 case=default\n"
    "load node N3 direction=MY value=1E4 case=default\n"
    "load point B1 direction=FZ value=3E4 position=2\n"
    "load distributed B1 value_start=1E4 value_end=2E4 position_start=1\n"
    "load temperature C2 uniform=20 gradient_z=30\n"
    "load prestress C1 value=1E4\n"
    "load jump B1 direction=Ry value=0.01 position=3\n"
    "load jump C2 direction=Dz value=0.02 position=1\n"
)
NODES, BEAMS = ("N1", "N2", "N3", "N4"), ("C1", "B1", "C2")
ORIGIN = (0.0, 0.0, 0.0)


def _results(tmp_path: Path, commands: str) -> dict[str, dict[str, dict[str, float]]]:
    script = tmp_path / "model.mfs"
    script.write_text(commands, encoding="utf-8")
    write_model(script, tmp_path / "model.json")
    output = tmp_path / "model.out"
    generate_and_run(tmp_path / "model.json", tmp_path / "model.py", output)
    return parse_result_log(output)["SLS"]


def _find(model: dict[str, object], collection: str, identifier: str) -> dict:
    key = "node" if collection == "supports" else "id"
    return next(item for item in model[collection] if item[key] == identifier)


def test_local_axes_are_those_of_the_solver() -> None:
    from Pynite import FEModel3D

    generator = random.Random(1)
    directions = [(0, 1, 0), (0, -2, 0), (1, 0, 0), (0, 0, -1), (-1, 0, 2)]
    directions += [[generator.uniform(-1, 1) for _ in "xyz"] for _ in range(20)]
    for direction in directions:
        model = FEModel3D()
        model.add_node("a", 1, 2, 3)
        end = tuple(a + b for a, b in zip((1, 2, 3), direction, strict=True))
        model.add_node("b", *end)
        model.add_material("m", 1, 1, 0.3, 0)
        model.add_section("s", 1, 1, 1, 1)
        model.add_member("B", "a", "b", "m", "s")
        exact = model.members["B"].T()[:3, :3]
        for ours, theirs in zip(local_axes((1, 2, 3), end), exact, strict=True):
            assert ours == pytest.approx(theirs, abs=1e-12)


@pytest.mark.parametrize(
    "motion",
    (
        Transformation.translation(3, 1, -2),
        Transformation.rotation("y", 90, (1, 0, 2)),
        Transformation.rotation("y", 180, ORIGIN),
        Transformation.reflection("x", 2),
        Transformation.reflection("z", 1),
        Transformation.reflection("x", 3).after(
            Transformation.rotation("y", -90, ORIGIN)
        ),
    ),
    ids=("move", "quarter", "half", "left-right", "up-down", "combined"),
)
def test_a_moved_structure_has_the_same_internal_forces(
    tmp_path: Path, motion: Transformation
) -> None:
    before = _results(tmp_path, FRAME)["beams"]
    moved = move_objects(FRAME, NODES, BEAMS, motion)
    assert not moved.warnings
    after = _results(tmp_path, moved.text)["beams"]
    for beam in BEAMS:
        for name in ("My", "Vz"):
            sizes = [
                sorted(abs(result[beam][f"{name}_{end}"]) for end in ("max", "min"))
                for result in (before, after)
            ]
            assert sizes[1] == pytest.approx(sizes[0], abs=11)


def test_an_inclined_rotation_keeps_the_internal_forces(tmp_path: Path) -> None:
    # Only fixed supports and no bedding, which can be turned by any angle.
    frame = FRAME.replace(" bedding_DX=1E5", "").replace(
        "DX=false DZ=true RY=false k_DX=2E6 u_DZ=0.01", "DX=true DZ=true RY=true"
    )
    before = _results(tmp_path, frame)["beams"]
    motion = Transformation.rotation("y", 30, (1, 0, 1))
    moved = move_objects(frame, NODES, BEAMS, motion)
    after = _results(tmp_path, moved.text)["beams"]
    for beam in BEAMS:
        for name in ("My_max", "My_min"):
            assert after[beam][name] == pytest.approx(before[beam][name], abs=11)
    inclined = move_objects(FRAME.replace(" bedding_DX=1E5", ""), NODES, BEAMS, motion)
    support = compile_commands(inclined.text)["supports"][1]
    assert support["rotation"] == pytest.approx({"RY": math.radians(30)})
    assert support["springs"] == {"DX": 2e6}
    assert support["displacements"] == {"DZ": 0.01}
    with pytest.raises(ValueError, match="bedding of beam C1"):
        move_objects(FRAME, NODES, BEAMS, motion)
    kept = move_objects(FRAME, NODES, BEAMS, motion, supports="keep", loads="keep")
    model, original = compile_commands(kept.text), compile_commands(FRAME)
    assert model["supports"] == original["supports"]
    assert model["loads"][:3] == original["loads"][:3]


def test_local_bedding_turns_with_the_beam() -> None:
    frame = FRAME.replace("bedding_DX=1E5", "bedding_Dz=1E5 bedding_Ry=2E5")
    motion = Transformation.rotation("y", 30, (1, 0, 1))
    beam = compile_commands(move_objects(frame, NODES, BEAMS, motion).text)["beams"][0]
    assert beam["bedding"] == pytest.approx({"Dz": 1e5, "Ry": 2e5})


def test_moving_keeps_comments_and_stretches_other_beams() -> None:
    result = move_objects(FRAME, ["N1"], [], Transformation.translation(-1, 0, 0.5))
    assert "node N1 x=-1 z=0.5 # base" in result.text
    changed = set(result.text.split("\n")) ^ set(FRAME.split("\n"))
    assert len(changed) == 2
    length = _find(compile_commands(result.text), "beams", "C1")["length"]
    assert length == pytest.approx(math.hypot(1, 4.5))
    with pytest.raises(ValueError, match="N1 would be moved onto node N2"):
        move_objects(FRAME, ["N1"], [], Transformation.translation(0, 0, -4))


def test_repeated_bays_share_their_columns() -> None:
    # A portal frame copied twice by its span: three bays with four columns.
    portal = (
        PROPERTIES + "node N1 x=0 z=0\nnode N2 x=0 z=-4\nnode N3 x=6 z=-4\n"
        "node N4 x=6 z=0\nbeam C1 N1 N2\nbeam B1 N2 N3\nbeam C2 N4 N3\n"
        "support N1 DX=true DZ=true RY=true\nsupport N4 DX=true DZ=true RY=true\n"
        "load distributed B1 value_start=1E4 value_end=1E4\n"
        "load node N2 direction=FZ value=5E3 case=default\n"
        "load node N3 direction=FZ value=5E3 case=default\n"
    )
    result = copy_objects(
        portal, NODES, BEAMS, Transformation.translation(6, 0, 0), copies=2
    )
    model = compile_commands(result.text)
    assert result.text.startswith(portal.rstrip())
    assert len(model["nodes"]) == 8
    assert len(model["beams"]) == 4 + 3
    assert len(model["supports"]) == 4
    assert sorted(node["x"] for node in model["nodes"]) == [0, 0, 6, 6, 12, 12, 18, 18]
    kinds = [load["type"] for load in model["loads"]]
    assert kinds.count("beam_distributed") == 3
    # The same load at a shared node is not doubled.
    assert kinds.count("node") == 4
    assert result.beams == ["B2", "C3", "B3", "C4"]


def test_mirroring_half_a_frame_gives_a_symmetric_frame(tmp_path: Path) -> None:
    half = (
        PROPERTIES + "node N1 x=0 z=0\nnode N2 x=0 z=-4\nnode N3 x=3 z=-5\n"
        "beam C1 N1 N2 section=S\nbeam B1 N2 N3\nsupport N1 DX=true DZ=true RY=false\n"
        "load distributed B1 value_start=1E4 value_end=2E4\n"
        "load node N2 direction=FX value=1E4 case=default\n"
        "load node N3 direction=FZ value=2E4 case=default\n"
    )
    result = copy_objects(half, [], ["C1", "B1"], Transformation.reflection("x", 3))
    model = compile_commands(result.text)
    assert len(model["nodes"]) == 5  # The node on the axis is shared.
    loads = [load for load in model["loads"] if load["type"] == "node"]
    assert [(load["direction"], load["value"]) for load in loads] == [
        ("FX", 1e4),
        ("FZ", 2e4),
        ("FX", -1e4),
    ]
    reactions = _results(tmp_path, result.text)["reactions"]
    left, right = reactions.values()
    assert left["FZ"] == pytest.approx(right["FZ"], abs=11)
    assert left["FX"] == pytest.approx(-right["FX"], abs=11)
    # Half of all vertical loads: 3.162 m * 15 kN/m + 10 kN.
    assert left["FZ"] == pytest.approx(-(math.sqrt(10) * 15e3 + 1e4), abs=11)


def test_polar_copies_and_options() -> None:
    spoke = PROPERTIES + "node M x=0 z=0\nnode N1 x=2 z=0\nbeam B1 M N1\n"
    spoke += "support N1 DX=true DZ=true RY=true\n"
    spoke += "load node N1 direction=FX value=10 case=default\n"
    motion = Transformation.rotation("y", 60, ORIGIN)
    result = copy_objects(spoke, [], ["B1"], motion, copies=5)
    model = compile_commands(result.text)
    assert len(model["nodes"]) == 7
    assert len(model["beams"]) == 6
    total = {"FX": 0.0, "FZ": 0.0}
    for load in model["loads"]:
        total[load["direction"]] += load["value"]
    assert total == pytest.approx({"FX": 0, "FZ": 0}, abs=1e-6)
    # A sixth copy would lie on the first beam and is left out.
    assert len(copy_objects(spoke, [], ["B1"], motion, copies=6).beams) == 5

    plain = copy_objects(spoke, [], ["B1"], motion, supports="none", loads="none")
    model = compile_commands(plain.text)
    assert (len(model["supports"]), len(model["loads"])) == (1, 1)
    with pytest.raises(ValueError, match="exactly on existing"):
        copy_objects(spoke, [], ["B1"], Transformation.reflection("z", 0))


def test_positive_angles_turn_from_z_to_x_about_y() -> None:
    # Counterclockwise on the canvas: from right (+x) to up (-z).
    assert Transformation.rotation("y", 90, ORIGIN).moved((1, 0, 0)) == (0, 0, -1)
    assert Transformation.rotation("z", 90, ORIGIN).moved((1, 0, 0)) == (0, 1, 0)


def test_sections_that_cannot_turn_are_reported() -> None:
    beam = PROPERTIES + "node N1 x=0 z=0\nnode N2 x=2 z=0\nbeam B1 N1 N2\n"
    motion = Transformation.rotation("x", 90, ORIGIN)
    result = copy_objects(
        beam, ["N1"], ["B1"], motion.after(Transformation.translation(0, 1, 0))
    )
    assert "do not turn with them: B1" in result.warnings[0]
    square = beam.replace("I_zz=5E-5", "I_zz=2E-4").replace(" A_Vz=0.003", "")
    result = copy_objects(
        square, [], ["B1"], motion.after(Transformation.translation(0, 1, 0))
    )
    assert not result.warnings


@pytest.mark.parametrize(
    ("text", "value"),
    (
        ("5*2.5^2/8", 3.90625),
        ("= 5 * 2,5**2 / 8", 3.90625),
        ("-(3+1)/2", -2),
        ("1.5e3", 1500),
        ("6*sin(rad(30))", 3),
        ("sqrt(3^2+4^2)", 5),
        ("pi/2", math.pi / 2),
    ),
)
def test_formulas(text: str, value: float) -> None:
    assert evaluate_formula(text) == pytest.approx(value, rel=1e-12)


@pytest.mark.parametrize(
    "text",
    ("", "2*(3", "1/0", "a+1", "9^9^9^9", "1.234,5", "True", "(-8)^0.5")
    + ("__import__('os')", "(1).real", "[1]", "1 if 1 else 2", "'a'*9"),
)
def test_invalid_formulas(text: str) -> None:
    with pytest.raises(ValueError):
        evaluate_formula(text)
