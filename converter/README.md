<!-- AI created the file -->
<!-- Author: Copilot -->
<!-- Created: 2026-12-05 -->
<!--
Last Changes:
YYYY-MM-DD HH:mm CET: Author: Changes
2026-12-05 13:50 CET: Copilot: Documented standalone converter usage and scope
2026-12-05 19:45 CET: Copilot: Documents 3D geometry export
2026-12-07 19:30 CET: Claude: Documents the complete model export
2026-12-14 12:00 CET: Claude: Names the German AQUA section record QUER
2026-12-23 00:50 CET: Claude Opus 5.6: Documents reinforced circles
2026-12-27 10:35 CET: Claude Opus 5.6: Lists what the converter rejects, such as self-weight
-->

# MyFEM SOFiSTiK Converter

This independent Python project provides the `myfem-convert` command and a
Python API that the MyFEM GUI uses. It has no GUI or MyFEM application runtime
dependency.

Install this project's environment and run its tests from this directory:

```shell
uv sync
uv run pytest
```

Convert a MyFEM JSON model from the terminal:

```shell
uv run myfem-convert path/to/model.json
```

The output defaults to the same path with a `.dat` suffix. An output path may
be supplied as the second argument.

The generated file contains these SOFiSTiK programs (German CADINP keywords,
as in SOFiSTiK's own ASCII export):

| Program | MyFEM content |
|---|---|
| `AQUA` | materials (`MATE`) and sections (`QUER`, one per section/material pair) |
| `SOFIMSHA` | nodes with supports (`KNOT ... FIX`) and beams (`STAB`) |
| `SOFILOAD` | one load case (`LF`) per MyFEM case with nodal and beam loads |
| `ASE` | linear analysis of all load cases, then each combination as its own load case (`LF` with `LC ... FAKT`) |

Conventions:

* SI values are converted to m, kN, kN/m, kNm, MPa, and kN/m3; units are
  written in brackets.
* Loads act in global directions (`PXX`, `PYY`, `PZZ`, `MXX`, `MYY`, `MZZ`);
  distributed loads refer to the true beam length, as in PyNite. Loads per projected
  length and in local beam axes are converted.
* A point load inside a beam splits that beam into several `STAB` elements at
  an inserted node and is applied as a nodal load.
* The converter rejects models with options that it cannot export: self-weight loads, beam
  releases, beams in tension or compression only, bedding, varying cross sections, springs,
  offsets, prescribed displacements, inclined supports, temperature, prestress, jumps, load
  heights, imperfections, influence lines, construction stages, envelopes, trains, and
  second-order, buckling, and plastic hinge analysis.
* The shear areas `A_Vy` and `A_Vz` become `AY` and `AZ`. Sections without them
  are rigid in shear (`AY 0 AZ 0`).
* A circle with bars becomes `QC` with their total area (`ASA`), diameter, number, and edge
  distance, if the material name contains a grade such as C30/37. The concrete is then
  written with `BETO`, and the bars with `STAH` as B 550B, because MyFEM has no
  reinforcement grade: check it. Unlike in MyFEM, `QC` sections deform in shear. Without a
  grade, the section is written with `QUER` and a comment. The syntax follows the AQUA
  manual 2025 and was not run in SOFiSTiK yet.
* With `SYST RAUM GDIR POSZ`, SOFiSTiK's default local beam axes match
  PyNite's for beams in the x-z or x-y plane (`I_yy -> IY`, `I_zz -> IZ`).
  If the axes are swapped, a separate section with exchanged moments of inertia
  is written. Beams whose axes cannot be matched (for example beams parallel to
  global Z) get a `$ VERIFY` comment if `I_yy` differs from `I_zz`.

The export is not a validated SOFiSTiK model. Check it in TEDDY, and have all
results verified independently by a qualified person.
