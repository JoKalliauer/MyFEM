# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 08:44 CET: Claude Opus 5.6: Checks the start program of the packed MyFEM
# 2026-12-25 13:43 CET: Claude Opus 5.6: Checks the GitHub releases for a newer packed program
# 2026-12-26 21:13 CET: Claude Opus 5.6: Starts extensions in the packed program

"""Start program of the packed MyFEM."""

import json
import subprocess
import sys
import urllib.error
from pathlib import Path

import pytest

from myfem.updater import (
    Release,
    UpdateError,
    check_installation_root,
    is_newer,
    latest_release,
    matching_file,
)
from myfem.versioning import FORMAT_VERSION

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


def test_launcher_runs_extensions_with_arguments(tmp_path: Path) -> None:
    (tmp_path / "helper.py").write_text("NAME = 'result.txt'", encoding="utf-8")
    script = tmp_path / "extension.py"
    script.write_text(
        "import sys\nfrom pathlib import Path\nfrom helper import NAME\n"
        "Path(__file__).with_name(NAME).write_text(' '.join(sys.argv[1:]))",
        encoding="utf-8",
    )
    command = [sys.executable, LAUNCHER, script, "model.json", "--output", "a"]
    assert subprocess.run(command, check=False).returncode == 0
    assert (tmp_path / "result.txt").read_text() == "model.json --output a"


def test_packed_program_does_not_update_itself(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    with pytest.raises(UpdateError, match="Install the new version"):
        check_installation_root(tmp_path)


def test_latest_release_is_read_from_github() -> None:
    answer = {"tag_name": "v0.3.2027.1.2.3.4", "assets": [{"name": "MyFEM.deb"}]}
    release = latest_release(lambda _url: json.dumps(answer).encode())
    assert release == Release("0.3.2027.1.2.3.4", ("MyFEM.deb",))


@pytest.mark.parametrize("code", [404, 403])
def test_missing_release_is_no_error(code: int) -> None:
    def refuse(url: str) -> bytes:
        raise urllib.error.HTTPError(url, code, "refused", None, None)

    if code == 404:
        assert latest_release(refuse) is None
    else:
        with pytest.raises(UpdateError, match="did not answer"):
            latest_release(refuse)


def test_unusable_answers_are_reported() -> None:
    def offline(_url: str) -> bytes:
        raise urllib.error.URLError("no network")

    with pytest.raises(UpdateError, match="Could not reach GitHub"):
        latest_release(offline)
    for answer in (b"<html>", b"[]", b"{}"):
        with pytest.raises(UpdateError, match="unexpected answer"):
            latest_release(lambda _url, answer=answer: answer)


def test_versions_are_compared_in_both_notations() -> None:
    assert not is_newer("0.3.2026.12.25.8.16", "0.3.2026-12-25_08-16")
    assert is_newer("0.3.2026.12.25.10.2", "0.3.2026-12-25_08-16")
    assert is_newer("0.3.2027", "0.3.2026-12-25_08-16")
    assert is_newer("0.4.2026", "0.3.2026-12-25_08-16")
    assert not is_newer("0.3.2026.12.24.23.59", "0.3.2026-12-25_08-16")
    assert not is_newer(FORMAT_VERSION, FORMAT_VERSION)


@pytest.mark.parametrize(
    ("system", "variable", "ending"),
    [
        ("win32", None, "-setup.exe"),
        ("linux", "APPIMAGE", ".AppImage"),
        ("linux", "FLATPAK_ID", ".flatpak"),
        ("linux", None, ".deb"),
    ],
)
def test_file_fits_the_installation(
    monkeypatch: pytest.MonkeyPatch, system: str, variable: str | None, ending: str
) -> None:
    for name in ("APPIMAGE", "FLATPAK_ID", "SNAP_NAME"):
        monkeypatch.delenv(name, raising=False)
    if variable:
        monkeypatch.setenv(variable, "x")
    monkeypatch.setattr(sys, "platform", system)
    monkeypatch.setattr("shutil.which", lambda _name: "/usr/bin/dpkg")
    endings = ("-setup.exe", ".AppImage", ".flatpak", ".deb", ".rpm", ".snap")
    release = Release("1", tuple(f"MyFEM{end}" for end in endings))
    assert matching_file(release) == f"MyFEM{ending}"
    assert matching_file(Release("1", ())) is None
