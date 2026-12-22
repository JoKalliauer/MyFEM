<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12
Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented the section command and first-declared section as the implicit default
2026-12-22 00:06 CET: Claude Opus 5.6: Documented the optional warping constant
2026-12-22 00:59 CET: Claude Opus 5.6: Documented the plastic section moduli
)

# `section`

Defines a beam cross section.

```text
section ID A=0.01491 I_yy=0.0002517 I_zz=0.00008563 I_T=0.00000185 [I_w=0.000001688] [W_pl_y=0.001869] [W_pl_z=0.0008701]
```

`A`, `I_yy`, `I_zz`, and `I_T` are required for an explicit section. Duplicate IDs are rejected.

| Property | Unit | Required | Default |
|---|---:|---:|---|
| `A` | m² | yes | none |
| `I_yy` | m⁴ | yes | none |
| `I_zz` | m⁴ | yes | none |
| `I_T` | m⁴ | yes | none |
| `I_w` | m⁶ | no | `0` |
| `W_pl_y`, `W_pl_z` | m³ | for the plastic hinge analysis | none |

`I_w` is the warping constant. Only the
[buckling analysis](analysis.md#buckling-loads-and-shapes) uses it, for
torsional and lateral-torsional buckling. Without it, critical loads of open
sections such as I-beams are underestimated.

`W_pl_y` and `W_pl_z` are the plastic section moduli for bending about local y
and z. Only the [plastic hinge analysis](analysis.md#plastic-hinges-and-collapse-load)
uses them.

With `section=default`, MyFEM uses an explicitly named `default` section if present; otherwise, it uses the first named section declared in the script. If no section is declared, MyFEM generates a fallback section with `A=1000000000000 m²` for numerically infinite axial/shear stiffness, `I_yy=0.0002517 m⁴`, `I_zz=0.00008563 m⁴`, and `I_T=0.00000185 m⁴`.
