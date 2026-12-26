<!-- AI created the file -->
[//]: # (Author: Claude Opus 5.6)
[comment]: # (Created: 2026-12-26)
<!--Last Changes:
2026-12-26 12:00 CET: Claude Opus 5.6: Documented the stages field
-->

# `stages`

Optional array of construction stages, in the order of construction. The
[`stage` command](../mfs/stage.md) explains their meaning.

```json
"stages": [
  {"id": "S1", "cases": {"G": 1.0}},
  {"id": "S2", "cases": {}, "beams": ["BC"], "removed_supports": ["P"]}
]
```

| Field | Type | Required | Meaning |
|---|---|---:|---|
| `id` | string | yes | name; also unique among combinations and envelopes |
| `cases` | object | yes | load cases and their factors from this stage on |
| `beams` | array of beam IDs | no | beams built in this stage |
| `supports` | array of node IDs | no | supports built in this stage |
| `removed_beams` | array of beam IDs | no | beams removed in this stage |
| `removed_supports` | array of node IDs | no | supports removed in this stage |
