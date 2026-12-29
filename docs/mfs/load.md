<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12)
<!--Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented distributed, nodal and point loads, including defaults, directions, and cases
2026-12-05 19:45 CET: Copilot: Documents global 3D force and moment axes
2026-12-21 23:27 CET: Claude Opus 5.6: Documents the self-weight load
2026-12-22 00:06 CET: Claude Opus 5.6: Documents the load height
2026-12-22 00:38 CET: Claude Opus 5.6: Documents temperature and prestress
2026-12-23 22:26 CET: Claude Opus 5.6: Documents snow and wind loads
2026-12-26 20:03 CET: Claude Opus 5.6: Adds jumps and kinks in beams
2026-12-29 01:12 CET: Claude Opus 5.6: Adds beams and loads that are switched off
-->

# `load node`

Applies a point force or moment at a node.

```text
load node NODE direction=DIRECTION value=VALUE case=CASE
```

`direction` is one of `FX`, `FY`, `FZ`, `MX`, `MY`, or `MZ`. Force values use
N and moment values use N·m. Directions are global axes.

# `load point`

Applies a point force or moment to a beam, measured from its start node.

```text
load point BEAM direction=DIRECTION value=VALUE position=POSITION [case=CASE] [height=HEIGHT]
```

`direction` is one of `FX`, `FY`, `FZ`, `MX`, `MY`, or `MZ`. Force values use
N, moment values use N·m, and `position` uses m and must lie on the beam.
Directions are global axes. `case` defaults to `default`.

# `load distributed`

Adds a distributed load to an existing beam.

```text
load distributed BEAM [direction=DIRECTION] [reference=REFERENCE] value_start=VALUE1 value_end=VALUE2 [position_start=S1] [position_end=S2] [case=CASE] [height=HEIGHT]
```

`position_start` defaults to `0`, `position_end` defaults to the beam length,
`case` defaults to `default`, and `direction` defaults to `FZ`.

| Option | Unit | Required | Default |
|---|---:|---:|---|
| `direction` | `FX`, `FY`, `FZ` (global), `Fy`, or `Fz` (local) | no | `FZ` |
| `reference` | `beam` or `projected` | no | `beam` |
| `value_start` | N/m | yes | none |
| `value_end` | N/m | yes | none |
| `position_start` | m | no | `0` |
| `position_end` | m | no | beam length |
| `case` | text | no | `default` |

PyNite does not support distributed moment loads on a beam.

## Snow: load per projected length

With `reference=projected`, the values refer to the length of the beam seen in the
direction of the load: for `FZ` in the x-z view, to the horizontal length.

```text
load distributed B1 reference=projected value_start=1000 value_end=1000
```

On a rafter that is 8 m wide and 6 m high (10 m long), this gives 8 kN in total, not
10 kN. A beam parallel to the load, such as a column under snow, gets no load.
`position_start` and `position_end` are still measured along the beam. The option
needs a global direction. The generated `.py` file contains the values converted to the
true beam length.

## Wind: load perpendicular to the beam

