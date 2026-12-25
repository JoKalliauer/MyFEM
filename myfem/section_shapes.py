# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 09:36 CET: Claude Opus 5.6: Calculates section properties from shapes
# 2026-12-23 00:35 CET: Claude Opus 5.6: Adds evenly spaced bars in circles
# 2026-12-25 05:25 CET: Claude Opus 5.6: Handles beams with a varying cross section

"""Cross-section properties of rectangles, circles, joined rectangles, and polygons.

Shapes use the local beam axes y and z in metres. A shape is a dictionary as stored
in the JSON field ``shape`` of a section.
"""

import json
import math
from functools import lru_cache
from itertools import combinations, pairwise

from myfem.formula import evaluate_formula

Point = tuple[float, float]

SHAPE_PROPERTIES = ("A", "I_yy", "I_zz", "I_T", "W_pl_y", "W_pl_z", "A_web", "I_yz")
SHAPE_FIELDS = {
    "rectangle": ("b", "h"),
    "circle": ("d",),
    "rectangles": ("rectangles",),
    "polygon": ("points",),
}
# Reinforcing bars, evenly spaced on a circle. Only the exports to design programs use
# them; the properties are those of the concrete alone.
BAR_FIELDS = ("bars", "bar_d", "bar_distance")
_RECTANGLE_KEYS = ("b", "h", "y", "z")
_MAX_CORNERS = 200
_ELEMENTS = 800
_TOLERANCE = 1e-9


def validate_shape(shape: object) -> None:
    """Raise ValueError if a shape is incomplete or impossible."""
    if not isinstance(shape, dict) or shape.get("type") not in SHAPE_FIELDS:
        raise ValueError(f"The shape must be one of {', '.join(SHAPE_FIELDS)}")
    kind = shape["type"]
    given = set(shape)
    if kind == "circle" and given & set(BAR_FIELDS):
        if missing := [key for key in BAR_FIELDS if key not in shape]:
            raise ValueError(f"Bars also need {' and '.join(missing)}")
        given -= set(BAR_FIELDS)
    if given != {"type", *SHAPE_FIELDS[kind]}:
        raise ValueError(f"The shape {kind} needs {', '.join(SHAPE_FIELDS[kind])}")
    if kind in ("rectangle", "circle"):
        for key in SHAPE_FIELDS[kind]:
            _check_size(shape[key], key)
        if "bars" in shape:
            _check_bars(shape)
    elif kind == "rectangles":
        _check_rectangles(shape["rectangles"])
    else:
        _check_polygon(shape["points"])


def shape_properties(shape: dict[str, object]) -> dict[str, float]:
    """Return the properties about the centroid in m², m³, and m⁴.

    ``A_web`` is only included for a solid rectangle and ``I_yz`` only if y and z
    are not the principal axes.
    """
    try:
        text = json.dumps(shape, sort_keys=True)
    except TypeError as error:
        raise ValueError(f"The shape is invalid: {error}") from error
    return dict(_properties(text))


def section_warnings(data: dict[str, object]) -> list[str]:
    """Return what the solver neglects for the cross sections that the beams use."""
    used = {
        name
        for beam in data.get("beams", [])
        for name in (
            beam.get("section"),
            beam.get("section_end"),
            *beam.get("sections_between", []),
        )
    }
    names = [
        str(section["id"])
        for section in data.get("sections", [])
        if section.get("I_yz") and section["id"] in used
    ]
    if not names:
        return []
    return [
        (
            f"The local y and z axes are not the principal axes of section "
            f"{', '.join(names)}. MyFEM ignores the product of inertia I_yz: a real beam "
            "also deflects sideways, is softer, and buckles at a lower load. The results "
            "only hold if the beam is held sideways along its length."
        )
    ]


