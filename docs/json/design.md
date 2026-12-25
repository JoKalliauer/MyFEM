<!-- AI created the file -->
[//]: # (Author: Claude Opus 5.6)
[comment]: # (Created: 2026-12-25
Last Changes:
2026-12-25 21:36 CET: Claude Opus 5.6: Documents the design object
2026-12-25 22:23 CET: Claude Opus 5.6: Designs steel by EN 1993-1-1 and timber by EN 1995-1-1
)

# `design`

Optional settings of the design checks. The [command `design`](../mfs/design.md) explains them.

```json
"design": {
  "deflection": 300,
  "service": ["CH1", "CH2"],
  "gamma_M1": 1.1,
  "service_class": 2,
  "durations": {"G": "permanent", "S": "short"},
  "members": [{"path": ["B1", "B2"], "deflection": 250, "L_y": 6.0, "L_LT": 2.0}]
}
```

| Field | Type | Required | Meaning |
|---|---|---:|---|
| `deflection` | positive number | no, default 300 | limit: length divided by this number |
| `service` | array of load combination IDs | no | combinations for deflections |
| `gamma_M0`, `gamma_M1` | positive number | no, default 1.0 | partial factors of steel |
| `gamma_M` | positive number | no, default 1.3 or 1.25 | partial factor of timber |
| `service_class` | 1, 2, or 3 | no, default 1 | service class of timber |
| `durations` | object | no | load duration of load cases, default `permanent` |
| `members` | array | no | members with a `path` of beam IDs, which form a straight chain, and optionally their own `deflection`, and `L_y`, `L_z`, `L_LT` in m, and `M_cr` in Nm |
