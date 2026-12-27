# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-27

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-27 14:50 CET: Claude Opus 5.6: Tests the export to Abaqus and the import
# 2026-12-27 15:14 CET: Claude Opus 5.6: Tests plane elements, and quadratic ones for shear
# 2026-12-27 15:24 CET: Claude Opus 5.6: Tests included files and steps that write matrices

"""Test the exchange of frames with Abaqus.

The Learning Edition 2025 of Abaqus calculated the reactions below on 2026-12-27, from
files of the export and from the files for the import in this module.
"""

import numpy as np
import pytest
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from myfem.abaqus_export import abaqus_text
from myfem.abaqus_import import abaqus_commands
from myfem.analytic import solve
from myfem.distributed_loads import with_true_lengths
from myfem.gui.main_window import MainWindow
from myfem.node_hinges import with_node_hinges
from myfem.script import compile_commands

_PROPERTIES = (
    "material S E=210E9 G=80E9 nu=0.3 rho=78500\n"
    "section Q A=5E-3 I_yy=2E-4 I_zz=5E-5 I_T=3E-6\n"
)
_COMBINATIONS = "combination C G=1.35\ncombination D G=1 H=0.5\n"
_FRAME = (
    "node A x=0 z=0\nnode B x=0 z=-4\nnode C x=4 z=-7\nnode D x=8 z=-5\nnode E x=8 z=0\n"
    "beam AB A B\nbeam BC B C\nbeam DC D C release_start=Ry\nbeam ED E D\n"
    "support A DX=true DZ=true RY=true\nsupport E DX=true DZ=true RY=false\n"
    "load distributed BC direction=FZ value_start=5000 value_end=9000 "
    "position_start=1 position_end=4 case=G\n"
    "load distributed DC direction=Fz value_start=2000 value_end=4000 case=G\n"
    "load node B direction=FX value=7000 case=G\n"
    "load node C direction=MY value=3000 case=H\n"
    "load point BC direction=FZ value=4000 position=2 case=G\n"
    "load distributed DC direction=FZ value_start=1500 value_end=1500 "
    "reference=projected case=H\n"
)
_BEAM = (
    "node A x=0 z=0\nnode B x=6 z=0\nbeam AB A B\nsupport A DX=true DZ=true RY=true\n"
)
_LOADED = "load node B direction=FZ value=1000 case=G\n"


def _model(commands: str) -> dict:
    return compile_commands(_PROPERTIES + commands + _COMBINATIONS)


def _export(commands: str) -> str:
    return abaqus_text(_model(commands))[0]


def _solved(model: dict) -> list:
    prepared = with_true_lengths(with_node_hinges(model))
    return [solve(prepared, item["cases"]) for item in model["load_combinations"]]


def _turned(values: tuple) -> list[float]:
    """Return x-z values of MyFEM in the x-y plane of plane elements: y = -z."""
    x, y, z, about_x, about_y, about_z = values
    return [x, -z, y, about_x, -about_z, about_y]


def _same_results(first: dict, second: dict, turned: bool = False) -> None:
    """Compare the displacements of all named nodes."""
    for one, two in zip(_solved(first), _solved(second), strict=True):
        moves = [
            np.array([frame.displacement(node["id"]) for node in first["nodes"]])
            for frame in (one, two)
        ]
        if turned:
            moves[0] = np.array([_turned(values) for values in moves[0]])
        size = np.abs(moves[0]).max()
        assert np.abs(moves[0] - moves[1]).max() < 1e-3 * size


