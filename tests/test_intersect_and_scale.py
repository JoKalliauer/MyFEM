# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 01:49 CET: Claude Opus 5.6: Checks intersecting and scaling, and the background command

"""Intersecting and scaling beams, and the background image command."""

import math
from pathlib import Path

import pytest
from result_log import FORCE_TOLERANCE, MOMENT_TOLERANCE, parse_result_log

from myfem.intersect import intersect_beams
from myfem.pynite_export import generate_and_run
from myfem.script import compile_commands, model_to_commands, write_model
from myfem.transform import scale_objects

PROPERTIES = (
    "material steel E=210E9 G=80E9 nu=0.3 rho=0\n"
    "section S A=0.01 I_yy=2E-4 I_zz=2E-4 I_T=1E-6\n"
)
# A grid of two equal beams that cross in the middle, seen from the side.
GRID = (
    PROPERTIES + "node A x=-3 y=0 z=0\nnode B x=3 y=0 z=0\n"
    "node C x=0 y=-3 z=0\nnode D x=0 y=3 z=0\n"
    "beam X1 A B release_end=Ry  # along x\nbeam Y1 C D\n"
    # Only bending is free: about y for the beam along x, about x for the other.
    + "support A DX=true DZ=true RY=false\nsupport B DX=true DZ=true RY=true\n"
    + "support C DX=true DZ=true RY=true RX=false\n"
    + "support D DX=true DZ=true RY=true RX=false\n"
    + "load distributed X1 value_start=10000 value_end=10000\n"
)


def _results(tmp_path: Path, commands: str) -> dict:
    script = tmp_path / "model.mfs"
    script.write_text(commands, encoding="utf-8")
    write_model(script, tmp_path / "model.json")
    generate_and_run(
        tmp_path / "model.json", tmp_path / "model.py", tmp_path / "model.out"
    )
    return parse_result_log(tmp_path / "model.out")["SLS"]


def test_crossing_beams_share_the_load(tmp_path: Path) -> None:
    before = _results(tmp_path, GRID)["reactions"]
    assert before["C"]["FZ"] == 0
    result = intersect_beams(GRID)
    assert result.nodes == ["N1"]
    assert result.beams == ["X1a", "X1b", "Y1a", "Y1b"]
    assert not result.warnings
    assert "beam X1a A N1 # along x" in result.text
    assert "beam X1b N1 B release_end=Ry" in result.text
    after = _results(tmp_path, result.text)
    # Both beams deflect equally: 5 q L^4 / 384 - F L^3 / 48 = F L^3 / 48.
    force = 10_000 * 6 * 5 / 16
    assert after["reactions"]["C"]["FZ"] == pytest.approx(
        -force / 2, abs=FORCE_TOLERANCE
    )
    assert after["beams"]["Y1a"]["My_max"] == pytest.approx(
        force * 6 / 4, abs=MOMENT_TOLERANCE
    )
    assert after["reactions"]["A"]["FZ"] == pytest.approx(
        -(60_000 - force) / 2, abs=FORCE_TOLERANCE
    )


def test_several_crossings_are_numbered_along_the_beam() -> None:
    commands = (
        PROPERTIES + "node N1 x=0 z=0\nnode N2 x=9 z=0\n"
        "node N5 x=6 z=0\nnode N6 x=6 z=4\nnode N7 x=1 z=-1\nnode N8 x=3 z=3\n"
        "beam B1 N1 N2\nbeam B2 N6 N5\nbeam B3 N7 N8\nbeam girder N7 N6\n"
    )
    commands = commands.replace("node N5 x=6 z=0\n", "").replace(
        "beam B2", "node N5 x=6 z=0\nbeam B2"
    )
    result = intersect_beams(commands, ["B1", "B2", "B3"])
    model = compile_commands(result.text)
    beams = {
        beam["id"]: (beam["node_start"], beam["node_end"]) for beam in model["beams"]
    }
    assert result.nodes == ["N3"]
    assert beams["B1a"] == ("N1", "N3")
    assert beams["B1b"] == ("N3", "N5")
    assert beams["B1c"] == ("N5", "N2")
    assert beams["B2"] == ("N6", "N5")
    assert beams["girder"] == ("N7", "N6")
    place = next(node for node in model["nodes"] if node["id"] == "N3")
    assert (place["x"], place["y"], place["z"]) == (1.5, 0, 0)
    # A second run finds nothing to do.
    again = intersect_beams(result.text, ["B1a", "B1b", "B1c", "B2", "B3a", "B3b"])
    assert not again.beams and again.text == result.text


def test_loads_influence_lines_and_exact_columns_are_kept() -> None:
    third = 1 / 3
    commands = (
        PROPERTIES + f"node N1 x={third!r} z=0\nnode N2 x={third!r} z=-4\n"
        "node N3 x=-1 z=-1\nnode N4 x=2 z=-2.7\nbeam B1 N1 N2\nbeam 4 N3 N4\n"
        "support N1 DX=true DZ=true RY=true\nsupport N3 DX=true DZ=true RY=true\n"
        "load point B1 direction=FX value=5 position=3\n"
        "influence section B1 position=3 component=My direction=FZ path=4\n"
    )
    result = intersect_beams(commands)
    model = compile_commands(result.text)
    place = next(node for node in model["nodes"] if node["id"] == result.nodes[0])
    assert place["x"] == third  # The column stays exactly vertical.
    load = model["loads"][0]
    assert load["beam"] == "B1b"
    assert load["position"] == pytest.approx(3 + place["z"])
    assert model["influence_lines"][0]["path"] == ["4a", "4b"]