def shape_options(shape: dict[str, object]) -> dict[str, str]:
    """Return the script options of a shape, such as ``b=0.3`` and ``h=0.5``."""
    kind = shape["type"]
    options = {"shape": kind}
    if kind == "rectangles":
        rows = [[item[key] for key in _RECTANGLE_KEYS] for item in shape[kind]]
    elif kind == "polygon":
        rows = shape["points"]
    else:
        keys = [key for key in (*SHAPE_FIELDS[kind], *BAR_FIELDS) if key in shape]
        return options | {key: f"{shape[key]}" for key in keys}
    return options | {
        SHAPE_FIELDS[kind][0]: ";".join(
            ",".join(f"{value}" for value in row) for row in rows
        )
    }


def shape_from_options(kind: object, options: dict[str, object]) -> dict[str, object]:
    """Return the shape described by script options.

    Lists separate rectangles or points by ``;`` and their values by ``,``.
    """
    if kind not in SHAPE_FIELDS:
        raise ValueError(f"shape must be one of {', '.join(SHAPE_FIELDS)}")
    if missing := [key for key in SHAPE_FIELDS[kind] if key not in options]:
        raise ValueError(f"shape={kind} needs {' and '.join(missing)}")
    if kind in ("rectangle", "circle"):
        keys = SHAPE_FIELDS[kind]
        if kind == "circle":
            keys += tuple(key for key in BAR_FIELDS if key in options)
        shape = {
            "type": kind,
            **{key: _value(str(options[key]), key) for key in keys},
        }
        if shape.get("bars", 0.5) % 1 == 0:
            shape["bars"] = int(shape["bars"])
        return shape
    key = SHAPE_FIELDS[kind][0]
    names = _RECTANGLE_KEYS if kind == "rectangles" else ("y", "z")
    rows = []
    for number, text in enumerate(str(options[key]).strip("; ").split(";"), 1):
        parts = text.split(",")
        if len(parts) != len(names):
            raise ValueError(
                f"Entry {number} of {key} needs {','.join(names)}, separated by "
                f"commas; got {text.strip()!r}"
            )
        rows.append([_value(part, f"entry {number} of {key}") for part in parts])
    if kind == "rectangles":
        return {"type": kind, key: [dict(zip(names, row)) for row in rows]}
    return {"type": kind, key: rows}


def _value(text: str, name: str) -> float:
    try:
        return evaluate_formula(text)
    except ValueError as error:
        raise ValueError(f"{name} must be a number: {error}") from error


def shape_outlines(shape: dict[str, object]) -> list[list[Point]]:
    """Return the closed outlines of the parts of a valid shape, for drawings."""
    if shape["type"] == "circle":
        radius = shape["d"] / 2
        angles = [math.tau * index / 72 for index in range(72)]
        return [[(radius * math.cos(a), radius * math.sin(a)) for a in angles]]
    return _parts(shape)


def bar_points(shape: dict[str, object]) -> list[Point]:
    """Return y and z of the bars of a valid circle; the first is at the +z side."""
    if "bars" not in shape:
        return []
    radius = shape["d"] / 2 - shape["bar_distance"]
    angles = [math.tau * index / shape["bars"] for index in range(shape["bars"])]
    return [(radius * math.sin(angle), radius * math.cos(angle)) for angle in angles]


def bars_text(shape: dict[str, object]) -> str:
    """Return the bars such as ``12 d20 = 37.70 cm2``, or an empty text."""
    if "bars" not in shape:
        return ""
    area = shape["bars"] * math.pi * shape["bar_d"] ** 2 / 4 * 1e4
    return f"{shape['bars']} d{shape['bar_d'] * 1000:g} = {area:.2f} cm2"


def shape_centroid(shape: dict[str, object]) -> Point:
    """Return y and z of the centroid in the coordinates of a valid shape."""
    if shape["type"] == "circle":
        return 0.0, 0.0
    sums = [math.fsum(values) for values in zip(*map(_moments, _parts(shape)))]
    return sums[1] / sums[0], sums[2] / sums[0]