# Commands, and the reactions FX, FY, FZ, MX, MY, MZ of Abaqus for combination C
_CASES = {
    "frame": (
        _FRAME,
        {
            "A": [-17550.0, 0.0, -18289.1, 0.0, 68184.3, 0.0],
            "E": [0.0, 0.0, 739.1, 0.0, 0.0, 0.0],
        },
    ),
    "third order": (
        f"{_FRAME}load node C direction=FZ value=300000 case=G\nanalysis order=3\n",
        {
            "A": [-23991.2, 0.0, -252235.8, 0.0, 377314.0, 0.0],
            "E": [6438.4, 0.0, -170308.6, 0.0, 0.0, 0.0],
        },
    ),
    "shear": (
        "section W A=5E-3 I_yy=2E-4 I_zz=5E-5 I_T=3E-6 A_Vz=2E-4\n"
        + _FRAME.replace("beam BC B C", "beam BC B C section=W"),
        {
            "A": [-17550.0, 0.0, -18152.0, 0.0, 67087.7, 0.0],
            "E": [0.0, 0.0, 602.0, 0.0, 0.0, 0.0],
        },
    ),
    "shear with a constant load": (
        (
            "section W A=5E-3 I_yy=2E-4 I_zz=5E-5 I_T=3E-6 A_Vz=2E-3\n"
            "node A x=0 z=0\nnode B x=3 z=0\nnode D x=8 z=0\n"
            "beam 1 A B section=W\nbeam 2 B D section=W\n"
            "support A DX=true DZ=true RY=true\nsupport B DX=false DZ=true RY=false\n"
            "support D DX=true DZ=true RY=true\n"
            "load distributed 1 value_start=9000 value_end=9000 case=G\n"
        ),
        {
            "A": [0.0, 0.0, -20715.4, 0.0, 11167.1, 0.0],
            "B": [0.0, 0.0, -16809.5, 0.0, 0.0, 0.0],
            "D": [0.0, 0.0, 1074.9, 0.0, 1678.6, 0.0],
        },
    ),
    "space": (
        (
            "model 3D xz x=right z=down\nnode A x=0 y=0 z=0\nnode B x=0 y=0 z=-3\n"
            "node C x=4 y=0 z=-3.5\nnode D x=4 y=3 z=-3\nnode E x=4 y=3 z=0\n"
            "beam AB A B\nbeam BC B C\nbeam DC D C release_end=Rx,Rz\nbeam ED E D\n"
            "support A DX=true DZ=true RY=true\nsupport E DX=true DZ=true RY=true\n"
            "load node C direction=FY value=5000 case=G\n"
            "load distributed BC direction=Fy value_start=1000 value_end=3000 case=G\n"
            "load point DC direction=MX value=2000 position=1 case=G\n"
            "load self_weight case=G\n"
        ),
        {
            "A": [-448.0, -4886.2, 1346.0, -14833.7, -14659.8, -121.1],
            "E": [448.0, -12747.9, -8272.8, -29685.6, -1354.6, 62.9],
        },
    ),
    "inclined and bedded": (
        (
            "node A x=0 z=0\nnode B x=5 z=0\nnode E x=9 z=1\nbeam AB A B\n"
            "beam BE B E bedding_Dz=1E6\nsupport A DX=true DZ=true RY=true\n"
            "support B DX=false DZ=true RY=false rotate_RY=0.5\n"
            "support E DX=true DZ=true RY=false u_DZ=0.01\n"
            "load distributed AB value_start=5000 value_end=5000 case=G\n"
            "load node B direction=FX value=4000 case=G\n"
        ),
        {
            "A": [-270605.0, 0.0, -5833.7, 0.0, -6705.0, 0.0],
            "B": [-65237.5, 0.0, -119416.5, 0.0, 0.0, 0.0],
            "E": [327087.4, 0.0, 104920.3, 0.0, 0.0, 0.0],
        },
    ),
}


@pytest.mark.parametrize("name", _CASES)
def test_export_and_import_agree_with_abaqus(name: str) -> None:
    commands, expected = _CASES[name]
    model = _model(commands)
    imported = compile_commands(abaqus_commands(_export(commands), "a.inp")[0])
    assert len(imported["beams"]) == len(model["beams"])
    for item in (model, imported):
        frame = _solved(item)[0]
        # Loads that vary are constant in each element of Abaqus.
        size = 1e-3 * max(np.abs(values).max() for values in expected.values())
        for node, values in expected.items():
            assert np.array(frame.reaction(node)) == pytest.approx(values, abs=size)
    _same_results(model, imported)


