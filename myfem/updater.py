# AI created the file
# Author: Claude
# Copyright, License: GPLv3
# Created: 2026-12-15

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-15 12:00 CET: Claude: Updates MyFEM by git pull, by turning a copied
#   folder into a Git checkout, or by downloading the GitHub archive

"""Update a MyFEM installation folder from GitHub.

Three methods are supported, chosen by :func:`choose_update_method`:

* ``git-pull``: the folder is a Git checkout; run ``git pull --ff-only``.
* ``git-convert``: the folder was copied without ``.git`` and Git is installed;
  turn it into a checkout of the GitHub repository.
* ``download``: Git is not installed; download the branch archive and write the
  files that differ.

Files that would be overwritten with different content are first copied into a
backup folder. Files that exist only locally (models, results) are never
touched or deleted. This module does not import Qt.
"""

import io
import os
import shutil
import subprocess
import sys
import tomllib
import urllib.request
import zipfile
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Literal

REPOSITORY_URL = "https://github.com/JoKalliauer/MyFEM.git"
BRANCH = "main"
ARCHIVE_URL = f"https://github.com/JoKalliauer/MyFEM/archive/refs/heads/{BRANCH}.zip"
BACKUP_DIRECTORY = "update_backup"
_TIMEOUT_SECONDS = 120

UpdateMethod = Literal["git-pull", "git-convert", "download"]
Downloader = Callable[[str], bytes]


class UpdateError(RuntimeError):
    """An update could not be carried out; the message explains why."""


@dataclass
class UpdateResult:
    """Summary of a finished update."""

    method: UpdateMethod
    changed_files: list[str] = field(default_factory=list)
    backup_folder: Path | None = None
    details: str = ""


def installation_root() -> Path:
    """Return the MyFEM folder that contains this package."""
    return Path(__file__).resolve().parents[1]


def check_installation_root(root: Path) -> None:
    """Raise UpdateError unless ``root`` is a MyFEM source folder."""
    pyproject = root / "pyproject.toml"
    try:
        project = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise UpdateError(
            f"{root} does not look like a MyFEM source folder "
            f"(cannot read pyproject.toml: {error})."
        ) from error
    if project.get("project", {}).get("name") != "myfem":
        raise UpdateError(f"{root} does not contain the MyFEM project.")


def find_git() -> str | None:
    """Return the Git executable, or None if Git is not installed."""
    return shutil.which("git")


def choose_update_method(root: Path, git: str | None) -> UpdateMethod:
    """Choose how ``root`` is updated, depending on ``.git`` and Git."""
    if (root / ".git").exists():
        if git is None:
            raise UpdateError(
                "This MyFEM folder is a Git checkout, but Git is not installed. "
                "Install Git and try again."
            )
        return "git-pull"
    return "git-convert" if git is not None else "download"


def describe_update_method(method: UpdateMethod, root: Path) -> str:
    """Return a user-facing description of what ``method`` will do."""
    if method == "git-pull":
        return (
            f"{root} is a Git checkout. MyFEM will run 'git pull --ff-only'. "
            "Local changes to tracked files stop the update."
        )
    if method == "git-convert":
        return (
            f"{root} is not a Git checkout, but Git is installed. MyFEM will "
            f"turn the folder into a checkout of {REPOSITORY_URL} "
            f"(branch {BRANCH}). Files that differ from GitHub are copied to "
            f"'{BACKUP_DIRECTORY}' before they are replaced."
        )
    return (
        f"Git is not installed. MyFEM will download {ARCHIVE_URL} and write "
        "every file that differs. Changed files are copied to "
        f"'{BACKUP_DIRECTORY}' before they are replaced."
    )


def run_update(
    root: Path,
    method: UpdateMethod,
    git: str | None,
    backup_name: str,
    *,
    repository_url: str = REPOSITORY_URL,
    downloader: Downloader | None = None,
) -> UpdateResult:
    """Update ``root`` with ``method``; ``backup_name`` names the backup folder."""
    check_installation_root(root)
    backup_folder = root / BACKUP_DIRECTORY / backup_name
    if method == "git-pull":
        return pull_with_git(root, _require_git(git))
    if method == "git-convert":
        return convert_to_git(root, _require_git(git), backup_folder, repository_url)
    return update_from_archive(root, backup_folder, downloader or download)


def pull_with_git(root: Path, git: str) -> UpdateResult:
    """Fast-forward an existing checkout; refuse if tracked files are modified."""
    status = _git(git, root, "status", "--porcelain", "--untracked-files=no")
    if status.strip():
        raise UpdateError(
            "The MyFEM folder has local changes to tracked files. Commit or "
            "discard them first:\n\n" + status.strip()
        )
    before = _git(git, root, "rev-parse", "HEAD").strip()
    output = _git(git, root, "pull", "--ff-only")
    after = _git(git, root, "rev-parse", "HEAD").strip()
    changed = (
        _git(git, root, "diff", "--name-only", before, after).splitlines()
        if before != after
        else []
    )
    return UpdateResult("git-pull", changed, None, output.strip())


