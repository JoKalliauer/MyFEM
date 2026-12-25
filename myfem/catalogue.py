# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-23

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-23 22:39 CET: Claude Opus 5.6: Adds rolled steel profiles and common materials
# 2026-12-25 21:36 CET: Claude Opus 5.6: Checks normal stresses and deflections
# 2026-12-25 22:23 CET: Claude Opus 5.6: Designs steel by EN 1993-1-1 and timber by EN 1995-1-1

"""Rolled I-profiles, timber, and common materials for the section and material dialogs.

The section values are calculated from the nominal dimensions (EN 10365), including
the fillets. They agree with published tables to about 0.5 %, and I_w and I_T to
about 3 %; see the tests.
"""

import math

from myfem.ec5 import KINDS, Timber

# Depth h, width b, web t_w, flange t_f, and fillet radius r in mm.
_DIMENSIONS = {
    "IPE": (
        (80, 80, 46, 3.8, 5.2, 5),
        (100, 100, 55, 4.1, 5.7, 7),
        (120, 120, 64, 4.4, 6.3, 7),
        (140, 140, 73, 4.7, 6.9, 7),
        (160, 160, 82, 5, 7.4, 9),
        (180, 180, 91, 5.3, 8, 9),
        (200, 200, 100, 5.6, 8.5, 12),
        (220, 220, 110, 5.9, 9.2, 12),
        (240, 240, 120, 6.2, 9.8, 15),
        (270, 270, 135, 6.6, 10.2, 15),
        (300, 300, 150, 7.1, 10.7, 15),
        (330, 330, 160, 7.5, 11.5, 18),
        (360, 360, 170, 8, 12.7, 18),
        (400, 400, 180, 8.6, 13.5, 21),
        (450, 450, 190, 9.4, 14.6, 21),
        (500, 500, 200, 10.2, 16, 21),
        (550, 550, 210, 11.1, 17.2, 24),
        (600, 600, 220, 12, 19, 24),
    ),
    "HEA": (
        (100, 96, 100, 5, 8, 12),
        (120, 114, 120, 5, 8, 12),
        (140, 133, 140, 5.5, 8.5, 12),
        (160, 152, 160, 6, 9, 15),
        (180, 171, 180, 6, 9.5, 15),
        (200, 190, 200, 6.5, 10, 18),
        (220, 210, 220, 7, 11, 18),
        (240, 230, 240, 7.5, 12, 21),
        (260, 250, 260, 7.5, 12.5, 24),
        (280, 270, 280, 8, 13, 24),
        (300, 290, 300, 8.5, 14, 27),
        (320, 310, 300, 9, 15.5, 27),
        (340, 330, 300, 9.5, 16.5, 27),
        (360, 350, 300, 10, 17.5, 27),
        (400, 390, 300, 11, 19, 27),
        (450, 440, 300, 11.5, 21, 27),
        (500, 490, 300, 12, 23, 27),
        (550, 540, 300, 12.5, 24, 27),
        (600, 590, 300, 13, 25, 27),
        (650, 640, 300, 13.5, 26, 27),
        (700, 690, 300, 14.5, 27, 27),
        (800, 790, 300, 15, 28, 30),
        (900, 890, 300, 16, 30, 30),
        (1000, 990, 300, 16.5, 31, 30),
    ),
    "HEB": (
        (100, 100, 100, 6, 10, 12),
        (120, 120, 120, 6.5, 11, 12),
        (140, 140, 140, 7, 12, 12),
        (160, 160, 160, 8, 13, 15),
        (180, 180, 180, 8.5, 14, 15),
        (200, 200, 200, 9, 15, 18),
        (220, 220, 220, 9.5, 16, 18),
        (240, 240, 240, 10, 17, 21),
        (260, 260, 260, 10, 17.5, 24),
        (280, 280, 280, 10.5, 18, 24),
        (300, 300, 300, 11, 19, 27),
        (320, 320, 300, 11.5, 20.5, 27),
        (340, 340, 300, 12, 21.5, 27),
        (360, 360, 300, 12.5, 22.5, 27),
        (400, 400, 300, 13.5, 24, 27),
        (450, 450, 300, 14, 26, 27),
        (500, 500, 300, 14.5, 28, 27),
        (550, 550, 300, 15, 29, 27),
        (600, 600, 300, 15.5, 30, 27),
        (650, 650, 300, 16, 31, 27),
        (700, 700, 300, 17, 32, 27),
        (800, 800, 300, 17.5, 33, 30),
        (900, 900, 300, 18.5, 35, 30),
        (1000, 1000, 300, 19, 36, 30),
    ),
    "HEM": (
        (100, 120, 106, 12, 20, 12),
        (120, 140, 126, 12.5, 21, 12),
        (140, 160, 146, 13, 22, 12),
        (160, 180, 166, 14, 23, 15),
        (180, 200, 186, 14.5, 24, 15),
        (200, 220, 206, 15, 25, 18),
        (220, 240, 226, 15.5, 26, 18),
        (240, 270, 248, 18, 32, 21),
        (260, 290, 268, 18, 32.5, 24),
        (280, 310, 288, 18.5, 33, 24),
        (300, 340, 310, 21, 39, 27),
        (320, 359, 309, 21, 40, 27),
        (340, 377, 309, 21, 40, 27),
        (360, 395, 308, 21, 40, 27),
        (400, 432, 307, 21, 40, 27),
        (450, 478, 307, 21, 40, 27),
        (500, 524, 306, 21, 40, 27),
        (550, 572, 306, 21, 40, 27),
        (600, 620, 305, 21, 40, 27),
        (650, 668, 305, 21, 40, 27),
        (700, 716, 304, 21, 40, 27),
        (800, 814, 303, 21, 40, 30),
        (900, 910, 302, 21, 40, 30),
        (1000, 1008, 302, 21, 40, 30),
    ),
}