@pytest.mark.parametrize("name", [name for name in _CASES if name != "space"])
def test_plane_elements_agree_with_abaqus(name: str) -> None:
    """Abaqus gave the same reactions for plane as for spatial elements."""
    commands, expected = _CASES[name]
    text, notes = abaqus_text(_model(commands), flat=True)
    assert "TYPE=B2" in text
    assert "TYPE=B3" not in text
    assert any("-z of MyFEM" in note for note in notes)
    imported = compile_commands(abaqus_commands(text, "a.inp")[0])
    assert imported["view_plane"] == "xy"
    frame = _solved(imported)[0]
    size = 1e-3 * max(np.abs(values).max() for values in expected.values())
    for node, values in expected.items():
        assert np.array(frame.reaction(node)) == pytest.approx(
            _turned(values), abs=size
        )
    _same_results(_model(commands), imported, turned=True)


def test_plane_elements_in_xy_and_for_spatial_models() -> None:
    plane = (
        "model IQ100\nmaterial S E=210E9 G=80E9 nu=0.3 rho=78500\n"
        "section Q A=5E-3 I_yy=2E-4 I_zz=5E-5 I_T=3E-6 A_Vz=2E-3\n"
        "node A x=0 y=0\nnode B x=0 y=4\nbeam AB A B\n"
        "support A DX=true DY=true RZ=true\nload node B direction=FX value=1000 case=G\n"
        "combination C G=1\n"
    )
    text, notes = abaqus_text(compile_commands(plane), flat=True)
    # A_Vz acts out of the plane, and I_zz is the inertia in the plane.
    assert "TYPE=B23, ELSET=AB" in text
    assert "0.005, 5e-05, 0., 0.0002, 3e-06\n0., 0., -1.\n" in text
    assert "2, 0., 4.\n" in text
    assert not notes
    text = abaqus_text(compile_commands(plane.replace("A_Vz", "A_Vy")), flat=True)[0]
    assert "TYPE=B22, ELSET=AB" in text

    text, notes = abaqus_text(_model(_CASES["space"][0]), flat=True)
    assert "TYPE=B33" in text
    assert any("leaves its plane" in note for note in notes)


def test_imported_names_and_plane_stay() -> None:
    text, notes = abaqus_commands(_export(_FRAME), "frame.inp")
    assert "model 2D xz x=right z=down\n" in text
    assert "beam DC D C material=M1 section=Q1 release_start=Ry\n" in text
    assert "load point BC direction=FZ value=5400 position=2 case=C\n" in text
    assert "value_start=6750 value_end=12150 position_start=1 position_end=4" in text
    assert len(notes) == 1
    assert "SI units" in notes[0]


@pytest.mark.parametrize(
    ("shear", "load", "kind", "count"),
    [("", 1000, "B33", 10), ("", 2000, "B33", 40), (" A_Vz=2E-3", 1000, "B32", 10)],
)
def test_number_of_elements(shear: str, load: int, kind: str, count: int) -> None:
    """Loads that vary need more elements, shear deformation only another type."""
    commands = f"{_PROPERTIES.rstrip()}{shear}\n{_BEAM}{_COMBINATIONS}"
    commands += f"load distributed AB value_start=1000 value_end={load} case=G\n"
    lines = abaqus_text(compile_commands(commands))[0].splitlines()
    start = lines.index(f"*ELEMENT, TYPE={kind}, ELSET=AB") + 1
    end = next(i for i in range(start, len(lines)) if lines[i].startswith("*"))
    assert end - start == count


def test_labels_of_abaqus() -> None:
    """Abaqus needs a letter first and ignores upper and lower case."""
    commands = (
        "node 1 x=0 z=0\nnode n x=3 z=0\nnode N x=3 z=3\nbeam 1 1 n\nbeam 2 n N\n"
        "support 1 DX=true DZ=true RY=true\nload node N direction=FX value=1000 case=G\n"
    )
    text = _export(commands)
    for line in ("NSET=ID-1", "NSET=n", "NSET=N-2", "ELSET=ID-2"):
        assert line in text
    imported = abaqus_commands(text, "a.inp")[0]
    assert "beam 1 1 n " in imported
    assert "beam 2 n N-2 " in imported


