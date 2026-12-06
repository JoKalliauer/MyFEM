<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12
Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented the JSON format_version field
2026-12-05 19:45 CET: Copilot: Documents breaking 0.3 model format
)

# `format_version`

Identifies the model schema.

```json
"format_version": "0.3.2026"
```

| Type | Required | Default |
|---|---:|---|
| string or legacy numeric `0.3` | yes | none |

New files are written with the canonical `0.3` version string. The 0.3 format
is incompatible with 0.2 models and `.mfs` scripts; only 0.3 versions are
accepted. Format-breaking changes require a new major/minor base.
