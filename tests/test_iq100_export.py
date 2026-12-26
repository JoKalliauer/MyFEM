# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-23

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-23 00:55 CET: Claude Opus 5.6: Tests the IQ 100 export
# 2026-12-26 20:27 CET: Claude Opus 5.6: Exports bedding across beams and against rotation
# 2026-12-26 23:56 CET: Claude Opus 5.6: Calculates like IQ 100 only in the plane if IQ 100 is chosen

"""Test the export of plane frames to IQ 100.

``test_iq100_and_myfem_agree`` contains results that IQ 100 calculated for the file of
this export on 2026-12-23.
"""

import json
import math
from itertools import islice
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from myfem import analytic
from myfem.beam_results import CombinationResult, read_beam_results
from myfem.gui.main_window import MainWindow
from myfem.iq100_export import file_names, held_in_plane, iq100_file
from myfem.node_hinges import with_node_hinges
from myfem.pynite_export import generate_and_run
from myfem.script import compile_commands, write_model

_MATERIAL = "material S E=210E9 G=80E9 nu=0.3 rho=78500\n"
_SECTION = "section Q A=5E-3 I_yy=2E-4 I_zz=3E-4 I_T=1E-6\n"
_CANTILEVER = (
    f"{_MATERIAL}{_SECTION}node A x=0 z=0\nnode B x=4 z=-3\n"
    "beam AB A B material=S section=Q\nsupport A DX=true DZ=true RY=true\n"
)
_FRAME = """
section R A=8e-3 I_yy=3e-4 I_zz=3e-4 I_T=1e-6
section Q A=5e-3 I_yy=2e-4 I_zz=2e-4 I_T=1e-6
node A x=0 z=0
node B x=0 z=-4
node C x=4 z=-7
node D x=8 z=-5
node E x=8 z=0
node F x=12 z=-5
beam AB A B material=S section=Q
beam BC B C material=S section=R
beam CD C D material=S section=R release_start=Ry
beam ED E D material=S section=Q
beam DF D F material=S section=Q
support A DX=true DZ=true RY=true
support E DX=true DZ=true RY=false k_RY=5e6
support F DX=false DZ=true RY=false u_DZ=0.01
load self_weight direction=FZ factor=1 case=G
load distributed BC direction=FZ value_start=5000 value_end=9000 position_start=1 position_end=4 case=G
load distributed CD direction=FX value_start=2000 value_end=2000 case=W
load point AB direction=FX value=12000 position=2.5 case=W
load point AB direction=MY value=7000 position=2.5 case=W
load point DF direction=FZ value=20000 position=1.5 case=G
load node C direction=FX value=9000 case=W
load node D direction=MY value=-6000 case=W
load node D direction=FZ value=30000 case=G
combination U G=1.35 W=1.5
"""


def _read(data: bytes) -> dict[str, list]:
    """Read a complete file; every value must be used."""
    lines = iter(data.decode("cp1252").removesuffix("\r\n").split("\r\n"))

    def take(count: int) -> list[float | str]:
        values = list(islice(lines, count))
        assert len(values) == count
        return [value if value.startswith('"') else float(value) for value in values]

    def number() -> int:
        return int(take(1)[0])

    file = {"settings": take(19), "nodes": [], "beams": []}
    for _ in range(number()):
        x, y, name, flag, count = take(5)
        assert flag == 0
        ends = [tuple(take(2)) for _ in range(int(count))]
        file["nodes"].append(
            {
                "place": (x, y),
                "name": name,
                "ends": ends,
                "kinds": take(3),
                "amounts": take(3),
                "loads": take(3),
            }
        )
    for _ in range(number()):
        beam = {"values": take(83)}
        for key in ("points", "across", "along"):
            beam[key] = [int(value) - 1 for value in take(number())]
        beam["rest"] = take(16)
        file["beams"].append(beam)
    for key, size in (("across", 5), ("along", 5), ("other", 5), ("points", 17)):
        records = []
        for _ in range(number()):
            record = take(2)
            # A load with a slope has one value more.
            extra = int(key != "points" and record[1] == 1)
            records.append(tuple(record + take(size - 2 + extra)))
        file[key] = records
    file["display"] = list(lines)
    assert len(file["display"]) == 35
    return file


