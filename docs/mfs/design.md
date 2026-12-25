<!-- AI created the file -->
[//]: # (Author: Claude Opus 5.6)
[comment]: # (Created: 2026-12-25
Last Changes:
2026-12-25 21:36 CET: Claude Opus 5.6: Documents the stresses, deflections, and design members
)

# `design`

Sets the limits of the design checks. **Analysis > Stresses and deflections** calculates
the model, shows the checks sorted by their utilization, and writes changed limits into
the script.

```text
design options [deflection=300] [service=COMBINATION,COMBINATION]
design member path=BEAM,BEAM [deflection=250]
```

| Option | Meaning | Default |
|---|---|---|
| `deflection` | the largest deflection is the length divided by this number | `300` |
| `service` | load combinations for deflections | the characteristic ones `CH`, `CH1`, ...; otherwise all without a factor above 1; otherwise all |
| `path` | beams of a member, separated by commas | see [members](#members) |

`design options` may appear once. The options of `design member` replace those of the
whole model for this member.

## Members

A girder that is divided by nodes is still one girder. MyFEM therefore joins beams that
continue straight at a node, unless a support or another beam is there. A hinge does not
end a member. `design member` sets the beams of a member instead, for example of a main
girder with secondary beams between its supports:

```text
design member path=B1,B2,B3
```

The beams must form a straight chain.

## Normal stresses

```text
sigma = N / A + My * z / I_yy - Mz * y / I_zz
```

* The largest stress at the edge of the section is compared with `f_y` of the
  [material](material.md). Without `f_y`, only the stress is shown.
* The section needs a [shape](section.md#shapes), or `W_el_y` and `W_el_z`. With these
  moduli, the stresses of both bending moments are added, which is exact for sections with
  corners such as I-sections.
* The stresses are elastic, without shear, torsion, and buckling. They are no complete
  design by a code.
* With [envelopes](envelope.md), the extreme values of `N`, `My`, and `Mz` are combined
  although they may not act at the same time. This is on the safe side.
* All load combinations count. MyFEM says so if none of them has a load safety factor.

## Deflections

The deflection is measured across the member from the straight line between its displaced
ends, so the settlement of supports does not count. If one end is free, it is measured
from the other end, and the limit is based on twice the length: `2L/300`.

* The sway of a frame and the settlement of the ends are not checked. Look at the
  displacements for them.
* If another beam carries an end of the member, its deflection is not included.
* The deflections come from 21 places along each beam.
* Creep, cracking, and a camber are not included. Reduce `E` for long-term deflections.
* Envelopes have no deflections. Add a `combination` for them.

Results must be verified by a qualified person.
