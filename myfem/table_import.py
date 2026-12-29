# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-29

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-29 01:14 CET: Claude Opus 5.6: Reads nodes and beams from tables

"""Turn a text file with a table of nodes and a table of beams into MyFEM commands.

This reads the files that MyFEM writes for RuckZuck, and tables that a spreadsheet saves
as CSV::

    Nodes
    name;x;z
    A;0;0
    B;0;-3,5
    Beams
    name;start;end
    1;A;B

The titles below ``Nodes`` and ``Beams`` are optional. What cannot be read for certain
raises a ``ValueError`` that names the line.
"""

import csv
import math

from myfem.script import _script_line, compile_commands

_NODES = {"nodes", "knoten"}
_BEAMS = {"beams", "members", "stäbe", "staebe"}
_TITLES = {
    "nodes": {"name": "name", "id": "name", "node": "name"} | {a: a for a in "xyz"},
    "beams": {
        "name": "name",
        "id": "name",
        "beam": "name",
        "member": "name",
        "start": "start",
        "node_start": "start",
        "end": "end",
        "node_end": "end",
    },
}
# The columns without titles, by their number
_COLUMNS = {
    "nodes": {2: ("x", "z"), 3: ("name", "x", "z"), 4: ("name", "x", "y", "z")},
    "beams": {2: ("start", "end"), 3: ("name", "start", "end")},
}
_LISTED = 8

Row = tuple[int, dict[str, str]]  # Line number, and the cells by their column


def table_commands(data: bytes, source_name: str) -> tuple[str, list[str]]:
    """Return the script of a new model, and notes on what to check.

    Coordinates are in m. ``z`` points down; a table with the titles ``x`` and ``y``
    has ``y`` upwards.
    """
    tables = _read_tables(_decoded(data))
    if not tables["nodes"]:
        raise ValueError("The file has no nodes")
    decimal = _decimal_mark(tables["nodes"])
    axes = [axis for axis in "xyz" if axis in tables["nodes"][0][1]]
    plane = "xy" if axes == ["x", "y"] else "xz"
    places = _places(tables["nodes"], axes, decimal)
    # Beams name their nodes, or count them if the nodes have no names.
    names = (
        {name: name for name in places}
        if "name" in tables["nodes"][0][1]
        else {name[1:]: name for name in places}
    )
    lines = [
        ["node", name, *(f"{axis}={value:.15g}" for axis, value in place.items())]
        for name, place in places.items()
    ]
    if plane == "xy":
        lines = [[*line, "z=0"] for line in lines]
    known: set[str] = set()
    for number, (line, cells) in enumerate(tables["beams"], 1):
        name = _new_name(cells, f"B{number}", known, line)
        ends = [cells["start"], cells["end"]]
        for end in ends:
            if end not in names:
                raise ValueError(f"Line {line}: beam {name!r} has no node {end!r}")
        if ends[0] == ends[1]:
            raise ValueError(f"Line {line}: beam {name!r} starts and ends at one node")
        lines.append(["beam", name, *(names[end] for end in ends)])

    spatial = plane == "xz" and any(place.get("y") for place in places.values())
    model_line = (
        "model 2D xy x=right y=up"
        if plane == "xy"
        else f"model {'3D' if spatial else '2D'} xz x=right z=down"
    )
    source = " ".join(source_name.split())
    script = "\n".join(
        [f"# Imported from {source}", model_line, *(_script_line(x, "") for x in lines)]
    )
    compile_commands(script)
    return script, _notes(places, len(tables["beams"]), plane)


def _decoded(data: bytes) -> str:
    """Return the text; spreadsheets on Windows often do not write UTF-8."""
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")


