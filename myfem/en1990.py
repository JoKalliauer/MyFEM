# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 21:20 CET: Claude Opus 5.6: Generates load combinations by EN 1990
# 2026-12-26 12:03 CET: Claude Opus 5.6: Adds construction stages

"""Load combinations by EN 1990:2002, for persistent and transient design situations.

The ultimate limit state STR uses equation 6.10, the serviceability limit states use
equations 6.14b, 6.15b, and 6.16b. Every variable action can be absent, and each one is
the leading action once. The factors psi are the recommended ones of table A1.1; a
National Annex can have others. Load cases of one category are one action: any of them
can act, with the same factor, or only one of them if they exclude each other.
"""

import math
import re
import shlex
from collections.abc import Iterator
from dataclasses import dataclass
from itertools import combinations, product

from myfem.script import _script_line, _split_command_comment

MAX_COMBINATIONS = 1000
PERMANENT, PRESTRESS, OTHER, UNUSED = "G", "P", "O", "-"
_SNOW, _WIND, _ROOF = ("S", "SH"), "W", "H"

# Name and psi0, psi1, psi2 of EN 1990, table A1.1.
KINDS: dict[str, tuple[str, tuple[float, float, float] | None]] = {
    PERMANENT: ("Permanent", None),
    PRESTRESS: ("Prestress (always factor 1)", None),
    "A": ("A: homes", (0.7, 0.5, 0.3)),
    "B": ("B: offices", (0.7, 0.5, 0.3)),
    "C": ("C: meeting rooms", (0.7, 0.7, 0.6)),
    "D": ("D: shops", (0.7, 0.7, 0.6)),
    "E": ("E: storage", (1.0, 0.9, 0.8)),
    "F": ("F: vehicles up to 30 kN", (0.7, 0.7, 0.6)),
    "GV": ("G: vehicles up to 160 kN", (0.7, 0.5, 0.3)),
    _ROOF: ("H: roofs", (0.0, 0.0, 0.0)),
    "S": ("Snow, up to 1000 m", (0.5, 0.2, 0.0)),
    "SH": ("Snow, above 1000 m", (0.7, 0.5, 0.2)),
    _WIND: ("Wind", (0.6, 0.2, 0.0)),
    "T": ("Temperature", (0.6, 0.5, 0.0)),
    OTHER: ("Other variable load", (1.0, 1.0, 1.0)),
    UNUSED: ("Not used", None),
}
# These usually exclude each other: wind directions, snow shapes, summer and winter.
EXCLUSIVE_KINDS = ("S", "SH", _WIND, "T")

SITUATIONS = {
    "ULS": "Ultimate limit state (6.10)",
    "CH": "Characteristic (6.14b)",
    "FR": "Frequent (6.15b)",
    "QP": "Quasi-permanent (6.16b), for crack widths",
}
_MARK = "# EN 1990:"


@dataclass(frozen=True)
class Action:
    """A load case or a train with its category."""

    case: str
    kind: str
    psi: tuple[float, float, float] = (0.0, 0.0, 0.0)
    exclusive: bool = False


@dataclass(frozen=True)
class Gammas:
    """Partial safety factors of the ultimate limit state."""

    unfavourable: float = 1.35
    favourable: float = 1.0
    variable: float = 1.5


def action(case: str, kind: str) -> Action:
    """Return an action with the recommended values of its category."""
    return Action(case, kind, KINDS[kind][1] or (0, 0, 0), kind in EXCLUSIVE_KINDS)


def guess_kind(case: str, loads: list[dict[str, object]]) -> str:
    """Return the probable category of a load case from its loads and its name."""
    types = {load.get("type") for load in loads if load.get("case") == case}
    if types == {"beam_prestress"}:
        return PRESTRESS
    if types == {"beam_temperature"}:
        return "T"
    if "self_weight" in types:
        return PERMANENT
    for pattern, kind in (
        (r"g\d*|eigen.*|dead.*|self.*|perm.*|st[aä]ndig.*", PERMANENT),
        (r"s\d*|snow.*|schnee.*", "S"),
        (r"w\d*|wind.*", _WIND),
        (r"t\d*|temp.*", "T"),
    ):
        if re.fullmatch(pattern, case.casefold().replace("_", "")):
            return kind
    return "A"


def _groups(actions: list[Action]) -> list[list[Action]]:
    """Return the independent variable actions, each with its load cases."""
    found: dict[str, list[Action]] = {}
    for item in actions:
        if item.kind not in (PERMANENT, PRESTRESS, UNUSED):
            key = f"{OTHER}{item.case}" if item.kind == OTHER else item.kind
            found.setdefault(key, []).append(item)
    for group in found.values():
        if len({item.psi for item in group}) > 1:
            raise ValueError(
                f"The load cases {', '.join(i.case for i in group)} have the same "
                "category, so they need the same factors psi."
            )
    # Roof loads need not act together with snow or wind, EN 1991-1-1, 3.3.2.
    return list(found.values())


