# AI created the file
# Author: Claude
# Copyright, License: GPLv3
# Created: 2026-12-15

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-15 12:00 CET: Claude: Tests git pull, conversion of copied folders
#   to Git checkouts, and archive downloads, all without network access
# 2026-12-16 10:30 CET: Claude: Tests forced updates over local changes,
#   untracked clashes, and local commits
# 2026-12-22 00:10 CET: Claude Opus 5.6: Tests switching Codeberg clones to GitHub
# 2026-12-22 15:50 CET: Claude Opus 5.6: Writes LF test files on Windows

import io
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest

from myfem.updater import (
    BACKUP_DIRECTORY,
    ForceableUpdateError,
    UpdateError,
    choose_update_method,
    run_update,
)

_PYPROJECT = '[project]\nname = "myfem"\nversion = "0.3.2026"\n'
_GIT = shutil.which("git")
needs_git = pytest.mark.skipif(_GIT is None, reason="Git is not installed")


def _git(cwd: Path, *arguments: str) -> str:
    assert _GIT is not None
    return subprocess.run(
        [_GIT, "-c", "user.name=Test", "-c", "user.email=test@example.invalid"]
        + list(arguments),
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    ).stdout


def _write(root: Path, files: dict[str, str]) -> None:
    for relative, text in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")


def _upstream(tmp_path: Path, files: dict[str, str]) -> tuple[Path, Path]:
    """Create a working repository and a bare remote on branch main."""
    work = tmp_path / "upstream"
    work.mkdir()
    _git(work, "init", "--quiet", "--initial-branch=main")
    _write(work, files)
    _git(work, "add", "--all")
    _git(work, "commit", "--quiet", "-m", "initial")
    remote = tmp_path / "remote.git"
    _git(tmp_path, "clone", "--quiet", "--bare", str(work), str(remote))
    _git(work, "remote", "add", "origin", str(remote))
    return work, remote


def _commit_upstream(work: Path, files: dict[str, str]) -> None:
    _write(work, files)
    _git(work, "add", "--all")
    _git(work, "commit", "--quiet", "-m", "update")
    _git(work, "push", "--quiet", "origin", "main")


def test_choose_update_method(tmp_path: Path) -> None:
    assert choose_update_method(tmp_path, "git") == "git-convert"
    assert choose_update_method(tmp_path, None) == "download"
    (tmp_path / ".git").mkdir()
    assert choose_update_method(tmp_path, "git") == "git-pull"
    with pytest.raises(UpdateError, match="Git is not installed"):
        choose_update_method(tmp_path, None)


def test_update_refuses_folders_without_myfem(tmp_path: Path) -> None:
    with pytest.raises(UpdateError, match="MyFEM source folder"):
        run_update(tmp_path, "download", None, "backup", downloader=lambda _: b"")


@needs_git
def test_copied_folder_becomes_git_checkout_with_backup(tmp_path: Path) -> None:
    _, remote = _upstream(
        tmp_path,
        {"pyproject.toml": _PYPROJECT, "myfem/a.py": "new\n", "README.md": "r\n"},
    )
    copy = tmp_path / "copy"
    _write(
        copy,
        {
            "pyproject.toml": _PYPROJECT,
            "myfem/a.py": "old\n",
            "model.mfs": "node N1 0 0 0\n",
        },
    )

    result = run_update(copy, "git-convert", _GIT, "backup", repository_url=str(remote))

    assert result.method == "git-convert"
    assert (copy / ".git").is_dir()
    assert (copy / "myfem/a.py").read_text(encoding="utf-8") == "new\n"
    assert (copy / "README.md").read_text(encoding="utf-8") == "r\n"
    assert (copy / "model.mfs").read_text(encoding="utf-8") == "node N1 0 0 0\n"
    backup = copy / BACKUP_DIRECTORY / "backup"
    assert result.backup_folder == backup
    assert (backup / "myfem/a.py").read_text(encoding="utf-8") == "old\n"
    assert sorted(result.changed_files) == ["README.md", "myfem/a.py"]
    assert _git(copy, "status", "--porcelain", "--untracked-files=no") == ""
    assert "origin/main" in _git(copy, "rev-parse", "--abbrev-ref", "@{upstream}")


