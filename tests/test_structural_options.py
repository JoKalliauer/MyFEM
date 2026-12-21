# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-21

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-21 23:27 CET: Claude Opus 5.6: Checks releases, springs, prescribed
#   displacements, one-sided beams, self-weight, and P-Delta against theory

"""Optional structural features against closed-form beam theory.

Global axes: x right, z down. All beams are Euler-Bernoulli beams.
"""

import json
import math
from pathlib import Path

import pytest
from result_log import (
    FORCE_TOLERANCE,
    LENGTH_TOLERANCE,
    MOMENT_TOLERANCE,
    parse_result_log,
)

from myfem.pynite_export import (
    CalculationError,
    _normalize_model_data,
    generate_and_run,
)
from myfem.script import (
    compile_commands,
    model_to_commands,
    split_beams_at_node,
    write_model,
)

E = 210e9
A = 0.01491
I_YY = 0.0002517
EI = E * I_YY
RHO = 78_500.0
PROPERTIES = (
    f"material steel E={E} G=80770000000 nu=0.3 rho={RHO}\n"
    f"section HEB300 A={A} I_yy={I_YY} I_zz=0.00008563 I_T=0.00000185\n"
)
FIXED = "DX=true DZ=true RY=true"
Results = dict[str, dict[str, dict[str, float]]]


def _solve(tmp_path: Path, commands: str, combination: str = "SLS") -> Results:
    script = tmp_path / "model.mfs"
    script.write_text(PROPERTIES + commands, encoding="utf-8")
    write_model(script, tmp_path / "model.json")
    log_path = tmp_path / "model.out"
    generate_and_run(tmp_path / "model.json", tmp_path / "model.py", log_path)
    return parse_result_log(log_path)[combination]


def _force(value: float) -> object:
    return pytest.approx(value, abs=FORCE_TOLERANCE)


def _moment(value: float) -> object:
    return pytest.approx(value, abs=MOMENT_TOLERANCE)


def _length(value: float) -> object:
    return pytest.approx(value, abs=LENGTH_TOLERANCE)


@pytest.mark.parametrize(
    ("release", "propped", "clamped"),
    (("release_end=Ry", "N2", "N1"), ("release_start=Ry", "N1", "N2")),
)
def test_hinge_turns_clamped_beam_into_propped_cantilever(
    tmp_path: Path, release: str, propped: str, clamped: str
) -> None:
    length, q = 6.0, 10_000.0
    result = _solve(
        tmp_path,
        f"node N1 x=0 z=0\nnode N2 x={length} z=0\nbeam B1 N1 N2 {release}\n"
        f"support N1 {FIXED}\nsupport N2 {FIXED}\n"
        f"load distributed B1 value_start={q} value_end={q}\n",
    )
    assert result["reactions"][propped]["FZ"] == _force(-3 * q * length / 8)
    assert result["reactions"][propped]["MY"] == _moment(0)
    assert result["reactions"][clamped]["FZ"] == _force(-5 * q * length / 8)
    assert result["beams"]["B1"]["My_min"] == _moment(-q * length**2 / 8)
    assert result["beams"]["B1"]["My_max"] == _moment(9 * q * length**2 / 128)


def test_inner_hinge_separates_two_cantilevers(tmp_path: Path) -> None:
    length, force = 3.0, 20_000.0
    result = _solve(
        tmp_path,
        f"node N1 x=0 z=0\nnode N2 x={length} z=0\nnode N3 x={2 * length} z=0\n"
        "beam B1 N1 N2 release_end=Ry\nbeam B2 N2 N3\n"
        f"support N1 {FIXED}\nsupport N3 {FIXED}\n"
        f"load node N2 direction=FZ value={force} case=default\n",
    )
    for beam in ("B1", "B2"):
        assert result["beams"][beam]["My_min"] == _moment(-force / 2 * length)
        assert result["beams"][beam]["dz_max"] == _length(
            force / 2 * length**3 / (3 * EI)
        )


def test_translational_spring_shares_load_with_cantilever(tmp_path: Path) -> None:
    length, force, stiffness = 3.0, 10_000.0, 5e6
    result = _solve(
        tmp_path,
        f"node N1 x=0 z=0\nnode N2 x={length} z=0\nbeam B1 N1 N2\n"
        f"support N1 {FIXED}\n"
        f"support N2 DX=false DZ=false RY=false k_DZ={stiffness}\n"
        f"load node N2 direction=FZ value={force} case=default\n",
    )
    deflection = force / (stiffness + 3 * EI / length**3)
    assert result["reactions"]["N2"]["FZ"] == _force(-stiffness * deflection)
    assert result["reactions"]["N1"]["FZ"] == _force(-force + stiffness * deflection)
    assert result["beams"]["B1"]["dz_max"] == _length(deflection)


