# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 21:51 CET: Claude Opus 5.6: Checks springs between nodes and at beam ends, and offsets
# 2026-12-26 20:03 CET: Claude Opus 5.6: Uses no sliding beam ends with second-order theory, because PyNite rejects them
# 2026-12-26 20:52 CET: Claude Opus 5.6: Compares the sway of offset beams with a leaning frame

"""Springs and offset beam ends against closed forms and equivalent models."""

import math
import re
from pathlib import Path

import pytest
from result_log import FORCE_TOLERANCE, MOMENT_TOLERANCE, parse_result_log, read_diagram
from scipy.optimize import brentq

from myfem.beam_results import read_beam_results
from myfem.buckling_results import read_buckling_results, read_influence_lines
from myfem.iq100_export import iq100_file
from myfem.pynite_export import generate_and_run
from myfem.ruckzuck_export import ruckzuck_text
from myfem.script import (
    beams_at_point,
    compile_commands,
    delete_node_from_script,
    model_to_commands,
    split_beams_at_node,
    write_model,
)
from myfem.stiffness import beam_stiffness
from myfem.transform import Transformation, copy_objects, move_objects, scale_objects

E, G = 210e9, 80.77e9
A, I_YY, I_ZZ, I_T = 0.01491, 0.0002517, 0.00008563, 0.00000185
PROPERTIES = (
    f"material S E={E} G={G} nu=0.3 rho=78500 alpha=1.2E-5\n"
    f"section H A={A} I_yy={I_YY} I_zz={I_ZZ} I_T={I_T}\n"
    # The links that take the place of offsets
    "section R A=10 I_yy=0.1 I_zz=0.1 I_T=0.1\n"
)
CLAMPED = "DX=true DZ=true RY=true"
LENGTH, LOAD = 6.0, 20e3
BEAM = f"node N1 x=0 z=0\nnode N2 x={LENGTH} z=0\n"
UNIFORM = "load distributed B1 value_start=20E3 value_end=20E3\n"


def _run(tmp_path: Path, commands: str, name: str = "model") -> Path:
    script = tmp_path / f"{name}.mfs"
    script.write_text(PROPERTIES + commands, encoding="utf-8")
    write_model(script, tmp_path / f"{name}.json")
    output = tmp_path / f"{name}.out"
    generate_and_run(tmp_path / f"{name}.json", tmp_path / f"{name}.py", output)
    return output


def _spring_forces(output: Path, name: str) -> list[float]:
    line = re.search(
        rf"^{name} \(.*\): (.*)$", output.read_text(encoding="utf-8"), re.MULTILINE
    )
    assert line is not None
    return [1000 * float(value) for value in re.findall(r"=(-?[\d.]+)", line[1])]


def _compare(
    first: Path, second: Path, beams: tuple[str, ...], moved: Path | None = None
) -> None:
    """Compare reactions, internal forces, and deflections of the common beams.

    The deflections can come from another file, ``moved``.
    """
    ours, theirs = (parse_result_log(path)["SLS"] for path in (first, second))
    for node, values in ours["reactions"].items():
        largest = max(map(abs, theirs["reactions"][node].values()))
        for key, value in values.items():
            expected = theirs["reactions"][node][key]
            assert value == pytest.approx(expected, abs=1e-3 * largest + 20), (
                node,
                key,
            )
    shapes = parse_result_log(moved or second)["SLS"]
    for beam in beams:
        for key, value in ours["beams"][beam].items():
            source = shapes if key == "dz_max" else theirs
            expected = source["beams"][beam][key]
            tolerance = 1.5e-5 if key == "dz_max" else 20
            assert value == pytest.approx(expected, rel=2e-3, abs=tolerance), (
                beam,
                key,
            )


def test_rotational_springs_at_both_ends_of_a_beam(tmp_path: Path) -> None:
    stiffness = 8e6
    output = _run(
        tmp_path,
        f"{BEAM}beam B1 N1 N2 k_start_Ry={stiffness} k_end_Ry={stiffness}\n{UNIFORM}"
        f"support N1 {CLAMPED}\nsupport N2 {CLAMPED}\n",
    )
    fixed = LOAD * LENGTH**2 / 12 / (1 + 2 * E * I_YY / (stiffness * LENGTH))
    result = parse_result_log(output)["SLS"]
    assert abs(result["reactions"]["N1"]["MY"]) == pytest.approx(
        fixed, abs=MOMENT_TOLERANCE
    )
    middle = LOAD * LENGTH**2 / 8 - fixed
    assert result["beams"]["B1"]["My_max"] == pytest.approx(
        middle, abs=MOMENT_TOLERANCE
    )
    deflection = (
        5 * LOAD * LENGTH**4 / 384 / E / I_YY - fixed * LENGTH**2 / 8 / E / I_YY
    )
    assert result["beams"]["B1"]["dz_max"] == pytest.approx(deflection, abs=1e-5)