@lru_cache(maxsize=256)
def _properties(text: str) -> tuple[tuple[str, float], ...]:
    shape = json.loads(text)
    validate_shape(shape)  # Here, because the result is cached.
    if shape["type"] == "circle":
        d = shape["d"]
        inertia = math.pi * d**4 / 64
        return (
            ("A", math.pi * d**2 / 4),
            ("I_yy", inertia),
            ("I_zz", inertia),
            ("I_T", 2 * inertia),
            ("W_pl_y", d**3 / 6),
            ("W_pl_z", d**3 / 6),
        )
    if shape["type"] == "rectangle":
        b, h = shape["b"], shape["h"]
        return (
            ("A", b * h),
            ("I_yy", b * h**3 / 12),
            ("I_zz", h * b**3 / 12),
            ("I_T", _rectangle_torsion(b, h)),
            ("W_pl_y", b * h**2 / 4),
            ("W_pl_z", h * b**2 / 4),
            ("A_web", b * h),
        )

    # Move the origin to the centroid first, which avoids cancellation.
    parts = _parts(shape)
    y, z = parts[0][0]
    parts = [_shifted(part, y, z) for part in parts]
    area = math.fsum(_moments(part)[0] for part in parts)
    y = math.fsum(_moments(part)[1] for part in parts) / area
    z = math.fsum(_moments(part)[2] for part in parts) / area
    parts = [_shifted(part, y, z) for part in parts]
    sums = [math.fsum(values) for values in zip(*map(_moments, parts))]
    i_zz, i_yy, i_yz = sums[3:]
    if shape["type"] == "polygon":
        outlines = parts
    else:
        outlines = _union_outlines(parts)
    result = [
        ("A", area),
        ("I_yy", i_yy),
        ("I_zz", i_zz),
        ("I_T", _torsion_constant(outlines)),
        ("W_pl_y", _plastic_modulus([[(b, a) for a, b in part] for part in parts])),
        ("W_pl_z", _plastic_modulus(parts)),
    ]
    if abs(i_yz) > 1e-6 * max(i_yy, i_zz):
        result.append(("I_yz", i_yz))
    return tuple(result)


def _is_number(value: object) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def _check_size(value: object, name: str) -> None:
    if not _is_number(value) or value <= 0:
        raise ValueError(f"{name} must be a positive number")


def _check_bars(shape: dict[str, object]) -> None:
    count, diameter, distance = (shape[key] for key in BAR_FIELDS)
    if not isinstance(count, int) or isinstance(count, bool) or not 3 <= count <= 200:
        raise ValueError("bars must be a whole number from 3 to 200")
    _check_size(diameter, "bar_d")
    _check_size(distance, "bar_distance")
    radius = shape["d"] / 2 - distance
    if distance < diameter / 2 or radius <= 0:
        raise ValueError(
            "bar_distance reaches from the concrete edge to the centre of the bars: at "
            "least half of bar_d and less than half of d"
        )
    if 2 * radius * math.sin(math.pi / count) < diameter * (1 - _TOLERANCE):
        raise ValueError("The bars overlap; use fewer or thinner ones")


def _check_rectangles(rectangles: object) -> None:
    if not isinstance(rectangles, list) or not rectangles:
        raise ValueError("rectangles must list at least one rectangle")
    if 4 * len(rectangles) > _MAX_CORNERS:
        raise ValueError(f"At most {_MAX_CORNERS // 4} rectangles are possible")
    for number, item in enumerate(rectangles, 1):
        if not isinstance(item, dict) or set(item) != set(_RECTANGLE_KEYS):
            raise ValueError(f"Rectangle {number} needs b, h, y, and z")
        _check_size(item["b"], f"b of rectangle {number}")
        _check_size(item["h"], f"h of rectangle {number}")
        if not _is_number(item["y"]) or not _is_number(item["z"]):
            raise ValueError(f"y and z of rectangle {number} must be numbers")

    tolerance = _TOLERANCE * max(max(item["b"], item["h"]) for item in rectangles)
    joined = {index: {index} for index in range(len(rectangles))}
    for (i, first), (j, second) in combinations(enumerate(rectangles), 2):
        # Positive: overlap; zero: the edges touch.
        over_y, over_z = (
            (first[size] + second[size]) / 2 - abs(first[axis] - second[axis])
            for size, axis in (("b", "y"), ("h", "z"))
        )
        if min(over_y, over_z) > tolerance:
            raise ValueError(
                f"Rectangles {i + 1} and {j + 1} overlap; the common area would "
                "count twice"
            )
        if min(over_y, over_z) >= -tolerance and max(over_y, over_z) > tolerance:
            group = joined[i] | joined[j]
            for index in group:
                joined[index] = group
    if len(joined[0]) < len(rectangles):
        number = min(set(joined) - joined[0]) + 1
        raise ValueError(
            f"Rectangle {number} is not connected to rectangle 1; the parts of a "
            "cross section must share an edge"
        )


