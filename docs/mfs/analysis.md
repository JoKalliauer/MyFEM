<!-- AI created the file -->
[//]: # (Author: Claude Opus 5.6)
[comment]: # (Created: 2026-12-21
Last Changes:
2026-12-21 23:27 CET: Claude Opus 5.6: Documented first- and second-order analysis
2026-12-21 23:59 CET: Claude Opus 5.6: Documented buckling loads and shapes
2026-12-22 00:06 CET: Claude Opus 5.6: Documented lateral-torsional buckling
2026-12-22 00:38 CET: Claude Opus 5.6: Documented the check for mechanisms
2026-12-22 00:59 CET: Claude Opus 5.6: Documented the plastic hinge analysis
2026-12-22 01:09 CET: Claude Opus 5.6: Documented the reduction of plastic moments by axial forces
2026-12-22 01:49 CET: Claude Opus 5.6: Names the Analysis menu
2026-12-25 07:50 CET: Claude Opus 5.6: Refers to the relevant combinations
2026-12-25 08:16 CET: Claude Opus 5.6: Adds the analytical solver
2026-12-25 18:19 CET: Claude Opus 5.6: Records solver=pynite too
2026-12-25 20:41 CET: Claude Opus 5.6: Chooses the solver only in the settings, no longer in the menu Analysis
2026-12-25 21:02 CET: Claude Opus 5.6: Calculates buckling lengths
2026-12-25 22:00 CET: Claude Opus 5.6: Calculates natural frequencies
2026-12-26 14:31 CET: Claude Opus 5.6: Explains the equilibrium of second-order theory
2026-12-26 15:48 CET: Claude Opus 5.6: Describes repeated axial forces and nodes on beams
2026-12-26 16:06 CET: Claude Opus 5.6: Adds third-order theory (large deformations)
2026-12-26 16:31 CET: Claude Opus 5.6: Connects beams only at their ends, like the analytical solver
2026-12-26 20:03 CET: Claude Opus 5.6: Adds springs at beam ends, jumps, and the moment of the axial force at sliding ends
2026-12-26 20:37 CET: Claude Opus 5.6: Adds a setting for the number of elements
2026-12-26 20:59 CET: Claude Opus 5.6: Explains the equations of second-order axial forces
2026-12-26 23:43 CET: Claude Opus 5.6: Names second- and third-order theory instead of P-Delta
)

# `analysis`

Selects the theory for all load combinations and requests buckling modes and natural frequencies.

```text
analysis order=1
analysis order=2
analysis order=3
analysis buckling=3
analysis order=2 buckling=3
analysis vibration=5 mass=QP
analysis order=2 solver=analytic
```

