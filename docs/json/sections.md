<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12
Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented the JSON sections collection
2026-12-22 00:06 CET: Claude Opus 5.6: Documented the optional warping constant
)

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
| `A_web` | m² | no | none |
| `A_Vy`, `A_Vz` | m² | no | rigid in shear |
| `auto_generated` | Boolean | no | `false` |

`I_w` is the warping constant about the shear centre, `W_pl_y` and `W_pl_z` are
the plastic section moduli, `A_web` is the web area, and `A_Vy` and `A_Vz` are
effective shear areas; see
[`section`](../mfs/section.md).
