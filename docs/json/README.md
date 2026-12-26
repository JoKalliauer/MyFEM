<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12
Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Added the English MyFEM JSON manual
2026-12-05 19:45 CET: Copilot: Documents view_plane for 3D models
2026-12-21 23:27 CET: Claude Opus 5.6: Adds the optional analysis field and its buckling_modes
2026-12-22 00:06 CET: Claude Opus 5.6: Adds the optional imperfections field
2026-12-22 00:38 CET: Claude Opus 5.6: Adds the optional influence_lines field
2026-12-22 00:55 CET: Claude Opus 5.6: Adds the optional conventions field
2026-12-22 00:59 CET: Claude Opus 5.6: Adds plastic to the analysis field
2026-12-22 01:49 CET: Claude Opus 5.6: Adds the optional background field
2026-12-25 05:38 CET: Claude Opus 5.6: Adds envelopes and trains of moving loads
2026-12-25 08:16 CET: Claude Opus 5.6: Adds the analytical solver
2026-12-25 18:19 CET: Claude Opus 5.6: Records solver=pynite too
2026-12-25 21:36 CET: Claude Opus 5.6: Checks normal stresses and deflections
2026-12-25 21:51 CET: Claude Opus 5.6: Adds springs between nodes and at beam ends, and offset beam ends
2026-12-25 22:00 CET: Claude Opus 5.6: Calculates natural frequencies
2026-12-25 22:23 CET: Claude Opus 5.6: Designs steel by EN 1993-1-1 and timber by EN 1995-1-1
2026-12-26 10:09 CET: Claude Opus 5.6: Moves the design by EN 1992 to EN 1995 to extensions, with National Annexes
2026-12-26 12:03 CET: Claude Opus 5.6: Adds construction stages
2026-12-26 15:48 CET: Claude Opus 5.6: Adds model IQ100
2026-12-26 16:06 CET: Claude Opus 5.6: Adds third-order theory (large deformations)
2026-12-27 00:19 CET: Claude Opus 5.6: Holds model IQ100 out of its plane with every solver
)

# MyFEM JSON Manual

MyFEM JSON files use UTF-8, SI units, and one top-level object. `.mfs` scripts are compiled into this format.

## Top-level overview

| Field | Type | Required | Page |
|---|---|---:|---|
| `format_version` | string or legacy number | yes | [format_version](format_version.md) |
| `units` | string | yes | [units](units.md) |
| `dimension` | integer | yes | [dimension](dimension.md) |
| `view_plane` | string | yes | [view_plane](view_plane.md) |
| `materials` | array | yes | [materials](materials.md) |
| `sections` | array | yes | [sections](sections.md) |
| `nodes` | array | yes | [nodes](nodes.md) |
| `beams` | array | yes | [beams](beams.md) |
| `supports` | array | yes | [supports](supports.md) |
| `loads` | array | yes | [loads](loads.md) |
| `load_combinations` | array | yes | [load_combinations](load_combinations.md) |
| `precision` | object | no | [precision](precision.md) |
| `analysis` | object `{"order": 1, "buckling_modes": 3, "vibration_modes": 5, "mass": "QP", "plastic": true, "solver": "analytic"}` | no, default first order without buckling, natural frequencies, and plastic hinges, solved by PyNite unless the preferences of the GUI name another solver. `order` is 1, 2, or 3; 3 needs the solver `analytic`, which is then the default | [analysis](../mfs/analysis.md) |
| `springs` | array | no | [springs](springs.md) |
| `imperfections` | array | no | [imperfections](imperfections.md) |
| `influence_lines` | array | no | [influence_lines](influence_lines.md) |
| `envelopes` | array | no | [envelopes](envelopes.md) |
| `stages` | array | no | [stages](stages.md) |
| `trains` | array | no | [trains](envelopes.md) |
| `conventions` | object `{"axial": "tension"}` or `"compression"`; optionally `"shear_drawing": "axes"` or `"signs": "IQ100"` | no, default tension is positive | [convention](../mfs/convention.md), [model](../mfs/model.md#iq100): `signs` also holds a plane model out of its plane |
| `design` | object | no | [design](design.md) |
| `background` | object `{"file": "plan.png", "x": 0, "z": -6, "width": 12, "opacity": 0.5}` | no | [background](../mfs/background.md) |

Stable string IDs are used for nodes and beams. IDs must be unique within their collection. Values in JSON use metres, newtons, pascals, kilograms, seconds, and radians.
