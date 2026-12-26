# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-23

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-23 22:25 CET: Claude Opus 5.6: Checks snow and wind loads against statics
# 2026-12-25 05:05 CET: Claude Opus 5.6: Checks triangular loads on divided beams

"""Snow (per projected length) and wind (local axes) against closed-form solutions."""

import json
import math
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication, QCheckBox, QComboBox, QDialog
from result_log import FORCE_TOLERANCE, MOMENT_TOLERANCE, parse_result_log

from myfem.distributed_loads import with_global_loads
from myfem.gui.main_window import MainWindow
from myfem.iq100_export import iq100_file
from myfem.pynite_export import generate_and_run
from myfem.script import (
    compile_commands,
    is_planar,
    model_to_commands,
    split_beams_at_node,
    write_model,
)
from myfem.transform import Transformation, move_objects

PROPERTIES = (
    "material S E=210E9 G=80E9 nu=0.3 rho=0\n"
    "section Q A=0.01 I_yy=1E-4 I_zz=1E-4 I_T=1E-5\n"
)
# 8 m wide, 6 m high, 10 m long.
WIDTH, HEIGHT, LENGTH = 8.0, 6.0, 10.0
RAFTER = (
    f"{PROPERTIES}node N1 x=0 z=0\nnode N2 x=8 z=-6\nbeam B1 N1 N2\n"
    "support N1 DX=true DZ=true RY=false\nsupport N2 DX=false DZ=true RY=false\n"
)
Q = 1000.0
SNOW = f"load distributed B1 reference=projected value_start={Q} value_end={Q}\n"
WIND = f"load distributed B1 direction=Fz value_start={Q} value_end={Q}\n"


@pytest.fixture(scope="session")
def qapp() -> QApplication:
    return QApplication.instance() or QApplication([])


def _run(tmp_path: Path, commands: str, name: str = "model") -> dict:
    script = tmp_path / f"{name}.mfs"
    script.write_text(commands, encoding="utf-8", newline="\n")
    write_model(script, tmp_path / f"{name}.json")
    output = tmp_path / f"{name}.out"
    generate_and_run(tmp_path / f"{name}.json", tmp_path / f"{name}.py", output)
    return parse_result_log(output)["SLS"]


def _total(commands: str) -> tuple[float, float, float]:
    """Return the global resultant of all distributed loads."""
    total = dict.fromkeys(("FX", "FY", "FZ"), 0.0)
    for load in with_global_loads(compile_commands(commands))["loads"]:
        mean = (load["value_start"] + load["value_end"]) / 2
        total[load["direction"]] += mean * (
            load["position_end"] - load["position_start"]
        )
    return tuple(total.values())


def test_snow_refers_to_the_horizontal_length(tmp_path: Path) -> None:
    result = _run(tmp_path, RAFTER + SNOW)
    for node in ("N1", "N2"):
        assert result["reactions"][node]["FZ"] == pytest.approx(
            -Q * WIDTH / 2, abs=FORCE_TOLERANCE
        )
    moment = Q * WIDTH**2 / 8
    assert result["beams"]["B1"]["My_max"] == pytest.approx(
        moment, abs=MOMENT_TOLERANCE
    )


def test_wind_is_perpendicular_to_a_sloping_beam(tmp_path: Path) -> None:
    result = _run(tmp_path, RAFTER + WIND)
    # Local z points down and to the right: (6, 0, 8) / 10.
    assert result["reactions"]["N1"]["FX"] == pytest.approx(
        -Q * HEIGHT, abs=FORCE_TOLERANCE
    )
    vertical = sum(result["reactions"][node]["FZ"] for node in ("N1", "N2"))
    assert vertical == pytest.approx(-Q * WIDTH, abs=2 * FORCE_TOLERANCE)
    moment = Q * LENGTH**2 / 8
    assert result["beams"]["B1"]["My_max"] == pytest.approx(
        moment, abs=MOMENT_TOLERANCE
    )


