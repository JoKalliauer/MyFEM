<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12)
<!--Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented the beam command and duplicate beam handling
2026-12-21 23:27 CET: Claude Opus 5.6: Documents end releases and one-sided axial behavior
2026-12-22 00:38 CET: Claude Opus 5.6: Documents elastic bedding
2026-12-25 03:17 CET: Claude Opus 5.6: Mentions hinged nodes
2026-12-25 05:16 CET: Claude Opus 5.6: Adds bedding along and about local axes
2026-12-25 05:25 CET: Claude Opus 5.6: Adds cross sections that vary along a beam
2026-12-25 21:51 CET: Claude Opus 5.6: Adds springs between nodes and at beam ends, and offset beam ends
2026-12-26 20:03 CET: Claude Opus 5.6: Explains beam ends that slide across the axis in second-order theory
2026-12-26 20:27 CET: Claude Opus 5.6: Names the different bedding against rotation of IQ 100
2026-12-26 20:37 CET: Claude Opus 5.6: Describes the number of elements and the mean sections of the IQ 100 import
2026-12-28 23:46 CET: Claude Opus 5.6: Adds rigid beams
2026-12-29 01:12 CET: Claude Opus 5.6: Adds beams and loads that are switched off
-->

# `beam`

Adds a beam between existing nodes.

