<!-- AI created the file -->
<!-- Author: Copilot -->
<!-- Created: 2026-11-23 -->
<!--
Last Changes:
YYYY-MM-DD HH:mm CET: Author: Changes
2026-11-23 23:35 CET: Copilot: Documented 2D support symbols and reference-fiber markers
2026-11-24 22:02 CET: Copilot: Renamed model orientation terminology to beams
2026-12-22 00:55 CET: Claude Opus 5.6: Changed N, V, and Mz to right-handed signs; documented diagrams
2026-12-22 01:09 CET: Claude Opus 5.6: Draws shear forces along the forces (TU Wien) by default
2026-12-22 09:39 CET: Claude Opus 5.6: Documented springs, buckling, imperfections, inclined supports, deflections, and section axes
2026-12-23 22:26 CET: Claude Opus 5.6: Documents local and projected distributed loads
2026-12-25 08:09 CET: Claude Opus 5.6: Corrects local y of beams that run right-to-left in the x-y plane
2026-12-26 16:31 CET: Claude Opus 5.6: Adds model IQ100 and third-order theory; connects beams only at their ends
2026-12-26 20:03 CET: Claude Opus 5.6: Explains the direction of V in second-order theory; adds jumps and kinks in beams
2026-12-26 22:03 CET: Claude Opus 5.6: Draws sliding supports as a triangle or block with a parallel line
2026-12-27 10:35 CET: Claude Opus 5.6: Describes the x-y plane, too
-->

# Coordinate and sign conventions

## Global axes

All models are spatial. The canvas shows one of two planes, chosen by the
[`model`](mfs/model.md) command:

| Plane | Right | Vertical | Third axis, towards the viewer |
|---|---|---|---|
| x-z (default) | x | z down | y |
| x-y | x | y up | z |

A 2D model lies in this plane, with `y = 0` or `z = 0`.

## Beam reference fiber

The beam's ordered start and end nodes define its direction. In the x-z plane,
the positive reference-fiber direction is the normalized vector
`(-delta_z, delta_x)`, where `delta_x` and `delta_z` are the end coordinates
minus the start coordinates. The canvas indicates this reference fiber with
three short, thin gray dashes parallel to and offset from the beam centerline.
In the x-y plane, it is drawn on the same side on the screen: below a beam directed
left-to-right, which is negative y.

Therefore, a beam directed left-to-right has its reference fiber below it
(positive z in the x-z plane). A beam directed bottom-to-top has its reference fiber to the
right (positive x). Reversing the beam's start and end nodes reverses the
reference-fiber direction.

This direction agrees with the solver's default local z-axis in the x-z plane
when the beam rotation is zero.

## Section shapes

Shapes use the local axes y and z. Seen along the beam from its start to its end, y
points right and z down. For beams in the x-z plane, z lies in the plane and y is
normal to it; for beams in the x-y plane, y lies in the plane and z is normal to it.

## Distributed loads

`FX`, `FY`, and `FZ` are global directions; `Fy` and `Fz` are the local axes of the beam.
In the x-z plane, `Fz` is perpendicular to the beam and positive towards the reference
fiber. Reversing the beam reverses this direction. In the x-y plane, `Fy` is perpendicular
to the beam and positive upwards, for beams in both directions; local z then points away
from the viewer for a beam directed right-to-left, so its `Mz` changes the sign. For a
vertical beam, `Fy` is positive to the left if it runs upwards, else to the right.

Values refer to the true beam length. With `reference=projected`, they refer to
`length * sin(angle between beam and load)`.

## 2D supports