def test_trusses_springs_and_offsets_return() -> None:
    truss = (
        "node A x=0 z=0 hinge=true\nnode B x=4 z=0 hinge=true\nnode C x=2 z=-3 hinge=true\n"
        "beam a A B\nbeam b B C\nbeam c C A\nsupport A DX=true DZ=true RY=false\n"
        "support B DX=false DZ=true RY=false\nload node C direction=FX value=1E4 case=G\n"
    )
    text = abaqus_commands(_export(truss), "a.inp")[0]
    assert text.count("hinge=true") == 3
    assert text.count("support ") == 2
    _same_results(_model(truss), compile_commands(text))

    connected = (
        f"{_BEAM}node D x=6 z=0\nnode E x=9 z=0\nbeam DE D E offset_end=0,0,0.2\n"
        "spring S B D k_DX=1E7 k_DZ=2E6 k_RY=1E6\nsupport E DX=true DZ=true RY=true\n"
        f"{_LOADED}analysis order=2\n"
    )
    text, notes = abaqus_commands(_export(connected), "a.inp")
    assert " B D k_DX=10000000 k_DZ=2000000 k_RY=1000000\n" in text
    assert "offset_end=0,0,0.2" in text
    assert "analysis order=2\n" in text
    assert any("second-order" in note for note in notes)


@pytest.mark.parametrize(
    ("commands", "message"),
    [
        (
            "support B DX=true DZ=true RY=true\nload temperature AB uniform=9 case=G\n",
            "Temp",
        ),
        ("load prestress AB value=9 case=G\n", "Prestress"),
        ("load jump AB direction=Dz value=0.1 position=2 case=G\n", "Jumps"),
        ("imperfection sway direction=DX value=0.005\n", "Imperfections"),
        ("node C x=9 z=0\nbeam BC B C tension_only=true\n", "tension_only"),
        ("node C x=9 z=0\nbeam BC B C k_start_Ry=1E6\n", "springs_start"),
        ("node C x=9 z=0\nbeam BC B C release_start=Dz\n", "only rotations"),
        ("node C x=9 z=0\nbeam BC B C bedding_Ry=1E6\n", "bedding_Ry"),
    ],
)
def test_export_refuses_what_would_be_lost(commands: str, message: str) -> None:
    material = _PROPERTIES.replace("rho=78500", "rho=78500 alpha=1.2E-5")
    model = compile_commands(material + _BEAM + _LOADED + commands + _COMBINATIONS)
    with pytest.raises(ValueError, match=message):
        abaqus_text(model)


# Files of others

_ELEMENTS = 16


def _portal(section: str) -> str:
    """Return a bent frame of elements with three nodes, along global z upwards."""
    count = _ELEMENTS
    places = [(0, 0, 3 * i / count) for i in range(count + 1)]
    places += [(4 * i / count, 0, 3 + i / count) for i in range(1, count + 1)]
    lines = ["*Heading", "** made by hand", "*Node"]
    lines += [f"{i}, {x}, {y}, {z}" for i, (x, y, z) in enumerate(places, 1)]
    for name, first in (("Column", 1), ("Rafter", count + 1)):
        lines.append(f"*Element, type=B32, elset={name}")
        lines += [
            f"{node // 2 + 1}, {node}, {node + 1}, {node + 2}"
            for node in range(first, first + count, 2)
        ]
        lines += [f"*Beam Section, elset={name}, material=Steel, section={section}"]
    return "\n".join(lines) + (
        "\n*Nset, nset=Base\n1,\n*Nset, nset=Tip\n33,\n"
        "*Material, name=Steel\n*Elastic\n2.1e11, 0.3\n*Density\n7850.,\n"
        "*Boundary\nBase, ENCASTRE\nTip, 2, 3\n"
        "*Step, name=Step-1\n*Static\n*Dload\n, GRAV, 9.81, 0., 0., -1.\n"
        "Rafter, P2, -2000.\n*Cload\n17, 1, 5000.\n*Output, field\n*End Step\n"
        "*Step, name=Step-2\n*Static\n*Dload\nColumn, PY, 700.\n"
        "*Cload\n17, 1, 9000.\n9, 2, 300.\n*End Step\n"
    )