def _export(script: str) -> dict[str, list]:
    model = compile_commands(script)
    return _read(iq100_file(model, model["load_combinations"][0]))


def test_beam_section_and_support() -> None:
    file = _export(f"{_CANTILEVER}load node B direction=FX value=1000 case=default\n")
    first, second = file["nodes"]
    assert (first["place"], second["place"]) == ((0, 0), (4, 3))
    assert first["name"] == '"A       "'
    assert (first["kinds"], second["kinds"]) == ([1, 1, 1], [0, 0, 0])
    assert (first["ends"], second["ends"]) == ([(1, 1)], [(1, 1)])
    values = file["beams"][0]["values"]
    assert values[1:5] == [0, 0, 1, 1]  # first order, no shear deformation
    assert values[6] == 210e6
    assert values[10:14] == [1, 2, 1, 1]
    assert values[15:18] == pytest.approx([5, 5, math.atan2(3, 4)])
    assert (values[44], values[55]) == (2e-4, 5e-3)


@pytest.mark.parametrize(
    ("direction", "expected"),
    [("FX", (10, 0, 0)), ("FZ", (0, 10, 0)), ("MY", (0, 0, -10))],
)
def test_node_loads(direction: str, expected: tuple[float, ...]) -> None:
    file = _export(
        f"{_CANTILEVER}load node B direction={direction} value=5000 case=G\n"
        "combination U G=2\n"
    )
    assert file["nodes"][1]["loads"] == pytest.approx(expected)


def test_loads_on_a_sloping_beam_are_split() -> None:
    file = _export(
        f"{_CANTILEVER}"
        "load distributed AB direction=FZ value_start=5000 value_end=10000 "
        "position_start=1 position_end=3 case=default\n"
        "load point AB direction=FX value=10000 position=2 case=default\n"
        "load point AB direction=MY value=7000 position=2 case=default\n"
    )
    # The second value is the slope, not the value at the end.
    assert file["across"] == [pytest.approx((0, 1, 4, 2, 1, 3))]
    assert file["along"] == [pytest.approx((0, 1, 3, 1.5, 1, 3))]
    assert file["points"] == [pytest.approx((1, 1, 0, 2, 6, -8, -7, *[0] * 10))]
    beam = file["beams"][0]
    assert (beam["across"], beam["along"], beam["points"]) == ([0], [0], [0])


def test_self_weight_and_opposite_loads() -> None:
    script = f"{_CANTILEVER}load self_weight direction=FZ factor=1 case=default\n"
    file = _export(script)
    weight = 78.5 * 5e-3
    assert file["across"] == [pytest.approx((0, 0, 0.8 * weight, 0, 5))]
    assert file["along"] == [pytest.approx((0, 0, 0.6 * weight, 0, 5))]
    file = _export(f"{script}load self_weight direction=FZ factor=-1 case=default\n")
    assert file["beams"][0]["across"] == []


def test_springs_displacements_and_hinges() -> None:
    file = _export(
        f"{_CANTILEVER}node C x=8 z=-3\nbeam BC B C release_start=Ry\n"
        "support C DX=true DZ=true RY=false u_DX=0.01 u_DZ=0.02 k_RY=3E6\n"
        "load node B direction=FX value=1000 case=default\n"
    )
    _, middle, last = file["nodes"]
    assert middle["ends"] == [(1, 1), (2, 0)]
    assert file["beams"][1]["values"][10:14] == [2, 3, 2, 1]
    assert last["kinds"] == [3, 3, 2]
    assert last["amounts"] == pytest.approx([-0.01, -0.02, 3000])


