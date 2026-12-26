# AI created the file
# Author: Copilot
# Copyright, License: GPLv3
# Created: 2026-11-24

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-11-24 23:39 CET: Copilot: Defines shared application and model version rules
# 2026-12-05 19:45 CET: Copilot: Starts the incompatible 0.3 3D model format
# 2026-12-21 23:27 CET: Claude Opus 5.6: Dates the optional 0.3 fields as 0.3.2026-12
# 2026-12-21 23:59 CET: Claude Opus 5.6: Dates the buckling field as 0.3.2026-12-21
# 2026-12-22 00:06 CET: Claude Opus 5.6: Dates imperfections, I_w, and height as 0.3.2026-12-22
# 2026-12-22 01:49 CET: Claude Opus 5.6: Dates support rotations and backgrounds as 0.3.2026-12-22_01-49
# 2026-12-22 09:37 CET: Claude Opus 5.6: Dates section shapes as 0.3.2026-12-22_09-37
# 2026-12-22 19:50 CET: Claude Opus 5.6: Uses one version for the application and the model format
# 2026-12-23 00:50 CET: Claude Opus 5.6: Dates the bars of circles as 0.3.2026-12-23_00-50
# 2026-12-23 22:26 CET: Claude Opus 5.6: Dates snow and wind loads as 0.3.2026-12-23_22-26
# 2026-12-25 02:52 CET: Claude Opus 5.6: Dates model RuckZuck as 0.3.2026-12-25_02-52
# 2026-12-25 03:17 CET: Claude Opus 5.6: Dates hinged nodes as 0.3.2026-12-25_03-15
# 2026-12-25 05:16 CET: Claude Opus 5.6: Dates the bedding along local axes as 0.3.2026-12-25_05-16
# 2026-12-25 05:25 CET: Claude Opus 5.6: Dates varying cross sections as 0.3.2026-12-25_05-25
# 2026-12-27 00:19 CET: Claude Opus 5.6: Holds model IQ100 out of its plane with every solver

"""Shared MyFEM application and model-format version handling."""

import re
from datetime import datetime

FORMAT_BASE_VERSION = "0.3"
# Version of the model format and of MyFEM itself; pyproject.toml has the same one.
FORMAT_VERSION = "0.3.2026-12-27_00-19"

_CANONICAL_VERSION_PATTERN = re.compile(
    r"(?P<base>\d+\.\d+)"
    r"(?:\.(?P<year>\d{4})"
    r"(?:-(?P<month>\d{2})"
    r"(?:-(?P<day>\d{2})"
    r"(?:_(?P<hour>\d{2})"
    r"(?:-(?P<minute>\d{2}))?)?)?)?)?"
)
_PACKAGE_VERSION_PATTERN = re.compile(
    r"(?P<base>\d+\.\d+)"
    r"(?:\.(?P<year>\d{4})"
    r"(?:\.(?P<month>\d{1,2})"
    r"(?:\.(?P<day>\d{1,2})"
    r"(?:\.(?P<hour>\d{1,2})"
    r"(?:\.(?P<minute>\d{1,2}))?)?)?)?)?"
)


def _date_components_are_valid(match: re.Match[str]) -> bool:
    year = match.group("year")
    if year is None:
        return True

    month = match.group("month")
    day = match.group("day")
    hour = match.group("hour")
    minute = match.group("minute")
    try:
        datetime(
            int(year),
            int(month or 1),
            int(day or 1),
            int(hour or 0),
            int(minute or 0),
        )
    except ValueError:
        return False
    return True


def is_compatible_format_version(value: object) -> bool:
    """Return whether a model version belongs to the current 0.3 format family."""
    if isinstance(value, bool):
        return False
    if isinstance(value, (int, float)):
        return value == 0.3
    if not isinstance(value, str):
        return False

    match = _CANONICAL_VERSION_PATTERN.fullmatch(value)
    return (
        match is not None
        and match.group("base") == FORMAT_BASE_VERSION
        and _date_components_are_valid(match)
    )


def format_package_version(value: str) -> str:
    """Display a PEP 440 dotted date version using MyFEM's canonical notation.

    Packaging tools drop leading zeros, so "9" and "09" are the same.
    """
    match = _PACKAGE_VERSION_PATTERN.fullmatch(value)
    if (
        match is None
        or match.group("base") != FORMAT_BASE_VERSION
        or not _date_components_are_valid(match)
    ):
        raise ValueError(
            f"MyFEM package version {value!r} must use the {FORMAT_BASE_VERSION} "
            "base and a valid date suffix"
        )

    displayed = match.group("base")
    for name, separator in (
        ("year", "."),
        ("month", "-"),
        ("day", "-"),
        ("hour", "_"),
        ("minute", "-"),
    ):
        component = match.group(name)
        if component is None:
            break
        displayed += separator + component.zfill(2)
    return displayed