@pytest.mark.parametrize(
    ("end", "options", "expected"),
    (
        ("x=8 z=-6", "reference=projected", (0, 0, 8)),
        ("x=8 z=-6", "direction=FX reference=projected", (6, 0, 0)),
        ("x=0 z=-6", "reference=projected", (0, 0, 0)),
        ("x=8 z=0", "reference=projected", (0, 0, 8)),
        ("x=8 z=-6", "", (0, 0, 10)),
        ("x=8 z=-6", "direction=Fz", (6, 0, 8)),
        ("x=-8 z=-6", "direction=Fz", (6, 0, -8)),
        ("x=0 z=-6", "direction=Fz", (6, 0, 0)),
        ("x=8 z=-6", "direction=Fy", (0, 10, 0)),
    ),
)
def test_resultants(end: str, options: str, expected: tuple[float, ...]) -> None:
    commands = (
        f"node N1 x=0 z=0\nnode N2 {end}\nbeam B1 N1 N2\n"
        f"load distributed B1 {options} value_start=1 value_end=1\n"
    )
    assert _total(commands) == pytest.approx(expected, abs=1e-9)


def test_wind_in_the_xy_view_uses_local_y() -> None:
    commands = (
        "model 2D xy x=right y=up\nnode N1 x=0 y=0\nnode N2 x=8 y=6\nbeam B1 N1 N2\n"
        "load distributed B1 direction=Fy value_start=-1 value_end=-1\n"
    )
    assert _total(commands) == pytest.approx((6, -8, 0))
    assert is_planar(compile_commands(commands), "xy")
    assert not is_planar(compile_commands(commands.replace("Fy", "Fz")), "xy")


def test_the_generated_script_and_iq100_agree_with_global_loads(tmp_path: Path) -> None:
    combined = RAFTER + SNOW + WIND
    # Snow 0.8 kN/m vertically; wind (0.6, 0.8) kN/m, both per true length.
    explicit = (
        f"{RAFTER}load distributed B1 direction=FZ value_start=1600 value_end=1600\n"
        "load distributed B1 direction=FX value_start=600 value_end=600\n"
    )
    first, second = _run(tmp_path, combined, "a"), _run(tmp_path, explicit, "b")
    for node, forces in first["reactions"].items():
        assert forces == pytest.approx(second["reactions"][node], abs=FORCE_TOLERANCE)
    files = []
    for text in (combined, explicit):
        model = compile_commands(text)
        files.append(iq100_file(model, {"id": "U", "cases": {"default": 1.0}}))
    values = [
        [float(line) for line in file.decode("cp1252").split() if _is_number(line)]
        for file in files
    ]
    assert values[0] == pytest.approx(values[1], abs=1e-9)


def _is_number(text: str) -> bool:
    try:
        return math.isfinite(float(text))
    except ValueError:
        return False


def test_round_trip_and_default_reference() -> None:
    model = compile_commands(RAFTER + SNOW + WIND)
    assert model["loads"][0]["reference"] == "projected"
    assert compile_commands(model_to_commands(model))["loads"] == model["loads"]
    default = compile_commands(RAFTER + SNOW.replace("projected", "beam"))
    assert "reference" not in default["loads"][0]


@pytest.mark.parametrize(
    "options",
    ("direction=Fx", "direction=Fz reference=projected", "reference=ground"),
)
def test_invalid_options(options: str) -> None:
    with pytest.raises(ValueError, match="Distributed load|reference=projected"):
        compile_commands(
            f"{RAFTER}load distributed B1 {options} value_start=1 value_end=1\n"
        )


def test_an_invalid_json_direction_is_rejected(tmp_path: Path) -> None:
    model = compile_commands(RAFTER + WIND)
    model["loads"][0]["direction"] = "Fx"
    path = tmp_path / "model.json"
    path.write_text(json.dumps(model), encoding="utf-8")
    with pytest.raises(ValueError, match="direction must be"):
        generate_and_run(path, tmp_path / "model.py", tmp_path / "model.out")


def test_splitting_a_beam_keeps_the_load() -> None:
    text = split_beams_at_node(RAFTER + SNOW + WIND, "node M x=4 z=-3", ["B1"])
    assert len(compile_commands(text)["loads"]) == 4
    assert _total(text) == pytest.approx(_total(RAFTER + SNOW + WIND))


