<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12
Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented the model command
2026-12-05 19:45 CET: Copilot: Documents 3D x-z and x-y projections
2026-12-05 22:04 CET: Copilot: Documents legacy 2D x-z declaration support
2026-12-22 00:55 CET: Claude Opus 5.6: Documents the 2D x-y declaration
2026-12-22 01:56 CET: Claude Opus 5.6: Documents the support dialog of 2D models
2026-12-22 02:11 CET: Claude Opus 5.6: 2D is the default
2026-12-25 02:52 CET: Claude Opus 5.6: Documents model RuckZuck
2026-12-26 15:48 CET: Claude Opus 5.6: Adds model IQ100
2026-12-26 16:22 CET: Claude Opus 5.6: Imports IQ 100 files as model IQ100 in the x-y plane
2026-12-26 19:40 CET: Claude Opus 5.6: Explains the direction of V in second-order theory
2026-12-27 00:02 CET: Claude Opus 5.6: The axes of the model command are enough without xz or xy
2026-12-27 00:19 CET: Claude Opus 5.6: Holds model IQ100 out of its plane with every solver
)

# `model`

Declares the 3D coordinate system and the 2D canvas projection.

```text
model 2D xz x=right z=down
model 2D xy x=right y=up
model 3D xz x=right z=down
model 3D xy x=right y=up
model RuckZuck
model IQ100
```

`xz` and `xy` can be omitted, because the axes already name the plane: `model 3D x=right y=up`.

The declaration is optional; the default is `model 2D xz x=right z=down`. The GUI
treats a script without it as 3D only if a node, support, or load leaves the x-z
plane. Better state 2D or 3D explicitly. The declaration must appear
before node and beam commands and may appear only once. `2D` and `3D` give the
same results: both create a 3D model with all three node coordinates.

With `2D`, the support dialog of the GUI only shows the directions in the drawing
plane: `DX`, `DZ`, `RY` (x-z) or `DX`, `DY`, `RZ` (x-y), and one angle for inclined
supports. The other directions stay fixed. If a support already has other values
there, the dialog shows all six directions.

Both planes belong to a right-handed system. The third axis (`y` in the x-z
view, `z` in the x-y view) points towards the viewer.

| Argument | Required | Default |
|---|---:|---|
| `model 2D xz x=right z=down` | alternative | default |
| `model 2D xy x=right y=up` | alternative | none |
| `model 3D xz x=right z=down` | alternative | none |
| `model 3D xy x=right y=up` | alternative | none |
| `model RuckZuck` | alternative | none |
| `model IQ100` | alternative | none |

Both projections define all three node coordinates. Canvas-created x-z nodes
start with `y=0`; canvas-created x-y nodes start with `z=0`. The off-plane
coordinate can be edited in the node dialog.

## RuckZuck

`model RuckZuck` shows a model as the plane frame program RuckZuck does. It means
`model 2D xz x=right z=down`, and for this model it replaces the preferences of the GUI:

| Setting | With `model RuckZuck` |
|---|---|
| axial force `N` | tension is positive |
| shear force `V` | positive values are drawn on the side of the reference fiber |
| bending moment `M` | positive if it stretches the reference fiber, drawn on that side |
| result buttons | `N`, `V`, `M` |

The signs of `V` and `M` are the same as in every MyFEM model; `V` is called `Q` in
RuckZuck. Upper and lower case do not matter in `RuckZuck`. A command
[`convention axial=compression`](convention.md) still changes the sign of `N`. MyFEM does
not read `.rzf` files.

## IQ100

`model IQ100` shows a model as the plane frame program IQ 100 does. It means
`model 2D xy x=right y=up`, and for this model it replaces the preferences of the GUI:

| Setting | With `model IQ100` |
|---|---|
| axial force `N` | tension is positive; positive values are drawn opposite the reference fiber |
| shear force, called `Q` | sign of IQ 100; positive values are drawn opposite the reference fiber |
| bending moment `M` | positive if it stretches the reference fiber, drawn on that side |
| result buttons | `N`, `Q`, `M` |

IQ 100 is a plane program. So every solver holds all nodes of `model IQ100` out of the plane, as if each
had `DZ=true RX=true RY=true`. A frame cannot sway or tip sideways then; between its nodes, a beam
can still buckle sideways with PyNite and the analytical solver. If a node, support, or load leaves
the plane, such as a support with `DZ=false`, nothing is held. For a check out of the plane, use
`model 2D x=right y=up` and enter the real supports.

Only the diagrams in the GUI have the signs of IQ 100. The result file keeps the signs of
[MyFEM](../conventions.md#internal-forces-and-influence-lines): for a beam from left to right,
`Q = -Vy` and `M = Mz`. With second-order theory, `Q` of MyFEM and of IQ 100 have
[different directions](../conventions.md#internal-forces-and-influence-lines). Loads and supports are also entered with the directions of MyFEM:
in IQ 100, a positive vertical load points down and a positive moment turns clockwise, but in
MyFEM a load `FY` points up and `MZ` turns counterclockwise. Upper and lower case do not
matter in `IQ100`. [Imported](../../README.md#iq-100-import) `.esw` files use `model IQ100`.