@pytest.mark.parametrize(
    ("end", "bedding", "expected"),
    [
        ("x=8 z=-3", "bedding_DZ=2E6 bedding_Dz=1E6 bedding_Ry=4E6", (3000, 4000)),
        ("x=4 z=1", "bedding_DX=2E6", (2000, 0)),
        ("x=8 z=0", "bedding_Dz=1E6 bedding_Dy=5E6 bedding_DY=5E6", (1000, 0)),
    ],
)
def test_bedding_in_the_plane(
    end: str, bedding: str, expected: tuple[float, float]
) -> None:
    file = _export(
        f"{_CANTILEVER}node C {end}\nbeam BC B C material=S section=Q {bedding}\n"
        "load node B direction=FX value=1000 case=default\n"
    )
    first, second = (beam["rest"] for beam in file["beams"])
    assert first == [0] * 16
    assert (second[2], second[4]) == pytest.approx(expected)


def test_x_y_plane_uses_its_own_section_values() -> None:
    file = _export(
        f"model 2D xy x=right y=up\n{_MATERIAL}"
        "section Q A=5E-3 I_yy=2E-4 I_zz=3E-4 I_T=1E-6 A_Vy=1E-3 A_Vz=2E-3\n"
        "node A x=0 y=-2\nnode B x=4 y=1\nbeam AB A B material=S section=Q\n"
        "support A DX=true DY=true RZ=true DZ=true RX=true RY=true\n"
        "load node B direction=FY value=-1000 case=default\n"
        "load node B direction=MZ value=1000 case=default\n"
    )
    # The frame is moved up, because the sheet of IQ 100 starts at 0.
    assert [node["place"] for node in file["nodes"]] == [(0, 0), (4, 3)]
    assert file["nodes"][1]["loads"] == [0, 1, -1]
    values = file["beams"][0]["values"]
    assert values[44] == 3e-4
    assert values[2:5] == [1, 0, 0]
    assert values[8] == pytest.approx(80e9 * 1e-3 / 1e3)


def test_second_order_uses_the_axial_forces_of_myfem() -> None:
    model = compile_commands(
        f"analysis order=2\n{_CANTILEVER}"
        "load node B direction=FZ value=1000 case=default\n"
    )
    combination = model["load_combinations"][0]
    with pytest.raises(ValueError, match="axial forces"):
        iq100_file(model, combination)
    diagram = [(0.0, -30.0), (5.0, -10.0), (10.0, -10.0)]
    result = CombinationResult(diagrams={"AB": {"N": diagram}})
    for convention, sign in (("tension", 1), ("compression", -1)):
        model["conventions"] = {"axial": convention}
        beam = _read(iq100_file(model, combination, result))["beams"][0]
        assert beam["values"][1] == 1
        assert beam["rest"][8] == pytest.approx(-15 * sign)


@pytest.mark.parametrize(
    ("command", "message"),
    [
        ("load node B direction=FY value=1 case=default", "load FY on 'B'"),
        ("node C x=5 y=1 z=0\nbeam BC B C", "nodes with different y"),
        ("node C x=5 z=0\nbeam BC B C tension_only=true", "tension_only of beam 'BC'"),
        ("node C x=5 z=0\nbeam BC B C bedding_DZ=1", "bedding_DZ of beam 'BC'"),
        ("node C x=4 z=0\nbeam BC B C bedding_Dx=1", "bedding_Dx of beam 'BC'"),
        ("node C x=5 z=0\nbeam BC B C release_end=Dx", "release Dx of beam 'BC'"),
        ("node C x=5 z=0\nbeam BC B C release_end=Dz", "release Dz of beam 'BC'"),
        (
            "support B DX=false DZ=true RY=false rotate_RY=0.5",
            "inclined support at node 'B'",
        ),
    ],
)
def test_unsupported_input_is_named(command: str, message: str) -> None:
    script = f"{_CANTILEVER}{command}\n"
    if "load" not in command:
        script += "load node B direction=FZ value=1 case=default\n"
    with pytest.raises(ValueError, match=message):
        _export(script)