def _check_polygon(points: object) -> None:
    if not isinstance(points, list) or not 3 <= len(points) <= _MAX_CORNERS:
        raise ValueError(f"A polygon needs 3 to {_MAX_CORNERS} points")
    for number, point in enumerate(points, 1):
        if (
            not isinstance(point, (list, tuple))
            or len(point) != 2
            or not all(map(_is_number, point))
        ):
            raise ValueError(f"Point {number} needs two numbers, y and z")
    size = max(math.dist(points[0], point) for point in points)
    tolerance = _TOLERANCE * size
    count = len(points)
    edges = [(points[index], points[(index + 1) % count]) for index in range(count)]
    for index, (start, end) in enumerate(edges):
        if math.dist(start, end) <= tolerance:
            raise ValueError(
                f"Points {index + 1} and {(index + 1) % count + 1} are equal; the "
                "polygon closes itself"
            )
    for (i, first), (j, second) in combinations(enumerate(edges), 2):
        if j == i + 1:
            touching = _distance(second[1], first) <= tolerance or (
                _distance(first[0], second) <= tolerance
            )
        elif (j + 1) % count == i:
            touching = _distance(first[1], second) <= tolerance or (
                _distance(second[0], first) <= tolerance
            )
        else:
            touching = _edges_meet(first, second, tolerance)
        if touching:
            raise ValueError(
                f"The polygon edges after points {i + 1} and {j + 1} cross or touch"
            )


def _distance(point: Point, edge: tuple[Point, Point]) -> float:
    """Return the distance of a point from an edge."""
    (y1, z1), (y2, z2) = edge
    dy, dz = y2 - y1, z2 - z1
    share = ((point[0] - y1) * dy + (point[1] - z1) * dz) / (dy**2 + dz**2)
    share = min(1.0, max(0.0, share))
    return math.dist(point, (y1 + share * dy, z1 + share * dz))


def _edges_meet(
    first: tuple[Point, Point], second: tuple[Point, Point], tolerance: float
) -> bool:
    if any(_distance(point, second) <= tolerance for point in first) or any(
        _distance(point, first) <= tolerance for point in second
    ):
        return True

    def side(edge: tuple[Point, Point], point: Point) -> bool:
        (y1, z1), (y2, z2) = edge
        return (y2 - y1) * (point[1] - z1) > (z2 - z1) * (point[0] - y1)

    return side(first, second[0]) != side(first, second[1]) and (
        side(second, first[0]) != side(second, first[1])
    )


def _parts(shape: dict[str, object]) -> list[list[Point]]:
    """Return counterclockwise polygons that do not overlap."""
    if shape["type"] == "polygon":
        points = [(float(y), float(z)) for y, z in shape["points"]]
        return [points if _moments(points)[0] > 0 else points[::-1]]
    rectangles = shape.get("rectangles") or [
        {"b": shape["b"], "h": shape["h"], "y": 0.0, "z": 0.0}
    ]
    return [
        [
            (item["y"] + sy * item["b"] / 2, item["z"] + sz * item["h"] / 2)
            for sy, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))
        ]
        for item in rectangles
    ]


def _shifted(points: list[Point], y: float, z: float) -> list[Point]:
    return [(a - y, b - z) for a, b in points]


