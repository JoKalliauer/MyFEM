# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 22:14 CET: Claude Opus 5.6: Checks steel by EN 1993-1-1 and timber by EN 1995-1-1

"""Design checks of steel (EN 1993-1-1) and timber (EN 1995-1-1) beams.

Steel beams need a material with f_y and the stiffness of steel, and a rolled profile or
a solid shape. Timber beams need the strengths of timber and a rectangle or circle.
"""

from collections.abc import Iterator
from dataclasses import dataclass

from myfem import ec3, ec5
from myfem.beam_results import CombinationResult
from myfem.buckling_results import BucklingResult
from myfem.catalogue import profile_dimensions, timber_strengths
from myfem.checks import Check, result_states
from myfem.condim_export import Forces
from myfem.design_options import Member, design_members
from myfem.ec3 import NotCovered

_STEEL_MODULUS = (190e9, 220e9)
_TWIST = 0.01  # Shear stress of torsion, relative to the strength, that is ignored
_LISTED = 3
_STATE = dict[str, list[tuple[float, Forces]]]


@dataclass(frozen=True)
class _Part:
    """A beam with everything that its checks need."""

    name: str
    length: float
    material: dict[str, object]
    section: dict[str, object]
    varies: bool


def is_steel(material: dict[str, object]) -> bool:
    """Return whether EN 1993-1-1 applies to a material."""
    low, high = _STEEL_MODULUS
    return "f_y" in material and low <= material["E"] <= high


def is_timber(material: dict[str, object]) -> bool:
    """Return whether EN 1995-1-1 applies to a material."""
    return "timber" in material


def used_materials(model: dict[str, object]) -> list[dict[str, object]]:
    """Return the materials of all beams."""
    used = {beam["material"] for beam in model["beams"]}
    return [item for item in model["materials"] if item["id"] in used]


def member_checks(
    model: dict[str, object],
    results: dict[str, CombinationResult],
    buckling: list[BucklingResult] | None = None,
) -> list[Check]:
    """Return the governing checks of cross sections and stability.

    What is not covered is returned as a check without utilization.
    """
    sections = {item["id"]: item for item in model["sections"]}
    materials = {item["id"]: item for item in model["materials"]}
    parts = {
        str(beam["id"]): _Part(
            str(beam["id"]),
            float(beam["length"]),
            materials[beam["material"]],
            sections[beam["section"]],
            "section_end" in beam,
        )
        for beam in model["beams"]
        if is_steel(materials[beam["material"]])
        or is_timber(materials[beam["material"]])
    }
    if not parts:
        return []
    design = _Design(model, results, buckling or [])
    checks, missing = [], {}
    for part in parts.values():
        try:
            checks.append(design.section_check(part))
        except NotCovered as error:
            key = _code(part), str(error)
            missing.setdefault(key, {})[part.name] = "section"
    for member in design_members(model):
        chosen = [parts[name] for name in member.beams if name in parts]
        if not chosen:
            continue
        try:
            if check := design.stability_check(member, chosen):
                checks.append(check)
        except NotCovered as error:
            names = missing.setdefault((_code(chosen[0]), str(error)), {})
            # Beams whose section is not covered are already listed.
            if not set(member.beams) <= set(names):
                names[member.name] = "stability"
    for (code, text), kinds in missing.items():
        names = list(kinds)
        kind = " and ".join(sorted(set(kinds.values())))
        listed = ", ".join(names[:_LISTED])
        more = f" and {len(names) - _LISTED} more" if len(names) > _LISTED else ""
        checks.append(
            Check(f"{code} {kind}", listed + more, note=f"Not checked: {text}")
        )
    return [check for check in checks if check is not None]


def _code(part: _Part) -> str:
    return "EC5" if is_timber(part.material) else "EC3"


def _steel_section(part: _Part) -> tuple[ec3.SteelSection, bool]:
    """Return the section, and whether its strong axis is the local axis y."""
    section = part.section
    if part.varies:
        raise NotCovered("varying cross sections")
    along_y = section["I_yy"] >= section["I_zz"]
    axes = ("y", "z") if along_y else ("z", "y")
    inertia = tuple(section[f"I_{axis}{axis}"] for axis in axes)
    kind = section.get("shape", {}).get("type")
    if "profile" in section:
        depth, width, web, flange, fillet = profile_dimensions(section["profile"])
        area = section["A"]
        inner = depth - 2 * flange
        along_web = max(
            area - 2 * width * flange + (web + 2 * fillet) * flange, inner * web
        )
        plastic = tuple(_modulus(section, "W_pl", axis) for axis in axes)
        elastic = inertia[0] / (depth / 2), inertia[1] / (width / 2)
        return ec3.SteelSection(
            *(area, inertia, plastic, elastic, (along_web, 2 * width * flange)),
            *(section["I_T"], section.get("I_w", 0.0)),
            *(depth, width, web, flange, fillet),
        ), along_y
    if kind in ("rectangle", "circle") and "bars" not in section["shape"]:
        shape = section["shape"]
        sizes = {
            "y": shape.get("h", shape.get("d")),
            "z": shape.get("b", shape.get("d")),
        }
        # The shear resistance of a circle is the elastic one.
        shear = section["A"] * (1.0 if kind == "rectangle" else 0.75)
        return ec3.SteelSection(
            section["A"],
            inertia,
            tuple(_modulus(section, "W_pl", axis) for axis in axes),
            tuple(
                value / (sizes[axis] / 2)
                for value, axis in zip(inertia, axes, strict=True)
            ),
            (shear, shear),
            section["I_T"],
        ), along_y
    raise NotCovered(
        f"section {section['id']} needs profile=, or the shape rectangle or circle"
    )