def test_longitudinal_and_transverse_springs_at_a_beam_end(tmp_path: Path) -> None:
    output = _run(
        tmp_path,
        f"{BEAM}beam B1 N1 N2 section=H k_start_Dx=5E7 k_start_Dz=4E6\n"
        f"support N1 {CLAMPED}\n"
        "load node N2 direction=FX value=100E3 case=default\n"
        "load node N2 direction=FZ value=10E3 case=default\n",
    )
    line = read_beam_results(output)["SLS"].deflections["B1"]
    # The beam begins where the springs let it go, not at the node.
    assert line[0][1:] == pytest.approx((2.0, 0.0, 2.5), abs=1e-3)
    along = 2 + 100e3 * LENGTH / E / A * 1000
    across = 2.5 + 10e3 * LENGTH**3 / 3 / E / I_YY * 1000
    assert line[-1][1:] == pytest.approx((along, 0.0, across), abs=1e-3)


def test_buckling_of_a_column_on_a_rotational_spring(tmp_path: Path) -> None:
    stiffness = 5e6
    output = _run(
        tmp_path,
        "node N1 x=0 z=0\nnode N2 x=0 z=-6\n"
        f"beam B1 N1 N2 section=H k_start_Ry={stiffness}\nsupport N1 {CLAMPED}\n"
        "support N2 DX=false DZ=false RY=false\n"
        "load node N2 direction=FZ value=1E6 case=default\nanalysis order=1 buckling=1\n",
    )
    root = brentq(
        lambda x: x * math.tan(x) - stiffness * LENGTH / E / I_YY,
        0.1,
        math.pi / 2 - 1e-6,
    )
    expected = root**2 * E * I_YY / LENGTH**2 / 1e6
    assert read_buckling_results(output)[0].modes[0].factor == pytest.approx(
        expected, rel=2e-4
    )


@pytest.mark.parametrize("order", (1, 2))
def test_springs_of_a_beam_end_equal_those_between_two_nodes(
    tmp_path: Path, order: int
) -> None:
    model = (
        "node N1 x=0 z=0\nnode N2 x=3 y=1 z=-2\nnode N3 x=7 y=1 z=-2\n{node}"
        f"support N1 {CLAMPED}\nsupport N3 {CLAMPED}\n"
        "beam B1 N1 N2 section=H\nbeam B2 {start} N3 section=H {springs}\n{coupling}"
        "load distributed B2 direction=FZ value_start=20E3 value_end=10E3 case=default\n"
        "load point B2 direction=MY value=30E3 position=2 case=default\n"
        f"load node N2 direction=FX value=600E3 case=default\nanalysis order={order}\n"
    )
    values = {"X": (5e7, 1e5), "Y": (8e6, 4e6), "Z": (9e6, 2e6)}
    if order == 2:
        # PyNite rejects beam ends that slide across the axis, so these are rigid.
        values |= {"Y": (1e12, 4e6), "Z": (1e12, 2e6)}
    at_end = " ".join(
        f"k_start_R{axis.lower()}={turn}"
        + (f" k_start_D{axis.lower()}={move}" if move < 1e12 else "")
        for axis, (move, turn) in values.items()
    )
    between = " ".join(
        f"k_D{axis}={move} k_R{axis}={turn}" for axis, (move, turn) in values.items()
    )
    first = _run(
        tmp_path, model.format(node="", start="N2", springs=at_end, coupling=""), "end"
    )
    second = _run(
        tmp_path,
        model.format(
            node="node N4 x=3 y=1 z=-2\n",
            start="N4",
            springs="",
            coupling=f"spring S1 N2 N4 {between}\n",
        ),
        "between",
    )
    _compare(first, second, ("B1", "B2"))