def _significant(value: float) -> float:
    return float(f"{value:.5g}")


def _i_section(h: float, b: float, web: float, flange: float, r: float) -> dict:
    """Return the values of a rolled I-section with its web along z; lengths in m."""
    inner = h - 2 * flange
    # Each fillet is a square less a quarter circle; its centroid is measured from
    # the corner between web and flange.
    fillet = (1 - math.pi / 4) * r**2
    offset = r * (10 - 3 * math.pi) / (12 - 3 * math.pi)
    own = _fillet_inertia(r)
    depth, side = inner / 2 - offset, web / 2 + offset
    area = 2 * b * flange + inner * web + 4 * fillet
    ring = ((r + web / 2) ** 2 + (r + flange) ** 2 - r**2) / (2 * r + flange)
    values = {
        "A": area,
        "I_yy": (b * h**3 - (b - web) * inner**3) / 12 + 4 * (own + fillet * depth**2),
        "I_zz": (2 * flange * b**3 + inner * web**3) / 12
        + 4 * (own + fillet * side**2),
        # El Darwish and Johnston (1965), as in the usual steel tables.
        "I_T": 2 / 3 * (b - 0.63 * flange) * flange**3
        + inner * web**3 / 3
        + 2 * (web / flange) * (0.145 + 0.1 * r / flange) * ring**4,
        "I_w": flange * b**3 / 24 * (h - flange) ** 2,
        "W_pl_y": b * flange * (h - flange) + web * inner**2 / 4 + 4 * fillet * depth,
        "W_pl_z": flange * b**2 / 2 + inner * web**2 / 4 + 4 * fillet * side,
        "W_el_y": 0.0,
        "W_el_z": 0.0,
        "A_web": min(area - 2 * b * flange, 0.8 * area),
    }
    values["W_el_y"] = values["I_yy"] / (h / 2)
    values["W_el_z"] = values["I_zz"] / (b / 2)
    return {key: _significant(value) for key, value in values.items()}


def _fillet_inertia(r: float) -> float:
    """Return the second moment of area of a fillet about its own centroid."""
    square = r**4 / 3
    # Quarter circle about the edge of the square opposite to its centre.
    quarter_area = math.pi * r**2 / 4
    arm = 4 * r / (3 * math.pi)
    quarter = (
        math.pi * r**4 / 16 - quarter_area * arm**2 + quarter_area * (r - arm) ** 2
    )
    area = r**2 - quarter_area
    centroid = r * (10 - 3 * math.pi) / (12 - 3 * math.pi)
    return square - quarter - area * centroid**2


_PROFILES = {
    f"{series}{row[0]}": tuple(value / 1000 for value in row[1:])
    for series, rows in _DIMENSIONS.items()
    for row in rows
}
PROFILE_NAMES = tuple(_PROFILES)


def profile_values(name: str, view_plane: str = "xz") -> dict[str, float]:
    """Return the section values with the web in the plane of the view.

    In the x-y view, local y lies in the plane, so y and z change places.
    """
    values = _i_section(*_PROFILES[name])
    if view_plane == "xz":
        return values
    swapped = {}
    for key in ("I_{0}{0}", "W_pl_{0}", "W_el_{0}"):
        along, across = key.format("y"), key.format("z")
        swapped |= {along: across, across: along}
    return {key: values[swapped.get(key, key)] for key in values}


def profile_dimensions(name: str) -> tuple[float, float, float, float, float]:
    """Return depth, width, web, flange, and fillet radius of a profile in m."""
    return _PROFILES[name]


