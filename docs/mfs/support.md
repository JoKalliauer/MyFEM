<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12
Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented the support command and duplicate support handling
)

# `support`

Restrains degrees of freedom at an existing node.

```text
support NODE DX=true DZ=true RY=false [DY=true] [RX=true] [RZ=true]
```

Boolean values must be `true` or `false`. `DX`, `DZ`, and `RY` are mandatory; `DY`, `RX`, and `RZ` default to `true`.

| Degree of freedom | Meaning | Default |
|---|---|---:|
| `DX` | Translation in X | required |
| `DY` | Translation in Y | `true` |
| `DZ` | Translation in Z | required |
| `RX` | Rotation about X | `true` |
| `RY` | Rotation about Y | required |
| `RZ` | Rotation about Z | `true` |

Only one support record may exist for a node. Repeated definitions with identical restraint values are merged automatically, including when omitted degrees of freedom have their default value `true`. When saving in the GUI, conflicting definitions prompt whether to replace the earlier definition or keep it. The command-line compiler reports an error for conflicting definitions.