`Fz` and `Fy` (lower case) are the [local axes](../conventions.md#distributed-loads) of
the beam. In the x-z view, use `Fz`; in the x-y view, `Fy`. The load stays perpendicular
to the beam at every slope, and its values refer to the true beam length.

```text
load distributed B1 direction=Fz value_start=800 value_end=800
```

In the x-z view, positive values act towards the dashed reference fiber; use negative
values for suction on the other side. When beams are copied, rotated, or mirrored, local
loads always turn with them.

# Switching loads off

Every load command accepts `active=false`. The load stays in the script and is drawn gray, but
nothing is calculated with it. In the drawing, right-click a load and choose **Switch off** or
**Switch on**. Add the option in the script for loads that are not drawn as arrows, such as self-weight or
temperature.

```text
load node N2 direction=FX value=20000 case=W active=false
```

Loads on a [beam that is switched off](beam.md#switching-beams-off) do not act either.

# Load height

`height` (m, default `0`) is the distance between the point where a force acts
on the cross section and the shear centre. Only the
[buckling analysis](analysis.md#buckling-loads-and-shapes) uses it.

* Positive: the force presses from outside, such as a load on the top flange.
  It lowers the critical load for lateral-torsional buckling.
* Negative: the force pulls, such as a load hanging from the bottom flange.

The side follows from the direction of the given load, not from the combination
factor. Point and distributed forces on beams accept it; moments, nodal loads,
and self-weight do not.

# `load self_weight`

Applies the weight `rho * A` to every beam as a uniform load.

```text
load self_weight [direction=DIRECTION] [factor=FACTOR] [case=CASE]
```

| Option | Required | Default |
|---|---:|---|
| `direction` | no | `FZ` in the x-z view, `FY` in the x-y view |
| `factor` | no | `1`; `-1` for `FY` in the x-y view, where y points up |
| `case` | no | `default` |

The defaults act downward. `rho` is the weight per volume in N/m³ (steel:
78500). All beams need a defined cross section; the assumed default section is
rejected because its area is only a rigid placeholder.

# `load temperature`

Heats or cools a whole beam.

```text
load temperature BEAM [uniform=K] [gradient_y=K_PER_M] [gradient_z=K_PER_M] [case=CASE]
```

| Option | Unit | Default | Meaning |
|---|---:|---:|---|
| `uniform` | K | `0` | Temperature change at the centroid; positive heats |
| `gradient_y` | K/m | `0` | Increase along the local y axis |
| `gradient_z` | K/m | `0` | Increase along the local z axis (towards the reference fiber) |
| `case` | text | `default` | Load case |

At least one temperature option is required. For a temperature difference
between two faces, divide it by their distance. The material needs
[`alpha`](material.md). A free beam only deforms; internal forces arise where
the structure restrains this.

# `load prestress`

Shortens a beam as if it were tensioned before installation.

```text
load prestress BEAM value=N [case=CASE]
```

`value` (N) is the tension that the beam would have between rigid ends. The
remaining force is smaller if the structure gives way; the results show it.
A negative value describes a beam that is too long. Tendons with an
eccentricity or friction losses are not covered.

# `load jump`

Moves or turns the part of a beam behind a place against the part before it, for example
a kink that was built in, a step at a joint, or a gap.

```text
load jump BEAM direction=DIRECTION value=VALUE position=POSITION [case=CASE]
```

| Option | Meaning |
|---|---|
| `direction` | [local axis](../conventions.md#jumps-and-kinks) of the beam: `Dx`, `Dy`, `Dz` for a jump, `Rx`, `Ry`, `Rz` for a kink |
| `value` | m for a jump, rad for a kink |
| `position` | distance from the beam start in m |
| `case` | load case, `default` if missing |

```text
load jump B1 direction=Ry value=0.01 position=2
load jump B1 direction=Dz value=0.02 position=3
```

The usual directions are `Ry`, `Dz`, and `Dx` in the x-z view, and `Rz`, `Dy`, and `Dx` in the
x-y view. A free beam only moves; internal forces arise where the structure restrains this. The
beam stays connected at the place. For a spring there, divide the beam and use
[springs at the beam ends](beam.md#springs-at-the-beam-ends).

* With second-order theory, the axial force acts beside the axis after a jump `Dy` or `Dz`. The
  bending moment then steps by the axial force times the jump.
* Beams with a varying cross section, `order=3`, and the plastic hinge analysis do not support
  jumps. Beams with bedding need the [analytical solver](analysis.md#analytical-solver).

# Limits of temperature, prestress, and jumps

* PyNite needs a first-order analysis (`order=1`) for them; the analytical solver also calculates them with `order=2`. Buckling analysis is
  possible; its load factor then multiplies these loads as well.
* The beam needs a defined cross section and must not act in tension or
  compression only.
