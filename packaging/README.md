<!-- AI created the file -->
[//]: # (Author: Claude Opus 5.6)
[comment]: # (Created: 2026-12-25
Last Changes:
YYYY-MM-DD HH:mm CET: Author: Changes
2026-12-25 08:44 CET: Claude Opus 5.6: Describes how the installable programs are built
)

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

* The programs are **not signed**. Windows shows "Windows protected your PC": **More info > Run
  anyway**. macOS blocks the first start: **System Settings > Privacy & Security > Open Anyway**.
  `--dangerous` only means that the snap does not come from the store.
* Linux needs an x86-64 computer and glibc 2.35 or newer (Ubuntu 22.04, Debian 12, Fedora 36).
* Update by installing the new version. **Help > Update instructions** works only for the source folder.
* On macOS, open `.mfs` files from within MyFEM.

## Files

| File | Purpose |
|---|---|
| `launcher.py` | starts the packed program and runs its calculation scripts |
| `myfem.spec` | describes the program folder for PyInstaller |
| `Dockerfile` | container with the build tools |
| `build-binaries.sh` | builds everything that is possible on this computer |
| `build-linux.sh` | builds the Linux packages inside the container |
| `myfem.nsi` | Windows installer |
| `../.github/workflows/macos.yml` | builds for macOS |
| `install-*-mfs.*` | register the source folder instead, without packing |

The packed libraries keep their licenses, see `_internal/licenses` in the program folder.