```text
beam ID NODE_START NODE_END [material=MATERIAL_ID] [section=SECTION_ID] [section_end=SECTION_ID] [sections_between=SECTION_IDS] [release_start=DIRECTIONS] [release_end=DIRECTIONS] [tension_only=true] [compression_only=true] [rigid=STIFFNESSES] [bedding_DIRECTION=K] [k_start_DIRECTION=K] [k_end_DIRECTION=K] [offset_start=X,Y,Z] [offset_end=X,Y,Z] [active=false]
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
| `rigid` | no | stiffness of the cross section |
| `bedding_DX`, `bedding_DY`, `bedding_DZ` (global axes) | no | no bedding |
| `bedding_Dx`, `bedding_Dy`, `bedding_Dz` (local axes) | no | no bedding |
| `bedding_Rx`, `bedding_Ry`, `bedding_Rz` (rotation about local axes) | no | no bedding |
| `k_start_Dx` to `k_start_Rz`, `k_end_Dx` to `k_end_Rz` (local axes) | no | rigid connection |
| `offset_start`, `offset_end` | no | beam ends at the nodes |
| `active` | no | `true` |

The endpoints must exist and must be different. With `default`, MyFEM uses an explicitly named `default` record if present. Otherwise, it uses the first declared named material or section; if none exists, it generates the fallback property.

Identical repeated definitions are merged. If a beam ID is repeated with different endpoints or properties, the GUI asks whether to replace the earlier definition or keep it; the command-line compiler reports an error.

## Switching beams off

With `active=false`, MyFEM calculates as if the beam were not there, for example to compare a frame
with and without a brace. The beam stays in the script and is drawn gray and dashed.

```text
beam B4 A C section=HEB300 active=false
```

In the drawing, right-click a beam and choose **Switch off** or **Switch on**. If several beams are
selected, this applies to all of them. [Loads](load.md#switching-loads-off) can be switched off too.

* Loads on the beam and its bow imperfection are left out with it. So are nodes that no other beam
  or spring reaches, with their supports and loads.
* Influence lines of the beam and design members that contain it are left out. A
  [train](train.md) cannot run over it; MyFEM then stops with a message.
* The status bar always shows how much is switched off, and the `.out` file names the beams.
* Exports, checks, and design leave these parts out as well.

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

## Springs at the beam ends

`k_start_` and `k_end_` with a **local** direction put a spring between the beam and its
node, for example for a semi-rigid joint. The unit is N/m for `Dx`, `Dy`, `Dz` and N·m/rad
for `Rx`, `Ry`, `Rz`.

```text
beam B1 N1 N2 section=HEB300 k_start_Ry=8E6 k_end_Ry=8E6
```

A direction can have a spring or a release, not both. The results show the beam itself,
so its deflection starts where the springs let it go and not at the node.

For a spring inside a beam, divide the beam there and give one of both parts the spring.

**Ends that slide across the axis:** With a release or a spring in `Dy` or `Dz`, the beam end moves away
from the node, and the axial force causes a moment there. Only the analytical solver includes it.
So `order=2` needs `solver=analytic` for such beams, and `buckling` is rejected. The spring
turns with the beam.

## Offsets (eccentric connections)

`offset_start` and `offset_end` move a beam end away from its node, by `x,y,z` in m along
the **global** axes. A rigid arm connects both. So the axes of beams need not meet at the
node, for example at a truss joint or for a beam below a slab:

```text
beam B1 N1 N2 section=HEB300 offset_start=0,0,0.2 offset_end=0,0,0.2
```

* `length`, positions of loads, and local axes belong to the beam between its offset ends.
* The axial force of the beam causes a moment at the node. The support reactions and the
  other beams at the node contain it.
* Second-order and buckling analysis include the arms.
* The arm has no weight, no load, and no results of its own.
* The hinge of a beam lies at its end, not at the node. A
  [hinged node](node.md#hinged-nodes) cannot hold an offset; release its beams instead.

In the beam dialogs of the GUI, tick **Springs or offsets at the beam ends**. The canvas
draws offsets as thick gray lines.

Beams with springs or offsets have no stiffness matrix. The exports to IQ 100, STIFF, and
SOFiSTiK do not support them. The analytical solver supports the springs with `order=1` and
`order=2`, but no offsets. Imperfections do not support beam ends that can
move sideways (`Dy`, `Dz`), because the axial force would act beside the node.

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
* The solver uses at least 40 elements of constant section per beam, each with the section in its
  middle. More elements can be [set](analysis.md#number-of-elements).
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

## Rigid beams

`rigid` makes stiffnesses of a beam infinite, separated by commas:

| Value | The beam has no |
|---|---|
| `EA` | change of length |
| `GA` | shear deformation |
| `EI` | bending, about both local axes |
| `GI_T` | twist |

```text
beam B1 N1 N2 section=HEB300 rigid=EA
beam B2 N2 N3 section=HEB300 rigid=EA,GA,EI
```

The example [`rigid_beam.mfs`](../examples/rigid_beam.mfs) is a frame with rigid beams.

* Only the [analytical solver](analysis.md#analytical-solver) supports rigid beams, with `order=1`
  and `order=2`. MyFEM chooses it if the script names no solver.
* The beam still needs a material and a cross section, for example for self-weight.
  Without `A_Vy` and `A_Vz` of the section, `GA` is infinite anyway.
* `EA`, `EI`, and `GI_T` are calculated as a million times the value of the cross section. So the forces are
  also defined where rigid beams act side by side, for example `N` in a beam with `EA`
  that is held along its axis at both ends: they are shared as with the real cross sections.
* If temperature, a prescribed displacement, or a jump forces a rigid beam to deform, the
  forces would be infinite, and MyFEM stops with a message.
* The exports to IQ 100, STIFF, Abaqus, and SOFiSTiK, and the stiffness matrix do not support rigid beams.

For a rigid arm between a node and a beam end, use an [offset](#offsets-eccentric-connections).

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
* `bedding_Rx`, `bedding_Ry`, and `bedding_Rz` act on the rotation φ of the **cross section**, not
  on the slope w' of the beam axis. Both only differ in beams with
  [shear deformation](section.md#shear-deformation), where w' = φ + γ with the shear strain γ. φ fits
  a bedding that holds the whole cross section; w' fits one that is attached along the axis or a
  flange. IQ 100 uses w'. In one of its examples (GA = 20 MN, EI = 12 MNm², L = 6 m), the
  largest difference of the moments was 2.2 kNm, 1 % of the largest moment.
* **The bedding also pulls.** If the pressure changes its sign, soil would lift
  off there, and the results are not valid for it.
* Support reactions do not contain the bedding. A rigid support carries the
  bedding next to it.
* The beam needs a defined cross section and cannot act in tension or
  compression only.