def test_spring_between_two_cantilevers(tmp_path: Path) -> None:
    stiffness, force = 1e6, 10e3
    output = _run(
        tmp_path,
        "node N1 x=0 z=0\nnode N2 x=6 z=0\nnode N3 x=6 z=2\nnode N4 x=0 z=2\n"
        f"support N1 {CLAMPED}\nsupport N4 {CLAMPED}\n"
        "beam B1 N1 N2 section=H\nbeam B2 N4 N3 section=H\n"
        f"spring S1 N2 N3 k_axial={stiffness}\n"
        f"load node N2 direction=FZ value={force} case=default\n",
    )
    flexibility = LENGTH**3 / 3 / E / I_YY
    transferred = force * flexibility / (2 * flexibility + 1 / stiffness)
    reactions = parse_result_log(output)["SLS"]["reactions"]
    assert reactions["N4"]["FZ"] == pytest.approx(-transferred, abs=FORCE_TOLERANCE)
    assert reactions["N1"]["FZ"] == pytest.approx(
        transferred - force, abs=FORCE_TOLERANCE
    )
    # The compressed spring pushes the loaded node back up.
    assert _spring_forces(output, "S1") == pytest.approx(
        [0, 0, -transferred, 0, 0, 0], abs=FORCE_TOLERANCE
    )
    # The springs do not appear as supports.
    assert set(read_beam_results(output)["SLS"].reactions) == {"N1", "N4"}


def test_shear_spring_between_distant_nodes_is_in_equilibrium(tmp_path: Path) -> None:
    """The spring sits in the middle, so its force has a lever arm to both nodes."""
    output = _run(
        tmp_path,
        f"node N1 x=0 z=0\nnode N2 x=2 z=0\nsupport N1 {CLAMPED}\n"
        "spring S1 N1 N2 k_DX=1E6 k_DY=1E6 k_DZ=1E6 k_RX=1E6 k_RY=1E6 k_RZ=1E6\n"
        "node N3 x=5 z=0\nbeam B1 N2 N3 section=H\n"
        "load node N3 direction=FZ value=10E3 case=default\n",
    )
    reaction = parse_result_log(output)["SLS"]["reactions"]["N1"]
    assert reaction["FZ"] == pytest.approx(-10e3, abs=FORCE_TOLERANCE)
    assert reaction["MY"] == pytest.approx(10e3 * 5, abs=MOMENT_TOLERANCE)
    # In the middle of the spring, 4 m from the load
    assert abs(_spring_forces(output, "S1")[4]) == pytest.approx(
        40e3, abs=MOMENT_TOLERANCE
    )


FRAME = (
    "node N1 x=0 z=0\nnode N2 x=0 z=-4\nnode N3 x=6 {y} z=-4\nnode N4 x=6 {y} z=0\n"
    f"support N1 {CLAMPED}\nsupport N4 {CLAMPED}\nbeam B3 N3 N4 section=H\n"
)
FRAME_LOADS = (
    "load distributed B2 direction=FZ value_start=20E3 value_end=10E3 case=default\n"
    "load point B2 direction=FX value=30E3 position=2 case=default\n"
    "load node N2 direction=FX value=20E3 case=default\n"
    "load node N2 direction=FZ value=300E3 case=default\n"
)
OFFSETS = (
    "beam B1 N1 N2 section=H offset_start=0.1,0,0 offset_end=0.2,{a},0.1\n"
    "beam B2 N2 N3 section=H offset_start=0.3,0,-0.25 offset_end=-0.2,{a},-0.25 {more}\n"
)
LINKS = (
    "node M1 x=0.1 z=0\nnode M2 x=0.2 y={a} z=-3.9\nnode M3 x=0.3 z=-4.25\n"
    "node M4 x=5.8 y={b} z=-4.25\n"
    "beam L1 N1 M1 section=R\nbeam L2 N2 M2 section=R\nbeam L3 N2 M3 section=R\n"
    "beam L4 M4 N3 section=R\nbeam B1 M1 M2 section=H\nbeam B2 M3 M4 section=H {more}\n"
)


SWAY = "imperfection sway direction=DX value=0.005"


def _leaning(commands: str) -> str:
    """Move the nodes as SWAY does.

    The equivalent loads of a sway use only the axial forces, which is not exact for the
    short links that carry the shear forces: it would change N of B2 by 21 N.
    """
    return re.sub(
        r"(?m)^(node \S+ )x=(\S+)(.* z=)(\S+)$",
        lambda m: f"{m[1]}x={float(m[2]) - 0.005 * float(m[4])}{m[3]}{m[4]}",
        commands.replace(SWAY, ""),
    )


