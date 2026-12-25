# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 03:55 CET: Claude Opus 5.6: Writes nodes and beams for RuckZuck
# 2026-12-25 21:51 CET: Claude Opus 5.6: Adds springs between nodes and at beam ends, and offset beam ends

"""Export nodes and beams as the text file that RuckZuck imports as a structure.

The manual of RuckZuck 6 describes the format in the chapter "Importieren eines Systems
aus einer Textdatei". It holds only coordinates and the two nodes of each beam.
"""

from myfem.connections import has_offset


def ruckzuck_text(model: dict[str, object]) -> str:
    """Return the nodes and beams of a plane model for the import of RuckZuck.

    RuckZuck numbers both in the order of the file. Nodes without beams are left out.
    """
    beams = model["beams"]
    if not beams:
        raise ValueError("The model has no beams")
    used = {beam[key] for beam in beams for key in ("node_start", "node_end")}
    nodes = [node for node in model["nodes"] if node["id"] in used]
    beside = [str(beam["id"]) for beam in beams if has_offset(beam)]
    if beside:
        raise ValueError(
            "RuckZuck cannot import beams with offsets from their nodes: "
            + ", ".join(beside)
        )
    in_xz = model["view_plane"] == "xz"
    normal = "y" if in_xz else "z"
    if len({round(node[normal], 9) for node in nodes}) > 1:
        raise ValueError(
            f"RuckZuck is plane, but the nodes have different {normal} coordinates"
        )
    numbers = {node["id"]: number for number, node in enumerate(nodes, 1)}
    # RuckZuck has x to the right and z down.
    lines = [f"Nodes;{len(nodes)}"]
    lines += [
        f"{_text(node['x'])};{_text(node['z'] if in_xz else -node['y'])}"
        for node in nodes
    ]
    lines.append(f"Members;{len(beams)}")
    lines += [
        f"{numbers[beam['node_start']]};{numbers[beam['node_end']]}" for beam in beams
    ]
    return "".join(f"{line}\r\n" for line in lines)


def _text(value: float) -> str:
    """Return a number with the decimal comma that the manual shows."""
    text = f"{round(value, 9) + 0.0:.9f}".rstrip("0").rstrip(".")
    return text.replace(".", ",")