def _compatible(groups: list[list[Action]]) -> list[list[list[Action]]]:
    """Return the sets of actions that can act together."""
    roof = [group for group in groups if group[0].kind != _ROOF]
    weather = [group for group in groups if group[0].kind not in (*_SNOW, _WIND)]
    if len(roof) == len(groups) or len(weather) == len(groups):
        return [groups]
    return [roof, weather]


def _check(actions: list[Action], gammas: Gammas) -> None:
    values = [
        *(gammas.unfavourable, gammas.favourable, gammas.variable),
        *(value for item in actions for value in item.psi),
    ]
    if any(not math.isfinite(value) or value < 0 for value in values):
        raise ValueError("The factors must not be negative.")
    if gammas.favourable > gammas.unfavourable:
        raise ValueError("The favourable factor is larger than the unfavourable one.")
    if all(item.kind == UNUSED for item in actions):
        raise ValueError("No load case is used.")


def _permanent(situation: str, gammas: Gammas) -> tuple[float, float]:
    if situation == "ULS":
        return gammas.favourable, gammas.unfavourable
    return 1.0, 1.0


def _factors(situation: str, item: Action, gammas: Gammas) -> tuple[float, float]:
    """Return the factors of a variable action as the leading one, and otherwise."""
    psi0, psi1, psi2 = item.psi
    leading, other = {
        "ULS": (gammas.variable, gammas.variable * psi0),
        "CH": (1.0, psi0),
        "FR": (psi1, psi2),
        "QP": (psi2, psi2),
    }[situation]
    return round(leading, 10), round(other, 10)


def _choices(group: list[Action]) -> Iterator[tuple[Action, ...]]:
    """Return which load cases of an action can act at the same time."""
    free = [item for item in group if not item.exclusive]
    single = [(), *((item,) for item in group if item.exclusive)]
    for count in range(len(free) + 1):
        for chosen in combinations(free, count):
            for more in single:
                yield (*chosen, *more)


def _possibilities(groups: list[list[Action]]) -> int:
    return math.prod(
        2 ** sum(not item.exclusive for item in group)
        * (1 + sum(item.exclusive for item in group))
        for group in groups
    )


def make_combinations(
    actions: list[Action], situations: list[str], gammas: Gammas
) -> dict[str, dict[str, float]]:
    """Return all different combinations with the factors of their load cases."""
    _check(actions, gammas)
    sets = _compatible(_groups(actions))
    too_many = ValueError(
        f"There are more than {MAX_COMBINATIONS} combinations. Use envelopes, or let "
        "load cases exclude each other."
    )
    if sum(map(_possibilities, sets)) > MAX_COMBINATIONS:
        raise too_many
    permanent = [item.case for item in actions if item.kind == PERMANENT]
    always = {item.case: 1.0 for item in actions if item.kind == PRESTRESS}
    result: dict[str, dict[str, float]] = {}
    for situation in situations:
        found: dict[frozenset, dict[str, float]] = {}
        low, high = _permanent(situation, gammas)
        for factor, groups in product(dict.fromkeys((high, low)), sets):
            for chosen in product(*(list(_choices(group)) for group in groups)):
                active = [items for items in chosen if items]
                for leading in active or [None]:
                    cases = {name: factor for name in permanent} | always
                    for items in active:
                        for item in items:
                            values = _factors(situation, item, gammas)
                            cases[item.case] = values[items is not leading]
                    cases = {name: value for name, value in cases.items() if value}
                    if cases:
                        found.setdefault(frozenset(cases.items()), cases)
        for number, cases in enumerate(found.values(), 1):
            result[f"{situation}{number}"] = cases
    if len(result) > MAX_COMBINATIONS:
        raise too_many
    return result


def make_envelopes(
    actions: list[Action], situations: list[str], gammas: Gammas
) -> dict[str, dict[str, tuple[float, float]]]:
    """Return envelopes with the same extreme values, one for each leading action.

    Several permanent load cases get their most unfavourable factors independently.
    """
    _check(actions, gammas)
    result: dict[str, dict[str, tuple[float, float]]] = {}
    for situation in situations:
        found: set[frozenset] = set()
        for groups in _compatible(_groups(actions)):
            for leading in groups or [None]:
                terms: dict[str, tuple[float, float]] = {}
                for item in actions:
                    if item.kind == PERMANENT:
                        terms[item.case] = _permanent(situation, gammas)
                    elif item.kind == PRESTRESS:
                        terms[item.case] = (1.0, 1.0)
                for group in groups:
                    factor = _factors(situation, group[0], gammas)[group is not leading]
                    names = [item.case for item in group if not item.exclusive]
                    single = [item.case for item in group if item.exclusive]
                    if single:
                        names.append("|".join(single))
                    if factor:
                        terms |= {name: (0.0, factor) for name in names}
                key = frozenset(terms.items())
                if not terms or key in found:
                    continue
                found.add(key)
                name = situation
                if leading is not None and situation != "QP":
                    other = leading[0].kind == OTHER
                    name += f"_{leading[0].case if other else leading[0].kind}"
                number, unique = 2, name
                while unique in result:
                    unique, number = f"{name}_{number}", number + 1
                result[unique] = terms
    return result


