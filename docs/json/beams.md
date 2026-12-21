<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12
Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented the JSON beams collection
2026-12-21 23:27 CET: Claude Opus 5.6: Documents optional releases and axial behavior
2026-12-22 00:38 CET: Claude Opus 5.6: Documents bedding
)

# `beams`

Contains beam records and references existing nodes.

```json
"beams": [
  {"id":"B1","node_start":"N1","node_end":"N2","length":4.0,"material":"steel","section":"HEB300","material_was_default":false,"section_was_default":false}
]
```

| Field | Unit | Required | Default |
|---|---:|---:|---|
| `id` | text | yes | none |
| `node_start` | node ID | yes | none |
| `node_end` | node ID | yes | none |
| `length` | m | yes | calculated |
| `material` | material ID | yes | `default` |
| `section` | section ID | yes | `default` |
| `material_was_default` | Boolean | no | `false` |
| `section_was_default` | Boolean | no | `false` |
| `releases_start`, `releases_end` | list of `Dx`, `Dy`, `Dz`, `Rx`, `Ry`, `Rz` | no | none released |
| `tension_only`, `compression_only` | Boolean | no | `false` |
| `bedding` | object with `DX`, `DY`, `DZ` in N/m² | no | none |

Releases use local beam directions. See [`beam`](../mfs/beam.md) for the rules.
