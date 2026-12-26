<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12
Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented the section command and first-declared section as the implicit default
2026-12-22 00:06 CET: Claude Opus 5.6: Documented the optional warping constant
2026-12-22 00:59 CET: Claude Opus 5.6: Documented the plastic section moduli
2026-12-22 01:09 CET: Claude Opus 5.6: Documented the web area
2026-12-22 01:17 CET: Claude Opus 5.6: Documented shear areas
2026-12-22 09:39 CET: Claude Opus 5.6: Documented section shapes
2026-12-22 23:58 CET: Claude Opus 5.6: Documented the smaller area of the fallback section
2026-12-23 00:50 CET: Claude Opus 5.6: Documented reinforced circles
2026-12-23 22:43 CET: Claude Opus 5.6: Documented rolled profiles
2026-12-25 21:36 CET: Claude Opus 5.6: Checks normal stresses and deflections
2026-12-25 22:23 CET: Claude Opus 5.6: Designs steel by EN 1993-1-1 and timber by EN 1995-1-1
2026-12-26 10:09 CET: Claude Opus 5.6: Moves the design by EN 1992 to EN 1995 to extensions, with National Annexes
)

# `section`

Defines a beam cross section.

```text
section ID A=0.01491 I_yy=0.0002517 I_zz=0.00008563 I_T=0.00000185 [I_w=0.000001688] [W_pl_y=0.001869] [W_pl_z=0.0008701] [W_el_y=0.001678] [W_el_z=0.0005709] [A_web=0.00351] [A_Vy=0.0095] [A_Vz=0.0031]
```

