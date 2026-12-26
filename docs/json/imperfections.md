<!-- AI created the file -->
[//]: # (Author: Claude Opus 5.6)
[comment]: # (Created: 2026-12-22)
<!--Last Changes:
2026-12-22 00:06 CET: Claude Opus 5.6: Documented initial imperfections
-->

# `imperfections`

Optional list of initial imperfections. It is omitted if there are none.

```json
"imperfections": [
  {"type":"sway","direction":"DX","value":0.005},
  {"type":"bow","beam":"B1","direction":"DZ","value":0.02,"combination":"ULS"},
  {"type":"mode","number":1,"value":0.02}
]
```

The fields equal the options of the
[`imperfection` command](../mfs/imperfection.md). `combination` is optional;
without it, the imperfection applies to all load combinations.
