<!-- AI created the file -->
[//]: # (Author: Claude Opus 5.6)
[comment]: # (Created: 2026-12-25
Last Changes:
2026-12-25 21:36 CET: Claude Opus 5.6: Documents the design object
)

# `design`

Optional settings of the design checks. The [command `design`](../mfs/design.md) explains them.

```json
"design": {
  "deflection": 300,
  "service": ["CH1", "CH2"],
  "members": [{"path": ["B1", "B2"], "deflection": 250}]
}
```

| Field | Type | Required | Meaning |
|---|---|---:|---|
| `deflection` | positive number | no, default 300 | limit: length divided by this number |
| `service` | array of load combination IDs | no | combinations for deflections |
| `members` | array | no | members with a `path` of beam IDs, which form a straight chain, and optionally their own `deflection` |
