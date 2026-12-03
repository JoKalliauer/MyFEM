<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12
Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented the beam command and duplicate beam handling
)

# `beam`

Adds a beam between existing nodes.

```text
beam ID NODE_START NODE_END [material=MATERIAL_ID] [section=SECTION_ID]
```

| Argument | Required | Default |
|---|---:|---|
| `ID` | yes | none |
| `NODE_START` | yes | none |
| `NODE_END` | yes | none |
| `material` | no | `default` |
| `section` | no | `default` |

The endpoints must exist and must be different. With `default`, MyFEM uses an explicitly named `default` record if present. Otherwise, it uses the first declared named material or section; if none exists, it generates the fallback property.

Identical repeated definitions are merged. If a beam ID is repeated with different endpoints or properties, the GUI asks whether to replace the earlier definition or keep it; the command-line compiler reports an error.
