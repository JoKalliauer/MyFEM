<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12
Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented the node command and duplicate node handling
)

# `node`

Adds a node.

```text
node ID x=X z=Z [y=Y]
```

| Argument | Unit | Required | Default |
|---|---:|---:|---|
| `ID` | text | yes | none |
| `x` | m | yes | none |
| `z` | m | yes | none |
| `y` | m | no | `0` |

Identical repeated definitions are merged. If an ID is repeated with different coordinates, the GUI asks whether to replace the earlier definition or keep it; the command-line compiler reports an error.