| Option | Values | Default |
|---|---|---|
| `order` | `1`, `2`, or [`3`](#third-order) | `1` |
| `buckling` | number of buckling modes, `0` to `20` | `0` |
| `vibration` | number of [natural frequencies](#natural-frequencies), `0` to `50` | `0` |
| `mass` | load combination whose downward loads count as mass | only the beams |
| `plastic` | `true` to calculate plastic hinges and the collapse load | `false` |
| `solver` | `pynite` or [`analytic`](#analytical-solver) | `pynite`, with `order=3` `analytic` |

At least one option is required and the command may appear once.

Without `solver`, the GUI uses the solver from **Settings > Preferences**, which is PyNite unless
you change it. Write `solver=pynite` or `solver=analytic` if a model shall always use the same one.

## First and second order

`order=1` (default) is linear analysis. `order=2` is second-order
theory (PyNite calls it P-Delta analysis): equilibrium is formed on the deformed structure, so compression
increases and tension reduces deflections and moments. In the GUI, use **Analysis > Second-order theory**.

* This is second-order theory with small rotations, not a theory of large deformations: the axial force
  times the deflection adds to the moments, but rotations are assumed to be small. For large rotations, use [`order=3`](#third-order).
* The axial forces are those in equilibrium with the deformed structure, because the deflections can
  redistribute them. The analytical solver finds them by
  [solving transcendental equations](#axial-forces-of-second-order-theory). With PyNite, MyFEM adapts
  them step by step until they no longer change; PyNite alone would use the axial forces of
  first-order analysis. If there is no solution, the calculation stops with an error.
* Every beam needs a defined cross section; the assumed default is rejected.
* Results of load cases cannot be added, so an [`envelope`](envelope.md) is rejected. With first-order theory,
  **File > Export > Nonlinear MyFEM** writes the relevant combinations instead.
* Beams are subdivided internally into eight [elements](#number-of-elements). Where beams cross
  without a common node, they stay unconnected.
* A beam is only connected to the nodes at its ends. If another node lies on it, both solvers leave
  them unconnected, and the result file contains a warning. To connect them, divide the beam at the
  node. Before version `0.3.2026-12-26_16-31`, PyNite connected them rigidly.
* If a load combination exceeds the critical load, the calculation stops and
  names the direction and place of the buckling mode. This check covers
  flexural buckling and St. Venant torsional buckling without warping
  stiffness, even if `I_w` is given. Lateral-torsional buckling is not covered;
  request `buckling` modes for it.
* Initial imperfections are not added automatically. Use the
  [`imperfection`](imperfection.md) command.
* PyNite's statics table is only written for first-order analysis.

## Number of elements

PyNite divides beams into elements for second-order theory, buckling, bedding, and varying cross
sections. **Settings > Preferences > Elements of PyNite** multiplies their number by 2 or 4 for all
calculations; the result file then contains a note. Compare the results to see whether the number is sufficient: with
twice as many elements, the error of a varying cross section is about a quarter. Large models then
take longer: a second-order example took 8 s, 15 s, and 51 s.

* The setting belongs to the program, not to the model. In the generated `.py` file, it is
  `REFINEMENT`.
* The analytical solver and IQ 100 do not use it. The places of plastic hinges under distributed
  loads stay the same.

## Third order

`order=3` calculates with large displacements and rotations: equilibrium is formed on the real
deformed shape. Use it for flexible structures, or to check whether `order=2` is enough. In the
GUI, use **Analysis > Third-order theory (large deformations)**. PyNite cannot do this, so
MyFEM always uses its own solver.

* The beam is geometrically exact (Reissner, Simo), with strains from N, V, T, and M. The material stays
  linear elastic, however large the stresses are. Results agree with exact solutions, such as a cantilever
  that an end moment rolls up into a circle, in at least five digits.
* All loads keep their direction, also those along the local axes of a beam, such as wind. Loads per
  length belong to the original length.
* N, V, T, and M refer to the axes of the turned cross section. Displacements refer to the original
  axes of the beam, and rotations are the components of the rotation vector in rad.
* The loads grow in steps. If a combination exceeds the critical load, the calculation stops and names
  the direction and place where the structure gives way. MyFEM does not follow a structure
  that snaps through or buckles suddenly. With a sufficiently large side load or an initially inclined
  geometry, it also calculates the states beyond the critical load of the perfect structure.
* A plane model is calculated in its plane. If it would give way sideways, for example by
  lateral-torsional buckling, the result file contains a warning. Warping stiffness is not considered.
* Results of load cases cannot be added, as with `order=2`.
* There are no formulas in the result file.
* Not supported, in addition to the [limits of the analytical solver](#analytical-solver): bedding
  against rotation, springs at beam ends, jumps and kinks, and point loads at a released end of a beam. Exports to IQ 100 and STIFF need
  `order=1` or `order=2`.

## Analytical solver

`solver=analytic` solves the differential equations of the beams exactly instead
of dividing the beams into finite elements. In the GUI, choose
**Analytical MyFEM** in **Settings > Preferences > Solver**.
The result file then also contains the formulas of the internal forces and of
the displacements `dx`, `dy`, and `dz` along the local axes:

```text
=== FORMULAS: SLS ===
s in m from the start of each part; N and V in kN, M and T in kNm, d in mm
B1, x = 0 to 6:
  N = -500
  Vz = 30 - 10*s
  My = 30*s - 5*s^2
```

A new part starts at every point load and at the ends of distributed loads.

* Maxima and minima are exact, also between the printed points.
* With `order=2`, the influence of the axial force is exact for a constant axial
  force (sine, cosine, and exponential functions) and practically exact for a varying
  one. If the axial force has little influence, the formula is a polynomial that agrees
  within the printed accuracy. If it varies, there is no elementary formula
  for the bending moments; the values are still calculated.
* With `order=2`, temperature, prestress, [jumps and kinks](load.md#load-jump), and beam ends that
  [slide across the axis](beam.md#springs-at-the-beam-ends) are possible, unlike with PyNite.
* Shear deformation, bedding, supports with springs, springs at beam ends, releases, inclined supports,
  and prescribed displacements are supported.
* Beams beyond the critical load are rejected.

### Axial forces of second-order theory

The stiffness of a beam depends on its axial force `N`, and `N` depends on the deflections. With
`order=2`, the unknowns are therefore the displacements `u` and the axial forces `N`:

```text
K(N) u = F(N)              equilibrium of the deformed structure
N = E*A/L * du_x(u)        elongation of each beam, here without loads along the beam
```

`K` contains transcendental functions of `N`. For compression with `e = L*sqrt(-N/(E*I))`, the
stiffness against the rotation of an end, without shear deformation, is

```text
E*I/L * e*(sin(e) - e*cos(e)) / (2*(1 - cos(e)) - e*sin(e))
```

For tension, `sinh` and `cosh` take the place of `sin` and `cos`. Insert `u = K(N)^-1 F(N)` into the second equation
to get one system for the axial forces only, `R(N) = N - N*(N) = 0`. Like `x = cos(x)`, it has no
closed-form solution. MyFEM solves it with Newton's method, usually in one to three steps, until the
largest `|R|` is about 1E-10 of the largest axial force. The section `AXIAL FORCES` of the result
file lists `|R|` in kN after each step.
* Not supported: envelopes, imperfections, influence lines, buckling modes, natural frequencies, plastic
  hinges, beams that act in tension or compression only, varying cross sections, springs between
  nodes, offsets of beam ends, and the assumed default section. MyFEM then names the reason and does not calculate.

"Exact" refers to the beam theory with its assumptions, not to the real structure.

## Buckling loads and shapes

`buckling=N` calculates the `N` lowest critical load factors and buckling
shapes of every load combination (linear buckling analysis). At a factor of
2.5, the structure buckles when all loads of the combination are multiplied by
2.5. A factor of 1 or less means that the loads already exceed the critical
load; the result then contains a warning. In the GUI, use **Analysis > Buckling
analysis** and choose the shape in the toolbar.

```text
=== BUCKLING: SLS ===
Mode 1: critical load factor 3.6229, mainly DZ at beam B1
  shape B1: 0.0000 0.0000 0.0000 0.0000; 0.1250 0.0000 0.0000 0.3827; ...
Torsional buckling without warping stiffness: critical load factor 6.6046 at beam B1
```

Each shape point lists the relative position along the beam and the global
displacements `DX DY DZ`. The largest displacement of a mode is scaled to 1;
its real size and sign are undetermined.

* Modes in all directions are reported, also out of the drawing plane. The
  restraints `DY`, `RX`, and `RZ` of a support therefore matter in flat models.
* The factor also multiplies self-weight and prescribed displacements, because
  they belong to the combination.
* The axial forces come from first-order analysis, also with `order=2`.
* Tension-only and compression-only beams keep the state (active or slack) they
  have under the unfactored loads. Slack beams do not contribute.
* Flexural, torsional, and lateral-torsional buckling are covered, including
  their interaction. A mode "with twist" indicates lateral-torsional or
  flexural-torsional buckling.
* Define the warping constant [`I_w`](section.md) of open sections. For
  compressed beams without it, a separate line reports the torsional critical
  load `N = G * I_T * A / (I_yy + I_zz)`; modes far above it may be missing.
* Loads act at the shear centre unless they have a [`height`](load.md#load-height).
* Beam ends warp freely, also at fixed supports. Only a straight continuation
  with the same section transfers warping. This is on the safe side.
* Cross sections are treated as doubly symmetric. Do not use the
  lateral-torsional result for sections such as channels, angles, or tees.
* The influence of torsional moments and of the deflections before buckling on
  the critical load is neglected.
* Plate buckling, yielding, and imperfections are not covered. The critical load
  is not a design resistance.
* Every beam needs a defined cross section.

### Buckling lengths

The same calculation lists the buckling (effective) length of every compressed beam:

```text
Buckling lengths Lcr for bending about the local axes y and z:
  length B1: N = 1000 kN; y: Lcr = 12 m, Ncr = 3622.9 kN, mode 1; z: Lcr = 5.9985 m, Ncr = 4932.5 kN, mode 2
```

`N` is the largest compression of the beam, `Ncr = factor * N` its axial force when the
structure buckles, and `Lcr = pi * sqrt(E * I / Ncr)` the length of a column with pinned ends
and the same critical force.

* The factor belongs to the lowest mode in which the beam bends or leans about the
  axis by at least 10 % of the most affected beam.
* Parts that buckle independently are searched separately, with at least 10 modes each,
  even if `buckling` prints fewer. In a flat structure, these are the modes in the plane and
  out of it. `higher mode` means that the mode is not among the printed ones.
* A buckling length belongs to its load combination, because the whole structure buckles at
  once. A beam with a small `N` gets a long `Lcr`, often much longer than the beam, if it
  only restrains or follows the others. This is on the safe side, but no property of the beam.
* `Lcr < 3 m, Ncr > 500 kN, no mode found` means that no calculated mode bends the beam
  about this axis. The values are limits. `no buckling` means that there is no such mode.
* In the GUI, the text beside a shape lists the lengths that belong to it. All lengths are in
  the `.out` file.
* `with twist` marks lateral-torsional or flexural-torsional buckling. `Lcr` then also contains
  the twist and is no pure flexural buckling length.
* With a varying axial force or section, `Lcr` belongs to the largest `N` and the smallest `I`.
* Split columns: every part is a beam of its own and gets the length of the whole column.
* The lengths are for a design with first-order forces. Second-order forces with imperfections
  already contain the effect.

## Natural frequencies

`vibration=N` calculates the `N` lowest frequencies of free vibration, for example for
floors, footbridges, and earthquakes. In the GUI, use **Analysis > Natural frequencies...**,
and choose the displayed shape in the toolbar.

```text
combination QP G=1 Q=0.3
analysis vibration=5 mass=QP
```

```text
=== VIBRATION ===
Mass: 2516.7 kg (beams 715.9 kg, loads 1800.8 kg)
Vibration 1: f = 15.49 Hz, T = 0.064558 s, modal mass X 0.0 %, Y 0.0 %, Z 81.1 %, mainly DZ at beam B1
```

* The mass of the beams always counts, as `A * rho / 9.81 m/s²` (`rho` is a weight per
  volume). Loads of the type `self_weight` are therefore left out of `mass`.
* `mass` turns the downward loads of a combination into masses by `F / 9.81 m/s²`, including
  their factors. They act in all directions at the axis of the beam. Upward and horizontal
  loads and moments do not count. Without `mass`, only the beams vibrate; for a floor, this
  gives too high frequencies.
* The modal mass is the part of the whole mass that moves in a direction. For earthquakes,
  EN 1998-1 asks for a sum of at least 90 % in each relevant direction; raise `vibration`
  until it is reached. Masses at supports never move, so the sum can stay below 100 %.
* In a 2D model, only vibrations in its plane are listed. The lowest frequency out of the
  plane is printed below. A model with nodes, supports, or loads out of the plane lists all
  directions.
* With `order=2` and `mass`, the axial forces of this combination change the stiffness:
  compression lowers the frequencies.
* Shear deformation counts for sections with `A_Vy` or `A_Vz`. The rotary inertia of bending
  is neglected; the one of twist is included.
* Beams get at least eight elements. The first frequencies of a beam are accurate to about
  0.2 %.
* Beams in tension or compression only are part of the structure if they act in the
  combination of `mass`, and always without it.
* Damping, response spectra, resonance, and comfort limits are not covered. Compare the
  frequencies with the limits of your design standard.
* Not available with the analytical solver and IQ 100.

## Mechanisms

Before every calculation MyFEM checks whether the structure can move without
resistance, for example because of missing supports or too many hinges. If so,
the calculation stops, and the result file lists up to six independent motions:

```text
=== MECHANISM ===
Motion 1: mainly DZ at node N3
  shape B2: 0.0000 0.0000 0.0000 0.0000; 1.0000 0.0000 0.0000 1.0000
CALCULATION FAILED: The structure is unstable: it can move freely in 1 way, ...
```

The GUI draws the first motion after **Calculate**; choose others in the
toolbar. The check depends on the geometry only. Beams that act in tension or
compression only count as acting in both directions, so a structure can still
become unstable when they go slack.

## Plastic hinges and collapse load

`plastic=true` increases all loads of a combination together. Where the bending
moment reaches the plastic moment `M_pl = f_y * W_pl`, a hinge forms that keeps
this moment. An axial force lowers the plastic moment, and a beam can also yield
in pure tension or compression. The analysis ends when enough hinges turn the
structure into a mechanism. In the GUI, use **Analysis > Plastic hinge analysis**; the
toolbar then offers the collapse mechanism with its hinges.

```text
material steel E=210E9 G=80.77E9 nu=0.3 rho=78500 f_y=235E6
section HEB300 A=0.01491 I_yy=0.0002517 I_zz=0.00008563 I_T=0.00000185 W_pl_y=0.001869 A_web=0.00351
analysis plastic=true
```

```text
=== PLASTIC ANALYSIS: ULS ===
Hinge 1: load factor 1.2533, My of beam B1 at 0 m (1 of M_pl)
Hinge 2: load factor 1.41, My of beam B1 at 3 m (1 of M_pl)
Collapse: load factor 1.41, mainly DZ at beam B1
Hinges at collapse: My of beam B1 at 0 m; My of beam B1 at 3 m
```

The file then lists the shape of the mechanism and `N`, `My`, and `Mz` at
collapse. MyFEM confirms the load factor by both limit theorems: the forces are in
equilibrium within all limits, and the work of the loads equals the plastic work. The other results in the file stay
elastic.

A hinge that turns back becomes elastic again.

Every material needs `f_y`, and every section `W_pl_y`, `W_pl_z`, or both. In the
x-z view, bending is about local y; in the x-y view, about local z. MyFEM uses
the values as given; include partial safety factors yourself.

### Axial force and plastic moment

With `n = |N| / (f_y * A)` and `a = A_web / A`, the plastic moment is multiplied by:

| Section | Bending about local y | Bending about local z |
|---|---|---|
| without `A_web` | `1 - n` | `1 - n` |
| I-section, `n <= a` | `1 - n² / (a * (2 - a))` | `1` |
| I-section, `n > a` | `(1 - n) / (1 - a / 2)` | `1 - ((n - a) / (1 - a))²` |
| solid rectangle (`A_web = A`) | `1 - n²` | `1 - n²` |

`1 - n` is on the safe side. The formulas for I-sections treat the flanges as thin
and assume that local y is the strong axis; for an HEB300, they differ from the
exact values by up to 2 % of `M_pl`. MyFEM replaces the curves by straight lines
inside them, which lowers the moment by less than 0.5 %.

### Limits of the plastic hinge analysis

These points are **not** considered. The first three make the load factor too high:

* Shear forces and torsion also reduce the plastic moment.
* Bending about both axes at one place is checked separately for each axis; a
  warning names the beams.
* Buckling and second-order effects are not included. Use the
  [buckling analysis](#buckling-loads-and-shapes) in addition.
* The rotation capacity is not checked. The cross sections must be able to form
  plastic hinges (class 1 in Eurocode 3).

Under distributed loads, a hinge can form at 39 equally spaced places of the
beam. This raises the load factor by less than about 0.2 %. The analysis is not
possible with `order=2`, imperfections, or beams that act in tension or
compression only.
