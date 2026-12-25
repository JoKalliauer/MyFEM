# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 22:12 CET: Claude Opus 5.6: Checks steel sections and members by EN 1993-1-1

"""Checks of steel beams by EN 1993-1-1: cross sections and stability.

All values are in SI units. ``strong`` and ``weak`` are the axes y-y and z-z of the
Eurocode, which need not be the local axes y and z of the beam. Section numbers refer to
EN 1993-1-1:2005 with the recommended values.
"""

import math
from dataclasses import dataclass

IMPERFECTION = {"a0": 0.13, "a": 0.21, "b": 0.34, "c": 0.49, "d": 0.76}
_SMALL = 1e-6


class NotCovered(ValueError):
    """The check does not apply; the message says why."""


@dataclass(frozen=True)
class SteelSection:
    """A rolled I-section, or a solid section if ``web`` is 0."""

    area: float
    inertia: tuple[float, float]  # strong, weak
    plastic: tuple[float, float]
    elastic: tuple[float, float]
    shear_areas: tuple[float, float]  # for shear along the web, and across it
    torsion: float = 0.0
    warping: float = 0.0
    depth: float = 0.0
    width: float = 0.0
    web: float = 0.0
    flange: float = 0.0
    fillet: float = 0.0

    @property
    def clear_web(self) -> float:
        """Return the straight part of the web."""
        return self.depth - 2 * self.flange - 2 * self.fillet

    @property
    def curves(self) -> tuple[str, str]:
        """Return the buckling curves of table 6.2 for f_y up to 420 MPa."""
        if not self.web:
            return "c", "c"
        return ("a", "b") if self.depth / self.width > 1.2 else ("b", "c")


@dataclass(frozen=True)
class SteelForces:
    """Internal forces in N and Nm; compression is positive, all others are amounts."""

    compression: float
    shear_web: float
    shear_flange: float
    strong: float
    weak: float


@dataclass(frozen=True)
class SteelLengths:
    """Buckling lengths in m, and optionally a given critical moment in Nm."""

    strong: float
    weak: float
    lateral: float
    critical_moment: float | None = None


def section_class(
    section: SteelSection, strength: float, forces: SteelForces, stress: bool = False
) -> int:
    """Return the class by table 5.2 for a proportional increase up to the resistance.

    With ``stress``, a section of class 4 counts as class 3 if its stress is low enough
    by 5.5.2 (9). This holds for cross sections, but not for the stability of members.
    """
    if not section.web:
        return 1
    parts = (
        max(forces.compression, 0.0) / section.area,
        forces.strong / section.elastic[0],
        forces.weak / section.elastic[1],
    )
    if sum(parts) <= _SMALL * strength:
        return 1
    epsilon = math.sqrt(235e6 / strength)
    outstand = (section.width - section.web) / 2 - section.fillet
    found = _class(outstand / section.flange / epsilon, (9, 10, 14))
    slenderness = section.clear_web / section.web / epsilon
    found = max(found, _web_class(section, strength, forces, slenderness))
    if found == 4 and stress:
        eased = math.sqrt(strength / max(min(sum(parts), strength), _SMALL * strength))
        third = 14 * eased >= outstand / section.flange / epsilon
        if third and slenderness <= eased * _third_limit(parts[0], parts[1]):
            return 3
    return found


def _class(value: float, limits: tuple[float, float, float]) -> int:
    return next((index for index, limit in enumerate(limits, 1) if value <= limit), 4)


def _web_class(
    section: SteelSection, strength: float, forces: SteelForces, slenderness: float
) -> int:
    axial = max(forces.compression, 0.0)
    used = (
        axial / section.area
        + forces.strong / section.plastic[0]
        + forces.weak / section.plastic[1]
    ) / strength
    share = axial / used / (section.clear_web * section.web * strength) if used else 0.0
    part = min(0.5 * (1 + share), 1.0)
    limits = (396 / (13 * part - 1), 456 / (13 * part - 1))
    third = _third_limit(axial / section.area, forces.strong / section.elastic[0])
    return _class(slenderness, (*limits, max(third, limits[1])))


def _third_limit(axial: float, bending: float) -> float:
    """Return the limit of class 3 for a web, divided by epsilon."""
    ratio = (axial - bending) / (axial + bending) if axial + bending > 0 else 1.0
    if ratio > -1:
        return 42 / (0.67 + 0.33 * ratio)
    return 62 * (1 - ratio) * math.sqrt(-ratio)


def section_utilization(
    section: SteelSection, strength: float, gamma: float, forces: SteelForces
) -> tuple[float, str]:
    """Return the utilization of a cross section by 6.2 and what governs it.

    Axial force and bending add up linearly by 6.2.1 (7), on the safe side. Shear above
    half of its resistance reduces the strength by 6.2.8.
    """
    design = strength / gamma
    if section.web:
        epsilon = math.sqrt(235e6 / strength)
        inner = section.depth - 2 * section.flange
        if forces.shear_web > 0 and inner / section.web > 72 * epsilon:
            raise NotCovered("shear buckling of the web (EN 1993-1-5) is not covered")
    shear = [
        amount / (area * design / math.sqrt(3))
        for amount, area in zip(
            (forces.shear_web, forces.shear_flange), section.shear_areas, strict=True
        )
    ]
    kind = section_class(section, strength, forces, stress=True)
    if kind == 4:
        raise NotCovered("class 4 (local buckling, EN 1993-1-5) is not covered")
    kept = [1 - (2 * ratio - 1) ** 2 if ratio > 0.5 else 1.0 for ratio in shear]
    kept = [max(value, _SMALL) for value in kept]
    moduli = section.plastic if kind < 3 else section.elastic
    normal = (
        abs(forces.compression) / section.area / min(kept)
        + forces.strong / moduli[0] / min(kept)
        + forces.weak / moduli[1] / min(kept)
    ) / design
    if max(shear) >= min(normal, 1.0):
        return max(shear), "V, 6.2.6"
    names = _names(abs(forces.compression) / section.area, forces, design)
    text = f"{names}, 6.2.1, class {kind}"
    return normal, text + (", reduced by V" if min(kept) < 1 else "")