@needs_git
def test_failed_conversion_leaves_folder_unchanged(tmp_path: Path) -> None:
    copy = tmp_path / "copy"
    _write(copy, {"pyproject.toml": _PYPROJECT, "myfem/a.py": "old\n"})

    with pytest.raises(UpdateError, match="fetch"):
        run_update(
            copy,
            "git-convert",
            _GIT,
            "backup",
            repository_url=str(tmp_path / "missing.git"),
        )

    assert not (copy / ".git").exists()
    assert (copy / "myfem/a.py").read_text(encoding="utf-8") == "old\n"


@needs_git
def test_git_pull_fast_forwards_and_refuses_local_changes(tmp_path: Path) -> None:
    work, remote = _upstream(
        tmp_path, {"pyproject.toml": _PYPROJECT, "myfem/a.py": "one\n"}
    )
    clone = tmp_path / "clone"
    _git(tmp_path, "clone", "--quiet", str(remote), str(clone))
    _commit_upstream(work, {"myfem/a.py": "two\n"})

    result = run_update(clone, "git-pull", _GIT, "backup")

    assert result.changed_files == ["myfem/a.py"]
    assert (clone / "myfem/a.py").read_text(encoding="utf-8") == "two\n"

    _commit_upstream(work, {"myfem/a.py": "three\n"})
    (clone / "myfem/a.py").write_text("local edit\n", encoding="utf-8")
    with pytest.raises(ForceableUpdateError, match="myfem/a.py"):
        run_update(clone, "git-pull", _GIT, "backup")
    assert (clone / "myfem/a.py").read_text(encoding="utf-8") == "local edit\n"


@needs_git
@pytest.mark.parametrize(
    "url",
    (
        "https://codeberg.org/JoKalliauer/MyFEM.git",
        "https://codeberg.org/jokalliauer/MyFEM",
        "git@codeberg.org:JoKalliauer/MyFEM.git",
        "ssh://git@codeberg.org/JoKalliauer/MyFEM.git",
    ),
)
def test_git_pull_switches_codeberg_clone_to_github(tmp_path: Path, url: str) -> None:
    work, remote = _upstream(
        tmp_path, {"pyproject.toml": _PYPROJECT, "myfem/a.py": "one\n"}
    )
    clone = tmp_path / "clone"
    _git(tmp_path, "clone", "--quiet", str(remote), str(clone))
    _git(clone, "remote", "set-url", "origin", url)
    _commit_upstream(work, {"myfem/a.py": "two\n"})

    result = run_update(clone, "git-pull", _GIT, "backup", repository_url=str(remote))

    assert result.changed_files == ["myfem/a.py"]
    assert _git(clone, "remote", "get-url", "origin").strip() == str(remote)
    assert "origin" in result.details


@needs_git
def test_git_pull_keeps_other_remotes(tmp_path: Path) -> None:
    work, remote = _upstream(
        tmp_path, {"pyproject.toml": _PYPROJECT, "myfem/a.py": "one\n"}
    )
    clone = tmp_path / "clone"
    _git(tmp_path, "clone", "--quiet", str(remote), str(clone))
    former = "git@codeberg.org:JoKalliauer/MyFEM.git"
    _git(clone, "remote", "add", "former", former)
    _commit_upstream(work, {"myfem/a.py": "two\n"})

    result = run_update(clone, "git-pull", _GIT, "backup", repository_url="unused")

    assert result.changed_files == ["myfem/a.py"]
    assert _git(clone, "remote", "get-url", "origin").strip() == str(remote)
    assert _git(clone, "remote", "get-url", "former").strip() == former