@pytest.mark.parametrize(
    ("spatial", "more", "analysis"),
    (
        (True, "", "analysis order=1 buckling=3"),
        (True, "k_start_Ry=8E6 bedding_DZ=2E6", "analysis order=1 buckling=2"),
        (False, "release_start=Ry", "analysis order=2 buckling=2"),
        (
            False,
            "",
            ("analysis order=2\nimperfection bow B2 direction=DZ value=0.01\n" + SWAY),
        ),
        (
            True,
            "",
            (
                "influence section B2 component=My position=2 path=B2\n"
                "influence reaction N1 component=MY path=B2"
            ),
        ),
    ),
)
def test_offsets_equal_rigid_links(
    tmp_path: Path, spatial: bool, more: str, analysis: str
) -> None:
    y, a, b = ("y=1", 0.1, 1.1) if spatial else ("", 0, 0)
    outputs = []
    for name, beams in (("offsets", OFFSETS), ("links", LINKS)):
        commands = (FRAME + beams + FRAME_LOADS).format(y=y, a=a, b=b, more=more)
        commands += f"{analysis}\n"
        outputs.append(_run(tmp_path, commands, name))
    if SWAY in analysis:
        # The axes of the columns lean, too, so only the forces of B2 are comparable.
        # The sideways movement of the leaning frame also lifts B2 by 0.02 mm.
        leaning = _run(tmp_path, _leaning(commands), "leaning")
        _compare(outputs[0], leaning, ("B2",), moved=outputs[1])
        _compare(*outputs, ("B1", "B3"))
    else:
        _compare(*outputs, ("B1", "B2", "B3"))
    if "buckling" in analysis:
        ours, theirs = (
            [mode.factor for mode in read_buckling_results(path)[0].modes]
            for path in outputs
        )
        assert ours == pytest.approx(theirs, rel=5e-4)
    if "influence" in analysis:
        for ours, theirs in zip(*map(read_influence_lines, outputs), strict=True):
            assert ours.values.keys() == theirs.values.keys()
            for beam, points in ours.values.items():
                for one, other in zip(points, theirs.values[beam], strict=True):
                    assert one == pytest.approx(other, abs=2e-3)


def test_envelope_with_springs_and_offsets(tmp_path: Path) -> None:
    model = (
        (FRAME + OFFSETS + FRAME_LOADS).format(y="", a=0, more="k_start_Ry=8E6")
        + "node N5 x=8 z=-4\nspring S1 N3 N5 k_DZ=1E6 k_axial=1E7\n"
        + "support N5 DX=true DZ=true RY=true\n"
    )
    _run(tmp_path, model, "single")
    output = _run(tmp_path, model + "envelope E1 default=1\n", "envelope")
    result = read_beam_results(output)
    single = read_beam_results(tmp_path / "single.out")["SLS"]
    assert result["E1"].extremes["B2"]["My"] == pytest.approx(
        single.extremes["B2"]["My"], abs=0.02
    )
    text = output.read_text(encoding="utf-8")
    for node, (across, down) in single.reactions.items():
        line = re.search(
            rf"^{node}: FX max/min (\S+) .* FZ max/min (\S+) ", text, re.MULTILINE
        )
        assert [float(value) for value in line.groups()] == pytest.approx(
            [across, down], abs=0.02
        )


def test_offset_of_a_cantilever_adds_a_moment(tmp_path: Path) -> None:
    output = _run(
        tmp_path,
        f"{BEAM}beam B1 N1 N2 section=H offset_start=0,0,-0.2 offset_end=0,0,-0.2\n"
        f"support N1 {CLAMPED}\n"
        "load node N2 direction=FX value=100E3 case=default\n",
    )
    assert read_diagram(output, "B1", "My") == pytest.approx([20e3] * 11, abs=6) or (
        read_diagram(output, "B1", "My") == pytest.approx([-20e3] * 11, abs=6)
    )
    reaction = parse_result_log(output)["SLS"]["reactions"]["N1"]
    assert reaction["MY"] == pytest.approx(0.0, abs=MOMENT_TOLERANCE)


SCRIPT = (
    "node N1 x=0 z=0\nnode N2 x=4 z=0\nnode N3 x=4 z=0\n"
    f"support N1 {CLAMPED}\nsupport N3 {CLAMPED}\n"
    "beam B1 N1 N2 offset_start=0,0,0.4/2 offset_end=0,0,0.2 k_start_Ry=2*4E6 k_end_Dz=1E7\n"
    "spring S1 N2 N3 k_DZ=5E6 k_RY=1E5\n"
)


