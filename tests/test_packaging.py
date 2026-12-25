# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 08:44 CET: Claude Opus 5.6: Checks the start program of the packed MyFEM

"""Start program of the packed MyFEM."""

import subprocess
import sys
from pathlib import Path

import pytest

from myfem.updater import UpdateError, check_installation_root

LAUNCHER = Path(__file__).resolve().parents[1] / "packaging" / "launcher.py"


@pytest.mark.parametrize(
    ("source", "code"),
    [
        ("from pathlib import Path\nPath(__file__).with_suffix('.out').touch()", 0),
        ("raise SystemExit(3)", 3),
        ("raise SystemExit('no result')", 1),
        ("raise ValueError('wrong')", 1),
    ],
)
def test_launcher_runs_calculation_scripts(
    tmp_path: Path, source: str, code: int
) -> None:
    script = tmp_path / "model.py"
    script.write_text(source, encoding="utf-8")
    result = subprocess.run([sys.executable, LAUNCHER, script], check=False)
    assert result.returncode == code
    assert (tmp_path / "model.out").exists() == (code == 0)


def test_packed_program_does_not_update_itself(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    with pytest.raises(UpdateError, match="Install the new version"):
        check_installation_root(tmp_path)