def test_long_names_become_numbers() -> None:
    model = compile_commands(
        f"{_CANTILEVER}load node B direction=FX value=1000 case=default\n"
    )
    model["beams"][0]["id"] = "Rafter-left"
    file = _read(iq100_file(model, model["load_combinations"][0]))
    assert file["beams"][0]["values"][18] == '"#1      "'


def test_file_names_differ() -> None:
    names = file_names("a", [{"id": "U 1"}, {"id": "u/1"}])
    assert names == ["a_U_1.esw", "a_u_1_2.esw"]


def test_iq100_and_myfem_agree(tmp_path: Path) -> None:
    script = tmp_path / "frame.mfs"
    script.write_text(_MATERIAL.replace("80E9", "80.77E9") + _FRAME, encoding="utf-8")
    write_model(script, tmp_path / "frame.json")
    generate_and_run(
        tmp_path / "frame.json", tmp_path / "frame.py", tmp_path / "frame.out"
    )
    result = read_beam_results(tmp_path / "frame.out")["U"]
    # M, Q, and N at both ends in IQ 100, in kN and m.
    expected = {
        "AB": (-78.8108, 31.5953, -4.88991, 10.0704, 13.5953, -2.77041),
        "BC": (10.0704, 10.3735, 9.214, 0.0, -15.6977, 28.7674),
        "CD": (0.0, -26.7132, -13.25, -113.632, -24.1044, -26.9456),
        "ED": (-16.5812, 13.3211, -108.346, 50.0243, 13.3211, -105.697),
    }
    for beam, values in expected.items():
        diagrams = result.diagrams[beam]
        found = [
            diagrams[name][end][1] for end in (0, -1) for name in ("My", "Vz", "N")
        ]
        assert found == pytest.approx(values, abs=0.006)
    # Displacements to the right and downwards in mm.
    assert result.deflections["BC"][-1][1::2] == pytest.approx((12.1608, 6.12432))

    # IQ 100 calculated exactly this model.
    model = json.loads((tmp_path / "frame.json").read_text(encoding="utf-8"))
    file = _read(iq100_file(model, model["load_combinations"][0]))
    assert file["across"][:2] == [
        pytest.approx((0, 0, 1.35 * 0.8 * 0.628, 0, 5)),
        pytest.approx((0, 1, 1.35 * 0.8 * 5, 1.35 * 0.8 * 4 / 3, 1, 4)),
    ]
    assert file["nodes"][3]["loads"] == pytest.approx((0, 40.5, 9))
    assert file["nodes"][5]["amounts"] == pytest.approx((0, -0.01, 0))


def _column(load: float, view: str) -> dict[str, object]:
    """A column, clamped at its foot and free at its top, that is weak sideways."""
    up, turn, inertia = (
        ("z", "RY", (2e-4, 2e-6)) if view == "xz" else ("y", "RZ", (2e-6, 2e-4))
    )
    sign = -1 if view == "xz" else 1
    axes = "model 2D xz x=right z=down" if view == "xz" else "model IQ100"
    return compile_commands(
        f"{axes}\nanalysis order=2 solver=analytic\n{_MATERIAL}"
        f"section Q A=5E-3 I_yy={inertia[0]} I_zz={inertia[1]} I_T=1E-6\n"
        f"node A x=0 {up}=0\nnode B x=0 {up}={4 * sign}\n"
        "beam AB A B material=S section=Q\n"
        f"support A DX=true D{up.upper()}=true {turn}=true\n"
        f"load node B direction=F{up.upper()} value={-sign * load} case=default\n"
        "load node B direction=FX value=1000 case=default\n"
    )


