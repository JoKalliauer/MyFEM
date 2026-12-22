# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 00:55 CET: Claude Opus 5.6: Checks signs and axes of all internal forces

"""Right-handed signs of N, Vy, Vz, T, My, and Mz."""

import re
from pathlib import Path

import numpy as np
import pytest
from result_log import read_diagram

from myfem.buckling_results import read_influence_lines
from myfem.pynite_export import generate_and_run
from myfem.script import compile_commands, model_to_commands, write_model

PROPERTIES = (
    "material steel E=210E9 G=80E9 nu=0.3 rho=0\n"
    "section S A=0.01 I_yy=2E-4 I_zz=1E-4 I_T=1E-5\n"
)
FIXED = "support N1 DX=true DY=true DZ=true RX=true RY=true RZ=true\n"
MODELS = {"xz": "model 2D xz x=right z=down\n", "xy": "model 2D xy x=right y=up\n"}
NAMES = ("N", "Vy", "Vz", "T", "My", "Mz")


def _run(tmp_path: Path, commands: str) -> Path:
    script = tmp_path / "model.mfs"
    script.write_text(commands, encoding="utf-8")
    write_model(script, tmp_path / "model.json")
    output = tmp_path / "model.out"
    generate_and_run(tmp_path / "model.json", tmp_path / "model.py", output)
    return output


@pytest.mark.parametrize(
    ("plane", "start", "end"),
    (
        ("xz", "x=0 z=0", "x=2 z=0"),
        ("xz", "x=0 z=0", "x=0 z=-2"),
        ("xz", "x=2 z=1", "x=0 z=0"),
        ("xy", "x=0 y=0", "x=0 y=2"),
        ("xy", "x=2 y=0", "x=0 y=1"),
    ),
)
def test_forces_at_the_beam_end_equal_the_load_there(
    tmp_path: Path, plane: str, start: str, end: str
) -> None:
    load = np.array([1000.0, 2000, 3000, 4000, 5000, 6000])
    commands = f"{MODELS[plane]}{PROPERTIES}node N1 {start}\nnode N2 {end}\n"
    commands += f"beam B1 N1 N2\n{FIXED}"
    for direction, value in zip(("FX", "FY", "FZ", "MX", "MY", "MZ"), load):
        commands += f"load node N2 direction={direction} value={value} case=default\n"
    output = _run(tmp_path, commands)
    match = re.search(
        r"Local axes: x=(.+), y=(.+), z=(.+)", output.read_text(encoding="utf-8")
    )
    assert match is not None
    axes = np.array([[float(value) for value in row.split()] for row in match.groups()])
    assert np.linalg.det(axes) == pytest.approx(1)  # right-handed
    expected = [*(axes @ load[:3]), *(axes @ load[3:])]
    assert [read_diagram(output, "B1", name)[-1] for name in NAMES] == pytest.approx(
        expected, abs=5.1
    )


@pytest.mark.parametrize(
    ("plane", "vertical", "moment", "shear", "at_start"),
    (("xz", "z", "My", "Vz", 5000), ("xy", "y", "Mz", "Vy", -5000)),
)
def test_span_moment_is_positive_in_both_planes(
    tmp_path: Path, plane: str, vertical: str, moment: str, shear: str, at_start: float
) -> None:
    rotation = "RY" if plane == "xz" else "RZ"
    down = 1 if plane == "xz" else -1
    held = f"D{vertical.upper()}=true {rotation}=false"
    output = _run(
        tmp_path,
        f"{MODELS[plane]}{PROPERTIES}node N1 x=0 {vertical}=0\n"
        f"node N2 x=4 {vertical}=0\nbeam B1 N1 N2\n"
        f"support N1 DX=true {held}\nsupport N2 DX=false {held}\n"
        f"load point B1 direction=F{vertical.upper()} value={down * 10000} position=2\n"
        f"influence section B1 component={moment} position=2\n",
    )
    assert read_diagram(output, "B1", moment)[5] == pytest.approx(10000 * 4 / 4)
    assert read_diagram(output, "B1", shear)[0] == pytest.approx(at_start)
    [line] = read_influence_lines(output)
    assert line.maximum == pytest.approx(1)


@pytest.mark.parametrize(("axial", "sign"), (("tension", 1), ("compression", -1)))
def test_file_selects_the_sign_of_the_axial_force(
    tmp_path: Path, axial: str, sign: int
) -> None:
    commands = (
        f"{PROPERTIES}node N1 x=0 z=0\nnode N2 x=2 z=0\nbeam B1 N1 N2\n{FIXED}"
        f"load node N2 direction=FX value=7000 case=default\n"
        f"convention axial={axial}\n"
        "influence section B1 component=N position=1 direction=FX path=B1\n"
        "combination SLS default=1\n"
    )
    output = _run(tmp_path, commands)
    assert read_diagram(output, "B1", "N") == pytest.approx([sign * 7000] * 11)
    assert f"N is positive in {axial}" in output.read_text(encoding="utf-8")
    [line] = read_influence_lines(output)
    assert line.values["B1"][-1][1] == pytest.approx(sign)
    model = compile_commands(commands)
    assert model["conventions"] == {"axial": axial}
    assert compile_commands(model_to_commands(model)) == model


def test_unknown_convention_is_rejected() -> None:
    with pytest.raises(ValueError, match="tension or compression"):
        compile_commands("convention axial=up\n")


def test_former_shear_names_are_translated() -> None:
    model = compile_commands(
        f"{PROPERTIES}node N1 x=0 z=0\nnode N2 x=2 z=0\nbeam B1 N1 N2\n{FIXED}"
        "influence section B1 component=Fz position=1\n"
    )
    assert model["influence_lines"][0]["component"] == "Vz"


def test_forces_are_listed_on_both_sides_of_a_point_load(tmp_path: Path) -> None:
    output = _run(
        tmp_path,
        f"{PROPERTIES}node N1 x=0 z=0\nnode N2 x=8 z=0\nbeam B1 N1 N2\n"
        "support N1 DX=true DZ=true RY=false\nsupport N2 DX=false DZ=true RY=false\n"
        "load point B1 direction=FZ value=8000 position=3\n",
    )
    text = output.read_text(encoding="utf-8")

    def row(name: str) -> list[float]:
        match = re.search(rf"  {name}: ([-\d., ]+)", text)
        assert match is not None
        return [float(value) for value in match[1].split(",")]

    at = row("Positions").index(0.375)
    assert row("Positions")[at + 1] == 0.375
    assert row("Vz diagram")[at : at + 2] == [5, -3]
    assert row("My diagram")[at : at + 2] == [15, 15]