def validate_profile(section: dict[str, object]) -> None:
    """Check that the optional profile of a section exists and fits its values."""
    if "profile" not in section:
        return
    kind, name = f"Section {section.get('id')!r}", section["profile"]
    if name not in _PROFILES:
        raise ValueError(
            f"{kind}: unknown profile {name!r}; use a name such as IPE300 or HEB300"
        )
    if "shape" in section:
        raise ValueError(f"{kind} can have a profile or a shape, not both")
    values = _i_section(*_PROFILES[name])
    given = section["A"], *sorted((section["I_yy"], section["I_zz"]))
    expected = values["A"], values["I_zz"], values["I_yy"]
    if any(
        not math.isclose(a, b, rel_tol=0.05)
        for a, b in zip(given, expected, strict=True)
    ):
        raise ValueError(f"{kind}: A, I_yy, or I_zz do not fit the profile {name}")


def validate_timber(material: dict[str, object]) -> None:
    """Check that the strengths of timber are complete or missing."""
    kind = f"Material {material.get('id')!r}"
    given = [key for key in ("timber", *TIMBER_STRENGTHS) if key in material]
    if not given:
        return
    if missing := [key for key in ("timber", *TIMBER_STRENGTHS) if key not in given]:
        raise ValueError(f"{kind}: timber also needs {', '.join(missing)}")
    if material["timber"] not in KINDS:
        raise ValueError(f"{kind}: timber must be {' or '.join(KINDS)}")
    if "f_y" in material:
        raise ValueError(f"{kind} cannot have f_y and be timber")
    for key in TIMBER_STRENGTHS:
        value = material[key]
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or value <= 0
        ):
            raise ValueError(f"{kind}: {key} must be positive")


def timber_strengths(material: dict[str, object]) -> Timber:
    """Return the characteristic strengths of a timber material."""
    return Timber(material["timber"], *(material[key] for key in TIMBER_STRENGTHS))


def _steel(strength: float) -> dict[str, float]:
    return {
        "E": 210e9,
        "G": 80.77e9,
        "nu": 0.3,
        "rho": 78_500.0,
        "alpha": 1.2e-5,
        "f_y": strength * 1e6,
    }


def _concrete(modulus: float) -> dict[str, float]:
    shear = _significant(modulus * 1e9 / 2.4)
    return {"E": modulus * 1e9, "G": shear, "nu": 0.2, "rho": 25_000.0, "alpha": 1e-5}


def _timber(kind: str, stiffness: tuple, strengths: tuple, weight: float) -> dict:
    """Return a timber grade; stiffness in GPa, strengths in MPa, weight in kN/m³."""
    modulus, modulus_05, shear = stiffness
    values = [round(value * 1e6) for value in strengths]
    return {
        "E": modulus * 1e9,
        "G": shear * 1e9,
        "nu": 0.3,
        "rho": weight * 1e3,
        "alpha": 5e-6,
        "timber": kind,
        **dict(zip(TIMBER_STRENGTHS, (*values, modulus_05 * 1e9), strict=True)),
    }


TIMBER_STRENGTHS = ("f_m_k", "f_t_k", "f_c_k", "f_v_k", "E_05")
# Solid timber: EN 338:2016. Glued laminated timber: EN 14080:2013. The strengths are
# those for bending, tension and compression along the grain, and shear. The weights are
# those of EN 1991-1-1, table A.3.
_TIMBER = {
    "C16": _timber("solid", (8.0, 5.4, 0.50), (16, 8.5, 17, 3.2), 3.7),
    "C18": _timber("solid", (9.0, 6.0, 0.56), (18, 10, 18, 3.4), 3.8),
    "C24": _timber("solid", (11.0, 7.4, 0.69), (24, 14.5, 21, 4.0), 4.2),
    "C30": _timber("solid", (12.0, 8.0, 0.75), (30, 19, 24, 4.0), 4.6),
    "GL24c": _timber("glulam", (11.0, 9.1, 0.65), (24, 17, 21.5, 3.5), 3.5),
    "GL24h": _timber("glulam", (11.5, 9.6, 0.65), (24, 19.2, 24, 3.5), 3.7),
    "GL28c": _timber("glulam", (12.5, 10.4, 0.65), (28, 19.5, 24, 3.5), 3.7),
    "GL28h": _timber("glulam", (12.6, 10.5, 0.65), (28, 22.3, 28, 3.5), 4.0),
    "GL32h": _timber("glulam", (14.2, 11.8, 0.65), (32, 25.6, 32, 3.5), 4.2),
}

# Steel: EN 1993-1-1, table 3.1, f_y up to 40 mm thickness. Concrete: E_cm of
# EN 1992-1-1, table 3.1, uncracked.
MATERIALS = {
    **{f"S{value}": _steel(value) for value in (235, 275, 355, 460)},
    **{
        name: _concrete(modulus)
        for name, modulus in (
            *(("C20/25", 30), ("C25/30", 31), ("C30/37", 33), ("C35/45", 34)),
            *(("C40/50", 35), ("C45/55", 36), ("C50/60", 37)),
        )
    },
    **_TIMBER,
}
