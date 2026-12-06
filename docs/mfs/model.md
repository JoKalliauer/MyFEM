<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12
Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented the model command
2026-12-05 19:45 CET: Copilot: Documents 3D x-z and x-y projections
2026-12-05 22:04 CET: Copilot: Documents legacy 2D x-z declaration support
)

# `model`

Declares the 3D coordinate system and the 2D canvas projection.

```text
model 2D xz x=right z=down
model 3D xz x=right z=down
model 3D xy x=right y=up
```

The declaration is optional and defaults to the x-z projection. It must appear
before node and beam commands and may appear only once. `model 2D xz` is
accepted as an alias for the x-z projection; it still creates a 3D model with
all three node coordinates.

| Argument | Required | Default |
|---|---:|---|
| `model 2D xz x=right z=down` | alternative | none |
| `model 3D xz x=right z=down` | alternative | none |
| `model 3D xy x=right y=up` | alternative | none |

Both projections define all three node coordinates. Canvas-created x-z nodes
start with `y=0`; canvas-created x-y nodes start with `z=0`. The off-plane
coordinate can be edited in the node dialog.
