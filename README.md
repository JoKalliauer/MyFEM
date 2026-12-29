<!-- AI helped creating the file -->
[comment]: # (Author: Johannes Kalliauer, ChatGPT, Claude, Copilot)
[//]: # (Created: 2026-11-20)
<!--Last Changes:
YYYY-MM-DD HH:mmCEST: Author:      Changes
2026-11-25 00:01 CET: Copilot: Documented GUI help instructions menu
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented default sections and loads, Ubuntu file association and manuals; removed obsolete manual and outdated model-entry details
2026-12-06 14:57 CET: Copilot: Documented version 0.3 with 3D projections, private maintenance, educational scope, safety limits, and GPLv3 usage terms
2026-12-10 18:05 CET: Johannes Kalliauer: Fixed header comments for GitHub rendering
2026-12-15 12:00 CET: Claude: Documented the SOFiSTiK export, git clone, uv/Git setup, moving to other computers, and Update now
2026-12-22 02:26 CET: Claude Opus 5.6: Moved the project back from Codeberg to GitHub, because Codeberg does not accept mostly AI-written projects; documented the Analysis menu
2026-12-23 22:43 CET: Claude Opus 5.6: Shows screenshots; documented the exports to ConDim, INCA2, and IQ 100, profiles, and printing
2026-12-25 22:00 CET: Claude Opus 5.6: Lists three separate solvers, IQ100 upon request; documented envelopes, extensions, springs, and natural frequencies
2026-12-26 20:37 CET: Claude Opus 5.6: Puts the simple GUI for plane frames first; links a comparison with other programs; documented model IQ100, STIFF files, and third-order theory
2026-12-26 23:56 CET: Claude Opus 5.6: Adds the code signing policy; calculates live like IQ 100 only in the plane if IQ 100 is chosen
2026-12-27 10:15 CET: Claude Opus 5.6: Draws beams one after the other until a right-click
2026-12-27 10:35 CET: Claude Opus 5.6: Corrects the version rule and the Ubuntu installer; there is no YAML format
2026-12-27 11:20 CET: Claude Opus 5.6: Documents choosing supports on the canvas, zooming to a window, the calculator, and restoring after a crash
2026-12-27 15:14 CET: Claude Opus 5.6: Documents the exchange of files with Abaqus
2026-12-29 01:14 CET: Claude Opus 5.6: Documents beams and loads that are switched off
2026-12-29 01:15 CET: Claude Opus 5.6: Documents the import of nodes and beams from a table
-->

# MyFEM
**A very simple GUI for plane frames, beams, and trusses**: draw nodes and beams with the mouse, add
supports and loads, press **Calculate**, and see N, V, M, the deflection, and the reactions in the
drawing. There is no mesh to make, and N, V, M, and the reactions need no material or cross section; without
them, MyFEM assumes the same one for all beams.

**Numerical or analytical calculation**: MyFEM calculates with finite elements (PyNite), or solves the
differential equations of the beams exactly and writes the
[formulas of N, V, M, and the deflection](./docs/mfs/analysis.md#analytical-solver), such as
`My = 30*s - 5*s^2`. The analytical calculation needs a material and a cross section. Choose the solver in
**Settings > Preferences**.

MyFEM is open source and runs on Linux, Windows, and WSL. It makes structural analysis freely
accessible, transparent, and reproducible. 2D is the default; the same GUI and scripts also handle
spatial frames.

## Screenshots

| | |
|---|---|
| ![Moment diagram of a beam](docs/screenshots/beam_moment.png) Moments and reactions | ![Axial forces of a truss](docs/screenshots/truss_axial.png) Axial forces of a truss |
| ![Collapse mechanism of a frame](docs/screenshots/plastic_hinges.png) Plastic hinges and collapse load | ![Cross-section dialog](docs/screenshots/section_dialog.png) Cross sections from shapes |

[More screenshots and their models](docs/screenshots/README.md)

## Aim and Scope
There exists a [German Scratchpad](https://github.com/JoKalliauer/MyFEM/blob/main/Developer_Scratchpad/Shedule_german.md) for Developers

[Comparison with other programs](docs/comparison.md)

## Structure
```
                 MyFEM
                   |
          +--------+--------+
          |                 |
       GUI (Qt)         file-format
          |               .mfs/JSON
          |                 |
          +--------+--------+
                   |
              FEM-Modell
                   |
      +------------+------------+
      |            |            |
    PyNite     Analytical     IQ100
  (default)     (MyFEM)   (upon request)
      |            |            |
      +------------+------------+
                   |
                Results
                   |
             GUI / Export
```

There are three separate solvers, chosen in **Settings > Preferences > Solver**:

* **PyNite** is the default. It uses finite elements.
* The [analytical solver](./docs/mfs/analysis.md#analytical-solver) of MyFEM needs no finite
  elements and writes the formulas of the internal forces.
* **IQ100** calculates plane frames through an [extension](#extensions), which
  is available upon request. It needs Windows and an installed IQ100. It does not check buckling
  out of the plane, and neither does the preview while drawing if IQ100 is chosen.

## Installation

This installs MyFEM from its source code. Installable programs for Windows, Linux, and macOS that
need neither Python nor Git can be built as described in [packaging](./packaging/README.md).
Uninstall the Windows program in **Settings > Apps > Installed apps**.

MyFEM needs [Git](https://git-scm.com/) and
[uv](https://docs.astral.sh/uv/getting-started/installation/). Python does not
need to be installed: uv is a standalone program and downloads the required
Python version automatically if no suitable one is found.

### 1. Install Git and uv (once per computer)

Ubuntu / WSL:

```shell
sudo apt install git curl
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Windows (PowerShell):

```powershell
winget install --id Git.Git -e
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Open a new terminal afterwards so that `uv` is found.

### 2. Get MyFEM and its dependencies

```shell
git clone https://github.com/JoKalliauer/MyFEM.git
cd MyFEM
uv sync
```

The same commands work on Linux, Windows, and WSL. Update an existing clone
with `git pull` followed by `uv sync`.

Alternatively, use **Help > Update instructions... > Update now** in the GUI. In
a Git clone it fast-forwards to GitHub (clones of the
former Codeberg repository are switched to GitHub first); if files or commits were changed
locally, it asks whether to force the update (changed files are backed up,
local commits are kept on a `myfem-backup-...` branch). A copied folder without `.git` is
turned into a Git clone if Git is installed; otherwise the files are downloaded
from GitHub. Files that would be overwritten are copied to `update_backup/`
first; model files and other local files are left untouched. Restart MyFEM
afterwards; `uv run` installs new dependencies on start.

### Moving MyFEM to another computer

Clone it there again, or copy the folder. The `.venv` folder does not need to be
copied; `uv sync` recreates it. If `.venv` is copied anyway, start MyFEM only
through `uv run` (or `run_myfem.sh` / `run_myfem.bat`), which repairs the
environment automatically. Do not run programs from `.venv` directly in a copy:
they may still use the code of the original folder. If anything misbehaves,
delete `.venv` and run `uv sync` again. Model files (`.mfs`, `.json`, `.dat`)
can be copied freely.


## Code signing policy

The Windows program is not signed yet. The [code signing policy](docs/code_signing.md) names who
may sign it and says which data MyFEM transfers.

## Start the GUI

After `uv sync`, start the GUI from the repository root:

```shell
uv run myfem
```

Alternatively, use `run_myfem.bat` on Windows or `./run_myfem.sh` on Linux/WSL.

## Using the GUI

The toolbar provides **New**, **Open**, **Save**, **Undo**, **Redo**, **Select**, **Node**, **Beam**,
**Support**, **Load**, and **Calculate**. Load opens a dialog for nodal loads,
point loads on a beam, or distributed beam loads. Nodal and beam point loads
support all three global force axes and all three global moment axes. Distributed
loads support the three global force axes, [snow per projected
length](./docs/mfs/load.md#snow-load-per-projected-length), and [wind perpendicular to
the beam](./docs/mfs/load.md#wind-load-perpendicular-to-the-beam); PyNite does not
support distributed moments. The Help menu contains
GUI instructions, version, and update information. Left-click **Node** or
**Beam** to enter it graphically; right-click to use its coordinate or endpoint
dialog. The **Beam** tool connects node after node, and a thin line shows the next beam;
right-click on the canvas to start at another place.
**Support** works in the same way: click a node, or an empty place to create a node with its
support, and then set the support. Ctrl+click several places, or drag a frame around nodes, to give
all of them the same support; a right-click or Enter continues. **Select** in the dialog leads
back to the canvas to choose other nodes. Press
**Esc**, or click the mouse pointer icon, to return to Select mode. Scroll the mouse wheel to zoom the canvas,
drag with the middle button to move it, and double-click the middle button to show the
whole model. Near a node, a click selects the node rather than a beam or load.
Click a node, beam, or support to select it;
the selected object is highlighted. Double-click to edit it. Node coordinates,
beam endpoints and material/section references, and support restraints can be
edited; support dialogs expose all six translational and rotational restraints, or only
the three in the drawing plane for a [2D model](./docs/mfs/model.md), which is the default.
Changes remain recorded in the `.mfs` script. Choose the x-z or x-y
canvas projection with the `.mfs` model declaration. Off-plane node coordinates
remain editable in the node dialog. On WSLg, Qt may require `libxcb-cursor0`.
When a node is added in the interior of a beam, MyFEM asks whether to split
that beam, with **Yes** before **No**. The split preserves its material,
section, distributed and point loads, and finds unused child beam IDs. Right-click a
node to edit it, delete it, or edit its support (or add one if absent).
Deleting a node also removes connected beams, their loads, nodal loads, and any
support at the node.

On the first save of a new GUI model, the `.mfs` file receives version/date
comments and, unless it is declared, `model 2D xz x=right z=down` at the top (`3D` if the model leaves the plane). [`model RuckZuck`](./docs/mfs/model.md#ruckzuck) and [`model IQ100`](./docs/mfs/model.md#iq100) take over the settings of these programs. This metadata is not
added when saving an opened script. The save dialog suggests
`MyFEM-Model-YYYY-MM-DD_HH_mm.mfs`, using the local date and time.

To compare variants, right-click a beam or load and choose **Switch off**. It stays in the script with
[`active=false`](./docs/mfs/beam.md#switching-beams-off) and in the drawing in gray, but MyFEM
calculates without it. The status bar shows how much is switched off.

For a truss, make its nodes [hinges](./docs/mfs/node.md#hinged-nodes): select them, right-click
one, and choose **Hinge**. Beam dialogs offer end releases (hinges), [rigid beams](./docs/mfs/beam.md#rigid-beams)
(EA, GA, or EI = ∞, with the analytical solver), and tension- or compression-only
behavior. Support dialogs offer a spring stiffness for each free direction and a
prescribed displacement for each restrained one. **Edit > Springs between nodes** couples two
nodes by [springs](./docs/mfs/spring.md). Beams can have [springs](./docs/mfs/beam.md#springs-at-the-beam-ends) or an
[offset](./docs/mfs/beam.md#offsets-eccentric-connections) at their ends. Supports can also be
[inclined](./docs/mfs/support.md#inclined-supports). **Load** can add the
self-weight of all beams. **Analysis > Second-order theory** switches
between first- and second-order theory, and **Analysis > Third-order theory** to
[large deformations](./docs/mfs/analysis.md#third-order). **Analysis > Buckling analysis** calculates
critical load factors, buckling shapes, and buckling lengths, including lateral-torsional
buckling; choose the displayed shape in the toolbar. **Analysis > Imperfections**
adds [sway, bow, or buckling-shape imperfections](./docs/mfs/imperfection.md). See the [`analysis` manual](./docs/mfs/analysis.md) for the limits.
**Analysis > Stresses and deflections** compares [normal stresses](./docs/mfs/design.md) with `f_y`,
and deflections with a limit such as L/300. The design by EN 1992 to EN 1995 needs an
[extension](#extensions).

Loads can also be [temperature changes and prestress](./docs/mfs/load.md#load-temperature),
and beams can have an [elastic bedding](./docs/mfs/beam.md#elastic-bedding) or a
[varying cross section](./docs/mfs/beam.md#varying-cross-sections).
Beams can also [deform in shear](./docs/mfs/section.md#shear-deformation).
**Analysis > Plastic hinge analysis** calculates
[plastic hinges and the collapse load](./docs/mfs/analysis.md#plastic-hinges-and-collapse-load).
**Analysis > Natural frequencies** calculates [frequencies, modal masses, and shapes](./docs/mfs/analysis.md#natural-frequencies) of free vibration.
**Settings > Preferences > Solver** sets the solver of all models that do not name one. The
analytical solver calculates [exactly and with formulas](./docs/mfs/analysis.md#analytical-solver).
**Settings > Preferences > Elements of PyNite** [refines the calculation](./docs/mfs/analysis.md#number-of-elements).
**Settings > Preferences > Load combinations** can calculate only the last load combination of the script, which
is faster for a file with many load steps. By default, MyFEM calculates all. Others can be more unfavourable, so
MyFEM names the one that it calculated, and design checks and exports that need results still calculate all.
Envelopes and construction stages are always calculated.
**Analysis > Influence lines** shows the [effect of a moving load](./docs/mfs/influence.md),
and **Analysis > Stiffness matrix** shows the stiffness matrix of a beam. If the
structure is a [mechanism](./docs/mfs/analysis.md#mechanisms), Calculate draws how it can move.

**Edit > Generate structure** adds a continuous beam, a frame with bays and storeys, a
frame with a pitched roof, or a truss, with continuous chords or hinged nodes. Write equal lengths as `3*5` and separate
different ones by `;`. Structures connect to nodes that already exist at the same place.

**Settings > Preferences** sets the font and size of the script window. If the chosen font is
missing, MyFEM uses the best existing one and shows its name. **Settings > Extensions > Fonts**
downloads the free fonts Liberation Mono and DejaVu Sans Mono for MyFEM; this works the same on Linux,
Windows, and macOS.

The **calculator** in the toolbar opens [Qalculate!](https://qalculate.github.io) if it is
installed, and otherwise the calculator of the system. **Settings > Extensions > Calculator** installs
the free Qalculate!: on Windows as a download only for MyFEM, on Linux and macOS with the package
manager, which can ask for an administrator password. The Flatpak of MyFEM cannot open other programs.

If MyFEM or the computer crashes, the next start offers to **restore unsaved changes**. MyFEM keeps
a copy of the unsaved script in the folder of its settings and deletes it when you save or discard the
changes. The file of the model itself only changes when you save.

The section dialog fills in [rolled profiles](./docs/mfs/section.md#rolled-profiles)
(IPE, HEA, HEB, HEM), the material dialog common
[steel and concrete grades](./docs/mfs/material.md#catalogue).

**File > Print** (Ctrl+P) shows a preview of the whole model with the displayed results,
followed by the script. From there it can also be saved as PDF if the system offers a PDF
printer.

Ctrl+click nodes and beams, or drag a frame, to select several. From left to right, the
frame takes what lies inside completely; from right to left, also beams that it crosses.
Ctrl+A on the canvas selects all. **Delete** removes the selection. The **Edit**
menu changes the selection, or the whole model if nothing is selected:

* **Material and section** sets both for several beams at once.
* **Copy or move** by a distance, **Rotate** about an axis, or **Mirror** in a
  plane. Copies and rotations can be repeated, for example for several bays.
* A copy uses nodes that already exist at the same place, so it is connected to the
  rest. Existing beams, supports, and equal loads at shared nodes are not doubled.
* Supports, bedding, and loads can turn with the objects, keep their global
  directions, or be left out of the copy. Supports become inclined where needed.
  Bedding cannot be inclined; MyFEM then reports an error. Loads perpendicular to a
  beam always turn with it.
* **Scale** changes the distances from a fixed point, with one factor per direction.
  Loads keep their values and their relative positions on the beams.
* **Intersect beams** divides beams where they cross or touch and connects them by
  common nodes. Without this, crossing beams do not influence each other. With one
  selected beam, it is intersected with all others.
* Bow imperfections and influence lines are not copied.
* Local axes follow from the beam direction. MyFEM warns if a cross section
  therefore cannot turn with its beam.

**Edit > Background image** shows a [plan or photo behind the model](./docs/mfs/background.md);
two clicks on points with a known distance set its scale.

Number fields accept formulas such as `5*2.5^2/8`, with `+ - * / ^`, brackets, `pi`, `tau`,
`sqrt`, `sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `abs`, `rad`, and `deg`. Angles
are in radians: `3*sin(rad(30))`. Both `.` and `,` are decimal separators. The script
stores the value, not the formula. Formulas written directly in a script are kept, for
example `node N1 x=sin(pi/4) z=sqrt(2)/2`.

Angle fields start in rad; choose `°`, `gon`, or `τ` (full turns, so 0.25 τ = 100 gon)
next to the field, or another start unit in the preferences. In rad, two decimals are
enough for multiples of `pi/2`: entries from 1.57 to 1.58 become `pi/2`. Angles that
are written in a script do not snap.

The cross-section dialog calculates the properties of a rectangle, a circle, several
joined rectangles, or a polygon and draws the [shape](./docs/mfs/section.md#shapes).

After a calculation, the toolbar shows the results of one load combination. With
several combinations, choose one or the **Envelope (max/min)** of the internal forces.
**Analysis > Load combinations (EN 1990)** writes the
[combinations of EN 1990](./docs/mfs/combination.md#combinations-by-en-1990) with their factors γ and
ψ. The load dialogs have a field for the load case, such as `G`, `Q`, or `S`.
The command [`envelope`](./docs/mfs/envelope.md) finds the extreme values of any number of
loads that can act, be absent, or exclude each other, and [`train`](./docs/mfs/train.md) moves
axle loads over a bridge. Both are written in the script.
**Analysis > Construction stages** calculates a structure that is
[built, propped, and loaded step by step](./docs/mfs/stage.md).
**u** draws the deflection line; it needs a defined material and cross section. **1.2**
switches the values at the diagrams on and off. Pointing at a beam shows the values at
the nearest calculated point.

**F1** opens the manual page of the command in the current line of the script or of the
command field, and the list of all commands otherwise.

The **View** menu hides parts of the drawing: grid, axes, background image, node names,
reference fibers, supports, loads, load values, reactions and their values, and the points
and values of the diagrams. It also hides the script. MyFEM remembers the choice. Hidden
loads and supports still act; the status bar then names them. **Zoom to model** (Ctrl+0)
fits the model into the window, as after opening or importing a file, and **Zoom window**
enlarges the part in a frame that you drag.

Texts and symbols keep their size when you zoom, and texts move aside so that they do not
cover each other. If there is no room for a value at a diagram, it is left out: zoom in, or
point at the beam.

The **grid** covers the whole view, and clicks snap to it. Its lines are 0.5 m apart, and
further when you zoom out, so it also suits a bridge of 300 m. **Settings > Preferences >
Grid** sets a fixed distance instead; such a grid is hidden while it is too dense.

**Settings > Preferences** shows where the settings are stored, switches between the 2D diagrams `N`, `V`, `M` and the 3D
diagrams `N`, `Vy`, `Vz`, `T`, `My`, `Mz`, and sets how signs are shown. See the
[conventions](./docs/conventions.md#internal-forces-and-influence-lines).

## Model-entry defaults

New JSON models use a string `format_version` with base `0.3`, a 3D `dimension`
of `3`, a `view_plane` of `xz` or `xy`, and a top-level `beams` collection.
MyFEM and the model format have the same version, including its date suffix.
The canonical date suffix supports year, month, day, hour, and minute precision. Package metadata uses equivalent PEP 440 dotted numeric components.

## Ubuntu file association for `.mfs`

From the repository, register MyFEM and the `application/x-myfem-mfs` MIME
type for Ubuntu desktop environments:

```shell
uv sync
chmod +x ./packaging/install-ubuntu-mfs.sh
./packaging/install-ubuntu-mfs.sh
```

Run the installer again if MyFEM shows a generic icon in the dock or for `.mfs` files:
entries installed before 2026-12-23 do not know the icon. Then restart MyFEM.

The installer stores a desktop entry under
`~/.local/share/applications/myfem.desktop` and starts `run_myfem.sh` of this repository
with the selected file. Run the installer again after moving the repository.
Afterward, Ubuntu can open `*.mfs` files with MyFEM from Files or the
applications menu. You can also verify or change the association:

```shell
xdg-mime query default application/x-myfem-mfs
xdg-mime default myfem.desktop application/x-myfem-mfs
```

## Windows Start menu and file association for `.mfs`

From the repository, add MyFEM to the Start menu and open `*.mfs` files with it by
double-click:

```powershell
powershell -ExecutionPolicy Bypass -File packaging\install-windows-mfs.ps1
```

This applies to the current user and needs no administrator rights. Run it again after
moving the repository. If Windows still opens another program, choose MyFEM under
**Open with > Choose another app** once.

For `*.esw` files of IQ 100, MyFEM is added under **Open with** and [imports](#iq-100-import) the
file. The program that opens them by double-click does not change.

## File-format manuals

- [`.mfs` command manual](./docs/mfs/README.md)
- [MyFEM JSON manual](./docs/json/README.md)

## Reproducible model scripts

The simply supported beam example is defined by a replayable `.mfs` command
script. Compile it from the repository root with:

```shell
uv run python -m myfem.script tests/reference/simply_supported_beam/simply_supported_beam_heb300.mfs
```

By default, the JSON is written beside the script with the same base name.
An output path can be supplied as the second argument.

## SOFiSTiK TEDDY geometry converter

The converter is a separate, GUI-independent Python project in `converter/`.
Install its environment and run its independent tests with:

```shell
uv sync --project converter
uv run --project converter python -m pytest converter/tests
```

Convert a MyFEM JSON model from the terminal with:

```shell
uv run --project converter myfem-convert model.json
```

The output defaults to `model.dat`; an output path can be provided as a second
argument. The converter exports materials, sections, nodes, supports, beams,
load cases, loads, and load combinations (programs AQUA, SOFIMSHA, SOFILOAD, and
ASE); see [converter/README.md](converter/README.md) for the conventions. Check
units, local axes, supports, and loads in TEDDY, and have all results verified
independently. [Reinforced circles](docs/mfs/section.md#reinforced-circles) are exported
with their bars. The GUI offers the same export under
**File > Export > SOFiSTiK TEDDY**.

## ConDim export

**File > Export > ConDim** calculates the model and writes the extreme internal forces of
all concrete beams to a text file. Open it in [ConDim](https://condim.at) with
**Datei > Importieren von Statik-Ergebnissen**, then calculate everything with
**Berechnung > Details zu Bauteilen / Positionen > Alle aktualisieren**.

**Biaxial bending is not covered.** ConDim designs `My` and `Mz` separately; check their
combined effect yourself.

Beams with the same section and material form one `Bauteil`, named after all these beams
(cut off after 220 characters).
Its positions are the extremes over all beams and load combinations, each with the other
forces at the same place. Forces that are zero everywhere are left out.

| Section | Positions |
|---|---|
| bending about one axis | `max My`, `min My`, `max \|Vz\|`, `max N`, `min N`, `max \|T\|` (or `Mz`, `Vy`) |
| bending about both axes | a second, turned `Bauteil` with `max Mz`, `min Mz`, `max \|Vy\|` |
| circle | the resultants `max sqrt(My^2+Mz^2)` and `max sqrt(Vy^2+Vz^2)`, `max N`, `min N` |

* **Circles** have no torsion in ConDim. MyFEM leaves it out and shows its largest value.
* **[Bars of circles](docs/mfs/section.md#reinforced-circles)**: ConDim cannot read them.
  MyFEM writes their edge distance into the file and their number and area into the name of
  the `Bauteil`. Compare it with the required area.
* **Concrete** is recognized by its stiffness (`E` from 15 to 50 GPa) and weight (`rho`
  from 10 to 30 kN/m³, or 0), without `f_y`. The grade is read from a material name such
  as `C30/37`; otherwise MyFEM asks for it.
* The beams need a [shape](docs/mfs/section.md#shapes). ConDim does not support polygons.
* **Two rectangles** become a T-beam; sideways offsets are neglected, so an L becomes a T.
* **More rectangles**, such as I-sections and boxes, become a T-beam: the flange is the
  width on the compression side, the web is the narrowest width (the sum of all webs).
  The compression side depends on the sign of the moment. Negative moments therefore get
  their own `Bauteil` marked `turned`: it is upside down, and `M` and `V` change their sign.
* **Load safety factor**: MyFEM proposes 1.4 if no load combination has a factor above 1,
  and otherwise 1.
* "Bottom" (`unten`) is the local +z side for `My` and the local -y side for `Mz`: the
  lower side of a beam drawn from left to right.
* Buckling lengths are 0. MyFEM calculates them with the
  [buckling analysis](docs/mfs/analysis.md#buckling-lengths); enter them in ConDim.

## Extensions

The folder `MyFEM-extensions` is not part of this repository; the extensions are available upon
request. MyFEM looks for the folder next to its own one. **Settings > Extensions** sets another
folder and the place of each program.

| Extension | Purpose | Needs |
|---|---|---|
| **EC2** | bars, stirrups, and [crack widths](#crack-widths) of concrete by EN 1992-1-1 | nothing else |
| **EC3** | cross sections and stability of steel by EN 1993-1-1 | nothing else |
| **EC4** | steel beams with a concrete slab by EN 1994-1-1 | nothing else |
| **EC5** | cross sections and stability of timber by EN 1995-1-1 | nothing else |
| **ConDim** | bars and stirrups of concrete | Windows, ConDim |
| **INCA2** | bars of concrete, also for bending about both axes and polygons, and [crack widths](#crack-widths) | Windows, INCA2 (freeware) |
| **IQ100** | solver for plane frames | Windows, IQ100 |

* **National Annex**: EC2 to EC5 and the crack widths of INCA2 use the recommended values of the
  base documents, or the National Annex of Germany or Austria. The choice is saved with the
  model as [`design options annex=`](docs/mfs/design.md#settings-for-extensions).
* **Extensions > EC3 > Design checks** (EC4 and EC5 too) shows all checks sorted by their
  utilization, and what was not checked.
* **Extensions > EC2 > Determine reinforcement** (ConDim and INCA2 too) designs the concrete beams
  and shows the required reinforcement as a diagram and a table.
* **IQ100** is chosen in **Settings > Preferences > Solver**. IQ100 takes
  several seconds, so the live calculation uses the analytical solver, or PyNite for models that it
  cannot calculate. What IQ100 does not support, such as envelopes,
  gives an error.
* **Get...** in **Settings > Extensions** opens the download page of INCA2.

Reinforcement is designed only at a few places: both ends of the beam, the largest moment, and
the places with the forces that the exports use. For a simple beam with a uniform load, these are
both ends and the middle. The dashed lines between them are no design. At each place, all load
combinations count, but not the limits of envelopes. Smallest reinforcement (in INCA2), the shift
of the tensile force, anchorage, and deflections are not included.
The design must be verified by a qualified person.

An extension is a subfolder with a file `extension.toml`, described in
[extensions.py](myfem/extensions.py). Everybody can write one.

### Crack widths

EC2 and INCA2 calculate crack widths directly by EN 1992-1-1, 7.3.4. The dialog asks for

* the **combination**: EN 1992-1-1 uses the quasi-permanent one for reinforced concrete. MyFEM
  proposes the quasi-permanent combinations `QP` of EN 1990, otherwise all combinations without
  a factor above 1. The load safety factor does not apply.
* the **bar diameter**, and the **existing bars**: as many whole bars as required, a spacing, or
  an area. Spacing and area apply to both sides of all beams, even if more is required.

The strains are those of the cracked section with elastic materials, without tension in the
concrete and without creep, for long-term load (`kt = 0.4`) and ribbed bars. The cover is the edge
distance minus half the diameter, and all bars of a side are in one row. There is no crack width
for circles, bending about both axes, and an inclined neutral axis; the table names the reason.

## INCA2 export

**File > Export > INCA2** calculates the model and writes one `.inc` file for each cross
section and material. Open it in [INCA2](https://www.u-pfeiffer.de/inca2/inca2-09.html)
with **Datei > Öffnen**. It contains

* the cross section with its [shape](docs/mfs/section.md#shapes), and the bars of
  [reinforced circles](docs/mfs/section.md#reinforced-circles). Add other reinforcement in
  INCA2.
* one load case (`LF`) for each extreme force over all beams and load combinations:
  `max My`, `min My`, `max Mz`, `min Mz`, `max sqrt(My²+Mz²)`, `max N`, and `min N`, each
  with the other forces at the same place. Biaxial bending is therefore covered. Equal load
  cases are written once, and MyFEM shows which one is which. INCA2 cannot store their names.
* design values of the materials. Concrete has the parabola-rectangle curve of EN 1992-1-1
  with 1.5 and `alpha_cc` (1.0, or 0.85 in Germany), reinforcement an ideally plastic curve
  with 1.15 and a strain limit of 25 per mille. Steel sections need `f_y`; it is used
  without a partial safety factor, and the strains are limited to 25 per mille.

All forces refer to the centroid of the concrete section and are multiplied by the load
safety factor, with the same proposal as for ConDim. `N` (tension positive), `My`, and `Mz`
have the same signs in both programs. INCA2 looks at the section from the end of the beam,
so it appears mirrored compared to the drawing in MyFEM.

Shear and torsion are not exported. Circles become polygons with 72 corners and the same
area. Polygons with more than 99 corners are left out, because INCA2 rejects them.

## RuckZuck export

**File > Export > RuckZuck** writes the nodes and beams of a plane model as a `.csv` file. In
RuckZuck, open or create a system, choose **Datei > Importieren > Struktur aus Textdatei**, click
where the first node shall be, and right-click to finish. The
[manual](https://www.ruckzuck.co.at/Download.aspx) of RuckZuck 6 describes this format. It has no
sections, materials, supports, hinges, or loads, so add them in RuckZuck. MyFEM can
[read this file again](#import-of-nodes-and-beams-from-a-table), but cannot read or write `.rzf` files.

## Import of nodes and beams from a table

**File > Import > Table of nodes and beams** makes a new model from a `.csv` or `.txt` file, for
example from a spreadsheet, a survey, or the RuckZuck export:

```text
Nodes
name;x;z
A;0;0
B;0;-3,5
C;6;-3,5
Beams
name;start;end
1;A;B
2;B;C
```

* Coordinates are in m. `z` points down, as in the x-z view. With the titles `x;y`, the model lies in the
  x-y plane and `y` points up; `x;y;z` is a 3D model.
* The titles are optional. Without them, the columns are `x;z`, `name;x;z`, or `name;x;y;z` for
  nodes, and `start;end` or `name;start;end` for beams. Nodes without names are counted from 1.
* The second table starts with `Beams`, `Members`, or `Stäbe`. A file with nodes only is fine.
* Columns are divided by semicolons, tabs, commas, or spaces. With semicolons or tabs, the decimal
  mark can be a comma or a point, but not both in one file. Lines with `#` are comments.
* MyFEM reads only nodes and beams. It names the line of everything it cannot read for certain, and nodes
  that lie at the same place.

## Relevant combinations for second-order theory

Results of second-order theory cannot be added, so every possibility needs its own combination.
**File > Export > Nonlinear MyFEM** finds the ones that matter and writes them to a new `.mfs`
file with `analysis order=2`:

* With first-order theory, MyFEM selects up to 12 combinations from each
  [`envelope`](./docs/mfs/envelope.md), or from the combinations if there is no envelope. The
  order is: the largest and smallest `N`, `Vy`, `Vz`, `T`, `My`, and `Mz` of the structure, then
  for each cross section the largest resultant moment `sqrt(My² + Mz²)`, compression, tension,
  resultant shear force, and torsion, and then the largest and smallest internal forces of each
  beam, the highest first. A position of a train becomes a load case.
* With second-order theory, MyFEM removes all combinations that are nowhere extreme.

Comments in the new file say why each combination of an envelope was selected and what was left
out. Second-order theory can make other combinations govern, so leave a margin or compare with
more of them. Temperature, prestress, and jumps in beams prevent the export.

In an IQ 100 example with eight such loads, 10 selected combinations gave the same largest and
smallest `N`, `V`, and `M` of every beam as all 256. Between the places of these extremes, the
envelope of all combinations can be wider.

## IQ 100 export

**File > Export > IQ 100** writes the frame as one `.esw` file for each load combination.
Open it in IQ 100 (TU Wien) with **Datei > Öffnen**. IQ 100 is plane, so the model must lie
in the x-z or x-y plane.

* Exported are nodes, beams with `E`, `A`, and the moment of inertia of the plane, hinges,
  supports with springs and prescribed displacements, nodal, point, and distributed loads,
  and self-weight. Beams with a shear area get their shear stiffness.
* Bedding across a beam and against its rotation in the plane is exported; bedding out of the plane
  has no influence and is left out. In beams with shear deformation, bedding against rotation
  [acts differently in IQ 100](./docs/mfs/beam.md#elastic-bedding).
* The loads already contain the factors of the combination. **Lastkombinationen** is empty.
* With `analysis order=2`, the beams use second-order theory. IQ 100 needs their axial forces
  for this, so MyFEM calculates first and writes the mean value of each beam. These forces do
  not follow later changes in IQ 100.
* Names longer than 8 characters are replaced by `#` and the number of the node or beam.
* Frames with negative coordinates are moved, because the sheet of IQ 100 starts at 0.

MyFEM refuses to export what would be lost: loads out of the plane, inclined supports, other
releases than hinges, beams that act in tension or compression only, bedding along a beam, temperature,
prestress, jumps and kinks in beams, springs between nodes or at beam ends, offsets, imperfections, and construction stages.

The layout of the files is not documented by IQ 100. In a test frame, both programs gave the
same first-order results. With second-order theory, moments and displacements differed by
about 1 %; `Q` in IQ 100 is normal to the deformed beam and can differ more.

## IQ 100 import

**File > Import > IQ 100**, **File > Open**, or **Open with** in the file manager reads an `.esw` file as a new [`model IQ100`](./docs/mfs/model.md#iq100): in the
x-y plane with y up and with the signs of IQ 100. MyFEM shows what differs and writes it as
comments at the top of the script.

* Imported are nodes, beams with `E`, `A`, `I`, and shear stiffness, hinges, supports with
  springs and prescribed displacements, all loads on nodes and beams, constant bedding across
  beams and against rotation, temperature, and [jumps and kinks](./docs/mfs/load.md#load-jump) in
  beams. With second-order theory, temperature and jumps make the model use the
  [analytical solver](./docs/mfs/analysis.md#analytical-solver); they are left out, with a note, if a
  cross section also varies.
* Springs inside a beam divide it into several beams, named in a note. Springs in the beam become
  [springs at a beam end](./docs/mfs/beam.md#springs-at-the-beam-ends), springs to the ground become supports.
  A spring across the beam turns with the beam in MyFEM and keeps its direction in IQ 100, so
  the results differ with second-order theory.
* Every load combination keeps its factors. Loads of the type **eventuell** act or are absent, and
  loads of the type **Wechsellast** act in both directions. MyFEM finds the extreme values of any
  number of such loads with an [`envelope`](./docs/mfs/envelope.md). With second-order theory, it
  needs one combination for each possibility. If a combination has more than four such loads
  (**Settings > Preferences**, up to eight), the model gets first-order theory and an envelope,
  with a warning. Then export the [relevant combinations](#relevant-combinations-for-second-order-theory).
* All kinds of cross sections can be imported, also those that vary along the beam. MyFEM uses up
  to 17 sections per beam for them. They are chosen so that `A` and `I` are right on average between
  them. So the sections in the script can differ slightly from those of the file at the same place.
* If a beam uses second-order theory, the whole model gets `analysis order=2`. Initial rotations
  and bows become loads that are in equilibrium, calculated with `N Ⅱ` of the file.
* IQ 100 has no weight and no values out of the plane. `rho=0`, `I_yy`, and `I_T` are placeholders,
  so MyFEM does not check buckling out of the plane.
* Very large areas, often used for rigid beams, are reduced to a value that is still rigid.
* Files with beams that have no cross section yet are not imported; the message names these beams.

Not imported are factors of prescribed
displacements, bedding that varies along a beam, strain differences of beams with varying height,
harmonic vibration, jumps across and kinks in beams with a varying section, and, with second-order
theory, temperature and all jumps in models with a varying section.

In the examples of IQ 100, both programs gave the same first-order results, unless the import
had reported something as not imported. With second-order theory, IQ 100 uses
the axial forces N Ⅱ of the file, while MyFEM calculates them. If N Ⅱ does not fit the loads, the
moments differ, in some examples by more than 10 %. After the axial forces of MyFEM were entered in
IQ 100, the results agreed within the printed accuracy, except 1 % in a beam with shear deformation and bedding
against rotation, which [acts on the slope of the axis](./docs/mfs/beam.md#elastic-bedding) in IQ 100 and on the
rotation of the cross section in MyFEM. A
suspension bridge could not be checked this way, because IQ 100 found no solution with these forces.

## STIFF export

**File > Export > STIFF** writes the frame as one `.xlsx` file for each load combination.
[STIFF](https://www.cee.ed.tum.de/st/software-1/stiff/) (TU Munich) calculates plane frames in
Excel. MyFEM needs neither Excel nor STIFF for the export, so it also works on Linux.

Open STIFF, import the file there, and **set the load factor to 1** before you calculate. In our
tests, STIFF used the load factor 0 after an import, also with its own examples; all results are
then 0. Opening the file directly in Excel shows only its tables.

* Exported are nodes, beams with `EI`, `EA`, and, with a shear area, `GAs`, hinges, supports with
  springs, prescribed displacements, and inclination, bedding across the beams, nodal, point, and
  distributed loads, self-weight, temperature, and prestress (as cooling).
* The loads already contain the factors of the combination.
* STIFF has room for 40 nodes and 40 elements. Point loads and partial loads divide a beam into
  several elements.
* STIFF is plane and does not check buckling out of the plane.

MyFEM refuses to export what would be lost: loads out of the plane, other releases than hinges,
beams that act in tension or compression only, springs between nodes or at beam ends, offsets,
jumps and kinks in beams, varying sections, imperfections, plastic hinges, construction stages, and envelopes. STIFF ignores loads that vary
along a beam and temperature in second-order theory, and has no shear strains or bedding there, so
these are refused, too.

## STIFF import

**File > Import > STIFF** reads an `.xlsx` or `.xlsm` file as a new model in the x-z plane. MyFEM
shows what differs and writes it as comments at the top of the script.

* STIFF has no units. MyFEM assumes kN, m, and K.
* STIFF has only `EI` and `EA`. The import uses `E` = 210 GPa and matching values of `A` and
  `I_yy`; the other values are placeholders.
* All loads act with the load factor 1. Dead load, snow, and wind get load cases of their own.
* Rigid elements (negative stiffness) become very stiff beams.
* Nodes at the same place with common numbers become one node, a hinge, or a stiff spring.
* Second- and third-order theory become `analysis order=2`. This applies to all beams.

Not imported are tendons, initial rotations `psi0`, jumps between two nodes, plastic moments,
influence lines, and results. A jump that stands for a construction stage can be modelled again with
[`stage`](./docs/mfs/stage.md). Files of STIFF light have another layout and are rejected.

Nine test frames gave the same reactions in STIFF and with the analytical solver of MyFEM.

## Abaqus export

**File > Export > Abaqus** writes the whole model, plane or spatial, as one input file (`.inp`) for
Abaqus/Standard. The units are N, m, kg, and s. Each load combination becomes a step, whose loads
contain the factors.

* Exported are nodes, beams with all section values, hinges, [offsets](./docs/mfs/beam.md#offsets-eccentric-connections),
  varying sections, bedding along `X`, `Y`, `Z` and across the beam, supports with springs, prescribed
  displacements, and inclination, springs between nodes, all forces and moments, and self-weight.
* The declaration of the [model](./docs/mfs/model.md) chooses the elements. Without a declaration, a model that
  stays in its plane counts as 2D.

  | Model | Without shear area (Euler-Bernoulli) | With shear area (Timoshenko) |
  |---|---|---|
  | `model 2D`, `model RuckZuck`, `model IQ100` | B23 | B22 |
  | `model 3D` | B33 | B32 |

* Plane elements of Abaqus always lie in x-y. An x-z model is therefore turned: `y` of Abaqus is `-z` of MyFEM, and
  moments about `z` are those about `y`. If you import the file again, the model stays in x-y. 3D models keep their
  coordinates, so Abaqus may show an x-z model upside down.
* A 2D model that leaves its plane, for example by a load `FY` in x-z, gets spatial elements, with a note.
* A beam becomes 10 elements, or 40 if its load or section varies, because both are constant within an element of
  Abaqus. Point loads and the ends of partial loads always get a node. B22 and B32 also have a node in the middle.
* `order=1` gives linear steps. `order=2` and `order=3` both use large deformations (`NLGEOM`).
* Each node and beam is a set with its name. Names that start with a digit get `ID-` in front, because Abaqus needs
  a letter.
* The Learning Edition of Abaqus calculates only 1000 nodes. MyFEM tells you if the model has more.

MyFEM refuses to export what would be lost: temperature, prestress, jumps and kinks in beams, imperfections,
plastic hinges, construction stages, beams that act in tension or compression only, springs at beam ends,
releases of displacements, bedding along a beam or against its rotation, and springs across the line between
two distant nodes. Envelopes, buckling, and natural frequencies are left out, with a note.

## Abaqus import

**File > Import > Abaqus** or **File > Open** reads an `.inp` file as a new model and shows the whole model. MyFEM
tells what differs and writes it as comments at the top of the script.

* **The file must use SI units** (N, m, kg, s, K). Abaqus files name no units, so MyFEM cannot check them. It
  only warns if `E` is so small that the file probably uses mm and N/mm².
* Imported are the beams B21, B22, B23, B31, B32, B33, the trusses T2D2 and T3D2, and the springs SPRING1,
  SPRING2, and SPRINGA, also from parts and instances. Sections can be `RECT`, `CIRC`, `PIPE`, `I`, `BOX`,
  and `GENERAL`.
* Elements in a row with the same section become one beam. Nodes with a support or with a set of their own stay
  nodes. Other loads between the ends become [`load point`](./docs/mfs/load.md#load-point).
* Elements that are soft in shear (B21, B22, B31, B32) get the shear areas that Abaqus assumes, such as `0.85 A` for
  a rectangle.
* `*RELEASE`, `*MPC` (`PIN`, `TIE`, `BEAM`), and `*EQUATION` between two nodes become hinges, common nodes, and
  offsets.
* Each static step becomes a load combination, with the loads that stay from the steps before it. `NLGEOM`
  becomes `analysis order=3`, or `order=2` with springs between nodes or offsets.
* A load with three or more different values in the steps becomes one load case, and the combinations contain the
  factors.
* Files that `*INCLUDE` names are read from the folder of the input file. Steps that only write matrices
  (`*MATRIX GENERATE`) are skipped.
* If everything lies in the x-y or x-z plane, the model is 2D. With `NLGEOM`, nodes that the file holds out of the
  plane keep a support for it, so that MyFEM does not let them give way sideways.
* A curved element with three nodes (B22, B32) becomes two straight beams.
* A beam with a varying section becomes one beam for each element.

Every other keyword stops the import with its line, for example plates, solids, contact, plasticity,
temperature, or amplitudes. Supports and prescribed displacements must be the same in all steps, and the main axes of a section must
lie along the [local axes](./docs/conventions.md) of MyFEM. Steps for buckling or natural frequencies are left out,
with a note.

In more than 20 test models, Abaqus (Learning Edition 2025) and MyFEM gave the same reactions within
0.1 % if the elements of Abaqus were small enough. With only two elements per beam, Abaqus itself
differed by up to 27 % from its result with 40. Files for CalculiX were not tested.
With large deformations, very small axial forces that only arise from the deflection of a restrained beam can differ,
in one test 71 N in MyFEM and 85 N in Abaqus, beside a load of 270 kN. A separate solution of the
exact beam equations gave the value of MyFEM.

For an arch of 20 curved B32H elements under a point load, the displacements at the load differed by about
0.5 % up to 94 % of the ultimate load, although they reached the size of the arch. MyFEM found the ultimate load at
339 kN; Abaqus stopped between 338 kN and 340 kN.

## Tests

Run the test suite with:

```shell
uv run pytest
```

## Generate a PyNite script and results log

From the folder containing `test.json`, run the MyFEM exporter using the
repository path on your computer:

```shell
uv run --project /path/to/MyFEM python /path/to/MyFEM/myfem/pynite_export.py ./test.json
```

This creates `test.py` next to the JSON file and writes PyNite's analysis
output to `test.out` next to the JSON file. The generated Python file is
standalone and can be run again with the same project environment:

```shell
uv run --project /path/to/MyFEM python ./test.py
```

Use `--python` and `--log` to choose different output paths.

# Declarations
## Vibe-Coding
Declare every file at the top the use of Artificial Intelligence (AI). This might be drop this later, however adding it later might be impossible.
Files without comments (e.g. *json) are excluded from this rule.
1) This file is created without AI
   * Everything is written by Hand out of the authors head, however AI might be used for finding a bug (not correcting) or recommendations of improvement.
   * The concept is designed by the Author, but might be unconsciously be influenced by past conversations with others or AI.
   * AI might be used for spell-checker, but all corrections are done by hand.
   * AI might be used by people with disabilities, to compensate the disability [e.g. screen-reader for blind people]
2) AI helped creating the file
   * the largest part (more than 50%) was created by human
   * AI might added comments, translated non-english-variables to english, improved the runtime, improved the structure
   * text might be copied directly from a LLM
3) AI created the file
   * at least some parts (maybe everything) was created by AI
  
## General
Author: Not everyone is familiar with Git, therefore explicitly mentioning at the beginning doesn't harm anyone<br/>
Create-Date:  for copyright and finding it in the history<br/>
Last-Changes: If something breaks, to find the important milestones.

# Safety and liability

MyFEM is maintained privately by Johannes Kalliauer as a free-time, non-commercial
project. It is currently maintained without remuneration and without a commercial
business purpose. Maintenance, support and further development are voluntary and
not offered as a paid service. This project-status statement does not create a
separate license or restriction; users receive the software under GPLv3.

MyFEM is intended for learning, teaching, demonstration and independent software
testing. It is not intended for real structural design or safety-relevant
evaluations. Results may be wrong because of software bugs, incorrect input,
unsuitable modelling assumptions or unsupported cases. They must not be used as
a basis for a real design, construction, certification or safety decision unless
they are independently verified and approved in the applicable professional
context. MyFEM does not replace code or standard checks such as Eurocode
verifications.

The software is provided without charge as GPLv3 software. GPLv3 permits
commercial use and distribution by recipients, including distribution for a fee,
provided that the GPLv3 terms are followed. A statement of private, non-commercial
maintenance by the author is therefore not a restriction on a recipient's use.

To the extent permitted by applicable law, the software comes without warranty
and the authors and copyright holders are not liable for damages arising from its
use (see sections 15 to 17 of the [GPLv3](LICENSE)). A license disclaimer cannot
exclude statutory rights or mandatory liability. For example, the EU Product Liability
Directive (Directive (EU) 2024/2853), applicable from 9 December 2026, and
national implementing laws may impose mandatory obligations regardless of
contractual labels or disclaimer text. Operators placing software into commerce or
using it in a professional or safety-relevant context should obtain qualified
legal and engineering advice.

```
THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED,
INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A
PARTICULAR PURPOSE AND NONINFRINGEMENT. TO THE EXTENT PERMITTED BY APPLICABLE LAW,
IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES
OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

# LICENSE
Unless stated otherwise, everything in this repository is published under GPLv3:
https://github.com/JoKalliauer/MyFEM/blob/main/LICENSE

Upon reasonable request, separate licensing arrangements may be possible. Such
arrangements are not available for third-party source or assets, and are not
granted merely by the repository's private-maintenance status.

## Exceptions from GPLv3:
Some are compatible with GPLv3, however I try to keep the original license wherever easily accessable
* everything in https://github.com/JoKalliauer/MyFEM/tree/main/not_GPLv3
  * [Creative Commons Attribution-ShareAlike 3.0 Unported (CC BY-SA 3.0)](https://creativecommons.org/licenses/by-sa/3.0)
    * [Screenshot_von_RFEM.png](https://github.com/JoKalliauer/MyFEM/blob/main/not_GPLv3/CC-BY-SA3.0/Screenshot_von_RFEM.png), by @ndre@s on Wikimedia Commons; see the [attribution record](https://github.com/JoKalliauer/MyFEM/blob/main/not_GPLv3/CC-BY-SA3.0/Screenshot_von_RFEM.wiki).
    * The load and zoom icons of the GUI toolbar in [not_GPLv3/CC-BY-SA3.0/Screenshot_von_RFEM](not_GPLv3/CC-BY-SA3.0/Screenshot_von_RFEM) are adapted from the image above.
  * [Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)](https://creativecommons.org/licenses/by-sa/4.0/)
    * [RFEM-6-Scaled-Sums-Envelope.png](https://github.com/JoKalliauer/MyFEM/blob/main/not_GPLv3/CC-BY-SA4.0/RFEM-6-Scaled-Sums-Envelope.png), by @ndre@s on Wikimedia Commons; see the [attribution record](https://github.com/JoKalliauer/MyFEM/blob/main/not_GPLv3/CC-BY-SA4.0/RFEM-6-Scaled-Sums-Envelope.wiki).
    * The GUI toolbar icons (also visible in the [screenshots](docs/screenshots/README.md)) in [not_GPLv3/CC-BY-SA4.0/RFEM-6-Scaled-Sums-Envelope](not_GPLv3/CC-BY-SA4.0/RFEM-6-Scaled-Sums-Envelope) are adapted from the image above.

## Acknowledgements

MyFEM is maintained and principally authored by [Johannes Kalliauer](https://github.com/JoKalliauer).

The solver is [PyNiteFEA](https://github.com/JWock82/Pynite), authored by
D. Craig Brinck, PE, SE, and maintained upstream by Craig ([`@JWock82`](https://github.com/JWock82)).
PyNiteFEA is distributed under the [MIT License](https://github.com/JWock82/Pynite/blob/main/LICENSE);
see its [contributors](https://github.com/JWock82/Pynite/graphs/contributors).