The canvas displays the in-plane restraint degrees of freedom: `DX`, `DZ`, and
`RY` in the x-z view, and `DX`, `DY`, and `RZ` in the x-y view. It uses a hatched triangle for a
pin (both translations restrained, the rotation free) and a
hatched block for a fixed support. If the support can move in one direction, a line parallel to
that direction takes the place of the hatching. Other in-plane combinations are marked directly at the node.
The other three restraints are not shown.
The symbols of [inclined supports](mfs/support.md#inclined-supports) turn with their
axes: counterclockwise for a positive `rotate_RY` in the x-z view and a positive
`rotate_RZ` in the x-y view.

## Releases, springs, and prescribed displacements

Beam releases use the local beam axes (`Dx` ... `Rz`). For beams in the x-z
plane, local y is normal to the plane, so `Ry` is the in-plane hinge; in the
x-y plane it is `Rz`. The canvas marks in-plane hinges with an open circle next
to the released end. A [hinged node](mfs/node.md#hinged-nodes) is itself an open circle.

Support springs and prescribed displacements use the global axes, or the turned axes
of an inclined support. A positive
prescribed displacement moves the node along the positive axis (`DZ` is
downward in the x-z view); a positive rotation follows the right-hand rule. A
spring reaction is `-k * displacement` and is reported with the support
reactions. The canvas draws in-plane springs as zigzags or spirals. Springs at beam ends
use local axes, springs between nodes and offsets use global axes.

## Buckling factors and shapes

A critical load factor multiplies all loads of a combination; only positive
factors are reported. Shapes use the global axes and are scaled to a largest
nodal displacement of 1. Their sign is arbitrary; MyFEM makes the first largest
component positive.

## Imperfections and load heights

Imperfections use global directions. A positive sway angle moves upper nodes
(negative z in the x-z view, positive y in the x-y view) along the given axis.
A positive load height means that the force acts on the side from which it
comes, which is destabilizing.

## Internal forces and influence lines

All internal forces are right-handed. They act on the face that points towards
the beam end, and they are positive along the positive local axes:

| Result | Positive if |
|---|---|
| `N` | tension (or compression, see [`convention`](mfs/convention.md)) |
| `Vy`, `Vz` | along local y, z |
| `T` | right-hand rotation about local x |
| `My` | right-hand rotation about local y; stretches the +z side |
| `Mz` | right-hand rotation about local z; stretches the -y side |

At the end of a cantilever, the internal forces therefore equal the forces
applied there. A downward load on a simply supported beam gives a positive span
moment in both views: `My` in the x-z view (z down) and `Mz` in the x-y view
(y up). It follows that `Vz = dMy/dx` and `Vy = -dMz/dx`. PyNite itself uses the
opposite signs, except for `My`. The result file lists the local axes of each
beam.

With second-order theory (`order=2`), `N` and `V` still refer to the **undeformed** beam axis.
`V` is then constant between loads, but `Vz = dMy/dx` and `Vy = -dMz/dx` no longer hold, because
the axial force times the slope of the deflection line also changes the moment. The slope of
the moment is the shear force across the **deformed** axis. IQ 100 shows this one. It acts in
the cross section, so use it to check the shear resistance if the sway is large. In an IQ 100
example with slender columns, it was 79 kN instead of `V` = 56 kN.

Influence lines use the same signs. A reaction acts on the structure, so a
downward load gives a negative `FZ` reaction in the x-z view.

With third-order theory (`order=3`), the internal forces refer to the local axes of the turned
cross section, and displacements to the original axes. Rotations are the components of the
rotation vector.

## Diagrams

In **Settings > Preferences**, choose between the 2D diagrams `N`, `V`, `M` of the
displayed plane and the 3D diagrams `N`, `Vy`, `Vz`, `T`, `My`, `Mz`. In 2D, a
message names internal forces that are not shown.

* The result file lists each diagram at the relative `Positions`: 11 equal steps,
  plus both sides of point loads, where forces can jump.
* Moments are drawn on the tension side.
* Shear forces follow the forces from the beam start to its end (TU Wien): an
  upward support force at the start is drawn upwards, and every further force
  moves the line in its own direction. The alternative draws them along the local
  axis (TU Graz), so a positive `Vz` is drawn towards +z.
  [`model RuckZuck`](mfs/model.md#ruckzuck) always uses the alternative.
* [`model IQ100`](mfs/model.md#iq100) shows the diagrams with the signs and sides of IQ 100.
* `N` and `T` are drawn towards the reference fiber if positive.
* All beams of a model share one scale, set by the largest value of the diagram. In
  trusses and frames with short beams, the diagrams are lower, so that they do not mix.
* The envelope shows the largest and smallest value of all load combinations at each
  position. It has no reactions or deflections, because their components belong
  together.
* The deflection line is exaggerated, but its labels show true displacements in mm
  within the drawing plane, at 21 points per beam.
* If the local axis is normal to the canvas, the side has no meaning.

## Temperature, prestress, and bedding

A positive temperature change lengthens the beam. A positive gradient means that
the side in the direction of the local axis is warmer, so the beam bulges towards
it. Prestress is a positive tension. Bedding pressure
is positive where the beam moves along the positive axis named with it, and the
moment of a bedding against rotation where the beam turns in the positive sense.

## Jumps and kinks

A [jump](mfs/load.md#load-jump) is the displacement or rotation of the part of the beam behind
the place minus that of the part before it. "Behind" means towards the end node. Its axes are the
local axes of the beam:

* `Dx` positive: a gap opens, so a clamped beam gets compression.
* `Dy`, `Dz` positive: the rear part moves along the positive local axis.
* `Rx`, `Ry`, `Rz` positive: the rear part turns about the positive local axis by the right-hand rule.

With second-order theory, a jump `Dz` changes the moment `My` by `-N * Dz`, and a jump `Dy`
changes `Mz` by `N * Dy`, where `N` is positive in tension.