def _moments(points: list[Point]) -> tuple[float, ...]:
    """Return the integrals of 1, y, z, y², z², and yz over a polygon."""
    sums = [0.0] * 6
    for (y1, z1), (y2, z2) in zip(points, points[1:] + points[:1]):
        cross = y1 * z2 - y2 * z1
        for index, value in enumerate(
            (
                1 / 2,
                (y1 + y2) / 6,
                (z1 + z2) / 6,
                (y1**2 + y1 * y2 + y2**2) / 12,
                (z1**2 + z1 * z2 + z2**2) / 12,
                (2 * y1 * z1 + y1 * z2 + y2 * z1 + 2 * y2 * z2) / 24,
            )
        ):
            sums[index] += cross * value
    return tuple(sums)


def _plastic_modulus(parts: list[list[Point]]) -> float:
    """Return the integral of the distance from the line u = const that halves the area.

    Each point of the parts is (u, v).
    """

    def beyond(limit: float) -> tuple[float, float]:
        """Return the area and first moment about the limit where u > limit."""
        area = moment = 0.0
        for part in parts:
            clipped = []
            moved = [(u - limit, v) for u, v in part]
            for (u1, v1), (u2, v2) in zip(moved, moved[1:] + moved[:1]):
                if u1 > 0:
                    clipped.append((u1, v1))
                if (u1 > 0) != (u2 > 0):
                    clipped.append((0.0, v1 + (v2 - v1) * u1 / (u1 - u2)))
            if clipped:
                values = _moments(clipped)
                area += abs(values[0])
                moment += abs(values[1])
        return area, moment

    low = min(u for part in parts for u, _ in part)
    high = max(u for part in parts for u, _ in part)
    total, about_low = beyond(low)
    for _ in range(100):
        middle = (low + high) / 2
        if beyond(middle)[0] > total / 2:
            low = middle
        else:
            high = middle
    lowest = min(u for part in parts for u, _ in part)
    _, moment = beyond(low)
    # Both halves: the first moment of the whole area is moment - other half.
    return 2 * moment - (about_low - total * (low - lowest))


def _union_outlines(parts: list[list[Point]]) -> list[list[Point]]:
    """Return the outer outline and the holes of rectangles that share edges.

    The material is on the left side of each outline.
    """
    size = max(abs(value) for part in parts for point in part for value in point)

    def lines(axis: int) -> list[float]:
        result: list[float] = []
        for value in sorted(point[axis] for part in parts for point in part):
            if not result or value - result[-1] > 10 * _TOLERANCE * size:
                result.append(value)
        return result

    ys, zs = lines(0), lines(1)
    filled = set()
    for i, (y1, y2) in enumerate(pairwise(ys)):
        for j, (z1, z2) in enumerate(pairwise(zs)):
            y, z = (y1 + y2) / 2, (z1 + z2) / 2
            if any(p[0][0] < y < p[2][0] and p[0][1] < z < p[2][1] for p in parts):
                filled.add((i, j))
    following: dict[tuple[int, int], list[tuple[int, int]]] = {}
    for i, j in filled:
        for neighbor, start, end in (
            ((i, j - 1), (i, j), (i + 1, j)),
            ((i + 1, j), (i + 1, j), (i + 1, j + 1)),
            ((i, j + 1), (i + 1, j + 1), (i, j + 1)),
            ((i - 1, j), (i, j + 1), (i, j)),
        ):
            if neighbor not in filled:
                following.setdefault(start, []).append(end)
    outlines = []
    while following:
        first = min(following)
        loop, previous, current = [], None, first
        while current in following:
            ends = following[current]
            if len(ends) > 1 and previous is not None:
                # Two cells touch at a corner: turn left to stay in the same cell.
                dy, dz = current[0] - previous[0], current[1] - previous[1]
                ends.sort(
                    key=lambda e: dy * (e[1] - current[1]) - dz * (e[0] - current[0])
                )
            end = ends.pop()
            if not ends:
                del following[current]
            if len(loop) > 1 and _collinear(loop[-2], loop[-1], current):
                loop[-1] = current
            else:
                loop.append(current)
            previous, current = current, end
        if len(loop) > 2 and _collinear(loop[-2], loop[-1], loop[0]):
            loop.pop()
        if len(loop) > 2 and _collinear(loop[-1], loop[0], loop[1]):
            loop.pop(0)
        outlines.append([(ys[i], zs[j]) for i, j in loop])
    return outlines