def convert_to_git(
    root: Path, git: str, backup_folder: Path, repository_url: str = REPOSITORY_URL
) -> UpdateResult:
    """Turn a copied MyFEM folder into a checkout of ``repository_url``."""
    git_folder = root / ".git"
    if git_folder.exists():
        raise UpdateError(f"{root} is already a Git checkout.")
    try:
        _git(git, root, "init", "--quiet", f"--initial-branch={BRANCH}")
        _git(git, root, "remote", "add", "origin", repository_url)
        _git(git, root, "fetch", "--quiet", "origin", BRANCH)
        # A mixed reset sets the branch and index but leaves the files alone.
        _git(git, root, "reset", "--quiet", "--mixed", f"origin/{BRANCH}")
        _git(git, root, "branch", "--quiet", f"--set-upstream-to=origin/{BRANCH}")
    except UpdateError:
        # Nothing in the working tree was changed yet: leave the folder as it was.
        shutil.rmtree(git_folder, ignore_errors=True)
        raise
    differing = _git(git, root, "diff", "--name-only", "-z").split("\0")
    differing = [name for name in differing if name]
    existing = [name for name in differing if (root / name).is_file()]
    _backup(root, existing, backup_folder)
    if differing:
        _git(git, root, "checkout", "--", *differing)
    return UpdateResult(
        "git-convert",
        differing,
        backup_folder if existing else None,
        f"Converted to a Git checkout of {repository_url} ({BRANCH}).",
    )


def download(url: str = ARCHIVE_URL) -> bytes:
    """Download ``url`` and return its bytes."""
    request = urllib.request.Request(url, headers={"User-Agent": "MyFEM-updater"})
    try:
        with urllib.request.urlopen(request, timeout=_TIMEOUT_SECONDS) as response:
            return response.read()
    except OSError as error:
        raise UpdateError(f"Could not download {url}: {error}") from error


def update_from_archive(
    root: Path, backup_folder: Path, downloader: Downloader = download
) -> UpdateResult:
    """Write every file of the GitHub archive that differs from ``root``."""
    files = _archive_files(downloader(ARCHIVE_URL))
    changed: list[str] = []
    replaced: list[str] = []
    for relative, content in files.items():
        target = root / relative
        if target.is_file():
            if target.read_bytes() == content:
                continue
            replaced.append(relative)
        changed.append(relative)
    _backup(root, replaced, backup_folder)
    for relative in changed:
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(files[relative])
    return UpdateResult(
        "download",
        changed,
        backup_folder if replaced else None,
        f"Downloaded {ARCHIVE_URL}.",
    )


def _archive_files(data: bytes) -> dict[str, bytes]:
    """Return the archive's files keyed by path below its top-level folder."""
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as error:
        raise UpdateError(
            f"The downloaded file is not a valid archive: {error}"
        ) from error
    files: dict[str, bytes] = {}
    with archive:
        for info in archive.infolist():
            if info.is_dir():
                continue
            parts = PurePosixPath(info.filename).parts
            if len(parts) < 2 or any(part in ("", ".", "..") for part in parts):
                raise UpdateError(f"Unsafe path in archive: {info.filename!r}")
            if PurePosixPath(info.filename).is_absolute() or ":" in info.filename:
                raise UpdateError(f"Unsafe path in archive: {info.filename!r}")
            files["/".join(parts[1:])] = archive.read(info)
    if "pyproject.toml" not in files:
        raise UpdateError("The downloaded archive does not contain MyFEM.")
    return files


def _backup(root: Path, relative_paths: Iterable[str], backup_folder: Path) -> None:
    for relative in relative_paths:
        target = backup_folder / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / relative, target)


def _require_git(git: str | None) -> str:
    if git is None:
        raise UpdateError("Git is not installed.")
    return git


def _git(git: str, root: Path, *arguments: str) -> str:
    environment = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    creation_flags = (
        subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0  # type: ignore[attr-defined]
    )
    try:
        completed = subprocess.run(
            [git, *arguments],
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=environment,
            timeout=_TIMEOUT_SECONDS,
            creationflags=creation_flags,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise UpdateError(f"git {' '.join(arguments)} failed: {error}") from error
    if completed.returncode != 0:
        message = (completed.stderr or completed.stdout).strip()
        raise UpdateError(f"git {' '.join(arguments)} failed:\n{message}")
    return completed.stdout
