<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12
Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented JSON loads and nodal/point load records
)

# `loads`

Contains nodal loads, point loads on beams, and distributed beam loads.

```json
"loads": [
  {"type":"node","node":"N1","direction":"MY","value":1000.0,"case":"default"},
  {"type":"beam_point","beam":"B1","direction":"FZ","value":5000.0,"position":2.0,"case":"default"},
  {"type":"beam_distributed","beam":"B1","direction":"FZ","value_start":10000.0,"value_end":10000.0,"position_start":0.0,"position_end":4.0,"case":"default"}
]
```

For `node`, `direction` is `FX`, `FZ`, or `MY`; `value` uses N for forces
and N·m for moments. `beam_point` uses the same directions and units, and its
`position` (m) is measured from the beam start. `beam_distributed` supports
`FX` and `FZ`; its values use N/m and its positions use m. Every load requires
a string `case`.
