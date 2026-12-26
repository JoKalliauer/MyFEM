<!-- AI created the file -->
[//]: # (Author: Claude Opus 5.6)
[comment]: # (Created: 2026-12-25)
<!--Last Changes:
2026-12-25 21:36 CET: Claude Opus 5.6: Documents the stresses, deflections, and design members
2026-12-25 22:23 CET: Claude Opus 5.6: Designs steel by EN 1993-1-1 and timber by EN 1995-1-1
2026-12-26 10:09 CET: Claude Opus 5.6: Moves the design by EN 1992 to EN 1995 to extensions, with National Annexes
-->

# `design`

Sets the limits of the design checks. **Analysis > Stresses and deflections** calculates the
model, shows the checks sorted by their utilization, and writes changed limits into the
script. It checks

* elastic [normal stresses](#normal-stresses) of all beams,
* [deflections](#deflections).

The design by EN 1992 to EN 1995 is not part of MyFEM. [Extensions](../../README.md#extensions)
that are available upon request do it, one for each material. MyFEM keeps their settings with
the model:

```text
design options [deflection=300] [service=COMBINATION,COMBINATION] [annex=DE] [gamma_M0=1.0] [gamma_M1=1.0] [gamma_M=1.3] [service_class=1] [durations=CASE:short,CASE:medium]
design member path=BEAM,BEAM [deflection=250] [L_y=6] [L_z=3] [L_LT=3] [M_cr=5E5] [slab_b=2.5 slab_h=0.12 slab_f_ck=25E6 studs=40 stud_d=0.019 stud_h=0.1]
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

## Settings for extensions

MyFEM itself does not use these options.

| Option | Meaning | Default |
|---|---|---|
| `annex` | National Annex: `EN` (none, recommended values), `DE` (Germany), or `AT` (Austria) | `EN` |
| `gamma_M0`, `gamma_M1` | partial factors of steel for cross sections and for stability | those of the annex |
| `gamma_M` | partial factor of timber | that of the annex |
| `service_class` | service class of timber, `1` to `3` | `1` |
| `durations` | load duration of each load case for timber: `permanent`, `long`, `medium`, `short`, or `instantaneous` | `permanent` |
| `L_y`, `L_z` | buckling length in m for bending about the local axis y or z | that of the [buckling analysis](analysis.md#buckling-lengths), otherwise the length of the member, or twice this length if one end is free |
| `L_LT` | distance in m between lateral supports of the compressed side | length of the member |
| `M_cr` | critical moment in Nm for lateral-torsional buckling of steel | calculated |

**The length of the member is unsafe as buckling length for frames that can sway.** Request a
buckling analysis or give the lengths for them.

A steel beam with a concrete slab on its upper side needs all of these options of
`design member`:

| Option | Meaning |
|---|---|
| `slab_b`, `slab_h` | width of the slab for this beam, and its height above the ribs, in m |
| `slab_f_ck` | characteristic strength of the concrete in Pa |
| `studs` | number of headed studs, evenly spread along the whole member |
| `stud_d`, `stud_h` | diameter and height of the studs in m |

Optional are `slab_rib` (height of the ribs of a profiled sheet in m, default `0`), `stud_f_u`
(tensile strength of the studs in Pa, default `450E6`), and `stud_k` (reduction factor of the
studs for ribs).

## Normal stresses

```text
sigma = N / A + My * z / I_yy - Mz * y / I_zz
```

* The largest stress at the edge of the section is compared with `f_y` of the
  [material](material.md). Without `f_y`, only the stress is shown.
* The section needs a [shape](section.md#shapes), or `W_el_y` and `W_el_z`. With these
  moduli, the stresses of both bending moments are added, which is exact for sections with
  corners such as I-sections.
* The stresses are elastic, without shear, torsion, buckling, and partial factors of the
  material. They are no design by a code.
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
* Creep, cracking, and a camber are not included. Reduce `E` for long-term deflections, for
  timber by `1 + k_def`.
* Envelopes have no deflections. Add a `combination` for them.

Results must be verified by a qualified person.
