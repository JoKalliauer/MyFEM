# AI created the file
# Author: Copilot
# Copyright, License: GPLv3
# Created: 2026-11-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-11-22 19:28 CET: Copilot: Tested PyNite script generation and result logging
# 2026-11-22 19:40 CET: Copilot: Checked .out result filenames
# 2026-11-23 21:17 CET: Copilot: Tested fallback result suppression and migration
# 2026-11-23 21:33 CET: Copilot: Tested migration to format version 0.1
# 2026-11-23 21:53 CET: Copilot: Tested precision defaults and result normalization
# 2026-11-23 21:53 CET: Copilot: Tested precision output and legacy migration
# 2026-11-23 22:15 CET: Copilot: Tested centered statics output cells
# 2026-11-24 22:02 CET: Copilot: Tested format 0.2 beam export and schema validation
# 2026-11-24 23:39 CET: Copilot: Tests compatible timestamped format versions
# 2026-11-28 22:03 CET: Copilot: Tests nodal and beam point load export
# 2026-12-05 19:45 CET: Copilot: Tests version 0.3 and 3D load directions
# 2026-12-06 12:00 CET: Claude Opus 5.5: Checks moment-load reactions by equilibrium
# 2026-12-07 20:00 CET: Claude: Tests relocatable generated scripts
# 2026-12-26 20:52 CET: Claude Opus 5.6: Expects results with three decimals

import json
import subprocess
import sys
from pathlib import Path

import pytest
from result_log import FORCE_TOLERANCE, MOMENT_TOLERANCE, parse_result_log

from myfem.pynite_export import (
    _normalize_model_data,
    generate_and_run,
    generate_python_script,
)
from myfem.script import write_model

REFERENCE_JSON = (
    Path(__file__).parent
    / "reference"
    / "simply_supported_beam"
    / "simply_supported_beam_heb300.json"
)


@pytest.mark.parametrize(
    "model_version",
    (
        0.3,
        "0.3",
        "0.3.2027",
        "0.3.2027-01",
        "0.3.2027-01-03",
        "0.3.2027-01-03_04",
        "0.3.2027-01-03_04-05",
    ),
)
def test_model_format_accepts_compatible_03_versions(model_version: object) -> None:
    model_data = json.loads(REFERENCE_JSON.read_text(encoding="utf-8"))
    model_data["format_version"] = model_version

    _normalize_model_data(model_data)


@pytest.mark.parametrize("model_version", ("0.2", "0.3.2026-13", 0.1))
def test_model_format_rejects_incompatible_versions(model_version: object) -> None:
    model_data = json.loads(REFERENCE_JSON.read_text(encoding="utf-8"))
    model_data["format_version"] = model_version

    with pytest.raises(ValueError, match="compatible 0.3 version family"):
        _normalize_model_data(model_data)


def test_generated_pynite_script_saves_results_to_log(tmp_path: Path) -> None:
    python_path = tmp_path / "model.py"
    log_path = tmp_path / "model.out"

    generate_and_run(REFERENCE_JSON, python_path, log_path)

    assert python_path.is_file()
    log = log_path.read_text(encoding="utf-8")
    assert "N1: FX=0.000 kN, FZ=-40.000 kN" in log
    assert "My max/min: 80.000 / 0.000 kNm" in log
    assert "dz max: 10.089 mm" in log


def test_generated_script_writes_result_next_to_itself_after_moving(
    tmp_path: Path,
) -> None:
    original = tmp_path / "original"
    moved = tmp_path / "moved"
    original.mkdir()
    moved.mkdir()
    python_path = original / "model.py"

    generate_python_script(REFERENCE_JSON, python_path, original / "model.out")
    source = python_path.read_text(encoding="utf-8")
    assert str(original) not in source
    moved_script = moved / "model.py"
    moved_script.write_text(source, encoding="utf-8")
    subprocess.run([sys.executable, str(moved_script)], check=True)

    assert not (original / "model.out").exists()
    assert "My max/min: 80.000 / 0.000 kNm" in (moved / "model.out").read_text(
        encoding="utf-8"
    )


def test_generated_script_keeps_result_path_in_other_directory(
    tmp_path: Path,
) -> None:
    results = tmp_path / "results"
    results.mkdir()
    python_path = tmp_path / "model.py"
    log_path = results / "model.out"

    generate_python_script(REFERENCE_JSON, python_path, log_path)

    assert repr(str(log_path.resolve())) in python_path.read_text(encoding="utf-8")