@pytest.mark.parametrize("view", ["xz", "xy"])
def test_held_in_plane_buckles_only_in_the_plane(view: str) -> None:
    critical = math.pi**2 * 210e9 * 2e-4 / (2 * 4) ** 2
    load = 0.5 * critical
    model = _column(load, view)
    with pytest.raises(analytic.AnalyticError, match="critical load"):
        analytic.solve(model, {"default": 1.0})  # Buckles sideways

    frame = analytic.solve(held_in_plane(model), {"default": 1.0})
    # Exact clamping moment of second-order theory: H * tan(k * L) / k
    k = math.sqrt(load / (210e9 * 2e-4))
    moments = [abs(float(value)) for value in frame.state("AB", 0)[9:12]]
    assert max(moments) == pytest.approx(1000 * math.tan(4 * k) / k, rel=1e-6)

    with pytest.raises(analytic.AnalyticError, match="critical load"):
        analytic.solve(held_in_plane(_column(1.01 * critical, view)), {"default": 1.0})


def test_held_in_plane_keeps_the_model_and_its_springs() -> None:
    model = compile_commands(
        f"{_MATERIAL}{_SECTION}node A x=0 z=0\nnode B x=3 z=-3 hinge=true\nnode C x=6 z=0\n"
        "beam AB A B material=S section=Q\nbeam BC B C material=S section=Q\n"
        "support A DX=true DZ=true RY=false DY=false k_DY=1000\nsupport C DX=true DZ=true RY=false\n"
        "load node B direction=FZ value=1000 case=default\nanalysis order=2\n"
    )
    before = json.dumps(model)
    held = held_in_plane(model)
    assert json.dumps(model) == before
    supports = {support["node"]: support for support in held["supports"]}
    assert supports["A"]["springs"] == {"DY": 1000}
    assert not supports["A"]["DY"] and not supports["A"]["RY"]
    assert supports["B"]["DY"] and supports["B"]["RX"]
    assert not supports["B"]["RY"] and not supports["B"]["DX"]
    assert supports["C"]["DY"] and supports["C"]["RX"] and supports["C"]["RZ"]
    frame = analytic.solve(with_node_hinges(held), {"default": 1.0})
    assert float(frame.state("AB", 0)[6]) == pytest.approx(
        -500 * math.sqrt(2), rel=1e-3
    )


def test_held_in_plane_rejects_what_iq100_cannot_calculate() -> None:
    model = compile_commands(
        f"{_CANTILEVER}load node B direction=FY value=1000 case=default\n"
    )
    with pytest.raises(ValueError, match="out of plane"):
        held_in_plane(model)


@pytest.mark.parametrize("order", [1, 2])
def test_gui_exports_and_asks_before_replacing(
    order: int, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    application = QApplication.instance() or QApplication([])
    assert application is not None
    window = MainWindow()
    window.current_script = tmp_path / "beam.mfs"
    window.script_editor.setPlainText(
        f"analysis order={order}\n{_CANTILEVER}"
        "load node B direction=FZ value=1000 case=G\n"
        "combination U1 G=1\ncombination U2 G=1.35\n"
    )
    messages = []
    monkeypatch.setattr(QMessageBox, "critical", lambda *a: pytest.fail(a[-1]))
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_: str(tmp_path))
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: messages.append(a[-1]))
    assert window.export_iq100()
    path = tmp_path / "beam_U2.esw"
    assert _read(path.read_bytes())["nodes"][1]["loads"] == [0, 1.35, 0]
    assert (tmp_path / "beam_U1.esw").exists()
    assert ("axial forces" in messages[-1]) == (order == 2)

    path.write_bytes(b"mine")
    monkeypatch.setattr(
        QMessageBox, "question", lambda *_: QMessageBox.StandardButton.No
    )
    assert not window.export_iq100()
    assert path.read_bytes() == b"mine"
    window.close()
