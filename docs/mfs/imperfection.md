<!-- AI created the file -->
[//]: # (Author: Claude Opus 5.6)
[comment]: # (Created: 2026-12-22)
<!--Last Changes:
2026-12-22 00:06 CET: Claude Opus 5.6: Documented sway, bow, and buckling-shape imperfections
2026-12-22 01:49 CET: Claude Opus 5.6: Names the Analysis menu
-->

# `imperfection`

Adds a stress-free initial deviation from the ideal geometry.

```text
imperfection sway direction=DX value=0.005 [combination=ULS]
imperfection bow BEAM direction=DZ value=0.02 [combination=ULS]
imperfection mode number=1 value=0.02 [combination=ULS]
```

| Type | Shape | `value` |
|---|---|---|
| `sway` | The whole structure leans; a positive value moves upper nodes along `direction`. | angle in rad, at most 0.1 |
| `bow` | Parabola between the beam ends, perpendicular to the beam. | amplitude in m, at most a tenth of the length |
| `mode` | Buckling shape `number` of the load combination. | largest displacement in m |

Directions are global. "Upper" means negative z in the x-z view and positive y
in the x-y view. Several imperfections are added together. A negative `value`
reverses the direction; check both directions, because only the given one is
calculated. Without `combination`, the imperfection applies to all load
combinations. In the GUI, use **Analysis > Imperfections...**.

## How it works

The axial force `N` of each beam acts in the imperfect shape. MyFEM applies the
resulting deviation forces as equivalent nodal loads and repeats the analysis
until loads and axial forces fit together. Use
[`analysis order=2`](analysis.md) to include the growth of the deflections;
first-order analysis only gives the moments `N * e0`.

* Beams are divided into eight elements. For a bow, the largest moment is about
  0.3 % too small compared with the exact second-order solution.
* Displacements are measured from the imperfect shape.
* The support reactions in the results contain the equivalent loads.
* The signs of buckling shapes are arbitrary, so check both signs for `mode`.
* A `mode` imperfection uses only the displacements of the shape, not its twist.
  Second-order analysis does not cover lateral-torsional buckling; use the
  [buckling analysis](analysis.md#buckling-loads-and-shapes) for it.
* MyFEM does not choose values. Take them from the design standard.
* Every beam needs a defined cross section. A beam with a bow cannot act in
  tension or compression only, and cannot be split at an inner node.