@pytest.mark.parametrize("loads", ("turn", "keep"))
@pytest.mark.parametrize("load", (SNOW, WIND))
def test_turned_loads(load: str, loads: str) -> None:
    text = RAFTER + load
    x, _, z = _total(text)
    angle = math.radians(20)
    motion = Transformation.rotation("y", 20, (0, 0, 0))
    result = _total(move_objects(text, ["N1"], ["B1"], motion, loads=loads).text)
    if load == SNOW and loads == "keep":
        # Snow stays vertical and follows the new horizontal length.
        width = WIDTH * math.cos(angle) - HEIGHT * math.sin(angle)
        assert result[2] == pytest.approx(Q * abs(width), rel=1e-6)
        assert result[0] == pytest.approx(0, abs=1e-6)
    else:
        expected = motion.turned((x, 0, z))
        assert result == pytest.approx(expected, abs=1e-6)


def test_mirrored_wind_presses_on_the_same_face() -> None:
    motion = Transformation.reflection("x", 0)
    moved = move_objects(RAFTER + WIND, ["N1"], ["B1"], motion, loads="keep").text
    assert _total(moved) == pytest.approx((-Q * HEIGHT, 0, Q * WIDTH))


@pytest.mark.parametrize("load", (SNOW, WIND))
def test_canvas_draws_and_finds_the_load(
    qapp: QApplication, tmp_path: Path, load: str
) -> None:
    window = MainWindow(tmp_path / "config.toml")
    window.canvas_2d.set_model(compile_commands(RAFTER + load))
    vector = window.canvas_2d._distributed_load_vector(window.canvas_2d._loads[0])
    assert vector == pytest.approx((0, 1) if load == SNOW else (0.6, 0.8))
    labels = [
        item.text()
        for item in window.canvas_2d.scene().items()
        if hasattr(item, "text")
    ]
    assert any("(projected)" in label for label in labels) == (load == SNOW)
    window.close()


@pytest.mark.parametrize("existing", (False, True))
@pytest.mark.parametrize(
    ("direction", "projected", "expected"),
    (
        ("FZ", True, "reference=projected"),
        ("Fz", True, "direction=Fz"),  # A local load ignores the disabled option.
        ("FX", False, "direction=FX"),
    ),
)
def test_dialogs(
    qapp: QApplication,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    existing: bool,
    direction: str,
    projected: bool,
    expected: str,
) -> None:
    window = MainWindow(tmp_path / "config.toml")
    window.script_editor.setPlainText(RAFTER + (SNOW if existing else ""))

    def accept(dialog: QDialog) -> QDialog.DialogCode:
        name = "edit_load_direction" if existing else "load_direction"
        box = dialog.findChild(QComboBox, name)
        assert box.findData("Fy") == -1  # normal to the plane of this 2D model
        box.setCurrentIndex(box.findData(direction))
        dialog.findChild(QCheckBox, "load_projected").setChecked(projected)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", accept)
    if existing:
        window.edit_distributed_load(0)
    else:
        window.add_load()
    command = window.script_editor.toPlainText().strip().splitlines()[-1]
    assert expected in command
    assert ("reference" in command) == (direction == "FZ")
    compile_commands(window.script_editor.toPlainText())
    window.script_editor.document().setModified(False)
    window.close()


@pytest.mark.parametrize("option", ["analysis order=2\n", "bedded"])
def test_triangular_load_on_a_divided_beam(tmp_path: Path, option: str) -> None:
    beam = "beam B1 N1 N2" + (" bedding_DZ=1E-3" if option == "bedded" else "")
    commands = (
        f"{PROPERTIES}node N1 x=0 z=0\nnode N2 x=6 z=0\n{beam}\n"
        "support N1 DX=true DZ=true RY=false\nsupport N2 DX=false DZ=true RY=false\n"
        "load distributed B1 value_start=0 value_end=10000\n"
        f"{'' if option == 'bedded' else option}"
    )
    result = _run(tmp_path, commands)
    for node, share in (("N1", 1 / 6), ("N2", 1 / 3)):
        assert result["reactions"][node]["FZ"] == pytest.approx(
            -10000 * 6 * share, abs=FORCE_TOLERANCE
        )
    assert result["beams"]["B1"]["My_max"] == pytest.approx(
        10000 * 6**2 / (9 * math.sqrt(3)),
        abs=5,  # N·m; the largest moment is searched at 200 places of the beam
    )
