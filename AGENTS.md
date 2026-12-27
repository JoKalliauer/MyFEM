<!-- AI created the file -->
[//]: # (Author: claude.ai, Copilot, Johannes Kalliauer)
[comment]: # (Created: 2026-11-22)
<!--Last Changes:
YYYY-MM-DD HH:mmCEST: Author:      Changes
2026-12-03 21:50 CET: gemma4:12b (local): Comprehensive documentation updates including initial draft, minor corrections, native Pynite x-z coordinates for 2D models, 2D reference and model plane set to x-z, .mfs workflow documented with concise change logs, format-version approval and patch rules clarified, early-stage breaking changes and beam format clarified, coordinated date-based application and format versions defined, F1 command-help requirement for the GUI added
2026-12-05 19:45 CET: Copilot: Updates project guidance for the confirmed 0.3.2026 3D model format
2026-12-22 19:50 CET: Claude Opus 5.6: Uses one version for MyFEM and the model format
2026-12-23 22:33 CET: Claude Opus 5.6: Adds snow and wind directions of distributed loads
2026-12-25 04:11 CET: Claude Opus 5.6: Forbids decompiling and disassembling other programs
2026-12-25 20:41 CET: Claude Opus 5.6: Lists three separate solvers, IQ100 upon request
2026-12-27 00:32 CET: Claude Opus 5.6: Describes the header comments of Markdown files
2026-12-27 10:35 CET: Claude Opus 5.6: Describes the real architecture and layout: the script is the model; drops steps that are done
2026-12-27 11:20 CET: Claude Opus 5.6: Adds the support tool
-->

# AGENTS.md: Instructions for AI coding assistants

This file is read at the start of every session. Follow it unless the human maintainer explicitly overrides it in the current conversation. If a rule here conflicts with a request, say so and ask before proceeding.

## 1. Project summary

MyFEM is open-source 3D structural beam analysis with a desktop GUI, intended to make structural analysis freely accessible, transparent and easy to reproduce. Solvers: PyNiteFEA (default), the analytical solver of MyFEM, and IQ100 through an extension that is available upon request.

Target platforms: **Linux, Windows (native) and WSL (WSLg).** Everything must work on all three. GitHub also builds `.dmg` files for macOS, but macOS is not officially tested.

## 2. Language

* All code, identifiers, comments, docstrings, commit messages, issue text and documentation are written in **English**.
* Do not introduce German identifiers. If you find some, translate them (and mention it in the file's change log).

## 3. Tech stack (decided)

| Task | Library |
|---|---|
| GUI | PySide6 (Qt Widgets) |
| 2D editor and diagrams (N/V/M etc.) | `QGraphicsView` / `QGraphicsScene` |
| 3D view (later) | PyVista + pyvistaqt |
| Solvers | PyNiteFEA, analytical (MyFEM), IQ100 (extension, upon request) |
| Model files | JSON (`.mfs` command source) |
| Configuration | see section 9 |
| Undo/redo | undo of the script editor (`QPlainTextEdit`) |
| Tests | pytest |
| Lint/format | ruff |
| Environment | uv (`pyproject.toml` + `uv.lock`) |
| Deployment | PyInstaller, see `packaging/README.md` |

Do **not** add other GUI toolkits (PyQt, wxPython, Tk, GTK, Dear PyGui, Electron/Tauri, browser/web frontends, Streamlit/Gradio/Kivy). Do not add new dependencies without asking; justify any proposal in one sentence.

## 4. Portability rules

* Use `pathlib.Path` for all paths. Never build paths with string concatenation or hard-coded separators.
* No shell-specific calls (`os.system`, `subprocess` with `bash`, `source`, `~` expansion by shell). If a subprocess is unavoidable, pass an argument list, never `shell=True`.
* Read and write text files with an explicit `encoding="utf-8"`.
* Use `uv sync` and `uv run ...` in all documentation. Do not tell users to activate a venv.
* Do not rely on case-sensitive file names or on Linux-only behavior.
* Qt on WSLg may need `libxcb-cursor0`; mention this in the docs, do not work around it in code.

## 5. Architecture

```
GUI (PySide6)  ->  .mfs script  ->  JSON model  ->  solver  ->  .out file  ->  GUI
```

1. **Only `myfem/gui/` imports Qt.** All other modules must be testable with plain pytest and no display, and must not import `myfem.gui`.
2. **The `.mfs` script is the model.** The GUI changes only the text of the script; `myfem/script.py` compiles it to the JSON model. So undo and redo are those of the script editor. Make each user action one undo step.
3. After each change of the script, the canvas gets the newly compiled model and redraws. The canvas never changes the model; it only sends signals such as `node_position_clicked`.
4. Only `myfem/pynite_export.py`, the scripts that it generates, and `myfem/stiffness.py` know PyNite's API and its axis conventions (see section 7).

Layout:

```
myfem/
  script.py             # compiles .mfs to JSON
  structural_options.py # validation of the optional model fields
  versioning.py         # version of MyFEM and of the model format
  pynite_export.py      # PyNite, writes and runs the .py file
  analytic.py           # analytical solver
  large_deformation.py  # third-order theory
  *_results.py          # read the .out file
  *_export.py, *_import.py  # files of other programs
  gui/                  # PySide6 only: window, canvas, dialogs
converter/              # SOFiSTiK export, a project of its own
packaging/              # installable programs
docs/                   # manuals of .mfs and JSON, conventions
tests/
  reference/            # reference cases with known analytical solutions
```

## 6. Interaction concept

| | 3D model canvas |
|---|---|
| Create node | click in the selected x-z or x-y projection (grid snapping); edit x, y, and z in a dialog |
| Move node | edit coordinates in a dialog |
| Create beam | click node after node; a thin line previews the next beam, a right-click starts at another place |
| Create support | click nodes or empty places first, then set the support in a dialog; Ctrl+click or a frame for several |
| Selection | click a node or beam |
| Technology | QGraphicsView |

* The canvas projects the 3D model onto either x-z (x right, z down) or x-y (x right, y up).
* Canvas-created x-z nodes start with `y = 0`; x-y nodes start with `z = 0`. The off-plane coordinate remains editable.
* Supports expose all six degrees of freedom. Nodal and beam point loads expose all three global force and moment axes; distributed beam loads expose the three global force axes, optionally per projected length (snow), and the local axes perpendicular to the beam (wind). For 2D models, dialogs offer only the local axis in the plane.
* **F1** shows the manual page of the `.mfs` command on the current line of the script or in the command field, otherwise the command overview. It opens in a window of its own and does not replace the canvas.

## 7. Units, axes, conventions

* **All internal data and all files use SI units**: meter (m), newton (N), pascal (Pa), kilogram (kg), second (s), radian (rad).
* The model file contains a `"units": "SI"` field so future unit systems can be distinguished.
* **All models are 3D**: nodes have `x, y, z` and JSON uses `"dimension": 3`. The GUI projection is `"view_plane": "xz"` (x right, z down) or `"view_plane": "xy"` (x right, y up). The selected projection does not restrict off-plane coordinates.
* Coordinates and loads use global axes directly; the selected view only affects how the canvas projects them. PyNite integration must be covered by tests.
* Document the sign conventions (axial force, shear, moment, rotation direction, local beam axes) in `docs/conventions.md` and keep it in sync with the code. Never change a sign convention silently.
* Default local axis rule for beams: derived from beam direction and global Z; document the special case of vertical beams.

## 8. Model file format

* JSON, UTF-8, one top-level object with `"format_version"`, `"units"`, `"dimension"`, `"view_plane"`, `"materials"`, `"sections"`, `"nodes"`, `"beams"`, `"supports"`, `"loads"`, and `"load_combinations"`.
* While the project is in early development, older model files do not need to remain loadable.
* MyFEM and its model format have the same version, including the date suffix. When it changes, update `FORMAT_VERSION` in `myfem/versioning.py`, `version` in `pyproject.toml` (then run `uv lock`), and `docs/json/format_version.md` together.
* During version base `0.3`, use this date-based hierarchy: `0.3`, `0.3.YYYY`, `0.3.YYYY-MM`, `0.3.YYYY-MM-DD`, `0.3.YYYY-MM-DD_HH`, `0.3.YYYY-MM-DD_HH-mm`. Add precision as needed, with at most one new version per minute. When an earlier date/time component changes, omit all later components.
* JSON `"format_version"` values use that canonical string form. Keep accepting the existing numeric `0.3` value; write new files with the canonical string. In `pyproject.toml`, encode the same package version as PEP 440 dotted numeric components (for example, canonical `0.3.2026-12-05_19-45` is stored as `0.3.2026.12.05.19.45`) and display the canonical form in the GUI.
* A breaking model-format change must increment the major/minor base (for example, `0.3` to `0.4`) and must be actively requested or explicitly confirmed by the maintainer before implementation. Do not decrease or reuse a version.
* Validate on load (JSON Schema or explicit checks) and fail with clear, specific error messages.
* Use stable string IDs for nodes and beams, not list indices.
* Write deterministic output (sorted keys, fixed indentation) so files diff cleanly in Git.
* `.mfs` is the line-oriented, human-readable MyFEM command script. Parse it as MyFEM commands; never execute it as Python. The script compiler generates the corresponding JSON model.
* The GUI's **Calculate** action saves the `.mfs`, generates same-basename `.json` and `.py` files, runs the chosen solver (PyNite by default), and saves its output as same-basename `.out`.
* Keep the generated `.py` runnable with the project's PyNite environment. Report calculation failures clearly; do not present partial output as a successful result.

## 9. Configuration

Configuration (user preferences, not model data) uses **TOML** read with `tomllib` from the standard library, unless the maintainer decides on YAML. Do not add a YAML dependency without asking. Model data is never stored in the config file.

## 10. Testing and verification

* Write pytest tests for model, io and solver **before** building GUI features on top of them.
* Reference cases with known analytical solutions (for GA=\infty, EA=\infty, and geometric linear and material linear), e.g.:
  * simply supported beam with uniform load q, span L: `M_max = q*L^2/8`, `delta_max = 5*q*L^4/(384*E*I)`
  * cantilever with end load P: `M_max = P*L`, `delta = P*L^3/(3*E*I)`
  * two-span continuous beam
  * a spatial frame with torsion (once 3D is implemented)
* Do not "fix" a failing reference test by changing the expected value without explaining the analytical reason.
* GUI tests: keep them few and use `pytest-qt` with the offscreen platform (`QT_QPA_PLATFORM=offscreen`, set from Python/conftest, not from the shell).
* Before finishing a task run: `uv run ruff check`, `uv run ruff format`, `uv run pytest`.

## 11. Working style

* Work in **small vertical slices**; one logical change per commit, tests green before the next step.
* Do not refactor unrelated code. Do not rename or move files without being asked.
* Prefer simple, readable code with type hints. Keep functions short, docstrings for public API.
* If a requirement is ambiguous (sign convention, unit, behavior), ask instead of guessing.
* Never invent PyNite API. If unsure, check the installed version's source or documentation.

## 12. Declaration rules (AI usage, from README.md)

Every file declares AI usage at the top:

1. `This file is created without AI`
2. `AI helped creating the file` (more than 50% by a human; AI may add comments, translate, improve structure or runtime)
3. `AI created the file` (at least some parts, maybe everything, by AI)

Every file also gets an author line, a creation date and a change log in the header (see the README.md: `Author`, `Created`, `Last Changes` with `YYYY-MM-DD HH:mm CET: Author: Changes`).

* When you create a file, add the header with the correct category (normally category 3 unless a human wrote most of it).
* In Markdown files, a `[comment]: # (...)` line must end on the same line, otherwise GitHub shows it. Put the change list in one `<!--Last Changes: ... -->` block, as in `README.md`.
* When you edit a file, update its change log for meaningful changes and **upgrade the category** if your share makes the old one untrue.
* Files that cannot hold comments (e.g. JSON) do not add a declaration.
* Keep `Last Changes` concise: about 10 entries maximum. Record meaningful changes, not every edit. Group minor edits with the latest or next meaningful entry; remove older, well-established entries when Git history is sufficient.

## 13. Safety and liability

This is structural engineering software. Results must be independently verified by a qualified person. Do not weaken validation or hide warnings to make a calculation "succeed". Keep the "no warranty, results must be checked" notice in the README. Report solver warnings (unstable structure, singular matrix) clearly to the user.

## 14. License

Default license is GPLv3 (the license may still change; do not hard-code license assumptions in code). Respect the exceptions documented in the README for files under `not_GPLv3/`. Do not copy code from other projects without checking license compatibility and recording the source.

**Never decompile or disassemble other programs** (EXE, DLL, or similar), not even to support their file formats. Learn formats only from documentation and by comparing files that the program reads or writes.
