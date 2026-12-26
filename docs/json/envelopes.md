<!-- AI created the file -->
[//]: # (Author: Claude Opus 5.6)
[comment]: # (Created: 2026-12-25)
<!--Last Changes:
2026-12-25 05:37 CET: Claude Opus 5.6: Documented the envelopes and trains collections
-->

# `envelopes` and `trains`

Optional lists of extreme superpositions and of trains of moving loads.

```json
"envelopes": [
  {"id":"ULS","terms":[
    {"cases":["G"],"min":1.0,"max":1.35},
    {"cases":["W1","W2"],"min":0.0,"max":1.5},
    {"cases":["T1"],"min":0.0,"max":1.5}
  ]}
],
"trains": [
  {"id":"T1","path":["B1","B2"],"axles":[100000.0,100000.0],"spacing":[1.2],"steps":100,"direction":"FZ"}
]
```

All shown fields are required. The `cases` of a term exclude each other; they are load cases or
IDs of `trains`. `spacing` has one distance for each gap between two axles. See
[`envelope`](../mfs/envelope.md) and [`train`](../mfs/train.md) for the meaning.

With `envelopes`, the list `load_combinations` can be empty.