def test_generated_pynite_model_calculates_nodal_and_point_moments(
    tmp_path: Path,
) -> None:
    model_data = json.loads(REFERENCE_JSON.read_text(encoding="utf-8"))
    beam_id = model_data["beams"][0]["id"]
    model_data["loads"].extend(
        (
            {
                "type": "node",
                "node": model_data["nodes"][0]["id"],
                "direction": "MY",
                "value": 500.0,
                "case": "G",
            },
            {
                "type": "beam_point",
                "beam": beam_id,
                "direction": "MY",
                "value": 1000.0,
                "position": 4.0,
                "case": "G",
            },
            {
                "type": "node",
                "node": model_data["nodes"][0]["id"],
                "direction": "FY",
                "value": 500.0,
                "case": "G",
            },
            {
                "type": "beam_point",
                "beam": beam_id,
                "direction": "MZ",
                "value": 250.0,
                "position": 4.0,
                "case": "G",
            },
        )
    )
    model_path = tmp_path / "model.json"
    model_path.write_text(json.dumps(model_data), encoding="utf-8")
    python_path = tmp_path / "model.py"
    output_path = tmp_path / "model.out"

    generate_and_run(model_path, python_path, output_path)

    generated_script = python_path.read_text(encoding="utf-8")
    assert "model.add_node_load(" in generated_script
    assert "model.add_member_pt_load(" in generated_script

    # Expected reactions: the uniform load gives -q*L/2 per support. The MY
    # moments (500 + 1000 N·m, right-hand rule about global y) are carried by a
    # force couple: a +z reaction at x = L contributes -L*R to MY, so
    # R_N2 = +1500/L and R_N1 = -1500/L. RY is free, so MY reactions vanish.
    # In the y direction both ends are clamped (DY and RZ restrained), so the
    # midspan MZ = 250 N·m acts on a fixed-fixed beam: end reactions
    # +/- 3*M/(2*L) in y and end moments +M/4 about z each,
    # which satisfies M + 2*(M/4) + L*(-3*M/(2*L)) = 0.
    length = model_data["beams"][0]["length"]
    q = model_data["loads"][0]["value_start"]
    total_my = 500.0 + 1000.0
    mz = 250.0
    reactions = parse_result_log(output_path)["SLS"]["reactions"]
    assert reactions["N1"]["FZ"] == pytest.approx(
        -q * length / 2 - total_my / length, abs=FORCE_TOLERANCE
    )
    assert reactions["N2"]["FZ"] == pytest.approx(
        -q * length / 2 + total_my / length, abs=FORCE_TOLERANCE
    )
    assert reactions["N1"]["MY"] == pytest.approx(0.0, abs=MOMENT_TOLERANCE)
    assert reactions["N2"]["MY"] == pytest.approx(0.0, abs=MOMENT_TOLERANCE)
    assert reactions["N1"]["FY"] == pytest.approx(
        -500.0 + 3 * mz / (2 * length), abs=FORCE_TOLERANCE
    )
    assert reactions["N2"]["FY"] == pytest.approx(
        -3 * mz / (2 * length), abs=FORCE_TOLERANCE
    )
    for node in ("N1", "N2"):
        assert reactions[node]["MZ"] == pytest.approx(mz / 4, abs=MOMENT_TOLERANCE)


def test_fallback_properties_omit_deformation_results(tmp_path: Path) -> None:
    script_path = tmp_path / "default_model.mfs"
    script_path.write_text(
        "node N1 x=0 y=0 z=0\n"
        "node N2 x=8 y=0 z=0\n"
        "beam B1 N1 N2 material=default section=default\n"
        "support N1 DX=true DY=true DZ=true RX=true RY=false RZ=true\n"
        "support N2 DX=false DY=true DZ=true RX=true RY=false RZ=true\n"
        "load distributed B1 direction=FZ value_start=10000 value_end=10000 "
        "position_start=0 position_end=8 case=default\n",
        encoding="utf-8",
    )
    model_path = script_path.with_suffix(".json")
    write_model(script_path, model_path)

    python_path = script_path.with_suffix(".py")
    output_path = script_path.with_suffix(".out")
    generate_and_run(model_path, python_path, output_path)
    output = output_path.read_text(encoding="utf-8")

    generated_source = python_path.read_text(encoding="utf-8")
    assert "generated_default" not in generated_source
    assert (
        "# MyFEM generated the default SLS combination (default=1)." in generated_source
    )
    assert "Deflections and rotations omitted" in output
    assert "dz max:" not in output


