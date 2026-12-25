# AI created the file
# Author: Claude
# Copyright, License: GPLv3
# Created: 2026-12-15

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-15 12:00 CET: Claude: Updates MyFEM by git pull, by turning a copied
#   folder into a Git checkout, or by downloading the GitHub archive
# 2026-12-16 10:30 CET: Claude: Can force a git update over local changes or
#   local commits after backing them up
# 2026-12-22 00:10 CET: Claude Opus 5.6: Switches clones of the former Codeberg repository
#   to GitHub before fetching
# 2026-12-25 08:46 CET: Claude Opus 5.6: Explains that a packed program does not update itself
# 2026-12-25 13:43 CET: Claude Opus 5.6: Checks the GitHub releases for a newer packed program

"""Update a MyFEM installation folder from GitHub.

Three methods are supported, chosen by :func:`choose_update_method`:

* ``git-pull``: the folder is a Git checkout; fast-forward it. Local changes
  stop the update unless it is forced, which backs them up first. A clone of the
  former Codeberg repository is switched to GitHub.
* ``git-convert``: the folder was copied without ``.git`` and Git is installed;
  turn it into a checkout of the GitHub repository.
* ``download``: Git is not installed; download the branch archive and write the
  files that differ.

Files that would be overwritten with different content are first copied into a
backup folder. Files that exist only locally (models, results) are never
touched or deleted.

A packed MyFEM (``.exe``, ``.deb``, ...) cannot replace itself. :func:`latest_release`
looks for a newer version among the GitHub releases, and the user installs it.
This module does not import Qt.
"""

import io
import json
import os
import platform
import re
import shutil
import ssl
import subprocess
import sys
import tomllib
import urllib.error
import urllib.request
import zipfile
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Literal

REPOSITORY_URL = "https://github.com/JoKalliauer/MyFEM.git"
BRANCH = "main"
ARCHIVE_URL = f"https://github.com/JoKalliauer/MyFEM/archive/refs/heads/{BRANCH}.zip"
RELEASE_PAGE = "https://github.com/JoKalliauer/MyFEM/releases/latest"
RELEASE_URL = "https://api.github.com/repos/JoKalliauer/MyFEM/releases/latest"
BACKUP_DIRECTORY = "update_backup"
# Certificates of Linux distributions, which the packed Python does not all know
_CERTIFICATES = (
    "/etc/ssl/certs/ca-certificates.crt",
    "/etc/pki/ca-trust/extracted/pem/tls-ca-bundle.pem",
    "/etc/ssl/ca-bundle.pem",
    "/etc/ssl/cert.pem",
)
_TIMEOUT_SECONDS = 120
_FORMER_REPOSITORY = re.compile(
    r"(?:^|[/@])codeberg\.org[:/]JoKalliauer/MyFEM(?:\.git)?/?$", re.IGNORECASE
)

UpdateMethod = Literal["git-pull", "git-convert", "download"]
Downloader = Callable[[str], bytes]


class UpdateError(RuntimeError):
    """An update could not be carried out; the message explains why."""


class ForceableUpdateError(UpdateError):
    """Local changes or commits stop the update; ``force=True`` overrides it."""


@dataclass
class UpdateResult:
    """Summary of a finished update."""

    method: UpdateMethod
    changed_files: list[str] = field(default_factory=list)
    backup_folder: Path | None = None
    details: str = ""


@dataclass(frozen=True)
class Release:
    """A published version of the packed program."""

    version: str
    files: tuple[str, ...]


def is_packed() -> bool:
    """Return whether MyFEM runs as a packed program instead of from its source."""
    return bool(getattr(sys, "frozen", False))


def latest_release(downloader: Downloader | None = None) -> Release | None:
    """Return the newest GitHub release, or None if there is none yet."""
    try:
        data = json.loads((downloader or _download_release)(RELEASE_URL))
        return Release(
            str(data["tag_name"]).removeprefix("v"),
            tuple(str(asset["name"]) for asset in data["assets"]),
        )
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise UpdateError(f"GitHub did not answer: {error}") from error
    except OSError as error:
        raise UpdateError(f"Could not reach GitHub: {error}") from error
    except (KeyError, TypeError, ValueError) as error:
        raise UpdateError("GitHub gave an unexpected answer") from error


def is_newer(version: str, current: str) -> bool:
    """Compare versions, written as ``0.3.2026-12-25_08-16`` or ``0.3.2026.12.25.8.16``."""
    numbers = [
        tuple(int(number) for number in re.findall(r"\d+", text))
        for text in (version, current)
    ]
    return numbers[0] > numbers[1]


def matching_file(release: Release) -> str | None:
    """Return the file of a release that fits the way this MyFEM was installed."""
    if sys.platform == "win32":
        ending = "-setup.exe"
    elif sys.platform == "darwin":
        arm = platform.machine() == "arm64"
        ending = "-apple-silicon.dmg" if arm else "-intel.dmg"
    elif "APPIMAGE" in os.environ:
        ending = ".AppImage"
    elif "FLATPAK_ID" in os.environ:
        ending = ".flatpak"
    elif os.environ.get("SNAP_NAME") == "myfem":
        ending = ".snap"
    else:
        ending = ".deb" if shutil.which("dpkg") else ".rpm"
    return next((name for name in release.files if name.endswith(ending)), None)


def _download_release(url: str) -> bytes:
    context = ssl.create_default_context()
    if sys.platform == "linux":
        for file in _CERTIFICATES:
            if Path(file).is_file():
                context.load_verify_locations(file)
                break
    request = urllib.request.Request(url, headers={"User-Agent": "MyFEM-updater"})
    with urllib.request.urlopen(request, timeout=10, context=context) as response:
        return response.read()


