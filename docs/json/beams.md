<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12)
<!--Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented the JSON beams collection
2026-12-21 23:27 CET: Claude Opus 5.6: Documents optional releases and axial behavior
2026-12-22 00:38 CET: Claude Opus 5.6: Documents bedding
2026-12-25 05:16 CET: Claude Opus 5.6: Adds bedding along and about local axes
2026-12-25 05:25 CET: Claude Opus 5.6: Adds cross sections that vary along a beam
2026-12-25 21:51 CET: Claude Opus 5.6: Adds springs between nodes and at beam ends, and offset beam ends
2026-12-28 23:46 CET: Claude Opus 5.6: Adds rigid beams
2026-12-29 01:12 CET: Claude Opus 5.6: Adds beams and loads that are switched off
-->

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
| `section_end` | section ID | no | constant section |
| `sections_between` | list of section IDs at equal distances | no | none |
| `material_was_default` | Boolean | no | `false` |
| `section_was_default` | Boolean | no | `false` |
| `releases_start`, `releases_end` | list of `Dx`, `Dy`, `Dz`, `Rx`, `Ry`, `Rz` | no | none released |
| `tension_only`, `compression_only` | Boolean | no | `false` |
| `rigid` | list of `EA`, `GA`, `EI`, `GI_T` that are infinite | no | none |
| `bedding` | object with `DX`, `DY`, `DZ` (global) and `Dx`, `Dy`, `Dz` (local) in N/m², and `Rx`, `Ry`, `Rz` (local) in N | no | none |
| `springs_start`, `springs_end` | object with `Dx`, `Dy`, `Dz` in N/m and `Rx`, `Ry`, `Rz` in N·m/rad | no | rigid |
| `offset_start`, `offset_end` | list of global x, y, z in m | no | at the node |
| `active` | Boolean; `false` [switches the beam off](../mfs/beam.md#switching-beams-off) | no | `true` |

Releases and springs use local beam directions. See [`beam`](../mfs/beam.md) for the rules.
