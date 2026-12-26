<!-- AI created the file -->
[//]: # (Author: Claude Opus 5.6)
[comment]: # (Created: 2026-12-25)
<!--Last Changes:
2026-12-25 05:37 CET: Claude Opus 5.6: Documented trains of moving loads
-->

# `train`

Defines axle loads that move together over beams, such as a vehicle on a bridge.

```text
train ID path=B1,B2 axles=100E3,100E3 spacing=1.2 [steps=100] [direction=FZ]
```

| Option | Meaning | Default |
|---|---|---|
| `path` | beams that carry the train; they must form a chain | required |
| `axles` | loads of the axles in N, the leading axle first | required |
| `spacing` | distances between the axles in m, along the beams; one value for all, or one for each gap | required for several axles |
| `steps` | number of equal steps; there is one more position | `100` |
| `direction` | global direction of the loads: `FX`, `FY`, or `FZ` | `FZ`; `FY` in the x-y view |

A train acts only in an [`envelope`](envelope.md). Its ID is used there like a load case, and its
positions exclude each other:

```text
train T1 path=B1,B2,B3 axles=100E3,100E3 spacing=1.2
envelope ULS G=1.0..1.35 T1=0..1.5
```

* The leading axle starts at the beginning of the path. The train moves until the last axle
  is at the end of the path. Axles that are not on the path do not act.
* The path begins at the end of the chain whose beam is listed first. A single beam is passed
  from its start to its end.
* Loads are positive along `direction`. In the x-y view, downward loads are negative:
  `axles=-100E3,-100E3`.
* With unequal axles or distances, the opposite direction can be worse. Define a second train
  with the axles in reverse order, and use both as alternatives: `T1|T2=0..1.5`.
* Between two steps, a peak can be slightly larger. More steps are more accurate; up to 1000
  are possible.
* Dynamic factors are not included. Put them into the factor or the axle loads.
* Splitting a beam keeps the path. Deleting a beam in the middle of the path deletes the train.

[`influence`](influence.md) shows how a single moving load affects one quantity.