def _read_tables(text: str) -> dict[str, list[Row]]:
    """Return the rows of both tables. A file that starts without a title has nodes."""
    separator = next((mark for mark in ";\t," if mark in text), " ")
    tables: dict[str, list[Row]] = {"nodes": [], "beams": []}
    expected: dict[str, int] = {}
    seen: set[str] = set()
    kind, columns = "nodes", None
    for line, source in enumerate(text.splitlines(), 1):
        if not source.strip() or source.lstrip().startswith("#"):
            continue
        cells = next(
            csv.reader([source.strip(" ")], delimiter=separator, skipinitialspace=True)
        )
        cells = [cell.strip() for cell in cells]
        while cells and not cells[-1]:
            cells.pop()  # Spreadsheets fill up short rows.
        if not cells:
            continue
        word = cells[0].lower().rstrip(":")
        if word in _NODES | _BEAMS and len(cells) <= 2:
            kind, columns = "nodes" if word in _NODES else "beams", None
            if kind in seen or tables[kind]:
                raise ValueError(f"Line {line}: there is a second table {cells[0]!r}")
            seen.add(kind)
            if len(cells) == 2:
                if not cells[1].isdecimal():
                    raise ValueError(
                        f"Line {line}: {cells[1]!r} is not a number of rows"
                    )
                expected[kind] = int(cells[1])
            continue
        if columns is None:
            titles = [_TITLES[kind].get(cell.lower()) for cell in cells]
            if None not in titles and not tables[kind]:
                columns = _checked_titles(kind, titles, line)
                continue
            columns = _COLUMNS[kind].get(len(cells))
            if columns is None:
                raise ValueError(
                    f"Line {line}: {len(cells)} columns need titles, such as "
                    f"{'name, x, z' if kind == 'nodes' else 'name, start, end'}"
                )
        if len(cells) != len(columns) or not all(cells):
            raise ValueError(
                f"Line {line}: expected the columns {', '.join(columns)}, "
                f"but found {source.strip()!r}"
            )
        tables[kind].append((line, dict(zip(columns, cells, strict=True))))
    for kind, count in expected.items():
        if len(tables[kind]) != count:
            raise ValueError(
                f"The file announces {count} {kind}, but has {len(tables[kind])}"
            )
    return tables


def _checked_titles(kind: str, titles: list[str], line: int) -> tuple[str, ...]:
    needed = {"x"} if kind == "nodes" else {"start", "end"}
    if (
        len(set(titles)) != len(titles)
        or not needed <= set(titles)
        or (kind == "nodes" and not {"y", "z"} & set(titles))
    ):
        raise ValueError(
            f"Line {line}: the titles of the {kind} must be "
            + (
                "x and z, x and y, or x, y, and z, and optionally name"
                if kind == "nodes"
                else "start and end, and optionally name"
            )
        )
    return tuple(titles)


def _decimal_mark(rows: list[Row]) -> str:
    """Return the decimal mark of the coordinates, which must be the same everywhere."""
    values = [
        cell for _, cells in rows for column, cell in cells.items() if column != "name"
    ]
    marks = {mark for mark in ".," for value in values if mark in value}
    if len(marks) == 2:
        raise ValueError(
            "The coordinates contain points and commas, so it is not clear which one is "
            "the decimal mark"
        )
    return marks.pop() if marks else "."


def _places(
    rows: list[Row], axes: list[str], decimal: str
) -> dict[str, dict[str, float]]:
    result: dict[str, dict[str, float]] = {}
    known: set[str] = set()
    for number, (line, cells) in enumerate(rows, 1):
        name = _new_name(cells, f"N{number}", known, line)
        result[name] = {}
        for axis in axes:
            try:
                value = float(cells[axis].replace(decimal, "."))
            except ValueError:
                value = math.nan
            if not math.isfinite(value) or "_" in cells[axis]:
                raise ValueError(
                    f"Line {line}: {axis} = {cells[axis]!r} is not a number"
                )
            result[name][axis] = value + 0.0
    return result


def _new_name(cells: dict[str, str], default: str, known: set[str], line: int) -> str:
    name = cells.get("name", default)
    if name in known:
        raise ValueError(f"Line {line}: the name {name!r} occurs twice")
    known.add(name)
    return name


def _notes(places: dict[str, dict[str, float]], beams: int, plane: str) -> list[str]:
    height = "y points up" if plane == "xy" else "z points down"
    notes = [
        (
            f"Read {len(places)} nodes and {beams} beams. The coordinates are taken as m, "
            f"and {height}."
        ),
        "Add supports and loads, and if needed hinges, materials, and cross sections.",
    ]
    at_place: dict[tuple[float, ...], list[str]] = {}
    for name, place in places.items():
        key = tuple(round(value, 6) for value in place.values())
        at_place.setdefault(key, []).append(name)
    shared = [" and ".join(names) for names in at_place.values() if len(names) > 1]
    if shared:
        more = ", ..." if len(shared) > _LISTED else ""
        notes.append(
            f"These nodes lie at the same place but are NOT connected: "
            f"{', '.join(shared[:_LISTED])}{more}."
        )
    return notes