@pytest.mark.parametrize(
    ("precision_command", "expected_precision"),
    (
        (
            "",
            {"absolute": 0.0, "relative": 1e-12, "defaulted": True},
        ),
        (
            "precision absolute=1e-11 relative=0\n",
            {"absolute": 1e-11, "relative": 0.0, "defaulted": False},
        ),
    ),
)
def test_precision_suppresses_small_statics_residual(
    tmp_path: Path,
    precision_command: str,
    expected_precision: dict[str, object],
) -> None:
    script_path = tmp_path / "small_residual.mfs"
    script_path.write_text(
        precision_command + "node N1 x=-4 y=0 z=3\n"
        "node rechts x=4 y=0 z=3\n"
        "beam B1 N1 rechts material=default section=default\n"
        "support N1 DX=true DY=true DZ=true RX=true RY=false RZ=true\n"
        "support rechts DX=false DY=true DZ=true RX=true RY=false RZ=true\n"
        "load distributed B1 direction=FZ value_start=1000 value_end=1000 "
        "position_start=0 position_end=8 case=default\n",
        encoding="utf-8",
    )
    model_path = script_path.with_suffix(".json")
    write_model(script_path, model_path)

    model_data = json.loads(model_path.read_text(encoding="utf-8"))
    assert model_data["precision"] == expected_precision

    generate_and_run(
        model_path, script_path.with_suffix(".py"), script_path.with_suffix(".out")
    )
    output = script_path.with_suffix(".out").read_text(encoding="utf-8")
    lines = output.splitlines()
    headers = [
        cell.strip()
        for cell in next(line for line in lines if "Sum FX" in line).split("|")[1:-1]
    ]
    row = next(
        line.split("|")[1:-1]
        for line in lines
        if line.startswith("|") and line.split("|")[1].strip() == "SLS"
    )
    statics_row = [cell.strip() for cell in row]

    assert statics_row[headers.index("Sum RMY")] == "0"
    rmy_cell = row[headers.index("Sum RMY")]
    assert rmy_cell == f"{'0':^{len(rmy_cell)}}"
    assert statics_row[headers.index("Sum FZ")] == "8e+03"
    assert "-3.64e-12" not in output


def test_single_named_property_definition_keeps_deformation_results(
    tmp_path: Path,
) -> None:
    script_path = tmp_path / "named_default.mfs"
    script_path.write_text(
        "material steel E=210000000000 G=80770000000 nu=0.3 rho=78500\n"
        "section HEB A=0.01491 I_yy=0.0002517 I_zz=0.00008563 I_T=0.00000185\n"
        "node N1 x=0 y=0 z=0\n"
        "node N2 x=8 y=0 z=0\n"
        "beam B1 N1 N2 material=default section=default\n"
        "support N1 DX=true DY=true DZ=true RX=true RY=false RZ=true\n"
        "support N2 DX=false DY=true DZ=true RX=true RY=false RZ=true\n"
        "load distributed B1 direction=FZ value_start=10000 value_end=10000 "
        "position_start=0 position_end=8 case=default\n",
        encoding="utf-8",
    )
    model_path = script_path.with_suffix(".json")
    write_model(script_path, model_path)

    generate_and_run(
        model_path, script_path.with_suffix(".py"), script_path.with_suffix(".out")
    )
    output = script_path.with_suffix(".out").read_text(encoding="utf-8")

    assert "dz max:" in output
    assert "Deflections and rotations omitted" not in output


@pytest.mark.parametrize("legacy_key", ("members", "member"))
def test_format_0_2_rejects_legacy_beam_keys(tmp_path: Path, legacy_key: str) -> None:
    data = json.loads(REFERENCE_JSON.read_text(encoding="utf-8"))
    if legacy_key == "members":
        data["members"] = data.pop("beams")
        message = "uses 'beams', not 'members'"
    else:
        data["loads"][0]["member"] = data["loads"][0].pop("beam")
        message = "loads must reference beams"
    model_path = tmp_path / "invalid_format_0_2.json"
    model_path.write_text(json.dumps(data), encoding="utf-8")

    with pytest.raises(ValueError, match=message):
        generate_python_script(
            model_path, tmp_path / "invalid.py", tmp_path / "invalid.out"
        )


def test_no_combination_with_non_default_case_is_rejected(tmp_path: Path) -> None:
    data = json.loads(REFERENCE_JSON.read_text(encoding="utf-8"))
    data["load_combinations"] = []
    data["loads"][0]["case"] = "G"
    model_path = tmp_path / "no_default_case.json"
    model_path.write_text(json.dumps(data), encoding="utf-8")

    with pytest.raises(ValueError, match="only be generated for load case 'default'"):
        generate_python_script(
            model_path, tmp_path / "model.py", tmp_path / "model.out"
        )
