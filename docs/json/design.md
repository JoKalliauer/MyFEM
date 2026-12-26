<!-- AI created the file -->
[//]: # (Author: Claude Opus 5.6)
[comment]: # (Created: 2026-12-25)
<!--Last Changes:
2026-12-25 21:36 CET: Claude Opus 5.6: Documents the design object
2026-12-25 22:23 CET: Claude Opus 5.6: Designs steel by EN 1993-1-1 and timber by EN 1995-1-1
2026-12-26 10:09 CET: Claude Opus 5.6: Moves the design by EN 1992 to EN 1995 to extensions, with National Annexes
-->

# `design`

Optional settings of the design checks. The [command `design`](../mfs/design.md) explains them.

```json
"design": {
  "deflection": 300,
  "service": ["CH1", "CH2"],
  "annex": "DE",
  "service_class": 2,
  "durations": {"G": "permanent", "S": "short"},
  "members": [{"path": ["B1", "B2"], "deflection": 250, "L_y": 6.0, "L_LT": 2.0}]
}
```

| Field | Type | Required | Meaning |
|---|---|---:|---|
| `deflection` | positive number | no, default 300 | limit: length divided by this number |
| `service` | array of load combination IDs | no | combinations for deflections |
| `annex` | `"EN"`, `"DE"`, or `"AT"` | no, default `"EN"` | National Annex for extensions: none, Germany, or Austria |
| `gamma_M0`, `gamma_M1` | positive number | no, default of the annex | partial factors of steel |
| `gamma_M` | positive number | no, default of the annex | partial factor of timber |
| `service_class` | 1, 2, or 3 | no, default 1 | service class of timber |
| `durations` | object | no | load duration of load cases, default `permanent` |
| `members` | array | no | members with a `path` of beam IDs, which form a straight chain, and optionally their own `deflection`, `L_y`, `L_z`, `L_LT` in m, `M_cr` in Nm, and the slab of a composite beam: `slab_b`, `slab_h`, `stud_d`, `stud_h` in m, `slab_f_ck` in Pa, and `studs` together, optionally with `slab_rib` in m, `stud_f_u` in Pa, and `stud_k` |