def test_rotational_spring_adds_rigid_body_rotation(tmp_path: Path) -> None:
    length, force, stiffness = 3.0, 10_000.0, 2e7
    result = _solve(
        tmp_path,
        f"node N1 x=0 z=0\nnode N2 x={length} z=0\nbeam B1 N1 N2\n"
        f"support N1 DX=true DZ=true RY=false k_RY={stiffness}\n"
        f"load node N2 direction=FZ value={force} case=default\n",
    )
    assert result["reactions"]["N1"]["MY"] == _moment(force * length)
    assert result["beams"]["B1"]["dz_max"] == _length(
        force * length**3 / (3 * EI) + force * length / stiffness * length
    )


def test_support_settlement_of_propped_cantilever(tmp_path: Path) -> None:
    length, settlement = 5.0, 0.01
    result = _solve(
        tmp_path,
        f"node N1 x=0 z=0\nnode N2 x={length} z=0\nbeam B1 N1 N2\n"
        f"support N1 {FIXED}\n"
        f"support N2 DX=false DZ=true RY=false u_DZ={settlement}\n"
        "load node N2 direction=FX value=0 case=default\n",
    )
    shear = 3 * EI * settlement / length**3
    assert result["reactions"]["N2"]["FZ"] == _force(shear)
    assert result["reactions"]["N1"]["FZ"] == _force(-shear)
    assert result["beams"]["B1"]["My_min"] == _moment(-shear * length)
    assert result["beams"]["B1"]["dz_max"] == _length(settlement)


@pytest.mark.parametrize(
    ("flag", "loaded", "slack"),
    (("tension_only", "N1", "N3"), ("compression_only", "N3", "N1")),
)
def test_one_sided_beams_go_slack(
    tmp_path: Path, flag: str, loaded: str, slack: str
) -> None:
    force = 50_000.0
    result = _solve(
        tmp_path,
        "node N1 x=0 z=0\nnode N2 x=2 z=0\nnode N3 x=4 z=0\n"
        f"beam B1 N1 N2 {flag}=true\nbeam B2 N2 N3 {flag}=true\n"
        f"support N1 {FIXED}\nsupport N3 {FIXED}\n"
        "support N2 DX=false DZ=true RY=true\n"
        f"load node N2 direction=FX value={force} case=default\n",
    )
    assert result["reactions"][loaded]["FX"] == _force(-force)
    assert result["reactions"][slack]["FX"] == _force(0)


@pytest.mark.parametrize(
    ("header", "axis", "sign"),
    (("", "FZ", 1), ("model 3D xy x=right y=up\n", "FY", -1)),
)
def test_self_weight_acts_downward_by_default(
    tmp_path: Path, header: str, axis: str, sign: int
) -> None:
    length = 8.0
    vertical, rotation = ("z", "RY") if axis == "FZ" else ("y", "RZ")
    pinned = f"DX=true D{vertical.upper()}=true {rotation}=false"
    result = _solve(
        tmp_path,
        f"{header}node N1 x=0 {vertical}=0\nnode N2 x={length} {vertical}=0\n"
        f"beam B1 N1 N2\nsupport N1 {pinned}\nsupport N2 {pinned}\n"
        "load self_weight\n",
    )
    for node in ("N1", "N2"):
        assert result["reactions"][node][axis] == _force(-sign * RHO * A * length / 2)


def _beam_column(length: float, axial: float, q: float) -> str:
    return (
        f"node N1 x=0 z=0\nnode N2 x={length} z=0\nbeam B1 N1 N2\n"
        "support N1 DX=true DZ=true RY=false\n"
        "support N2 DX=false DZ=true RY=false\n"
        f"load distributed B1 value_start={q} value_end={q}\n"
        f"load node N2 direction=FX value={-axial} case=default\n"
        "analysis order=2\n"
    )


@pytest.mark.parametrize("load_ratio", (0.3, 0.7))
def test_second_order_beam_column_matches_exact_solution(
    tmp_path: Path, load_ratio: float
) -> None:
    length, q = 8.0, 10_000.0
    axial = load_ratio * math.pi**2 * EI / length**2
    result = _solve(tmp_path, _beam_column(length, axial, q))["beams"]["B1"]

    # Pinned beam-column: M = q/k^2 * (sec(kL/2) - 1) with k^2 = N/(E*I).
    k = math.sqrt(axial / EI)
    moment = q / k**2 * (1 / math.cos(k * length / 2) - 1)
    deflection = (moment - q * length**2 / 8) / axial
    assert result["My_max"] == pytest.approx(moment, rel=2e-3)
    assert result["dz_max"] == pytest.approx(deflection, rel=2e-3)


def test_second_order_reports_exceeded_buckling_load(tmp_path: Path) -> None:
    length = 12.0  # Long enough for flexural buckling to govern over torsion.
    critical = math.pi**2 * EI / length**2
    _solve(tmp_path, _beam_column(length, 0.99 * critical, 10.0))
    with pytest.raises(CalculationError, match="mainly in (DZ|RY) at beam B1"):
        _solve(tmp_path, _beam_column(length, 1.01 * critical, 10.0))