@needs_git
def test_forced_git_update_backs_up_changes_and_local_commits(
    tmp_path: Path,
) -> None:
    work, remote = _upstream(
        tmp_path,
        {"pyproject.toml": _PYPROJECT, "run.bat": "old\n", "myfem/a.py": "one\n"},
    )
    clone = tmp_path / "clone"
    _git(tmp_path, "clone", "--quiet", str(remote), str(clone))
    _write(clone, {"myfem/a.py": "local commit\n"})
    _git(clone, "commit", "--quiet", "-am", "local")
    local_commit = _git(clone, "rev-parse", "HEAD").strip()
    _write(clone, {"run.bat": "edited\n", "new.py": "mine\n", "model.mfs": "m\n"})
    _git(clone, "add", "run.bat")
    _commit_upstream(work, {"myfem/a.py": "two\n", "new.py": "theirs\n"})

    with pytest.raises(ForceableUpdateError) as error:
        run_update(clone, "git-pull", _GIT, "b1")
    message = str(error.value)
    assert "run.bat" in message
    assert "new.py" in message
    assert "commits that are not on GitHub" in message

    result = run_update(clone, "git-pull", _GIT, "b1", force=True)

    upstream = _git(work, "rev-parse", "HEAD").strip()
    assert _git(clone, "rev-parse", "HEAD").strip() == upstream
    assert _git(clone, "status", "--porcelain", "--untracked-files=no") == ""
    assert (clone / "run.bat").read_text(encoding="utf-8") == "old\n"
    assert (clone / "new.py").read_text(encoding="utf-8") == "theirs\n"
    assert (clone / "myfem/a.py").read_text(encoding="utf-8") == "two\n"
    assert (clone / "model.mfs").read_text(encoding="utf-8") == "m\n"
    backup = clone / BACKUP_DIRECTORY / "b1"
    assert result.backup_folder == backup
    assert (backup / "run.bat").read_text(encoding="utf-8") == "edited\n"
    assert (backup / "new.py").read_text(encoding="utf-8") == "mine\n"
    branch = _git(clone, "rev-parse", "myfem-backup-b1").strip()
    assert branch == local_commit
    assert "myfem-backup-b1" in result.details


def _archive(files: dict[str, str], top: str = "MyFEM-main") -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(f"{top}/", "")
        for relative, text in files.items():
            archive.writestr(f"{top}/{relative}", text)
    return buffer.getvalue()


def test_download_writes_changed_files_and_backs_them_up(tmp_path: Path) -> None:
    _write(
        tmp_path,
        {
            "pyproject.toml": _PYPROJECT,
            "myfem/a.py": "old\n",
            "myfem/same.py": "same\n",
            "model.mfs": "node N1 0 0 0\n",
        },
    )
    data = _archive(
        {
            "pyproject.toml": _PYPROJECT,
            "myfem/a.py": "new\n",
            "myfem/same.py": "same\n",
            "myfem/added.py": "added\n",
        }
    )

    result = run_update(tmp_path, "download", None, "b1", downloader=lambda _: data)

    assert sorted(result.changed_files) == ["myfem/a.py", "myfem/added.py"]
    assert (tmp_path / "myfem/a.py").read_text(encoding="utf-8") == "new\n"
    assert (tmp_path / "myfem/added.py").read_text(encoding="utf-8") == "added\n"
    assert (tmp_path / "model.mfs").exists()
    backup = tmp_path / BACKUP_DIRECTORY / "b1"
    assert result.backup_folder == backup
    assert (backup / "myfem/a.py").read_text(encoding="utf-8") == "old\n"
    assert not (backup / "myfem/same.py").exists()
    assert not (tmp_path / ".git").exists()


@pytest.mark.parametrize("name", ["MyFEM-main/../evil.py", "evil.py"])
def test_download_rejects_unsafe_archives(tmp_path: Path, name: str) -> None:
    _write(tmp_path, {"pyproject.toml": _PYPROJECT})
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("MyFEM-main/pyproject.toml", _PYPROJECT)
        archive.writestr(name, "x")
    data = buffer.getvalue()

    with pytest.raises(UpdateError, match="Unsafe path"):
        run_update(tmp_path, "download", None, "b1", downloader=lambda _: data)
    assert not (tmp_path.parent / "evil.py").exists()
