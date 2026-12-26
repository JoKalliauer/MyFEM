# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-26

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-26 11:25 CET: Claude Opus 5.6: Reads and writes the values of simple .xlsx files

"""Read and write the values of ``.xlsx`` files, without formats and formulas.

A sheet is a dictionary from ``(column, row)``, such as ``("AB", 3)``, to a value.
"""

import io
import re
import zipfile
from xml.etree import ElementTree
from xml.sax.saxutils import escape, quoteattr

type Value = str | float
type Sheet = dict[tuple[str, int], Value]

_SCHEMAS = "http://schemas.openxmlformats.org"
_MAIN = f"{_SCHEMAS}/spreadsheetml/2006/main"
_PACKAGE = f"{_SCHEMAS}/package/2006"
_RELATED = f"{_SCHEMAS}/officeDocument/2006/relationships"
_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml"
_LARGEST = 100_000_000  # bytes of one unpacked part


def write_xlsx(sheets: dict[str, Sheet]) -> bytes:
    """Return a file with the given sheets."""
    numbers = range(1, len(sheets) + 1)
    parts = {
        "[Content_Types].xml": (
            f'<Types xmlns="{_PACKAGE}/content-types">'
            '<Default Extension="rels" ContentType='
            '"application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" '
            f'ContentType="{_TYPE}.sheet.main+xml"/>'
            + "".join(
                f'<Override PartName="/xl/worksheets/sheet{number}.xml" '
                f'ContentType="{_TYPE}.worksheet+xml"/>'
                for number in numbers
            )
            + "</Types>"
        ),
        "_rels/.rels": _relationships([("officeDocument", "xl/workbook.xml")]),
        "xl/workbook.xml": (
            f'<workbook xmlns="{_MAIN}" xmlns:r="{_RELATED}"><sheets>'
            + "".join(
                f'<sheet name={quoteattr(name)} sheetId="{number}" r:id="rId{number}"/>'
                for number, name in enumerate(sheets, 1)
            )
            + "</sheets></workbook>"
        ),
        "xl/_rels/workbook.xml.rels": _relationships(
            [("worksheet", f"worksheets/sheet{number}.xml") for number in numbers]
        ),
    }
    for number, sheet in enumerate(sheets.values(), 1):
        parts[f"xl/worksheets/sheet{number}.xml"] = _sheet_text(sheet)
    file = io.BytesIO()
    with zipfile.ZipFile(file, "w") as archive:
        for name, text in parts.items():
            # A fixed date, so that the same model gives the same file
            entry = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            head = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            archive.writestr(entry, (head + text).encode("utf-8"))
    return file.getvalue()


def _relationships(items: list[tuple[str, str]]) -> str:
    return (
        f'<Relationships xmlns="{_PACKAGE}/relationships">'
        + "".join(
            f'<Relationship Id="rId{number}" Type="{_RELATED}/{kind}" '
            f'Target="{target}"/>'
            for number, (kind, target) in enumerate(items, 1)
        )
        + "</Relationships>"
    )


def _column_number(column: str) -> int:
    number = 0
    for letter in column:
        number = number * 26 + ord(letter) - ord("A") + 1
    return number


def _sheet_text(sheet: Sheet) -> str:
    rows: dict[int, list[str]] = {}
    for (column, row), value in sorted(
        sheet.items(), key=lambda item: (item[0][1], _column_number(item[0][0]))
    ):
        place = f'<c r="{column}{row}"'
        if isinstance(value, str):
            text = f'{place} t="inlineStr"><is><t>{escape(value)}</t></is></c>'
        else:
            text = f"{place}><v>{float(value):.15g}</v></c>"
        rows.setdefault(row, []).append(text)
    return (
        f'<worksheet xmlns="{_MAIN}"><sheetData>'
        + "".join(
            f'<row r="{row}">{"".join(cells)}</row>' for row, cells in rows.items()
        )
        + "</sheetData></worksheet>"
    )


def read_xlsx(data: bytes, wanted: tuple[str, ...]) -> dict[str, Sheet]:
    """Return the values of the ``wanted`` sheets that exist.

    Formulas give the values that the file stores for them. A ``ValueError`` explains
    why a file cannot be read.
    """
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            return _read(archive, wanted)
    except (
        zipfile.BadZipFile,
        ElementTree.ParseError,
        KeyError,
        IndexError,
        NotImplementedError,
        RuntimeError,
    ) as error:
        raise ValueError("The file is not a readable Excel file (.xlsx)") from error


def _part(archive: zipfile.ZipFile, name: str) -> ElementTree.Element:
    if archive.getinfo(name).file_size > _LARGEST:
        raise ValueError("The Excel file is too large")
    return ElementTree.fromstring(archive.read(name))


def _read(archive: zipfile.ZipFile, wanted: tuple[str, ...]) -> dict[str, Sheet]:
    texts: list[str] = []
    if "xl/sharedStrings.xml" in archive.namelist():
        texts = [
            "".join(part.text or "" for part in item.iter(f"{{{_MAIN}}}t"))
            for item in _part(archive, "xl/sharedStrings.xml")
        ]
    targets = {
        item.get("Id"): str(item.get("Target"))
        for item in _part(archive, "xl/_rels/workbook.xml.rels")
    }
    result = {}
    for item in _part(archive, "xl/workbook.xml").iter(f"{{{_MAIN}}}sheet"):
        name = item.get("name")
        if name not in wanted:
            continue
        target = targets[item.get(f"{{{_RELATED}}}id")]
        path = target.lstrip("/") if target.startswith("/") else f"xl/{target}"
        sheet: Sheet = {}
        for cell in _part(archive, path).iter(f"{{{_MAIN}}}c"):
            place = re.fullmatch(r"([A-Z]+)(\d+)", cell.get("r", ""))
            value = _cell_value(cell, texts)
            if place and value is not None:
                sheet[place[1], int(place[2])] = value
        result[name] = sheet
    return result


def _cell_value(cell: ElementTree.Element, texts: list[str]) -> Value | None:
    kind = cell.get("t", "n")
    if kind == "inlineStr":
        return "".join(part.text or "" for part in cell.iter(f"{{{_MAIN}}}t"))
    text = cell.findtext(f"{{{_MAIN}}}v")
    if text is None or kind == "e":
        return None
    if kind == "s":
        return texts[int(text)]
    if kind == "str":
        return text
    try:
        return float(text)
    except ValueError:
        return None
