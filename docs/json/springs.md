<!-- AI created the file -->
[//]: # (Author: Claude Opus 5.6)
[comment]: # (Created: 2026-12-25)
<!--Last Changes:
2026-12-25 21:51 CET: Claude Opus 5.6: Documented springs between two nodes
-->

# `springs`

Optional list of springs between two nodes. It is omitted if there are none.

```json
"springs": [
  {"id":"S1","node_start":"N2","node_end":"N3","springs":{"DZ":5000000.0,"RY":2000000.0}}
]
```

| Field | Unit | Required |
|---|---|---:|
| `id` | text that no beam or other spring uses | yes |
| `node_start`, `node_end` | node ID | yes |
| `springs` | object with `DX`, `DY`, `DZ`, `axial` in N/m and `RX`, `RY`, `RZ` in N·m/rad | yes |

See [`spring`](../mfs/spring.md) for the rules.
