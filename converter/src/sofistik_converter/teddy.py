# AI created the file
# Author: Copilot
# Copyright, License: GPLv3
# Created: 2026-12-05

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-05 13:50 CET: Copilot: Added validated MyFEM geometry export to TEDDY
# 2026-12-05 19:45 CET: Copilot: Accepts MyFEM 0.3 3D node coordinates

"""Write the currently supported MyFEM geometry as SOFiSTiK TEDDY text."""

import json
import math
from pathlib import Path

_GEOMETRY_ONLY_NOTICE = (
    "$ GEOMETRY ONLY: materials, sections, supports, loads, and combinations "
    "are not exported.\n"
    "$ QNR 1 on each member is a placeholder, not a MyFEM section mapping.\n"
    "$ This file is not ready for structural analysis. Complete and verify it "
    "in TEDDY first.\n"
)


def _records(model: dict[str, object], key: str) -> list[dict[str, object]]:
    value = model.get(key)
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError(f"MyFEM field {key!r} must be a list of objects")
    return value


def _identifier(record: dict[str, object], key: str, kind: str) -> str:
    value = record.get(key)
    if not isinstance(value, str) or not value:
        raise ValueError(f"{kind} field {key!r} must be a non-empty string")
    return value


def _coordinate(record: dict[str, object], key: str, node_id: str) -> float:
    value = record.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"Node {node_id!r} coordinate {key!r} must be numeric")
    try:
        coordinate = float(value)
    except OverflowError as error:
        raise ValueError(
            f"Node {node_id!r} coordinate {key!r} must be finite"
        ) from error
    if not math.isfinite(coordinate):
        raise ValueError(f"Node {node_id!r} coordinate {key!r} must be finite")
    return coordinate


def _format_number(value: float) -> str:
    if value == 0:
        return "0"
    return format(value, ".15g")


def convert_model(data: object) -> str:
    """Convert 2D SI MyFEM node and beam geometry to TEDDY source text.

    The initial converter deliberately exports geometry only. It adds a clear
    warning to the output because physical properties, restraints, and loading
    must still be defined and checked in TEDDY before analysis.
    """
    if not isinstance(data, dict):
        raise TypeError("MyFEM JSON must contain a top-level object")
    format_version = data.get("format_version")
    if format_version != 0.3 and not (
        isinstance(format_version, str)
        and (format_version == "0.3" or format_version.startswith("0.3."))
    ):
        raise ValueError("Only MyFEM JSON format version 0.3 is supported")
    if data.get("units") != "SI":
        raise ValueError("MyFEM model units must be SI")
    if data.get("dimension") != 3:
        raise ValueError("Only 3D MyFEM models can be exported")
    if data.get("view_plane") not in ("xz", "xy"):
        raise ValueError("MyFEM model view_plane must be 'xz' or 'xy'")

    nodes = _records(data, "nodes")
    beams = _records(data, "beams")
    node_by_id: dict[str, dict[str, object]] = {}
    for node in nodes:
        node_id = _identifier(node, "id", "Node")
        if node_id in node_by_id:
            raise ValueError(f"Duplicate MyFEM node ID {node_id!r}")
        _coordinate(node, "y", node_id)
        _coordinate(node, "x", node_id)
        _coordinate(node, "z", node_id)
        node_by_id[node_id] = node

    beam_by_id: dict[str, tuple[str, str]] = {}
    for beam in beams:
        beam_id = _identifier(beam, "id", "Beam")
        if beam_id in beam_by_id:
            raise ValueError(f"Duplicate MyFEM beam ID {beam_id!r}")
        start_id = _identifier(beam, "node_start", f"Beam {beam_id!r}")
        end_id = _identifier(beam, "node_end", f"Beam {beam_id!r}")
        if start_id not in node_by_id or end_id not in node_by_id:
            raise ValueError(f"Beam {beam_id!r} references an unknown node")
        if start_id == end_id:
            raise ValueError(f"Beam {beam_id!r} must connect two different nodes")
        start = node_by_id[start_id]
        end = node_by_id[end_id]
        if _coordinate(start, "x", start_id) == _coordinate(
            end, "x", end_id
        ) and _coordinate(start, "z", start_id) == _coordinate(end, "z", end_id):
            raise ValueError(f"Beam {beam_id!r} has zero length")
        beam_by_id[beam_id] = (start_id, end_id)

    sorted_node_ids = sorted(node_by_id)
    sorted_beam_ids = sorted(beam_by_id)
    node_numbers = {node_id: index for index, node_id in enumerate(sorted_node_ids, 1)}

    lines = [
        _GEOMETRY_ONLY_NOTICE.rstrip(),
        "+PROG SOFIMSHA",
        "KOPF MyFEM geometry-only export",
        "SYST ART 3D",
        "KNOT NR X Y Z",
    ]
    for node_id in sorted_node_ids:
        node = node_by_id[node_id]
        x = _format_number(_coordinate(node, "x", node_id))
        y = _format_number(_coordinate(node, "y", node_id))
        z = _format_number(_coordinate(node, "z", node_id))
        lines.append(f"{node_numbers[node_id]:7d} {x:>16} {y:>16} {z:>16}")

    lines.extend(["", "GRUP 1"])
    for beam_index, beam_id in enumerate(sorted_beam_ids, 1):
        start_id, end_id = beam_by_id[beam_id]
        lines.append(
            f"STAB NR {beam_index} KA {node_numbers[start_id]} "
            f"KE {node_numbers[end_id]} QNR 1"
        )
    lines.extend(["ENDE", ""])
    return "\n".join(lines)


def write_dat(model: object, destination: Path) -> None:
    """Convert a model dictionary and write UTF-8 TEDDY source text."""
    destination.write_text(convert_model(model), encoding="utf-8")


def convert_json_file(source: Path, destination: Path) -> None:
    """Read a MyFEM JSON file and write its geometry-only TEDDY export."""
    data = json.loads(source.read_text(encoding="utf-8"))
    write_dat(data, destination)