# Largest reaction, reaction of the other support, and largest moment
@pytest.mark.parametrize(
    ("section", "expected"),
    [
        ("RECT\n0.1, 0.3\n0., 1., 0.", [(14349.17, 16622.8), (13322.11, 24514.5)]),
        ("PIPE\n0.1, 0.004\n0., 1., 0.", [(7000.0, 15262.5), (11000.0, 23153.9)]),
        (
            "BOX\n0.2, 0.3, 0.008, 0.01, 0.008, 0.01\n0., 1., 0.",
            [(7000.0, 15571.2), (11000.0, 23476.8)],
        ),
        (
            "I\n0.15, 0.3, 0.15, 0.15, 0.01, 0.01, 0.007\n0., 1., 0.",
            [(7000.0, 15401.2), (11000.0, 23309.7)],
        ),
    ],
)
def test_import_agrees_with_abaqus(section: str, expected: list) -> None:
    """Loads stay in the next step until it replaces them."""
    text, _ = abaqus_commands(_portal(section), "portal.inp")
    assert "beam Column Base 17 " in text
    assert "load self_weight direction=FZ factor=-1 case=Step-1_Step-2\n" in text
    assert "load point Column direction=FY value=300 position=1.5 case=Step-2" in text
    for frame, (force, moment) in zip(
        _solved(compile_commands(text)), expected, strict=True
    ):
        base = np.abs(frame.reaction("Base"))
        assert base[:3].max() == pytest.approx(force, abs=0.02)
        assert base[3:].max() == pytest.approx(moment, abs=0.1)


_ASSEMBLY = """*Heading
*Part, name=Beam
*Node
1, 0., 0.
2, 2., 0.
3, 4., 0.
*Element, type=B21
1, 1, 2
2, 2, 3
*Elset, elset=All, generate
1, 2, 1
*Beam Section, elset=All, material=Steel, section=RECT
0.1, 0.2
0.,0.,-1.
*End Part
*Assembly, name=Assembly
*Instance, name=One, part=Beam
*End Instance
*Instance, name=Two, part=Beam
4., 1., 0.
4., 1., 0., 4., 1., 1., 90.
*End Instance
*Instance, name=Three, part=Beam
4., 0., 0.
*End Instance
*Nset, nset=Fixed, instance=One
1,
*Nset, nset=Joint, instance=One
3,
*Nset, nset=Low, instance=Two
1,
*Nset, nset=Hinge, instance=Three
1,
*Equation
2
Hinge, 1, 1.
Joint, 1, -1.
*Equation
2
Hinge, 2, 1.
Joint, 2, -1.
*MPC
BEAM, Low, Joint
*End Assembly
*Material, name=Steel
*Elastic
2.1e11, 0.3
*Boundary
Fixed, ENCASTRE
Two.3, 1, 1
Three.3, 2, 2
*Step, name=Live, nlgeom=NO
*Static
*Dload
One.All, PY, -5000.
Two.All, P2, 500.
*Cload
Three.2, 2, -1000.
*End Step
"""


def test_import_of_parts_and_connections() -> None:
    text, _ = abaqus_commands(_ASSEMBLY, "Job-1.inp")
    assert "model 2D xy x=right y=up\n" in text
    assert "section Q1 shape=rectangle b=0.2 h=0.1 " in text
    beams = [line for line in text.splitlines() if line.startswith("beam ")]
    assert len(beams) == 3
    assert beams[0].startswith("beam All Fixed Joint ")
    assert beams[1].endswith("offset_start=0,1,0")
    assert beams[2].endswith("release_start=Rz")
    assert "node Two.3 x=4 y=5\n" in text
    assert "load distributed All_2 direction=Fy value_start=500 value_end=500" in text


