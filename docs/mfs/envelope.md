<!-- AI created the file -->
[//]: # (Author: Claude Opus 5.6)
[comment]: # (Created: 2026-12-25
Last Changes:
2026-12-25 05:37 CET: Claude Opus 5.6: Documented envelopes
)

# `envelope`

Calculates the largest and smallest results of loads that can act or be absent.

```text
envelope ID CASE=MIN..MAX CASE=FACTOR CASE1|CASE2=MIN..MAX
```

```text
envelope ULS G=1.0..1.35 Q1=0..1.5 Q2=0..1.5 W1|W2=0..1.5 T1=0..1.5
```

| Term | Meaning |
|---|---|
| `G=1.35` | the case always acts with this factor |
| `Q1=0..1.5` | the case can be absent, or act with up to this factor |
| `W=-1.5..1.5` | the case can act in both directions |
| `W1\|W2=0..1.5` | the cases exclude each other: at most one of them acts |

Each name is a load case or a [`train`](train.md) of moving loads, whose positions exclude
each other. A name can occur once in an envelope. The number of cases is not limited.

At every place of every beam, and for every internal force and support reaction, MyFEM takes
the most unfavourable factor of each term and adds them. This gives the same limits as
combinations of all possibilities, without calculating them: 20 cases would need more than a
million. Prescribed displacements of supports always act.

In the GUI, choose the envelope in the toolbar like a load combination. A model with envelopes
needs no [`combination`](combination.md).

## Limits

* The values do not belong together: the largest `My` and the `N` printed next to it come from
  different loads. For a design with several internal forces, use combinations. The exports to
  ConDim and INCA2 therefore leave envelopes out.
* Results can only be added in a linear calculation: `order=1`, no imperfections, no beams
  that act in tension or compression only, and defined cross sections. With second-order
  theory, use combinations.
* An envelope has no deflection line. The result file has the largest and smallest `dy` and `dz`
  of each beam.
* Extremes are searched at 40 equal steps per beam and on both sides of point loads.
* MyFEM warns if there is no load with a name.
