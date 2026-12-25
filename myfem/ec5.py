# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 22:12 CET: Claude Opus 5.6: Checks timber sections and members by EN 1995-1-1

"""Checks of timber beams by EN 1995-1-1: cross sections and stability.

All values are in SI units. The grain runs along the beam. Section numbers refer to
EN 1995-1-1:2004 with the recommended values. The size factor k_h and the system factor
k_sys are taken as 1, which is on the safe side.
"""

import math
from dataclasses import dataclass

KINDS = ("solid", "glulam")
GAMMA = {"solid": 1.3, "glulam": 1.25}
DURATIONS = ("permanent", "long", "medium", "short", "instantaneous")
# Table 3.1 for solid timber and glued laminated timber
_K_MOD = {
    1: (0.6, 0.7, 0.8, 0.9, 1.1),
    2: (0.6, 0.7, 0.8, 0.9, 1.1),
    3: (0.5, 0.55, 0.65, 0.7, 0.9),
}
_CRACKS = 0.67  # k_cr of 6.1.7
_STRAIGHTNESS = {"solid": 0.2, "glulam": 0.1}  # beta_c of 6.3.2


def modification(service_class: int, duration: str) -> float:
    """Return k_mod."""
    return _K_MOD[service_class][DURATIONS.index(duration)]


@dataclass(frozen=True)
class Timber:
    """Characteristic strengths in Pa."""

    kind: str
    bending: float
    tension: float
    compression: float
    shear: float
    modulus_05: float


@dataclass(frozen=True)
class TimberSection:
    """A solid rectangle with ``b`` along local y and ``h`` along z, or a circle."""

    b: float
    h: float
    circle: bool = False

    @property
    def area(self) -> float:
        """Return the area."""
        return self.b * self.h * (math.pi / 4 if self.circle else 1.0)

    @property
    def moduli(self) -> tuple[float, float]:
        """Return the elastic section moduli about local y and z."""
        if self.circle:
            return (math.pi * self.b**3 / 32,) * 2
        return self.b * self.h**2 / 6, self.h * self.b**2 / 6

    @property
    def radii(self) -> tuple[float, float]:
        """Return the radii of gyration about local y and z."""
        if self.circle:
            return self.b / 4, self.b / 4
        return self.h / math.sqrt(12), self.b / math.sqrt(12)


@dataclass(frozen=True)
class TimberForces:
    """Internal forces in N and Nm; tension is positive, all others are amounts."""

    axial: float
    shear_y: float
    shear_z: float
    moment_y: float
    moment_z: float


def _bending(
    section: TimberSection, timber: Timber, factor: float, forces: TimberForces
) -> tuple[float, float]:
    """Return both bending stresses divided by the strength."""
    strength = timber.bending * factor
    first, second = section.moduli
    ratios = forces.moment_y / first / strength, forces.moment_z / second / strength
    if section.circle:
        return math.hypot(*ratios), 0.0
    return ratios


def section_utilization(
    section: TimberSection, timber: Timber, factor: float, forces: TimberForces
) -> tuple[float, str]:
    """Return the utilization of a cross section by 6.1 and 6.2, and what governs it.

    ``factor`` is k_mod / gamma_M.
    """
    shape = 4 / 3 if section.circle else 1.5
    stress = shape * math.hypot(forces.shear_y, forces.shear_z) / section.area
    shear = stress / _CRACKS / (timber.shear * factor)
    first, second = _bending(section, timber, factor, forces)
    bending = max(first + 0.7 * second, 0.7 * first + second)
    if forces.axial >= 0:
        axial = forces.axial / section.area / (timber.tension * factor)
        normal, text = axial + bending, "N + M, (6.17), (6.18)"
    else:
        axial = -forces.axial / section.area / (timber.compression * factor)
        normal, text = axial**2 + bending, "N + M, (6.19), (6.20)"
        # The square hides how far N alone is from its limit.
        if axial > normal:
            normal, text = axial, "N, (6.2)"
    if bending < 1e-3:
        normal, text = axial, "N, (6.1), (6.2)"
    elif axial < 1e-3:
        text = "M, (6.11), (6.12)"
    if shear > normal:
        return shear, "V, (6.13)"
    return normal, text


def buckling_factor(slenderness: float, kind: str) -> float:
    """Return k_c by (6.25) to (6.29) for a relative slenderness."""
    if slenderness <= 0.3:
        return 1.0
    k = 0.5 * (1 + _STRAIGHTNESS[kind] * (slenderness - 0.3) + slenderness**2)
    return 1 / (k + math.sqrt(k**2 - slenderness**2))


def lateral_factor(slenderness: float) -> float:
    """Return k_crit by (6.34)."""
    if slenderness <= 0.75:
        return 1.0
    if slenderness <= 1.4:
        return 1.56 - 0.75 * slenderness
    return 1 / slenderness**2


def stability_utilization(
    section: TimberSection,
    timber: Timber,
    factor: float,
    forces: TimberForces,
    lengths: tuple[float, float, float],
) -> tuple[float, str, str]:
    """Return the utilization of a member by 6.3, what governs it, and the factors.

    ``lengths`` are the buckling lengths about local y and z, and the length between
    lateral restraints. Its effective length includes 2 h for loads on the top.
    """
    slender = [
        length / radius / math.pi * math.sqrt(timber.compression / timber.modulus_05)
        for length, radius in zip(lengths[:2], section.radii, strict=True)
    ]
    k_y, k_z = (buckling_factor(value, timber.kind) for value in slender)
    pressure = max(-forces.axial, 0.0) / section.area / (timber.compression * factor)
    first, second = _bending(section, timber, factor, forces)
    text = f"k_c,y {k_y:.3f}, k_c,z {k_z:.3f}"
    found = [
        (pressure / k_y + first + 0.7 * second, "(6.23)"),
        (pressure / k_z + 0.7 * first + second, "(6.24)"),
    ]
    if not section.circle:
        strong_is_y = section.h >= section.b
        depth, width = sorted((section.h, section.b), reverse=True)
        strong, weak = (first, second) if strong_is_y else (second, first)
        k_weak = k_z if strong_is_y else k_y
        critical = (
            0.78 * width**2 * timber.modulus_05 / depth / (lengths[2] + 2 * depth)
        )
        k_crit = lateral_factor(math.sqrt(timber.bending / critical))
        text += f", k_crit {k_crit:.3f}"
        found.append((strong / k_crit + weak, "(6.33)"))
        # The Eurocode has no term for bending about the weak axis; it is added.
        found.append(((strong / k_crit) ** 2 + pressure / k_weak + weak, "(6.35)"))
    value, equation = max(found)
    return value, equation, text