def test_loads_add_up_within_a_step_only() -> None:
    data = _ASSEMBLY.replace(
        "*Cload\nThree.2, 2, -1000.\n",
        "*Cload\nThree.2, 2, -1000.\nThree.2, 2, -500.\n*End Step\n"
        "*Step, name=Next\n*Static\n*Cload\nThree.2, 2, -70.\n*End Step\n"
        "*Step, name=New\n*Static\n*Cload, OP=NEW\nThree.2, 1, 1.\n*End Step\n"
        "*Step, name=Alone, perturbation\n*Static\n*Cload\nThree.3, 1, 5.\n",
    )
    text = abaqus_commands(data, "a.inp")[0]
    assert "value=-1500 position=2 case=Live\n" in text
    assert "value=-70 position=2 case=Next\n" in text
    assert "direction=FX value=1 position=2 case=New\n" in text
    assert "combination Alone Alone=1\n" in text
    assert "value_start=-5000 value_end=-5000 case=Live_Next_New\n" in text


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("type=B21", "type=S4R", "Line 7.*type S4R|line 7.*type S4R"),
        ("*Elastic\n2.1e11, 0.3", "*Plastic\n235e6, 0.", "cannot import this keyword"),
        ("section=RECT", "section=ARBITRARY", "section ARBITRARY"),
        ("0.,0.,-1.", "0.,1.,-1.", "turned about its axis"),
        ("PY, -5000.", "P, -5000.", "loads of the type P"),
        ("*Dload\n", "*Dload, amplitude=Ramp\n", "AMPLITUDE"),
        ("Hinge, 2, 1.\nJoint, 2, -1.", "Hinge, 6, 1.\nJoint, 6, -1.", "Only some"),
        ("Two.3, 1, 1", "Four.3, 1, 1", "FOUR.3 is not defined"),
        ("*Heading", "Heading", "no input file of Abaqus"),
        ("*Static", "*Static, riks", "Riks"),
    ],
)
def test_import_refuses_what_myfem_cannot_represent(
    old: str, new: str, message: str
) -> None:
    assert old in _ASSEMBLY
    with pytest.raises(ValueError, match=message):
        abaqus_commands(_ASSEMBLY.replace(old, new), "a.inp")


_ARCH = """*Include, input=arch.inpData
*Step, name=Lambda-1
*Matrix generate, stiffness
*Matrix output, stiffness, format=matrix input
*End Step
*Step, name=Load, nlgeom=YES
*Static
*Cload
Top, 2, -2000.
*End Step
"""
_ARCH_DATA = """*Node
1, -4., 0.
2, 0., 3.
3, 4., 0.
4, -2.2, 2.
5, 2.2, 2.
*Element, type=B32H, elset=Arch
1, 1, 4, 2
2, 2, 5, 3
*Nset, nset=All, generate
1, 5, 1
*Nset, nset=Top
2,
*Beam Section, elset=Arch, material=Steel, section=RECT
0.1, 0.2
0., 0., -1.
*Material, name=Steel
*Elastic
2.1e11, 0.3
*Boundary
1, 1, 6
3, 1, 2
All, 3, 5
"""


def test_import_of_included_file(tmp_path) -> None:
    """A file from an Abaqus user: an arch, with steps that only write matrices."""
    with pytest.raises(ValueError, match=r"Line 1, \*INCLUDE.*arch.inpData cannot"):
        abaqus_commands(_ARCH, "arch.inp", tmp_path)
    (tmp_path / "arch.inpData").write_text(_ARCH_DATA, encoding="utf-8")
    text, notes = abaqus_commands(_ARCH, "arch.inp", tmp_path)
    assert "model 2D xy x=right y=up\n" in text
    assert text.count("\nbeam ") == 4
    assert text.count("\ncombination ") == 1
    assert "analysis order=3\n" in text
    assert not any("NOT IMPORTED" in note for note in notes)
    # With large deformations, the arch must not give way out of its plane.
    assert "support Top DX=false DY=false DZ=true RX=true RY=true RZ=false\n" in text
    linear = _ARCH.replace("nlgeom=YES", "nlgeom=NO")
    assert "support Top" not in abaqus_commands(linear, "arch.inp", tmp_path)[0]

    (tmp_path / "arch.inpData").write_text(
        _ARCH_DATA.replace("*Elastic", "*Plastic"), encoding="utf-8"
    )
    with pytest.raises(ValueError, match=r"Line 18 of arch.inpData, \*PLASTIC"):
        abaqus_commands(_ARCH, "arch.inp", tmp_path)


