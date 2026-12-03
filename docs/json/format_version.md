<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12
Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented the JSON format_version field
)

# `format_version`

Identifies the model schema.

```json
"format_version": "0.2.2026-11-27"
```

| Type | Required | Default |
|---|---:|---|
| string or legacy numeric `0.2` | yes | none |

New files are written as a canonical date-based `0.2` string. Older compatible `0.2` models can be loaded. A format-breaking change requires a new major/minor base.