def combination_lines(found: dict[str, dict[str, float]]) -> list[str]:
    """Return the commands for combinations."""
    return [
        _script_line(
            [
                "combination",
                name,
                *(f"{case}={value:.10g}" for case, value in c.items()),
            ],
            "",
        )
        for name, c in found.items()
    ]


def envelope_lines(found: dict[str, dict[str, tuple[float, float]]]) -> list[str]:
    """Return the commands for envelopes."""

    def term(case: str, limits: tuple[float, float]) -> str:
        low, high = limits
        return (
            f"{case}={high:.10g}" if low == high else f"{case}={low:.10g}..{high:.10g}"
        )

    return [
        _script_line(["envelope", name, *(term(*item) for item in terms.items())], "")
        for name, terms in found.items()
    ]


def _command(line: str) -> list[str]:
    try:
        return shlex.split(_split_command_comment(line)[0])
    except ValueError:
        return []


def without_combinations(text: str) -> str:
    """Return a script without its combinations and envelopes."""
    return "\n".join(
        line
        for line in text.split("\n")
        if _command(line)[:1] not in (["combination"], ["envelope"])
        and not line.startswith(_MARK)
    )


def count_combinations(text: str) -> int:
    """Return how many combinations and envelopes a script defines."""
    return sum(
        _command(line)[:1] in (["combination"], ["envelope"])
        for line in text.split("\n")
    )


def write_lines(
    text: str, lines: list[str], actions: list[Action], replace: bool
) -> str:
    """Return the script with new combinations, and a comment with the categories."""
    kept = [
        line
        for line in (without_combinations(text) if replace else text).split("\n")
        if not line.startswith(_MARK)
    ]
    notes = []
    for item in actions:
        note = f"{item.case}={item.kind}"
        if KINDS[item.kind][1] is not None:
            note += "".join(f":{value:g}" for value in item.psi)
            note += ":exclusive" if item.exclusive else ""
        notes.append(shlex.quote(note))
    return "\n".join(
        ["\n".join(kept).rstrip(), f"{_MARK} {' '.join(notes)}", *lines]
    ).lstrip("\n")


def written_actions(text: str) -> dict[str, Action]:
    """Return the categories in the comment of ``write_lines``, if there is one."""
    found = {}
    for line in text.split("\n"):
        if not line.startswith(_MARK):
            continue
        try:
            for token in shlex.split(line.removeprefix(_MARK)):
                case, note = token.rsplit("=", 1)
                kind, *values = note.split(":")
                exclusive = values[-1:] == ["exclusive"]
                numbers = tuple(map(float, values[: len(values) - exclusive]))
                if kind in KINDS and len(numbers) == (3 if KINDS[kind][1] else 0):
                    found[case] = Action(case, kind, numbers or (0, 0, 0), exclusive)
        except ValueError:
            continue  # Somebody has changed the comment.
    return found


def cover_case(text: str, case: str) -> tuple[str, bool]:
    """Let a combination contain a load case, and return whether one does.

    Only a missing combination, or the single combination ``SLS`` whose factors are all
    1, is changed. Other combinations are up to the user.
    """
    lines = text.split("\n")
    commands = [_command(line) for line in lines]
    found = [i for i, c in enumerate(commands) if c[:1] == ["combination"]]
    envelopes = [c for c in commands if c[:1] == ["envelope"]]
    used = [commands[index] for index in found] + envelopes
    names = {
        name
        for tokens in used
        for token in tokens[2:]
        for name in token.rsplit("=", 1)[0].split("|")
    }
    if case in names:
        return text, True
    stages = [c for c in commands if c[:1] == ["stage"]]
    if stages and not used:
        # Stages need no combination; their factors are up to the user.
        return text, any(t.startswith(f"{case}=") for c in stages for t in c[2:])
    if not used:
        cases = {
            next((t[5:] for t in c if t.startswith("case=")), "default"): "1"
            for c in commands
            if c[:1] == ["load"]
        }
        if set(cases) <= {"default"}:
            return text, True  # MyFEM adds this combination itself.
        line = _script_line(["combination", "SLS", *(f"{c}=1" for c in cases)], "")
        return f"{text.rstrip()}\n{line}", True
    tokens = used[0]
    plain = (
        len(used) == 1
        and tokens[:2] == ["combination", "SLS"]
        and all(token.rsplit("=", 1)[-1] in ("1", "1.0") for token in tokens[2:])
    )
    if not plain:
        return text, False
    lines[found[0]] = _script_line([*tokens, f"{case}=1"], "")
    return "\n".join(lines), True