def test_script_and_json_hold_the_same_connections() -> None:
    model = compile_commands(SCRIPT)
    beam = model["beams"][0]
    assert beam["offset_start"] == [0.0, 0.0, 0.2]
    assert beam["springs_start"] == {"Ry": 8e6}
    assert beam["springs_end"] == {"Dz": 1e7}
    assert model["springs"] == [
        {
            "id": "S1",
            "node_start": "N2",
            "node_end": "N3",
            "springs": {"DZ": 5e6, "RY": 1e5},
        }
    ]
    again = compile_commands(model_to_commands(model))
    for key in ("beams", "springs"):
        assert again[key] == model[key]


def test_split_delete_and_find_with_connections() -> None:
    assert beams_at_point(SCRIPT, 2, 0.2) == ["B1"]
    assert beams_at_point(SCRIPT, 2, 0.0) == []
    split = compile_commands(split_beams_at_node(SCRIPT, "node N9 x=1 z=0.2", ["B1"]))
    left, right = split["beams"]
    assert (left["length"], right["length"]) == pytest.approx((1, 3))
    assert "springs_end" not in left and "offset_end" not in left
    assert "springs_start" not in right and "offset_start" not in right
    assert left["springs_start"] == {"Ry": 8e6} and right["springs_end"] == {"Dz": 1e7}
    assert "springs" not in compile_commands(delete_node_from_script(SCRIPT, "N3"))


def test_transformations_turn_the_connections() -> None:
    quarter = Transformation.rotation("y", 90, (0, 0, 0))
    text = SCRIPT.replace("k_end_Dz=1E7", "")
    moved = compile_commands(move_objects(text, ["N3"], ["B1"], quarter).text)
    # z turns to x, and x to -z.
    assert moved["beams"][0]["offset_end"] == pytest.approx([0.2, 0, 0])
    assert moved["beams"][0]["length"] == pytest.approx(4)
    assert moved["springs"][0]["springs"] == {"DX": 5e6, "RY": 1e5}
    shift = Transformation.translation(0, 0, 5)
    with pytest.raises(ValueError, match="would be one node"):
        copy_objects(text, ["N3"], ["B1"], shift)
    apart = text.replace("node N3 x=4", "node N3 x=5")
    copied = compile_commands(copy_objects(apart, ["N3"], ["B1"], shift).text)
    assert copied["springs"][1]["springs"] == copied["springs"][0]["springs"]
    inclined = Transformation.rotation("y", 30, (0, 0, 0))
    with pytest.raises(ValueError, match="would become inclined"):
        move_objects(text, ["N3"], ["B1"], inclined)
    scaled = scale_objects(text, [], ["B1"], (2, 1, 1), (0, 0, 0))
    assert any("Offsets" in warning for warning in scaled.warnings)


@pytest.mark.parametrize(
    ("change", "message"),
    (
        (("k_DZ=5E6", "k_DZ=-1"), "must be positive"),
        (("k_DZ=5E6 k_RY=1E5", "k_axial=1E6"), "at one place"),
        (("k_DZ=5E6 k_RY=1E5", ""), "spring syntax"),
        (("S1 N2 N3", "B1 N2 N3"), "needs a name"),
        (("S1 N2 N3", "S1 N2 N2"), "two different nodes"),
        (("k_start_Ry", "release_start=Ry k_start_Ry"), "a spring and a release"),
        (("offset_end=0,0,0.2", "offset_end=0,0.2"), "three numbers"),
        (("offset_end=0,0,0.2", "offset_end=-4,0,0.2"), "must be different"),
        (
            ("offset_start=0,0,0.4/2 offset_end=0,0,0.2", "offset_end=1,0,0"),
            "lies inside",
        ),
        (("node N2 x=4 z=0", "node N2 x=4 z=0 hinge=true"), "is a hinge"),
        (("k_start_Ry", "tension_only=true k_start_Ry"), "tension or compression"),
        (("\nspring", "\nanalysis order=1 solver=analytic\nspring"), "analytical"),
        (
            ("\nspring", "\nimperfection sway direction=DX value=0.005\nspring"),
            "move sideways|explicit|cross section",
        ),
    ),
)
def test_invalid_connections_are_rejected(
    change: tuple[str, str], message: str
) -> None:
    assert change[0] in SCRIPT
    with pytest.raises(ValueError, match=message):
        compile_commands(SCRIPT.replace(*change))


def test_exports_do_not_lose_connections() -> None:
    model = compile_commands(PROPERTIES + SCRIPT)
    with pytest.raises(ValueError, match="spring 'S1'"):
        iq100_file(model, "SLS")
    with pytest.raises(ValueError, match="offsets"):
        ruckzuck_text(model)
    with pytest.raises(ValueError, match="springs or offsets"):
        beam_stiffness(model, "B1", "local")