`A`, `I_yy`, `I_zz`, and `I_T` are required unless a [shape](#shapes) or a
[profile](#rolled-profiles) is given. Duplicate IDs are rejected.

| Property | Unit | Required | Default |
|---|---:|---:|---|
| `A` | m² | yes | none |
| `I_yy` | m⁴ | yes | none |
| `I_zz` | m⁴ | yes | none |
| `I_T` | m⁴ | yes | none |
| `I_w` | m⁶ | no | `0` |
| `W_pl_y`, `W_pl_z` | m³ | for the plastic hinge analysis | none |
| `W_el_y`, `W_el_z` | m³ | for [stresses](design.md#normal-stresses) without a shape | none |
| `A_web` | m² | no | none |
| `A_Vy`, `A_Vz` | m² | no | rigid in shear |

`I_w` is the warping constant. Only the
[buckling analysis](analysis.md#buckling-loads-and-shapes) uses it, for
torsional and lateral-torsional buckling. Without it, critical loads of open
sections such as I-beams are underestimated.

`W_pl_y` and `W_pl_z` are the plastic section moduli for bending about local y
and z. Only the [plastic hinge analysis](analysis.md#plastic-hinges-and-collapse-load)
uses them.

`A_web` is the web area of an I-section, `A - 2 * b * t_f`, at most `0.8 * A`.
For a solid rectangle, set it equal to `A`. The plastic hinge analysis uses it to
[reduce the plastic moment](analysis.md#axial-force-and-plastic-moment) by the
axial force more precisely.

## Shapes

Instead of the values, give a shape. MyFEM then calculates `A`, `I_yy`, `I_zz`,
`I_T`, `W_pl_y`, and `W_pl_z`, and for a rectangle `A_web`:

```text
section R shape=rectangle b=0.3 h=0.5
section C shape=circle d=0.4
section T shape=rectangles rectangles=1.0,0.2,0,0.1;0.3,0.5,0,0.45
section P shape=polygon points=0,0;0.3,0;0.4,0.5;-0.1,0.5
```

| Shape | Options, in m |
|---|---|
| `rectangle` | `b` along local y, `h` along local z |
| `circle` | diameter `d` (solid) |
| `rectangles` | `b,h,y,z` for each rectangle; `y,z` is its centre |
| `polygon` | `y,z` of each corner, in order around the section |

`;` separates rectangles or corners, `,` separates values. Values in these lists
therefore need a decimal point; formulas such as `0.2+0.5/2` are possible.

* The local axes are those of the [conventions](../conventions.md#section-shapes).
  In a 2D x-z model, `h` is the visible height; in a 2D x-y model it is `b`.
* The origin of `y` and `z` is free: the beam axis always runs through the centroid.
* Rectangles must share edges and must not overlap. They may enclose holes, so four
  plates form a box section. They act as one section, as if welded or glued.
* A polygon closes itself. Its edges must not cross or touch.
* `I_T` is exact for rectangles and circles. For the other shapes, MyFEM solves the
  torsion problem numerically, usually to better than 0.1 % (about 0.3 % for plates
  200 times longer than thick).
* Fillets are not included, so rolled sections have slightly higher table values.
* `I_w`, `A_Vy`, and `A_Vz` are not calculated: without them, the beam has no warping
  stiffness and is rigid in shear.
* Options such as `I_T=0` replace the calculated value, for example for cracked
  concrete.

If local y and z are not the principal axes, for example for an angle section, the
product of inertia `I_yz` is not zero. MyFEM ignores it and warns after the
calculation: the results only hold if the beam is held sideways along its length.
Loads are assumed to act through the shear centre, as for all sections.

## Rolled profiles

The names IPE80 to IPE600 and HEA, HEB, and HEM 100 to 1000 give all values of a section:

```text
section S1 profile=HEB300
section S2 profile=IPE300 A_Vz=0.00211
```

Other options replace single values, but `A`, `I_yy`, and `I_zz` must fit the profile. The
design of steel by an [extension](design.md#settings-for-extensions) needs the profile for its dimensions. The
section dialog of the GUI offers the same profiles.

* MyFEM calculates them from the nominal dimensions of EN 10365, including the fillets.
  `A`, `I`, and `W_pl` agree with published tables to about 0.5 %. Published values of
  `I_T` and `I_w` differ among each other by up to about 4 % for small profiles.
* The web lies in the drawing plane, so the profile bends about its strong axis. For the
  other direction, give the exchanged values: `I_yy` with `I_zz`, `W_pl_y` with `W_pl_z`,
  and `W_el_y` with `W_el_z`.
* `A_Vy` and `A_Vz` stay empty: the beam is rigid in shear, see
  [shear deformation](#shear-deformation).

## Reinforced circles

A circle can have evenly spaced longitudinal bars, for example 12 bars of 20 mm:

```text
section K shape=circle d=0.5 bars=12 bar_d=0.02 bar_distance=0.05
```

| Option | Unit | Meaning |
|---|---:|---|
| `bars` | | number of bars, 3 to 200 |
| `bar_d` | m | diameter of a bar |
| `bar_distance` | m | from the concrete edge to the centre of the bars |

The three options are only possible together. The first bar lies on the +z side. MyFEM
calculates with the concrete section alone; only the exports to
[ConDim, INCA2, and SOFiSTiK](../../README.md#condim-export) use the bars.

## Shear deformation

`A_Vy` and `A_Vz` are the effective areas for the shear forces `Vy` and `Vz`, at
most `A`. With them, the beam also deforms in shear (Timoshenko beam):

```text
shear strain = V / (G * A_V)
```

| Section | `A_Vz` | `A_Vy` |
|---|---|---|
| solid rectangle | `5/6 * A` | `5/6 * A` |
| I-section, local z along the web | about `(h - t_f) * t_w` | about `5/6 * 2 * b * t_f` |

These are areas for the stiffness, not the shear areas for the resistance in
design codes. Without a value, the beam is rigid in shear for that direction.

Shear deformation matters for short, deep beams and for sandwich or built-up
sections. For an HEB300 with a load at midspan, it adds about 28 % to the
deflection at a span of 3 m, and 7 % at 6 m. In statically indeterminate
structures, it also changes the internal forces.

It is considered in all analyses: first and second order, buckling, plastic
hinges, influence lines, and the stiffness matrix. Buckling loads drop to
`1 / (1 / P_Euler + 1 / (G * A_V))` for a column pinned at both ends (Engesser).
Lateral-torsional buckling uses the bending curvature of the cross sections, an
approximation for beams that are very soft in shear.

With `section=default`, MyFEM uses an explicitly named `default` section if present; otherwise, it uses the first named section declared in the script. If no section is declared, MyFEM generates a fallback section with `A=10000 m²` for a practically rigid axial stiffness, `I_yy=0.0002517 m⁴`, `I_zz=0.00008563 m⁴`, and `I_T=0.00000185 m⁴`.
