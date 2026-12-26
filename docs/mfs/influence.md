<!-- AI created the file -->
[//]: # (Author: Claude Opus 5.6)
[comment]: # (Created: 2026-12-22)
<!--Last Changes:
2026-12-22 00:38 CET: Claude Opus 5.6: Documented influence lines
2026-12-22 01:49 CET: Claude Opus 5.6: Defines reactions of inclined supports; names the Analysis menu
-->

# `influence`

Requests an influence line: the value of one quantity while a unit load moves
over the structure.

```text
influence section BEAM component=My position=2 [direction=FZ] [factor=1] [path=B1,B2]
influence reaction NODE component=FZ [direction=FZ] [factor=1] [path=B1,B2]
```

| Option | Meaning | Default |
|---|---|---|
| `component` | `section`: `N`, `Vy`, `Vz`, `T`, `My`, `Mz` in local axes; `reaction`: `FX` ... `MZ` in global axes | required |
| `position` | distance from the beam start in m (`section` only) | required |
| `direction` | global direction of the moving force | downward |
| `factor` | size and sign of the moving force | `1`; `-1` for `FY` in the x-y view |
| `path` | beams that carry the moving load | all beams perpendicular to it |

For bending in the x-z view use `My` and `Vz`, in the x-y view `Mz` and `Vy`.
A reaction component at an [inclined support](support.md#inclined-supports) acts along
the turned axis of the support.

In the GUI, use **Analysis > Influence lines...** and choose the displayed line in
the toolbar. Positive values are drawn in the direction of the load.

## Results

```text
=== INFLUENCE LINES ===
Influence line 1: My of beam B1 at 2 m, moving load FZ = 1
  line B1: 0 0; 0.05 0.2; ...
  max: 1.33333 with the load on B1 at 2 m
  min: 0 with the load on B1 at 0 m
```

Each pair is the relative position on the beam and the value per newton of
load: m for moments, dimensionless for forces. Multiply it by the real load.
A shear force jumps at its section, so this position occurs twice. Signs follow
the [conventions](../conventions.md#internal-forces-and-influence-lines).

* Loads of the model do not matter. The structure must be linear: `order=1` and
  no beams that act in tension or compression only.
* Every beam needs a defined cross section.
* The worst position of several axles is found by a [`train`](train.md).