def test_beams_that_cannot_be_divided_and_overlaps_are_reported() -> None:
    braces = (
        PROPERTIES + "node N1 x=0 z=0\nnode N2 x=4 z=-4\nnode N3 x=4 z=0\n"
        "node N4 x=0 z=-4\nbeam B1 N1 N2 tension_only=true\nbeam B2 N3 N4\n"
    )
    result = intersect_beams(braces)
    assert result.text == braces and not result.beams
    assert "B1" in result.warnings[0] and "tension" in result.warnings[0]
    overlap = braces.replace(
        "beam B1 N1 N2 tension_only=true", "beam B1 N1 N3"
    ).replace("beam B2 N3 N4", "node N5 x=2 z=0\nbeam B2 N5 N3")
    assert "overlap" in intersect_beams(overlap).warnings[0]
    with pytest.raises(ValueError, match="Unknown beams: B9"):
        intersect_beams(braces, ["B9"])


def test_beams_at_different_heights_do_not_cross() -> None:
    result = intersect_beams(GRID.replace("node C x=0 y=-3 z=0", "node C x=0 y=-3 z=1"))
    assert not result.nodes and not result.beams


def test_scaling_a_span_follows_beam_theory(tmp_path: Path) -> None:
    commands = (
        PROPERTIES + "node N1 x=1 z=0\nnode N2 x=5 z=0\nbeam B1 N1 N2\n"
        "support N1 DX=true DZ=true RY=false\nsupport N2 DX=false DZ=true RY=false\n"
        "load point B1 direction=FZ value=1000 position=1\n"
        "load distributed B1 value_start=100 value_end=100 position_start=0 "
        "position_end=4\n"
    )
    result = scale_objects(commands, [], ["B1"], (math.pi, 1.0, 1.0), (1.0, 0.0, 0.0))
    model = compile_commands(result.text)
    span = model["beams"][0]["length"]
    assert model["nodes"][0]["x"] == 1
    assert span == pytest.approx(4 * math.pi)
    assert model["loads"][0]["position"] == pytest.approx(span / 4)
    assert model["loads"][1]["position_end"] == span
    reactions = _results(tmp_path, result.text)["reactions"]
    assert reactions["N1"]["FZ"] == pytest.approx(
        -(750 + 100 * span / 2), abs=FORCE_TOLERANCE
    )


def test_scaling_a_part_stretches_attached_beams() -> None:
    commands = (
        PROPERTIES + "node N1 x=0 z=0\nnode N2 x=2 z=0\nnode N3 x=6 z=0\n"
        "beam B1 N1 N2\nbeam B2 N2 N3\n"
        "load point B2 direction=FZ value=1 position=3\n"
        "influence section B2 position=1 component=My direction=FZ\n"
        "imperfection bow B1 direction=DZ value=0.01\n"
        "support N1 DX=true DZ=true RY=true\n"
    )
    result = scale_objects(commands, [], ["B1"], (2.0, 2.0, 2.0), (0.0, 0.0, 0.0))
    model = compile_commands(result.text)
    assert [node["x"] for node in model["nodes"]] == [0, 4, 6]
    assert model["loads"][0]["position"] == pytest.approx(1.5)
    assert model["influence_lines"][0]["position"] == pytest.approx(0.5)
    assert "Bow imperfections" in result.warnings[0]
    with pytest.raises(ValueError, match="onto node N3"):
        scale_objects(commands, [], ["B1"], (3.0, 1.0, 1.0), (0.0, 0.0, 0.0))
    with pytest.raises(ValueError, match="must be positive"):
        scale_objects(commands, [], ["B1"], (-1.0, 1.0, 1.0), (0.0, 0.0, 0.0))


def test_background_command_and_json() -> None:
    command = "background 'my plan.png' x=-1 z=-5 width=12.5 opacity=0.4"
    model = compile_commands(command)
    assert model["background"] == {
        "file": "my plan.png",
        "x": -1,
        "z": -5,
        "width": 12.5,
        "opacity": 0.4,
    }
    again = compile_commands(model_to_commands(model))
    assert again["background"] == model["background"]
    for wrong, message in (
        ("background plan.png x=0 y=0 width=1", "Missing"),
        ("background plan.png x=0 z=0 width=0", "width must be positive"),
        ("background plan.png x=0 z=0 width=1 opacity=2", "opacity"),
        ("background x=0 z=0 width=1", "image file"),
        (f"{command}\n{command}", "Only one"),
    ):
        with pytest.raises(ValueError, match=message):
            compile_commands(wrong)


def test_background_does_not_change_the_calculation(tmp_path: Path) -> None:
    plain = _results(tmp_path, GRID)
    assert _results(tmp_path, GRID + "background a.png x=0 z=0 width=1\n") == plain
