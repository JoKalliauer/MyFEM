<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12)
<!--Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented the JSON dimension field
2026-12-05 19:45 CET: Copilot: Documents 3D model dimensions
-->

# `dimension`

Defines the spatial dimension of the structural model.

```json
"dimension": 3
```

| Type | Required | Default |
|---|---:|---|
| integer | yes | none |

The supported value is `3`. Every node defines `x`, `y`, and `z`; select the
canvas projection separately with [`view_plane`](view_plane.md).
