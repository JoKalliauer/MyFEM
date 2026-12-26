<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12)
<!--Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented the JSON sections collection
2026-12-22 00:06 CET: Claude Opus 5.6: Documented the optional warping constant
2026-12-22 09:39 CET: Claude Opus 5.6: Documented section shapes
2026-12-23 00:50 CET: Claude Opus 5.6: Documented the bars of circles
2026-12-25 21:36 CET: Claude Opus 5.6: Checks normal stresses and deflections
2026-12-25 22:23 CET: Claude Opus 5.6: Designs steel by EN 1993-1-1 and timber by EN 1995-1-1
-->

# `sections`

Contains named cross-section records.

```json
"sections": [
  {"id":"HEB300","A":0.01491,"I_yy":0.0002517,"I_zz":0.00008563,"I_T":0.00000185,"auto_generated":false}
]
```

| Field | Unit | Required | Default |
|---|---:|---:|---|
| `id` | text | yes | none |
| `A` | m² | yes | none |
| `I_yy` | m⁴ | yes | none |
| `I_zz` | m⁴ | yes | none |
| `I_T` | m⁴ | yes | none |
| `I_w` | m⁶ | no | `0` |
| `W_pl_y`, `W_pl_z` | m³ | for `plastic` of `analysis` | none |
| `W_el_y`, `W_el_z` | m³ | for stresses without a shape | none |
| `A_web` | m² | no | none |
| `A_Vy`, `A_Vz` | m² | no | rigid in shear |
| `shape` | object | no | none |
| `I_yz` | m⁴ | no | `0` |
| `profile` | text | for the design of steel | none |
| `auto_generated` | Boolean | no | `false` |

`I_w` is the warping constant about the shear centre, `W_pl_y` and `W_pl_z` are
the plastic section moduli, `W_el_y` and `W_el_z` the elastic ones, `A_web` is the web area, and `A_Vy` and `A_Vz` are
effective shear areas; see
[`section`](../mfs/section.md).

`profile` is the name of a rolled profile, such as `HEB300`, whose values are given in the
other fields.

`shape` holds the dimensions in m:

```json
{"type":"rectangle","b":0.3,"h":0.5}
{"type":"circle","d":0.4}
{"type":"circle","d":0.5,"bars":12,"bar_d":0.02,"bar_distance":0.05}
{"type":"rectangles","rectangles":[{"b":1.0,"h":0.2,"y":0.0,"z":0.1},{"b":0.3,"h":0.5,"y":0.0,"z":0.45}]}
{"type":"polygon","points":[[0.0,0.0],[0.3,0.0],[0.3,0.5]]}
```

`bars`, `bar_d`, and `bar_distance` are optional, but only possible together; see
[reinforced circles](../mfs/section.md#reinforced-circles).

The solver uses `A`, `I_yy`, and the other values, not `shape`. If you change the
dimensions in a JSON file by hand, also change these values, or edit the `.mfs`
script, which calculates them. `I_yz` is the integral of `y * z` over the area, given
if it is not zero; the solver ignores it and warns.
