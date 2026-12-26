<!-- AI created the file -->
[//]: # (Author: Claude Opus 5.6)
[comment]: # (Created: 2026-12-22)
<!--Last Changes:
2026-12-22 00:38 CET: Claude Opus 5.6: Documented the influence_lines collection
-->

# `influence_lines`

Optional list of requested influence lines.

```json
"influence_lines": [
  {"type":"section","beam":"B1","position":2.0,"component":"My","direction":"FZ","factor":1.0,"path":["B1","B2"]},
  {"type":"reaction","node":"N1","component":"FZ","direction":"FZ","factor":1.0,"path":["B1","B2"]}
]
```

All shown fields are required. See [`influence`](../mfs/influence.md) for their
meaning. `path` lists the loaded beams; the `.mfs` compiler fills it in if the
command does not name them.
