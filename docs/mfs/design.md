<!-- AI created the file -->
[//]: # (Author: Claude Opus 5.6)
[comment]: # (Created: 2026-12-25
Last Changes:
2026-12-25 21:36 CET: Claude Opus 5.6: Documents the stresses, deflections, and design members
2026-12-25 22:23 CET: Claude Opus 5.6: Designs steel by EN 1993-1-1 and timber by EN 1995-1-1
)

# `design`

Sets the limits of the design checks. **Analysis > Design checks (EC3, EC5)** calculates
the model, shows the checks sorted by their utilization, and writes changed limits into
the script. It checks

* [steel](#steel-en-1993-1-1) by EN 1993-1-1 and [timber](#timber-en-1995-1-1) by
  EN 1995-1-1: cross sections, and the stability of members,
* elastic [normal stresses](#normal-stresses) of all beams,
* [deflections](#deflections).

```text
design options [deflection=300] [service=COMBINATION,COMBINATION] [gamma_M0=1.0] [gamma_M1=1.0] [gamma_M=1.3] [service_class=1] [durations=CASE:short,CASE:medium]
design member path=BEAM,BEAM [deflection=250] [L_y=6] [L_z=3] [L_LT=3] [M_cr=5E5]
```

| Option | Meaning | Default |
|---|---|---|
| `deflection` | the largest deflection is the length divided by this number | `300` |
| `service` | load combinations for deflections | the characteristic ones `CH`, `CH1`, ...; otherwise all without a factor above 1; otherwise all |
| `gamma_M0`, `gamma_M1` | partial factors of steel for cross sections and for stability | `1.0` |
| `gamma_M` | partial factor of timber | `1.3` for solid timber, `1.25` for glulam |
| `service_class` | service class of timber, `1` to `3` | `1` |
| `durations` | load duration of each load case for timber: `permanent`, `long`, `medium`, `short`, or `instantaneous` | `permanent` |
| `path` | beams of a member, separated by commas | see [members](#members) |
| `L_y`, `L_z` | buckling length in m for bending about the local axis y or z | see [buckling lengths](#buckling-lengths) |
| `L_LT` | distance in m between lateral supports of the compressed side | length of the member |
| `M_cr` | critical moment in Nm for lateral-torsional buckling of steel | calculated |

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

## Buckling lengths

MyFEM takes the first of these that it finds:

1. `L_y` and `L_z` of `design member`,
2. the [buckling lengths](analysis.md#buckling-lengths) of the buckling analysis
   (`analysis buckling=N`) for the same load combination,
3. the length of the member, or twice this length if one end is free.

**The length of the member is unsafe for frames that can sway.** Request a buckling analysis
or give the lengths for them. The table names the source of each length. In 2D models, the
third rule assumes that the ends of the members are held out of the plane.

The buckling analysis does not assume this: without lateral supports, a plane frame falls over
sideways, and the buckling lengths out of the plane are long. If bracing holds the nodes, add
supports such as `support N2 DX=false DY=true DZ=false RX=false RY=false RZ=false`, or
give `L_z`. A weakly compressed beam can also get a long buckling length, because it buckles
together with others; this is on the safe side.

## Steel (EN 1993-1-1)

Steel is every material with `f_y` and `E` between 190 and 220 GPa. The sections need a
rolled [profile](section.md#rolled-profiles), such as `profile=HEB300`, or the solid
shape `rectangle` or `circle`.

| Check | Method |
|---|---|
| Class of the section | table 5.2, for `N`, `My`, and `Mz` increased together up to the resistance; 5.5.2 (9) for cross sections |
| `N`, `My`, `Mz` | linear sum (6.2) of 6.2.1 (7), plastic for the classes 1 and 2, elastic for 3 |
| `Vy`, `Vz` | plastic shear resistance, 6.2.6, with `eta = 1.0` |
| Bending with high shear | above half of the shear resistance, `f_y` is reduced for the whole section, 6.2.8 |
| Buckling | flexural and torsional buckling, 6.3.1, with the curves of table 6.2 |
| Lateral-torsional buckling | general case 6.3.2.2 |
| `N` with bending | (6.61) and (6.62) with annex B and all `C_m = 1` |

* Several of these choices are on the safe side: the linear sum, `C_m = 1`, and the largest
  forces of a member as if they acted at the same place. A more detailed check can
  give a lower utilization.
* `M_cr` is the smaller value of a uniform moment and of a uniform load on the top flange
  (`C1 = 1.127`, `C2 = 0.454`), with both ends held laterally and against twist. Loads above
  the top flange give lower values: use `M_cr`.
* A member with a free end needs `M_cr` as soon as it bends about its strong axis. The
  [buckling analysis](analysis.md#buckling-loads-and-shapes) can calculate it.
* `f_y` is not reduced for thick flanges. The curves are those for steel up to S420, which is
  on the safe side for S460.

Not covered, and listed as not checked: class 4, shear buckling of the web, other
sections, sections that vary along the beam or the member, and the stability of bent
solid sections. Torsion is only mentioned. Net sections, connections, and concentrated
forces on the web are not checked.

## Timber (EN 1995-1-1)

Timber is every material with the option [`timber`](material.md#timber). The section needs
the shape `rectangle` or `circle`. The grain runs along the beam.

| Check | Equations |
|---|---|
| Tension or compression, with bending | (6.1), (6.2), (6.11), (6.12), (6.17) to (6.20) |
| Shear, with `k_cr = 0.67` | (6.13) |
| Columns and beams in compression | (6.23), (6.24) |
| Lateral-torsional buckling | (6.33), (6.35) |

* `k_mod` follows from `service_class` and from the shortest load of the combination,
  table 3.1. Without `durations`, all loads count as permanent, which is on the safe side.
* Also add a combination of the permanent loads alone. Its lower `k_mod` can decide.
* The effective length for lateral-torsional buckling is `L_LT + 2 h`, which includes
  loads on the top. (6.32) is used for solid timber and glulam.
* (6.33) and (6.35) have no term for bending about the weak axis; MyFEM adds it.
* `k_h` and `k_sys` are 1, on the safe side.
* Not checked: torsion (only mentioned), compression across the grain at supports,
  notches, holes, curved or tapered beams, connections, and vibration of floors.

National Annexes can require other values than the recommended ones, for example
`gamma_M1 = 1.1`, or another `gamma_M` or `k_cr`. The design for fire is not covered. With
[envelopes](envelope.md), the extreme values of all internal forces are combined, and the
longest load of the envelope decides `k_mod`.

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