def installation_root() -> Path:
    """Return the MyFEM folder that contains this package."""
    return Path(__file__).resolve().parents[1]


def check_installation_root(root: Path) -> None:
    """Raise UpdateError unless ``root`` is a MyFEM source folder."""
    if is_packed():
        raise UpdateError(
            "This MyFEM was installed as a finished program. Install the new version "
            "in the same way as this one."
        )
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
            f"{root} is a Git checkout. MyFEM will fetch {BRANCH} from GitHub "
            "and fast-forward to it. If files or commits were changed locally, "
            "MyFEM asks before overwriting them."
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
    force: bool = False,
) -> UpdateResult:
    """Update ``root`` with ``method``; ``backup_name`` names the backup folder.

    ``force`` only matters for ``git-pull``: local changes and commits are
    backed up and then replaced by the GitHub state.
    """
    check_installation_root(root)
    backup_folder = root / BACKUP_DIRECTORY / backup_name
    if method == "git-pull":
        return pull_with_git(
            root,
            _require_git(git),
            backup_folder,
            force,
            f"myfem-backup-{backup_name}",
            repository_url,
        )
    if method == "git-convert":
        return convert_to_git(root, _require_git(git), backup_folder, repository_url)
    return update_from_archive(root, backup_folder, downloader or download)


def pull_with_git(
    root: Path,
    git: str,
    backup_folder: Path,
    force: bool = False,
    backup_branch: str = "myfem-backup",
    repository_url: str = REPOSITORY_URL,
) -> UpdateResult:
    """Fast-forward a checkout to its upstream branch.

    Without ``force``, local changes to tracked files or local commits raise
    :class:`ForceableUpdateError`. With ``force``, changed files are copied to
    ``backup_folder``, local commits are kept on ``backup_branch``, and the
    checkout is reset to the upstream branch. Untracked files are kept unless
    the update brings a file of the same name; such files are backed up too.
    A remote that is the former Codeberg repository is changed to
    ``repository_url``; other remotes, such as forks, are kept.
    """
    switched_remote = _leave_former_repository(root, git, repository_url)
    local_changes = _names(_git(git, root, "diff", "--name-only", "-z", "HEAD"))
    _git(git, root, "fetch", "--quiet")
    upstream = _git(git, root, "rev-parse", "@{upstream}").strip()
    before = _git(git, root, "rev-parse", "HEAD").strip()
    diverged = not _git_succeeds(
        git, root, "merge-base", "--is-ancestor", before, upstream
    )
    incoming = _names(_git(git, root, "diff", "--name-only", "-z", before, upstream))
    untracked = set(_names(_git(git, root, "ls-files", "--others", "-z")))
    clashes = [n for n in incoming if n in untracked and (root / n).is_file()]
    if not force and (local_changes or clashes or diverged):
        problems = []
        if local_changes or clashes:
            problems.append(
                "Files that would be overwritten:\n"
                + "\n".join(f"  {n}" for n in local_changes + clashes)
            )
        if diverged:
            problems.append("The folder contains commits that are not on GitHub.")
        raise ForceableUpdateError("\n\n".join(problems))

    overwritten = [n for n in local_changes if (root / n).is_file()] + clashes
    _backup(root, overwritten, backup_folder)
    details = []
    if switched_remote:
        details.append(f"Remote '{switched_remote}' now points to {repository_url}.")
    if diverged:
        _git(git, root, "branch", "--force", backup_branch, before)
        details.append(f"Local commits were kept on branch '{backup_branch}'.")
    if force:
        _git(git, root, "reset", "--quiet", "--hard", upstream)
    else:
        _git(git, root, "merge", "--quiet", "--ff-only", upstream)
    details.insert(0, f"Updated to {upstream[:7]}.")
    changed = sorted(set(incoming) | set(local_changes))
    return UpdateResult(
        "git-pull",
        changed,
        backup_folder if overwritten else None,
        " ".join(details),
    )


def _leave_former_repository(root: Path, git: str, repository_url: str) -> str | None:
    """Point the current branch's remote away from Codeberg; return its name."""
    branch = _run_git(git, root, "symbolic-ref", "--short", "HEAD").stdout.strip()
    remote = _run_git(
        git, root, "config", "--get", f"branch.{branch}.remote"
    ).stdout.strip()
    url = _run_git(git, root, "config", "--get", f"remote.{remote}.url").stdout.strip()
    if not _FORMER_REPOSITORY.search(url):
        return None
    _git(git, root, "remote", "set-url", remote, repository_url)
    return remote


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


def _names(output: str) -> list[str]:
    return [name for name in output.split("\0") if name]


def _require_git(git: str | None) -> str:
    if git is None:
        raise UpdateError("Git is not installed.")
    return git


def _git(git: str, root: Path, *arguments: str) -> str:
    completed = _run_git(git, root, *arguments)
    if completed.returncode != 0:
        message = (completed.stderr or completed.stdout).strip()
        raise UpdateError(f"git {' '.join(arguments)} failed:\n{message}")
    return completed.stdout


def _git_succeeds(git: str, root: Path, *arguments: str) -> bool:
    return _run_git(git, root, *arguments).returncode == 0


def _run_git(git: str, root: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    environment = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    creation_flags = (
        subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0  # type: ignore[attr-defined]
    )
    try:
        return subprocess.run(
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
