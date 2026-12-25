<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12
Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented the combination command
2026-12-25 05:38 CET: Claude Opus 5.6: Documented envelopes and trains
)

# `combination`

Defines a load combination.

```text
combination ID CASE1=FACTOR1 CASE2=FACTOR2
```

At least one `CASE=FACTOR` option is required. Factors are dimensionless numbers. Duplicate combination IDs are rejected.

| Argument | Required | Default |
|---|---:|---|
| `ID` | yes | none |
| `CASE=FACTOR` | at least one | none |

If no combination is declared, MyFEM creates `SLS` with `default=1` only when all loads use the `default` case. A combination or an [`envelope`](envelope.md) is required for custom load cases. An envelope finds the extreme values of loads that can also be absent.
