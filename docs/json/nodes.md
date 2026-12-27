<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12)
<!--Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented the JSON nodes collection
2026-12-05 19:45 CET: Copilot: Requires all 3D node coordinates
2026-12-27 10:35 CET: Claude Opus 5.6: Adds hinge
-->

# `nodes`

Contains model nodes.

```json
"nodes": [
  {"id":"N1","x":0.0,"y":0.0,"z":0.0}
]
```

| Field | Unit | Required | Default |
|---|---:|---:|---|
| `id` | text | yes | none |
| `x` | m | yes | none |
| `y` | m | yes | none |
| `z` | m | yes | none |
| `hinge` | Boolean | no | `false` |

Coordinates are global and all three are stored regardless of the selected
canvas projection. `hinge` connects all beams at the node by a
[hinge](../mfs/node.md#hinged-nodes).