def test_loads_that_grow_become_one_load_case(tmp_path) -> None:
    (tmp_path / "arch.inpData").write_text(_ARCH_DATA, encoding="utf-8")
    steps = "".join(
        f"*Step, name=S{i}, nlgeom=YES\n*Static\n*Cload\nTop, 2, {-2000 * i}.\n*End Step\n"
        for i in range(1, 5)
    )
    text = abaqus_commands(_ARCH.splitlines()[0] + "\n" + steps, "a.inp", tmp_path)[0]
    assert text.count("\nload ") == 1
    assert "load node Top direction=FY value=-2000 case=S1_S2_S3_S4\n" in text
    assert "combination S1 S1_S2_S3_S4=1\n" in text
    assert "combination S3 S1_S2_S3_S4=3\n" in text


def test_import_warns_about_other_units_and_skipped_steps() -> None:
    data = _ASSEMBLY.replace("2.1e11", "210000.") + (
        "*Step, name=Modes, perturbation\n*Frequency\n5\n*End Step\n"
    )
    notes = abaqus_commands(data, "a.inp")[1]
    assert any("CHECK THE UNITS" in note for note in notes)
    assert "NOT IMPORTED: THE STEP Modes (*FREQUENCY)." in notes


def test_abaqus_in_the_gui(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    application = QApplication.instance() or QApplication([])
    assert application is not None
    messages: list[str] = []
    for kind in ("critical", "warning", "information"):
        monkeypatch.setattr(
            QMessageBox, kind, lambda *args: messages.append(str(args[2]))
        )
    window = MainWindow()
    path = tmp_path / "beam.inp"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (str(path), ""))
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *_: (str(path), ""))
    script = _PROPERTIES + _BEAM + _LOADED + _COMBINATIONS
    for model, kind in (
        ("model RuckZuck\n", "B23"),
        ("model 2D xz x=right z=down\n", "B23"),
        ("model 3D xz x=right z=down\n", "B33"),
    ):
        window.script_editor.setPlainText(model + script)
        assert window.export_abaqus(), messages
        assert f"TYPE={kind}" in path.read_text(encoding="ascii")
    assert "N, m, kg" in messages[-1]
    window.script_editor.document().setModified(False)
    assert window.import_abaqus(), messages
    text = window.script_editor.toPlainText()
    assert "load node B direction=FZ value=1350 case=C" in text
    assert window.current_script is None

    # The view shows the whole model after the import, wherever it lies.
    far = _BEAM.replace("x=0 z=0", "x=500 z=90").replace("x=6 z=0", "x=560 z=90")
    path.write_text(_export(far + _LOADED), encoding="utf-8")
    window.show()
    window.script_editor.document().setModified(False)
    assert window.open_script_path(path), messages
    canvas = window.canvas_2d
    shown = canvas.mapToScene(canvas.viewport().rect()).boundingRect()
    assert len(canvas._node_positions) == 2
    assert all(shown.contains(place) for place in canvas._node_positions.values())
    # Many texts at one node must not push the structure out of the view.
    many = "".join(
        f"load node B direction=FZ value={i} case=L{i}\n" for i in range(1, 200)
    )
    window.script_editor.setPlainText(_PROPERTIES + far + many + _COMBINATIONS)
    canvas.zoom_to_model()
    shown = canvas.mapToScene(canvas.viewport().rect()).boundingRect()
    first, last = canvas._node_positions.values()
    assert shown.contains(first)
    assert shown.contains(last)
    assert abs(last.x() - first.x()) > shown.width() / 2
    window.script_editor.setPlainText(text := script)

    window.script_editor.document().setModified(False)
    path.write_text("other", encoding="utf-8")
    assert not window.open_script_path(path)
    assert window.script_editor.toPlainText() == text
    window.script_editor.document().setModified(False)
    window.close()