def _modulus(section: dict[str, object], name: str, axis: str) -> float:
    if f"{name}_{axis}" not in section:
        raise NotCovered(f"section {section['id']} needs {name}_{axis}")
    return section[f"{name}_{axis}"]


def _timber_section(part: _Part) -> ec5.TimberSection:
    if part.varies:
        raise NotCovered("varying cross sections")
    shape = part.section.get("shape", {})
    if shape.get("type") == "rectangle":
        return ec5.TimberSection(shape["b"], shape["h"])
    if shape.get("type") == "circle" and "bars" not in shape:
        return ec5.TimberSection(shape["d"], shape["d"], circle=True)
    raise NotCovered(
        f"section {part.section['id']} needs the shape rectangle or circle"
    )


def _steel_forces(state: Forces, along_y: bool) -> ec3.SteelForces:
    shears = abs(state.Vz) * 1e3, abs(state.Vy) * 1e3
    moments = abs(state.My) * 1e3, abs(state.Mz) * 1e3
    if not along_y:
        shears, moments = shears[::-1], moments[::-1]
    return ec3.SteelForces(-state.N * 1e3, *shears, *moments)


def _timber_forces(state: Forces) -> ec5.TimberForces:
    amounts = (abs(value) * 1e3 for value in (state.Vy, state.Vz, state.My, state.Mz))
    return ec5.TimberForces(state.N * 1e3, *amounts)


def _largest(states: list[Forces]) -> Forces:
    """Return the largest compression and moments of a member, as if at one place."""
    return Forces(
        min(0.0, *(state.N for state in states)),
        *(
            max(abs(getattr(state, key)) for state in states)
            for key in ("Vy", "Vz", "T")
        ),
        *(max(abs(getattr(state, key)) for state in states) for key in ("My", "Mz")),
    )


def _described(state: Forces) -> str:
    """Return the internal forces that are not zero."""
    units = ("kN", "kN", "kN", "kNm", "kNm", "kNm")
    texts = [
        f"{name} {getattr(state, name):.4g} {unit}"
        for name, unit in zip(Forces.__dataclass_fields__, units, strict=True)
        if abs(getattr(state, name)) >= 5e-4
    ]
    return ", ".join(texts) or "no forces"


