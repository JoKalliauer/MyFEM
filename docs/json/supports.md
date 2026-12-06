<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12
Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented the JSON supports collection
2026-12-05 19:45 CET: Copilot: Documents six editable restraint directions
)

# `supports`

Contains support records.

```json
"supports": [
  {"node":"N1","DX":true,"DY":true,"DZ":true,"RX":true,"RY":false,"RZ":true}
]
```

| Field | Type | Required | Default |
|---|---|---:|---|
| `node` | node ID | yes | none |
| `DX` | Boolean | yes | none |
| `DY` | Boolean | yes | none |
| `DZ` | Boolean | yes | none |
| `RX` | Boolean | yes | none |
| `RY` | Boolean | yes | none |
| `RZ` | Boolean | yes | none |

Each Boolean indicates whether the corresponding global translation (`D*`) or
rotation (`R*`) is restrained.
