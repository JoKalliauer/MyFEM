<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12)
<!--Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented the JSON load_combinations collection
2026-12-25 05:38 CET: Claude Opus 5.6: Documented envelopes and trains
-->

# `load_combinations`

Contains load-combination records.

```json
"load_combinations": [
  {"id":"SLS","cases":{"default":1.0},"generated_default":true}
]
```

| Field | Required | Default |
|---|---:|---|
| `id` | yes | none |
| `cases` | yes | none |
| `generated_default` | no | `false` |

Each `cases` object maps a load-case ID to a dimensionless factor. If no combination is defined, MyFEM generates `SLS` only for the `default=1` load case. The list can be empty if the model has [`envelopes`](envelopes.md).