class _Design:
    """The settings and results that all checks of a model share."""

    def __init__(
        self,
        model: dict[str, object],
        results: dict[str, CombinationResult],
        buckling: list[BucklingResult],
    ) -> None:
        settings = model.get("design", {})
        self.gamma_0 = float(settings.get("gamma_M0", 1.0))
        self.gamma_1 = float(settings.get("gamma_M1", 1.0))
        self.gamma_timber = settings.get("gamma_M")
        self.service_class = int(settings.get("service_class", 1))
        self.results = results
        self.compression = model.get("conventions", {}).get("axial") == "compression"
        self.lengths: dict[tuple[str, str, str], float] = {}
        for result in buckling:
            for entry in result.lengths:
                key = result.combination, entry.beam, entry.axis
                self.lengths[key] = entry.length
        order = ec5.DURATIONS
        durations = {
            case: order.index(duration)
            for case, duration in settings.get("durations", {}).items()
        }
        # The shortest load of a combination decides, 3.1.3 (2).
        self.durations = {}
        for item in model["load_combinations"]:
            given = [
                durations.get(case, 0)
                for case, factor in item["cases"].items()
                if factor
            ]
            self.durations[str(item["id"])] = order[max(given, default=0)]
        # An envelope can consist of its longest load alone.
        for item in model.get("envelopes", []):
            given = [
                durations.get(case, 0)
                for term in item["terms"]
                for case in term["cases"]
            ]
            self.durations[str(item["id"])] = order[min(given, default=0)]

    def _states(self, name: str) -> Iterator[tuple[str, float, Forces]]:
        for combination, result in self.results.items():
            if name in result.diagrams:
                for place, state in result_states(result, name, self.compression):
                    yield combination, place, state

    def _timber(
        self, material: dict[str, object], combination: str
    ) -> tuple[ec5.Timber, float, str]:
        """Return the strengths, k_mod / gamma_M, and k_mod as a text."""
        timber = timber_strengths(material)
        duration = self.durations.get(combination, ec5.DURATIONS[0])
        k_mod = ec5.modification(self.service_class, duration)
        gamma = float(self.gamma_timber or ec5.GAMMA[timber.kind])
        return timber, k_mod / gamma, f"k_mod {k_mod:g} ({duration})"

    def section_check(self, part: _Part) -> Check | None:
        """Return the largest utilization of the cross section along a beam."""
        best, twist = None, 0.0
        if is_timber(part.material):
            timber_section = _timber_section(part)
        else:
            steel, along_y = _steel_section(part)
        known: dict[str, tuple] = {}
        for combination, place, state in self._states(part.name):
            if is_timber(part.material):
                if combination not in known:
                    known[combination] = self._timber(part.material, combination)
                timber, factor, k_mod = known[combination]
                value, text = ec5.section_utilization(
                    timber_section, timber, factor, _timber_forces(state)
                )
                text += f"; {k_mod}"
                strength = timber.shear * factor
            else:
                strength = part.material["f_y"]
                value, text = ec3.section_utilization(
                    steel, strength, self.gamma_0, _steel_forces(state, along_y)
                )
            twist = max(twist, abs(state.T) * 1e3 / strength)
            if best is None or value > best[0]:
                best = value, text, combination, place, state
        if best is None:
            return None
        value, text, combination, place, state = best
        if twist * _thickness(part.section) / part.section["I_T"] > _TWIST:
            text += "; torsion is not checked"
        return Check(
            f"{_code(part)} section",
            part.name,
            combination,
            place * part.length,
            _described(state),
            "",
            value,
            text,
        )

    def _length(self, member: Member, combination: str, axis: str) -> tuple[float, str]:
        """Return the buckling length for bending about a local axis, and its source."""
        if f"L_{axis}" in member.options:
            return member.options[f"L_{axis}"], "given"
        found = [
            self.lengths[combination, beam, axis]
            for beam in member.beams
            if (combination, beam, axis) in self.lengths
        ]
        if found:
            return max(found), "buckling analysis"
        if any(member.free):
            return 2 * member.length, "2L, free end"
        return member.length, "L of the member"

    def stability_check(self, member: Member, parts: list[_Part]) -> Check | None:
        """Return the largest utilization of a member for buckling."""
        first = parts[0]
        if len(parts) < len(member.beams) or any(
            (part.material["id"], part.section["id"], part.varies)
            != (first.material["id"], first.section["id"], False)
            for part in parts
        ):
            raise NotCovered("members with different sections or materials")
        by_combination: dict[str, list[Forces]] = {}
        for part in parts:
            for combination, _, state in self._states(part.name):
                by_combination.setdefault(combination, []).append(state)
        if is_timber(first.material):
            timber_section = _timber_section(first)
        else:
            steel, along_y = _steel_section(first)
        best = None
        for combination, states in by_combination.items():
            state = _largest(states)
            if max(-state.N, abs(state.My), abs(state.Mz)) < 1e-6:
                continue
            (l_y, from_y), (l_z, from_z) = (
                self._length(member, combination, axis) for axis in "yz"
            )
            lateral = member.options.get("L_LT", member.length)
            if is_timber(first.material):
                timber, factor, k_mod = self._timber(first.material, combination)
                value, equation, factors = ec5.stability_utilization(
                    *(timber_section, timber, factor, _timber_forces(state)),
                    (l_y, l_z, lateral),
                )
                factors += f", {k_mod}"
            else:
                value, equation, factors = self._steel_stability(
                    *(member, first, steel, along_y, state, (l_y, l_z, lateral))
                )
            if best is None or value > best[0]:
                source = from_y if from_y == from_z else f"y: {from_y}, z: {from_z}"
                limit = f"Lcr,y {l_y:.4g} m, Lcr,z {l_z:.4g} m, L_LT {lateral:.4g} m"
                note = f"{equation}; {factors}; Lcr: {source}"
                shown = Forces(state.N, 0.0, 0.0, 0.0, state.My, state.Mz)
                best = value, combination, _described(shown), limit, note
        if best is None:
            return None
        value, combination, forces, limit, note = best
        kind = f"{_code(first)} stability"
        return Check(kind, member.name, combination, None, forces, limit, value, note)

    def _steel_stability(
        self,
        member: Member,
        part: _Part,
        steel: ec3.SteelSection,
        along_y: bool,
        state: Forces,
        lengths: tuple[float, float, float],
    ) -> tuple[float, str, str]:
        forces = _steel_forces(state, along_y)
        l_y, l_z, lateral = lengths
        given = member.options.get("M_cr")
        bent = forces.strong > 1e-3 * steel.elastic[0] * part.material["f_y"]
        if steel.web and any(member.free) and bent and given is None:
            raise NotCovered(
                "lateral-torsional buckling with a free end; give M_cr= in design member"
            )
        buckling = (l_y, l_z) if along_y else (l_z, l_y)
        return ec3.stability_utilization(
            steel,
            part.material["f_y"],
            (part.material["E"], part.material["G"]),
            self.gamma_1,
            forces,
            ec3.SteelLengths(*buckling, lateral, given),
        )


def _thickness(section: dict[str, object]) -> float:
    """Return the thickness that decides the shear stress of torsion."""
    if "profile" in section:
        return profile_dimensions(section["profile"])[3]
    shape = section["shape"]
    return min(shape[key] for key in ("b", "h", "d") if key in shape)
