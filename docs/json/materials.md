<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12
Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented the JSON materials collection
2026-12-21 23:27 CET: Claude Opus 5.6: Corrects the unit of rho to N/m³, as used by the solver and exports
2026-12-22 00:38 CET: Claude Opus 5.6: Documents alpha
2026-12-22 00:59 CET: Claude Opus 5.6: Documents f_y
)

# `materials`

Contains named material records.

```json
"materials": [
  {"id":"steel","E":210000000000,"G":80770000000,"nu":0.3,"rho":78500,"auto_generated":false}
]
```

| Field | Unit | Required | Default |
|---|---:|---:|---|
| `id` | text | yes | none |
| `E` | Pa | yes | none |
| `G` | Pa | yes | none |
| `nu` | dimensionless | yes | none |
| `rho` | N/m³ (weight per volume) | yes | none |
| `alpha` | 1/K | for temperature loads | none |
| `f_y` | Pa | for the plastic hinge analysis | none |
| `auto_generated` | Boolean | no | `false` |
