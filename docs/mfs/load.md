<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12
Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented distributed, nodal and point loads, including defaults, directions, and cases
2026-12-05 19:45 CET: Copilot: Documents global 3D force and moment axes
2026-12-21 23:27 CET: Claude Opus 5.6: Documents the self-weight load
)

# `load node`

Applies a point force or moment at a node.

```text
load node NODE direction=DIRECTION value=VALUE case=CASE
```

`direction` is one of `FX`, `FY`, `FZ`, `MX`, `MY`, or `MZ`. Force values use
N and moment values use N·m. Directions are global axes.

# `load point`

Applies a point force or moment to a beam, measured from its start node.

```text
load point BEAM direction=DIRECTION value=VALUE position=POSITION [case=CASE]
```

`direction` is one of `FX`, `FY`, `FZ`, `MX`, `MY`, or `MZ`. Force values use
N, moment values use N·m, and `position` uses m and must lie on the beam.
Directions are global axes. `case` defaults to `default`.

# `load distributed`

Adds a distributed load to an existing beam.

```text
load distributed BEAM [direction=DIRECTION] value_start=VALUE1 value_end=VALUE2 [position_start=S1] [position_end=S2] [case=CASE]
```

`position_start` defaults to `0`, `position_end` defaults to the beam length,
`case` defaults to `default`, and `direction` defaults to `FZ`.

| Option | Unit | Required | Default |
|---|---:|---:|---|
| `direction` | `FX`, `FY`, or `FZ` | no | `FZ` |
| `value_start` | N/m | yes | none |
| `value_end` | N/m | yes | none |
| `position_start` | m | no | `0` |
| `position_end` | m | no | beam length |
| `case` | text | no | `default` |

PyNite does not support distributed moment loads on a beam.

# `load self_weight`

Applies the weight `rho * A` to every beam as a uniform load.

```text
load self_weight [direction=DIRECTION] [factor=FACTOR] [case=CASE]
```

| Option | Required | Default |
|---|---:|---|
| `direction` | no | `FZ` in the x-z view, `FY` in the x-y view |
| `factor` | no | `1`; `-1` for `FY` in the x-y view, where y points up |
| `case` | no | `default` |

The defaults act downward. `rho` is the weight per volume in N/m³ (steel:
78500). All beams need a defined cross section; the assumed default section is
rejected because its area is only a rigid placeholder.