def _names(axial: float, forces: SteelForces, design: float) -> str:
    small = 1e-3 * design
    parts = [
        *(["N"] if axial > small else []),
        *(["M strong"] if forces.strong > small * 1e-6 else []),
        *(["M weak"] if forces.weak > small * 1e-6 else []),
    ]
    return " + ".join(parts) or "N"


def reduction(slenderness: float, curve: str) -> float:
    """Return chi of 6.3.1.2, also used for chi_LT of 6.3.2.2."""
    if slenderness <= 0.2:
        return 1.0
    factor = IMPERFECTION[curve]
    phi = 0.5 * (1 + factor * (slenderness - 0.2) + slenderness**2)
    return min(1 / (phi + math.sqrt(phi**2 - slenderness**2)), 1.0)


def critical_moment(
    section: SteelSection, modulus: float, shear_modulus: float, length: float
) -> float:
    """Return M_cr of a beam that is held laterally at both ends.

    It is the smaller one of a uniform moment (C1 = 1) and of a uniform load on the top
    flange (C1 = 1.127, C2 = 0.454), with ends that are free to warp.
    """
    euler = math.pi**2 * modulus * section.inertia[1] / length**2
    ratio = (
        section.warping / section.inertia[1] + shear_modulus * section.torsion / euler
    )
    arm = 0.454 * section.depth / 2
    return euler * min(math.sqrt(ratio), 1.127 * (math.sqrt(ratio + arm**2) - arm))


def stability_utilization(
    section: SteelSection,
    strength: float,
    moduli: tuple[float, float],
    gamma: float,
    forces: SteelForces,
    lengths: SteelLengths,
) -> tuple[float, str, str]:
    """Return the utilization of a member by 6.3, what governs it, and the factors.

    ``forces`` are the largest ones along the member. The interaction of 6.3.3 uses
    annex B with all C_m = 1, which is on the safe side.
    """
    modulus, shear_modulus = moduli
    axial = max(forces.compression, 0.0)
    moments = forces.strong, forces.weak
    kind = section_class(section, strength, forces)
    if kind == 4:
        raise NotCovered("class 4 (local buckling, EN 1993-1-5) is not covered")
    squash = section.area * strength
    slender = [
        math.sqrt(squash / (math.pi**2 * modulus * inertia)) * length
        for inertia, length in zip(
            section.inertia, (lengths.strong, lengths.weak), strict=True
        )
    ]
    curves = section.curves
    chi = [
        reduction(value, curve) for value, curve in zip(slender, curves, strict=True)
    ]
    factors = f"chi strong {chi[0]:.3f}, weak {chi[1]:.3f}"
    if not section.web:
        if any(
            moment / plastic > 1e-3 * strength
            for moment, plastic in zip(moments, section.plastic, strict=True)
        ):
            raise NotCovered("bending of solid sections is not covered")
        return axial / (min(chi) * squash / gamma), "N, 6.3.1", factors
    # Torsional buckling, 6.3.1.4
    polar = sum(section.inertia) / section.area
    twisting = (
        shear_modulus * section.torsion
        + math.pi**2 * modulus * section.warping / lengths.lateral**2
    ) / polar
    twist = reduction(math.sqrt(squash / twisting), curves[1])
    if twist < chi[1]:
        chi[1] = twist
        factors += f", torsion {twist:.3f}"
    resisting = section.plastic if kind < 3 else section.elastic
    lateral = 1.0
    if moments[0] / resisting[0] > 1e-3 * strength:
        critical = lengths.critical_moment
        if critical is None:
            critical = critical_moment(section, modulus, shear_modulus, lengths.lateral)
        curve = "a" if section.depth / section.width <= 2 else "b"
        lateral = reduction(math.sqrt(resisting[0] * strength / critical), curve)
        factors += f", LT {lateral:.3f}"
    ratios = [axial / (value * squash / gamma) for value in chi]
    strong = moments[0] / (lateral * resisting[0] * strength / gamma)
    weak = moments[1] / (resisting[1] * strength / gamma)
    if kind < 3:
        k_strong = 1 + min(max(slender[0] - 0.2, 0.0), 0.8) * ratios[0]
        k_weak = 1 + min(max(2 * slender[1] - 0.6, 0.0), 1.4) * ratios[1]
        k_mixed = 0.6 * k_weak
    else:
        k_strong = 1 + 0.6 * min(slender[0], 1.0) * ratios[0]
        k_weak = 1 + 0.6 * min(slender[1], 1.0) * ratios[1]
        k_mixed = k_weak
    names = _names(axial / section.area, forces, strength / gamma)
    first = ratios[0] + k_strong * strong + k_mixed * weak
    second = ratios[1] + strong + k_weak * weak  # k_zy = 1
    factors += f", class {kind}"
    if first > second:
        return first, f"{names}, (6.61)", factors
    return second, f"{names}, (6.62)", factors
