<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12
Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented the beam command and duplicate beam handling
2026-12-21 23:27 CET: Claude Opus 5.6: Documents end releases and one-sided axial behavior
2026-12-22 00:38 CET: Claude Opus 5.6: Documents elastic bedding
2026-12-25 03:17 CET: Claude Opus 5.6: Mentions hinged nodes
2026-12-25 05:16 CET: Claude Opus 5.6: Adds bedding along and about local axes
2026-12-25 05:25 CET: Claude Opus 5.6: Adds cross sections that vary along a beam
)

# `beam`

Adds a beam between existing nodes.

```text
beam ID NODE_START NODE_END [material=MATERIAL_ID] [section=SECTION_ID] [section_end=SECTION_ID] [sections_between=SECTION_IDS] [release_start=DIRECTIONS] [release_end=DIRECTIONS] [tension_only=true] [compression_only=true] [bedding_DIRECTION=K]
```

| Argument | Required | Default |
|---|---:|---|
| `ID` | yes | none |
| `NODE_START` | yes | none |
| `NODE_END` | yes | none |
| `material` | no | `default` |
| `section` | no | `default` |
| `section_end`, `sections_between` | no | constant cross section |
| `release_start`, `release_end` | no | rigid connection |
| `tension_only`, `compression_only` | no | `false` |
| `bedding_DX`, `bedding_DY`, `bedding_DZ` (global axes) | no | no bedding |
| `bedding_Dx`, `bedding_Dy`, `bedding_Dz` (local axes) | no | no bedding |
| `bedding_Rx`, `bedding_Ry`, `bedding_Rz` (rotation about local axes) | no | no bedding |

The endpoints must exist and must be different. With `default`, MyFEM uses an explicitly named `default` record if present. Otherwise, it uses the first declared named material or section; if none exists, it generates the fallback property.

Identical repeated definitions are merged. If a beam ID is repeated with different endpoints or properties, the GUI asks whether to replace the earlier definition or keep it; the command-line compiler reports an error.

## End releases (hinges)

`release_start` and `release_end` take a comma-separated list of **local**
directions: `Dx`, `Dy`, `Dz` (translations) and `Rx`, `Ry`, `Rz` (rotations).
The usual hinge is `Ry` in the x-z plane and `Rz` in the x-y plane.

```text
beam B1 N1 N2 release_end=Ry
```

To hinge all beams at a node, use [`hinge=true` of the node](node.md#hinged-nodes)
instead.

At least one member or support must still hold the rotation of each node. If
every beam end at a node is released, use a rigid end for one of them;
otherwise the calculation stops with an unstable-structure error. Releasing
`Dx` or `Rx` at both ends is rejected.

## Varying cross sections

With `section_end`, the cross section changes from `section` at the start to this one
at the end. `sections_between` lists further sections, separated by commas, that
divide the beam into parts of equal length. A beam with two haunches is:

```text
section support shape=rectangle b=0.4 h=0.9
section span shape=rectangle b=0.4 h=0.5
beam B1 N1 N2 section=support sections_between=span section_end=support
```

* If both sections have a [shape](section.md#shapes) of the same kind with the same
  number of points or rectangles, its dimensions change linearly. Otherwise, areas and
  radii of gyration change linearly. This is exact for a rectangle whose height or width
  changes linearly.
* The solver uses at least 40 elements of constant section per beam.
* The axis of the beam stays straight, through the centroids of all sections. MyFEM
  neglects that the edges are inclined to the axis. This matters for the shear stress of
  steep haunches and for lateral-torsional buckling of tapered I-sections.
* The beam cannot be split at a node or act in tension or compression only. Stiffness
  matrices and the exports for ConDim, INCA2, IQ 100, and SOFiSTiK do not support it.

## Tension-only and compression-only beams

The solver removes such a beam from a load combination while its axial force
has the wrong sign. It then also carries no bending. These beams cannot be
split at an inner node. In a second-order analysis they are not subdivided, so
buckling of the beam itself between its nodes is not captured accurately. The
separate [buckling analysis](analysis.md#buckling-loads-and-shapes) does
capture it.

## Elastic bedding

`bedding_DX`, `bedding_DY`, and `bedding_DZ` support the beam continuously
along **global** axes (Winkler foundation). The unit is N/m² (force per length
and displacement): multiply the subgrade modulus in N/m³ by the beam width.

```text
beam B1 N1 N2 section=footing bedding_DZ=2E7
```

For a sloping beam, `bedding_Dx`, `bedding_Dy`, and `bedding_Dz` act along its
**local** axes. In the x-z view, `bedding_Dz` acts across the beam. Upper and
lower case matter, as in `DX` and `Dx`. Beddings in several directions add up.

`bedding_Rx`, `bedding_Ry`, and `bedding_Rz` hold the rotation about the local
axes. The unit is N (moment in N·m per length and rad). `bedding_Ry` belongs to
bending in the x-z view, `bedding_Rz` to bending in the x-y view.

```text
beam B2 N2 N3 section=footing bedding_Dz=2E7 bedding_Ry=5E6
```

* MyFEM divides the beam into short elements with springs at their nodes. For a
  long beam under a point load, the largest moment is within about 0.1 % of the
  exact solution.
* The results list the largest and smallest bedding pressure in kN/m and the
  moment of a bedding against rotation in kNm/m.
* With a bedding against rotation, the shear force is not the slope of the moment:
  the moment of the bedding adds to it. MyFEM prints the force that acts on the
  cross section. IQ 100 prints the slope of the moment.
* **The bedding also pulls.** If the pressure changes its sign, soil would lift
  off there, and the results are not valid for it.
* Support reactions do not contain the bedding. A rigid support carries the
  bedding next to it.
* The beam needs a defined cross section and cannot act in tension or
  compression only.
