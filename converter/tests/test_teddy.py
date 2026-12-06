# AI created the file
# Author: Copilot
# Copyright, License: GPLv3
# Created: 2026-12-05

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-05 13:50 CET: Copilot: Added isolated converter tests
# 2026-12-05 19:45 CET: Copilot: Tests 3D coordinate and version handling

import json
from pathlib import Path

import pytest
from sofistik_converter import convert_model, write_dat
from sofistik_converter.cli import main


def _model() -> dict[str, object]:
    return {
        "format_version": "0.3.2026",
        "units": "SI",
        "dimension": 3,
        "view_plane": "xz",
        "materials": [],
        "sections": [],
        "nodes": [
            {"id": "N2", "x": 4, "y": 0, "z": 2},
            {"id": "N1", "x": 0, "y": 0, "z": 0},
        ],
        "beams": [
            {"id": "B1", "node_start": "N1", "node_end": "N2"},
        ],
        "supports": [],
        "loads": [],
        "load_combinations": [],
    }


def test_geometry_export_is_deterministic_and_preserves_z_down() -> None:
    text = convert_model(_model())

    assert "$ GEOMETRY ONLY:" in text
    assert "$ This file is not ready for structural analysis." in text
    assert "+PROG SOFIMSHA" in text
    assert "      1                0                0                0" in text
    assert "      2                4                0                2" in text
    assert "STAB NR 1 KA 1 KE 2 QNR 1" in text
    assert convert_model(_model()) == text


@pytest.mark.parametrize(
    ("field", "value", "message"),
    (
        ("dimension", 2, "Only 3D"),
        ("units", "US", "units must be SI"),
        ("format_version", "0.2", "format version 0.3"),
    ),
)
def test_rejects_unsupported_model_envelopes(
    field: str, value: object, message: str
) -> None:
    model = _model()
    model[field] = value

    with pytest.raises(ValueError, match=message):
        convert_model(model)


def test_geometry_export_accepts_off_plane_node_coordinates() -> None:
    model = _model()
    nodes = model["nodes"]
    assert isinstance(nodes, list)
    node = nodes[0]
    assert isinstance(node, dict)
    node["y"] = 0.1

    assert "0.1" in convert_model(model)


def test_rejects_beams_with_unknown_nodes() -> None:
    model = _model()
    beams = model["beams"]
    assert isinstance(beams, list)
    beam = beams[0]
    assert isinstance(beam, dict)
    beam["node_end"] = "missing"

    with pytest.raises(ValueError, match="unknown node"):
        convert_model(model)


def test_rejects_zero_length_beams() -> None:
    model = _model()
    nodes = model["nodes"]
    assert isinstance(nodes, list)
    nodes[0] = {"id": "N2", "x": 0, "y": 0, "z": 0}

    with pytest.raises(ValueError, match="zero length"):
        convert_model(model)


def test_write_dat_and_cli_default_to_dat_suffix(tmp_path: Path) -> None:
    source = tmp_path / "model.json"
    source.write_text(json.dumps(_model()), encoding="utf-8")
    destination = tmp_path / "model.dat"

    write_dat(_model(), destination)
    assert destination.read_text(encoding="utf-8") == convert_model(_model())

    assert main([str(source)]) == 0
    assert source.with_suffix(".dat").read_text(encoding="utf-8") == convert_model(
        _model()
    )
