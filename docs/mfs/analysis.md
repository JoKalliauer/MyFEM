<!-- AI created the file -->
[//]: # (Author: Claude Opus 5.6)
[comment]: # (Created: 2026-12-21
Last Changes:
2026-12-21 23:27 CET: Claude Opus 5.6: Documented first- and second-order analysis
2026-12-21 23:59 CET: Claude Opus 5.6: Documented buckling loads and shapes
2026-12-22 00:06 CET: Claude Opus 5.6: Documented lateral-torsional buckling
2026-12-22 00:38 CET: Claude Opus 5.6: Documented the check for mechanisms
)

# `analysis`

Selects the theory for all load combinations and requests buckling modes.

```text
analysis order=1
analysis order=2
analysis buckling=3
analysis order=2 buckling=3
```

| Option | Values | Default |
|---|---|---|
| `order` | `1` or `2` | `1` |
| `buckling` | number of buckling modes, `0` to `20` | `0` |

At least one option is required and the command may appear once.

## First and second order

`order=1` (default) is linear analysis. `order=2` runs PyNite's P-Delta
analysis: equilibrium is formed on the deformed structure, so compression
increases and tension reduces deflections and moments. In the GUI, use **File > Second-order analysis (P-Delta)**.

* Every beam needs a defined cross section; the assumed default is rejected.
* Beams are subdivided internally into eight elements. Where beams cross
  without a common node, they stay unconnected.
* If a load combination exceeds the critical load, the calculation stops and
  names the direction and place of the buckling mode. This check covers
  flexural buckling and St. Venant torsional buckling without warping
  stiffness, even if `I_w` is given. Lateral-torsional buckling is not covered;
  request `buckling` modes for it.
* Initial imperfections are not added automatically. Use the
  [`imperfection`](imperfection.md) command.
* PyNite's statics table is only written for first-order analysis.

## Buckling loads and shapes

`buckling=N` calculates the `N` lowest critical load factors and buckling
shapes of every load combination (linear buckling analysis). At a factor of
2.5, the structure buckles when all loads of the combination are multiplied by
2.5. A factor of 1 or less means that the loads already exceed the critical
load; the result then contains a warning. In the GUI, use **File > Buckling
analysis** and choose the shape in the toolbar.

```text
=== BUCKLING: SLS ===
Mode 1: critical load factor 3.6229, mainly DZ at beam B1
  shape B1: 0.0000 0.0000 0.0000 0.0000; 0.1250 0.0000 0.0000 0.3827; ...
Torsional buckling without warping stiffness: critical load factor 6.6046 at beam B1
```

Each shape point lists the relative position along the beam and the global
displacements `DX DY DZ`. The largest displacement of a mode is scaled to 1;
its real size and sign are undetermined.

* Modes in all directions are reported, also out of the drawing plane. The
  restraints `DY`, `RX`, and `RZ` of a support therefore matter in flat models.
* The factor also multiplies self-weight and prescribed displacements, because
  they belong to the combination.
* The axial forces come from first-order analysis, also with `order=2`.
* Tension-only and compression-only beams keep the state (active or slack) they
  have under the unfactored loads. Slack beams do not contribute.
* Flexural, torsional, and lateral-torsional buckling are covered, including
  their interaction. A mode "with twist" indicates lateral-torsional or
  flexural-torsional buckling.
* Define the warping constant [`I_w`](section.md) of open sections. For
  compressed beams without it, a separate line reports the torsional critical
  load `N = G * I_T * A / (I_yy + I_zz)`; modes far above it may be missing.
* Loads act at the shear centre unless they have a [`height`](load.md#load-height).
* Beam ends warp freely, also at fixed supports. Only a straight continuation
  with the same section transfers warping. This is on the safe side.
* Cross sections are treated as doubly symmetric. Do not use the
  lateral-torsional result for sections such as channels, angles, or tees.
* The influence of torsional moments and of the deflections before buckling on
  the critical load is neglected.
* Plate buckling, yielding, and imperfections are not covered. The critical load
  is not a design resistance.
* Every beam needs a defined cross section.

## Mechanisms

Before every calculation MyFEM checks whether the structure can move without
resistance, for example because of missing supports or too many hinges. If so,
the calculation stops, and the result file lists up to six independent motions:

```text
=== MECHANISM ===
Motion 1: mainly DZ at node N3
  shape B2: 0.0000 0.0000 0.0000 0.0000; 1.0000 0.0000 0.0000 1.0000
CALCULATION FAILED: The structure is unstable: it can move freely in 1 way, ...
```

The GUI draws the first motion after **Calculate**; choose others in the
toolbar. The check depends on the geometry only. Beams that act in tension or
compression only count as acting in both directions, so a structure can still
become unstable when they go slack.
