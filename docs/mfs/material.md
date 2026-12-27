<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12)
<!--Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented the material command, implicit first-declared default, and explicit defaults needed to avoid ambiguity when adding materials
2026-12-21 23:27 CET: Claude Opus 5.6: Corrects the unit of rho to N/m³, as used by the solver and exports
2026-12-22 00:38 CET: Claude Opus 5.6: Documents alpha
2026-12-22 00:59 CET: Claude Opus 5.6: Documents f_y
2026-12-23 22:43 CET: Claude Opus 5.6: Documents the catalogue
2026-12-25 21:36 CET: Claude Opus 5.6: Checks normal stresses and deflections
2026-12-25 22:23 CET: Claude Opus 5.6: Designs steel by EN 1993-1-1 and timber by EN 1995-1-1
2026-12-26 10:09 CET: Claude Opus 5.6: Moves the design by EN 1992 to EN 1995 to extensions, with National Annexes
2026-12-27 10:35 CET: Claude Opus 5.6: Corrects G in the example, which was 1000 times too large
-->

# `material`

Defines an elastic material.

```text
material ID E=210E9 G=80.77E9 nu=0.3 rho=78500 [alpha=1.2E-5] [f_y=235E6]
material ID E=11E9 G=0.69E9 nu=0.3 rho=4200 timber=solid f_m_k=24E6 f_t_k=14.5E6 f_c_k=21E6 f_v_k=4E6 E_05=7.4E9
```

The first four properties are required for an explicitly named material. Duplicate IDs are rejected, including using `"default"` more than once.

| Property | Unit | Required | Default |
|---|---:|---:|---|
| `E` | Pa | yes | none |
| `G` | Pa | yes | none |
| `nu` | dimensionless | yes | none |
| `rho` | N/m³ (weight per volume) | yes | none |
| `alpha` (thermal expansion) | 1/K | for temperature loads | none |
| `f_y` (yield strength) | Pa | for the plastic hinge analysis and [stresses](design.md#normal-stresses) | none |
| `timber` and its strengths | | for the design of timber by an [extension](design.md#settings-for-extensions) | none |

If a beam selects `default`, MyFEM uses an explicitly named `default` material if present. Otherwise, it uses the first named material declared in the script. If no material is declared, MyFEM generates the fallback material automatically. Adding further named materials does not change which material acts as the implicit default.

## Timber

`timber=solid` or `timber=glulam` makes the material timber. It then needs all of these
characteristic values in Pa:

| Property | Meaning |
|---|---|
| `f_m_k` | bending strength |
| `f_t_k`, `f_c_k` | tensile and compressive strength along the grain |
| `f_v_k` | shear strength |
| `E_05` | 5 % value of the modulus of elasticity along the grain |

`E` is the mean value and decides the deflections.

## Catalogue

The material dialog of the GUI fills in the values of S235, S275, S355, and S460, of
the concrete grades C20/25 to C50/60, and of the timber grades C16 to C30 and GL24 to GL32. The values can be changed afterwards.

* The yield strength of steel is the nominal value of EN 1993-1-1 for thicknesses up to
  40 mm, without a safety factor. Product standards may give lower values above 16 mm.
* The values of timber are those of EN 338:2016 and EN 14080:2013, its weights those of
  EN 1991-1-1.
* `E` of concrete is the mean value `E_cm` of EN 1992-1-1 for uncracked concrete.
  Cracking and creep are not included; they increase the deflections.
