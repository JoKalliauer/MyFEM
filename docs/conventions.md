<!-- AI created the file -->
<!-- Author: Copilot -->
<!-- Created: 2026-11-23 -->
<!--
Last Changes:
YYYY-MM-DD HH:mm CET: Author: Changes
2026-11-23 23:35 CET: Copilot: Documented 2D support symbols and reference-fiber markers
2026-11-24 22:02 CET: Copilot: Renamed model orientation terminology to beams
2026-12-21 23:27 CET: Claude Opus 5.6: Documented releases, springs, and prescribed displacements
2026-12-21 23:59 CET: Claude Opus 5.6: Documented buckling factors and shapes
2026-12-22 00:06 CET: Claude Opus 5.6: Documented imperfections and load heights
2026-12-22 00:38 CET: Claude Opus 5.6: Documented internal forces, strains, bedding, and influence lines
-->

# 2D coordinate and beam-orientation convention

## Global axes

The 2D model lies in the global x-z plane with `y = 0`. Positive x points right
and positive z points down. The canvas uses the same directions.

## Beam reference fiber

The beam's ordered start and end nodes define its direction. In the x-z plane,
the positive reference-fiber direction is the normalized vector
`(-delta_z, delta_x)`, where `delta_x` and `delta_z` are the end coordinates
minus the start coordinates. The canvas indicates this reference fiber with
three short, thin gray dashes parallel to and offset from the beam centerline.

Therefore, a beam directed left-to-right has its reference fiber below it
(positive z). A beam directed bottom-to-top has its reference fiber to the
right (positive x). Reversing the beam's start and end nodes reverses the
reference-fiber direction.

This direction agrees with the solver's default local z-axis in the x-z plane
when the beam rotation is zero.

## 2D supports

The canvas displays the in-plane restraint degrees of freedom: `DX`, `DZ`, and
`RY`. It uses a triangle for a pin (`DX` and `DZ` restrained, `RY` free), a
hatched block for a fixed support, and roller symbols for a single restrained
translation. Other in-plane combinations are marked directly at the node.
Out-of-plane restraints (`DY`, `RX`, and `RZ`) are not shown in the 2D view.

## Releases, springs, and prescribed displacements

Beam releases use the local beam axes (`Dx` ... `Rz`). For beams in the x-z
plane, local y is normal to the plane, so `Ry` is the in-plane hinge; in the
x-y plane it is `Rz`. The canvas marks in-plane hinges with an open circle next
to the released end.

Support springs and prescribed displacements use the global axes. A positive
prescribed displacement moves the node along the positive axis (`DZ` is
downward in the x-z view); a positive rotation follows the right-hand rule. A
spring reaction is `-k * displacement` and is reported with the support
reactions. The canvas draws in-plane springs as zigzags or spirals.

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

Results follow PyNite. `N` is positive in compression. `My` is positive when it
stretches the reference fiber (+local z). `Fz` is positive where `My` decreases
along the beam. Influence lines use the same signs; for a simply supported
beam in the x-y view, a downward load therefore gives a negative `Mz`. A
reaction acts on the structure, so a downward load gives a negative `FZ`
reaction in the x-z view.

## Temperature, prestress, and bedding

A positive temperature change lengthens the beam. A positive gradient means that
the side in the direction of the local axis is warmer, so the beam bulges towards
it. Prestress is a positive tension, unlike `N` in the results. Bedding pressure
is positive where the beam moves along the positive global axis.
