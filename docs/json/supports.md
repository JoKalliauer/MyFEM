<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12)
<!--Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented the JSON supports collection
2026-12-05 19:45 CET: Copilot: Documents six editable restraint directions
2026-12-21 23:27 CET: Claude Opus 5.6: Documents optional springs and displacements
2026-12-22 01:49 CET: Claude Opus 5.6: Documents the rotation of inclined supports
-->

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

Two optional objects map directions to values:

```json
{"node":"N2","DX":false,"DY":true,"DZ":false,"RX":true,"RY":true,"RZ":true,
 "springs":{"DZ":5000000.0},"displacements":{"RY":0.001}}
```

`springs` (N/m or N·m/rad) requires the direction to be `false`,
`displacements` (m or rad) requires it to be `true`.
An optional object `rotation` with `RX`, `RY`, and `RZ` in rad turns all
directions of the support, for example `"rotation":{"RY":0.5236}`.
See [`support`](../mfs/support.md) for the rules.
