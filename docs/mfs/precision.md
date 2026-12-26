<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12)
<!--Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented the precision command
2026-12-26 20:52 CET: Claude Opus 5.6: Names the number of decimals
-->

# `precision`

Configures result values that are considered zero. It does not change the number of decimals:
MyFEM shows three, which is 0.001 kN, 0.001 kNm, and 0.001 mm.

```text
precision absolute=VALUE
precision relative=VALUE
precision absolute=VALUE relative=VALUE
```

At least one option is required. Each value must be non-negative and finite.

| Option | Required | Default |
|---|---:|---|
| `absolute` | no | `0` |
| `relative` | no | `1e-12` |

The command may set either property independently, but an option cannot be declared more than once.