def test_second_order_reports_torsional_buckling(tmp_path: Path) -> None:
    # St. Venant torsional buckling: N = G*I_T*A/(I_yy + I_zz), any length.
    critical = 80.77e9 * 0.00000185 * A / (I_YY + 0.00008563)
    _solve(tmp_path, _beam_column(8.0, 0.99 * critical, 10.0))
    with pytest.raises(CalculationError, match="mainly in RX at beam B1"):
        _solve(tmp_path, _beam_column(8.0, 1.01 * critical, 10.0))


def test_second_order_does_not_connect_crossing_beams(tmp_path: Path) -> None:
    corners = "node N1 x=0 z=0\nnode N2 x=4 z=4\nnode N3 x=0 z=4\nnode N4 x=4 z=0\n"
    commands = (
        f"{corners}beam B1 N1 N2\nbeam B2 N3 N4\n"
        f"support N1 {FIXED}\nsupport N2 {FIXED}\n"
        f"support N3 {FIXED}\nsupport N4 {FIXED}\n"
        "load distributed B1 value_start=10000 value_end=10000\n"
    )
    result = _solve(tmp_path, commands + "analysis order=2\n")
    assert result["reactions"]["N3"]["FZ"] == _force(0)
    assert result["reactions"]["N4"]["FZ"] == _force(0)


OPTIONS_MODEL = (
    PROPERTIES + "node N1 x=0 z=0\nnode N2 x=4 z=0\nnode N3 x=8 z=0\n"
    "beam B1 N1 N2 release_start=Rz,Ry release_end=Ry\n"
    "beam B2 N2 N3 tension_only=true\n"
    "support N1 DX=true DZ=true RY=false u_DZ=0.01 k_RY=1000\n"
    "load self_weight factor=1.1\nanalysis order=2\n"
)


def test_options_round_trip_between_script_and_json() -> None:
    model = compile_commands(OPTIONS_MODEL)
    beam, tie = model["beams"]
    assert beam["releases_start"] == ["Ry", "Rz"]
    assert beam["releases_end"] == ["Ry"]
    assert tie["tension_only"] is True
    assert model["supports"][0]["springs"] == {"RY": 1000.0}
    assert model["supports"][0]["displacements"] == {"DZ": 0.01}
    assert model["analysis"] == {"order": 2}
    restored = compile_commands(model_to_commands(json.loads(json.dumps(model))))
    # The importer writes the generated SLS combination as an explicit command.
    del model["load_combinations"][0]["generated_default"]
    assert restored == model


def test_models_without_options_keep_their_json_fields() -> None:
    model = compile_commands("node N1 x=0 z=0\nnode N2 x=1 z=0\nbeam B1 N1 N2\n")
    assert "analysis" not in model
    assert not {"releases_start", "tension_only"} & model["beams"][0].keys()


@pytest.mark.parametrize(
    ("command", "message"),
    (
        ("beam B3 N1 N3 release_start=RY", "local directions"),
        ("beam B3 N1 N3 release_start=Rx release_end=Rx", "unstable"),
        ("beam B3 N1 N3 tension_only=true compression_only=true", "both"),
        ("support N2 DX=true DZ=true RY=false k_DZ=1000", "must be false"),
        ("support N2 DX=true DZ=false RY=false k_DZ=-1", "must be positive"),
        ("support N2 DX=true DZ=false RY=false u_DZ=0.01", "must be true"),
        ("analysis order=1", "only appear once"),
    ),
)
def test_invalid_options_are_rejected(command: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        compile_commands(OPTIONS_MODEL + command)


@pytest.mark.parametrize("command", ("load self_weight", "analysis order=2"))
def test_assumed_default_section_is_rejected(command: str) -> None:
    with pytest.raises(ValueError, match="assumed default section"):
        compile_commands(
            f"node N1 x=0 z=0\nnode N2 x=1 z=0\nbeam B1 N1 N2\n{command}\n"
        )


def test_export_validates_hand_edited_json() -> None:
    model = compile_commands(OPTIONS_MODEL)
    model["supports"][0]["springs"] = {"DZ": 1000.0}
    with pytest.raises(ValueError, match="must be false"):
        _normalize_model_data(model)


def test_splitting_keeps_releases_at_the_original_ends() -> None:
    script = split_beams_at_node(
        PROPERTIES + "node N1 x=0 z=0\nnode N2 x=4 z=0\n"
        "beam B1 N1 N2 release_start=Ry release_end=Rz",
        "node N3 x=2 z=0",
        ["B1"],
    )
    left, right = compile_commands(script)["beams"]
    assert left["releases_start"] == ["Ry"]
    assert "releases_end" not in left
    assert "releases_start" not in right
    assert right["releases_end"] == ["Rz"]


def test_splitting_a_one_sided_beam_is_rejected() -> None:
    with pytest.raises(ValueError, match="cannot be split"):
        split_beams_at_node(OPTIONS_MODEL, "node N4 x=6 z=0", ["B2"])