def _collinear(a: Point, b: Point, c: Point) -> bool:
    return (b[0] - a[0]) * (c[1] - b[1]) == (b[1] - a[1]) * (c[0] - b[0])


def _rectangle_torsion(b: float, h: float) -> float:
    """Return the exact torsion constant of a rectangle (Saint-Venant)."""
    short, long = sorted((b, h))
    series = math.fsum(
        math.tanh(n * math.pi * long / (2 * short)) / n**5 for n in range(1, 40, 2)
    )
    return long * short**3 / 3 * (1 - 192 * short / (math.pi**5 * long) * series)


def _torsion_constant(outlines: list[list[Point]]) -> float:
    """Return the Saint-Venant torsion constant from boundary elements.

    The stress function f with div grad f = -2 is zero on the outer outline and has an
    unknown constant value on each hole. The unknowns are its normal derivative q,
    constant on each element, and the values at the holes. The integral of the known
    right-hand side over the area is transformed exactly to the outline.
    """
    import numpy as np  # Installed with PyNite; only needed for these shapes.

    size = max(math.dist((0, 0), point) for loop in outlines for point in loop)
    edges = [
        (np.array(start) / size, np.array(end) / size, number)
        for number, loop in enumerate(outlines)
        for start, end in zip(loop, loop[1:] + loop[:1])
    ]
    count = max(12, min(60, _ELEMENTS // len(edges)))
    # Short elements near corners, where the shear stress varies strongly.
    steps = np.linspace(0.0, 1.0, count + 1)
    steps = steps**3 / (steps**3 + (1 - steps) ** 3)
    starts = np.concatenate([a + np.outer(steps[:-1], b - a) for a, b, _ in edges])
    ends = np.concatenate([a + np.outer(steps[1:], b - a) for a, b, _ in edges])
    owner = np.repeat([number for *_, number in edges], count)
    middle = (starts + ends) / 2
    length = np.linalg.norm(ends - starts, axis=1)

    def log_integral(first: np.ndarray, last: np.ndarray) -> tuple[np.ndarray, ...]:
        """Integrate ln(r) from every middle along straight lines."""
        span = np.linalg.norm(last - first, axis=1)
        along = (last - first) / span[:, None]
        offset = first[None] - middle[:, None]
        begin = np.einsum("ijk,jk->ij", offset, along)
        # The outward normal is right of the direction.
        normal = offset[..., 0] * along[:, 1] - offset[..., 1] * along[:, 0]
        normal[abs(normal) < 1e-13] = 0.0
        stop = begin + span

        def antiderivative(s: np.ndarray) -> np.ndarray:
            square = s**2 + normal**2
            logarithm = np.log(np.where(square > 0, square, 1.0)) / 2
            angle = np.arctan2(s, abs(normal))
            return s * logarithm - s + abs(normal) * angle

        return antiderivative(stop) - antiderivative(begin), normal, span

    logs, *_ = log_integral(starts, ends)
    matrix = -logs / math.tau
    logs, normal, span = log_integral(
        np.array([a for a, *_ in edges]), np.array([b for _, b, _ in edges])
    )
    load = ((2 * logs - span) * normal).sum(axis=1) / (4 * math.pi)

    holes = [number for number, loop in enumerate(outlines) if _moments(loop)[0] < 0]
    total = len(length) + len(holes)
    system = np.zeros((total, total))
    right = np.zeros(total)
    system[: len(length), : len(length)] = matrix
    right[: len(length)] = load
    for row, number in enumerate(holes, len(length)):
        inside = owner == number
        system[: len(length), row] = -inside.astype(float)
        system[row, : len(length)] = inside * length
        right[row] = 2 * abs(_moments(outlines[number])[0]) / size**2
    q = np.linalg.solve(system, right)[: len(length)]
    square = (middle**2).sum(axis=1) + length**2 / 12
    polar = sum(sum(_moments(loop)[3:5]) for loop in outlines) / size**4
    return float((-polar - (square * q * length).sum() / 2) * size**4)
