<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12
Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented distributed, nodal and point loads, including defaults, directions, and cases
)

# `load node`

Applies a point force or moment at a node.

```text
load node NODE direction=DIRECTION value=VALUE case=CASE
```

`direction` is `FX`, `FZ`, or `MY`. Force values use N and moment values use N·m.

# `load point`

Applies a point force or moment to a beam, measured from its start node.

```text
load point BEAM direction=DIRECTION value=VALUE position=POSITION [case=CASE]
```

`direction` is `FX`, `FZ`, or `MY`. Force values use N, moment values use N·m,
and `position` uses m and must lie on the beam. `case` defaults to `default`.

# `load distributed`

Adds a distributed load to an existing beam.

```text
load distributed BEAM [direction=DIRECTION] value_start=VALUE1 value_end=VALUE2 [position_start=S1] [position_end=S2] [case=CASE]
```

`position_start` defaults to `0`, `position_end` defaults to the beam length,
`case` defaults to `default`, and `direction` defaults to `FZ`.

| Option | Unit | Required | Default |
|---|---:|---:|---|
| `direction` | `FX` or `FZ` | no | `FZ` |
| `value_start` | N/m | yes | none |
| `value_end` | N/m | yes | none |
| `position_start` | m | no | `0` |
| `position_end` | m | no | beam length |
| `case` | text | no | `default` |

PyNite does not support a distributed moment load on a beam; `MY` is available
for nodal and point loads.
