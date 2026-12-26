<!-- AI created the file -->
[//]: # (Author: Claude Opus 5.6)
[comment]: # (Created: 2026-12-25)
<!--Last Changes:
YYYY-MM-DD HH:mm CET: Author: Changes
2026-12-25 08:44 CET: Claude Opus 5.6: Describes how the installable programs are built
2026-12-25 13:43 CET: Claude Opus 5.6: Checks the GitHub releases for a newer packed program
2026-12-25 14:44 CET: Claude Opus 5.6: Lets the packed program calculate from its window
2026-12-26 23:10 CET: Claude Opus 5.6: Prepares code signing with SignPath, and keeps files only of runs started by hand
-->

# Packaging

Builds installable programs that need neither Python, uv, nor Git.

## Build

Commit first: the last commit is packed. Start Docker, then run on Linux or in Git Bash:

```text
packaging/build-binaries.sh
```

| System | Result |
|---|---|
| Linux (such as Ubuntu 26.04) | `.deb`, `.rpm`, `.AppImage`, `.snap`, `.flatpak` |
| Windows (also needs [uv](https://docs.astral.sh/uv/)) | the same and `setup.exe` |
| Windows, only the installer | GitHub builds it too: **Actions > Windows > Run workflow** |
| macOS | not here; GitHub builds the `.dmg` files: **Actions > macOS > Run workflow** |

The files and `SHA256SUMS.txt` are written to `../MyFEM-Binary`, or to the folder given as argument.
PyInstaller cannot build for another system, so `setup.exe` needs Windows.

## Install

| File | Command |
|---|---|
| `setup.exe` | open it; no administrator rights needed |
| `.deb` | `sudo apt install ./MyFEM-….deb` |
| `.rpm` | `sudo dnf install ./MyFEM-….rpm` |
| `.AppImage` | `chmod +x MyFEM-….AppImage`, then open it |
| `.snap` | `sudo snap install --dangerous --classic ./MyFEM-….snap` |
| `.flatpak` | `flatpak install ./MyFEM-….flatpak` (loads its runtime from Flathub) |
| `.dmg` | open it and drag MyFEM into Applications |

* The programs are **not signed** yet; [code signing](../docs/code_signing.md) is prepared.
  Windows shows "Windows protected your PC": **More info > Run anyway**. macOS blocks the first start: **System Settings > Privacy & Security > Open Anyway**.
  `--dangerous` only means that the snap does not come from the store.
* Linux needs an x86-64 computer and glibc 2.35 or newer (Ubuntu 22.04, Debian 12, Fedora 36).
* **Help > Check for updates** asks GitHub for a newer release and opens its download page.
  Install the new version in the same way as the old one.
* On macOS, open `.mfs` files from within MyFEM.

## Publish a release

The update check finds a new version only if it is published as a GitHub release:

1. Raise the version (`AGENTS.md`, section 8), commit, push, and build the files.
2. On GitHub, open **Releases > Draft a new release** and create the tag `v` plus the version in
   `pyproject.toml`, such as `v0.3.2026.12.25.8.16`.
3. Attach the files of `MyFEM-Binary` and the two `.dmg` files. Keep their names.
4. Press **Publish release**. Drafts and pre-releases are not found by the update check.

Files of a finished run under **Actions** are not a release, but everybody with a GitHub
account can download them. Only runs started by hand keep their files.

## Files

| File | Purpose |
|---|---|
| `launcher.py` | starts the packed program and runs its calculation scripts |
| `check_calculation.py` | lets the packed program calculate; every build runs it |
| `myfem.spec` | describes the program folder for PyInstaller |
| `Dockerfile` | container with the build tools |
| `build-binaries.sh` | builds everything that is possible on this computer |
| `build-linux.sh` | builds the Linux packages inside the container |
| `myfem.nsi` | Windows installer |
| `../.github/workflows/macos.yml` | builds for macOS |
| `../.github/workflows/windows.yml` | builds, tests, and signs the Windows installer |
| `signpath/*.xml` | what SignPath signs |
| `install-*-mfs.*` | register the source folder instead, without packing |

The packed libraries keep their licenses, see `_internal/licenses` in the program folder.
