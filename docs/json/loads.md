<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12)
<!--Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented JSON loads and nodal/point load records
2026-12-05 19:45 CET: Copilot: Documents 3D force and moment directions
2026-12-21 23:27 CET: Claude Opus 5.6: Documents the self-weight load
2026-12-22 00:06 CET: Claude Opus 5.6: Documents the load height
2026-12-22 00:38 CET: Claude Opus 5.6: Documents temperature and prestress
2026-12-23 22:26 CET: Claude Opus 5.6: Documents local and projected distributed loads
2026-12-26 20:03 CET: Claude Opus 5.6: Adds jumps and kinks in beams
2026-12-29 01:12 CET: Claude Opus 5.6: Adds beams and loads that are switched off
-->

# `loads`

Contains nodal loads, point loads on beams, and distributed beam loads.

```json
"loads": [
  {"type":"node","node":"N1","direction":"MY","value":1000.0,"case":"default"},
  {"type":"beam_point","beam":"B1","direction":"FZ","value":5000.0,"position":2.0,"case":"default"},
  {"type":"beam_distributed","beam":"B1","direction":"FZ","value_start":10000.0,"value_end":10000.0,"position_start":0.0,"position_end":4.0,"case":"default"}
]
```

For `node` and `beam_point`, `direction` is one of `FX`, `FY`, `FZ`, `MX`,
`MY`, or `MZ`; directions refer to global axes. `value` uses N for forces and
N·m for moments. A beam point load's `position` (m) is measured from the beam
start. `beam_distributed` supports the global directions `FX`, `FY`, and `FZ`, and
the local beam axes `Fy` and `Fz`; its values use N/m and its positions use m. With
a global direction, the optional `"reference": "projected"` relates the values to the
projected length, see [snow loads](../mfs/load.md#snow-load-per-projected-length). Every load requires a string `case`. Distributed moments
are not supported by PyNite.

Point and distributed forces on beams accept an optional `height` (m), see
[`load`](../mfs/load.md#load-height).

Every load accepts an optional `"active": false`, which
[switches it off](../mfs/load.md#switching-loads-off).

A self-weight load acts on every beam and has no target:

```json
{"type":"self_weight","direction":"FZ","factor":1.0,"case":"default"}
```

See [`load self_weight`](../mfs/load.md#load-self_weight).

Temperature and prestress loads act on a whole beam; all fields are required:

```json
{"type":"beam_temperature","beam":"B1","uniform":30.0,"gradient_y":0.0,"gradient_z":50.0,"case":"default"}
{"type":"beam_prestress","beam":"B1","value":100000.0,"case":"default"}
```

See [`load temperature`](../mfs/load.md#load-temperature).

A jump moves or turns the part of a beam behind `position` (m). `direction` is a local axis;
`value` uses m for `Dx`, `Dy`, `Dz` and rad for `Rx`, `Ry`, `Rz`:

```json
{"type":"beam_jump","beam":"B1","direction":"Ry","value":0.01,"position":2.0,"case":"default"}
```

See [`load jump`](../mfs/load.md#load-jump).
