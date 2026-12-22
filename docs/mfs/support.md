<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12
Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented the support command and duplicate support handling
2026-12-21 23:27 CET: Claude Opus 5.6: Documents springs and prescribed displacements
2026-12-22 01:49 CET: Claude Opus 5.6: Documents inclined supports
2026-12-22 02:11 CET: Claude Opus 5.6: Documents angle units in the dialog
2026-12-22 02:21 CET: Claude Opus 5.6: Documents angles such as pi/2
)

# `support`

Restrains degrees of freedom at an existing node.

```text
support NODE DX=true DZ=true RY=false [DY=true] [RX=true] [RZ=true] [k_DIRECTION=STIFFNESS] [u_DIRECTION=VALUE] [rotate_AXIS=ANGLE]
```

Boolean values must be `true` or `false`. `DX`, `DZ`, and `RY` are mandatory; `DY`, `RX`, and `RZ` default to `true`.

| Degree of freedom | Meaning | Default |
|---|---|---:|
| `DX` | Translation in X | required |
| `DY` | Translation in Y | `true` |
| `DZ` | Translation in Z | required |
| `RX` | Rotation about X | `true` |
| `RY` | Rotation about Y | required |
| `RZ` | Rotation about Z | `true` |

`DIRECTION` is one of the six directions above.

| Option | Meaning | Unit | Requires |
|---|---|---|---|
| `k_DX`, `k_DY`, `k_DZ` | Spring stiffness | N/m | direction is `false` |
| `k_RX`, `k_RY`, `k_RZ` | Rotational spring stiffness | N·m/rad | direction is `false` |
| `u_DX`, `u_DY`, `u_DZ` | Prescribed displacement | m | direction is `true` |
| `u_RX`, `u_RY`, `u_RZ` | Prescribed rotation | rad | direction is `true` |

```text
support N2 DX=false DZ=false RY=false k_DZ=5000000
support N3 DX=false DZ=true RY=false u_DZ=0.01
```

Springs must be positive and act in both directions. Prescribed values follow
the positive global axes, so `u_DZ=0.01` settles the support by 10 mm in the
x-z view. They belong to the support, not to a load case: they act with their
full value in **every** load combination and are not multiplied by factors.

## Inclined supports

`rotate_RX`, `rotate_RY`, and `rotate_RZ` turn the directions of a support, in rad.
They accept numbers and formulas without spaces, such as `pi/2`, `3*pi/4`, or
`rad(30)`. The GUI writes simple fractions of pi this way.
All restraints, springs, and prescribed values then act along the turned axes.

```text
support N2 DX=false DZ=true RY=false rotate_RY=pi/6
```

This roller moves along a slope of 30°. In the x-z view, use `rotate_RY`; in the x-y
view, use `rotate_RZ`. A positive angle turns the support counterclockwise on the
screen. The three values form one rotation vector: the support turns about its
direction by its length (right-hand rule). With a single value, this is a
rotation about that global axis. Scripts always use rad; the GUI dialog also accepts
degrees, gon, and full turns.

The results list the reactions of all supports in global directions (`FX`, ...), and
those of inclined supports also along their own axes (`fx`, ...). Loads and nodal
displacements stay global. A beam with bedding cannot end at or pass through an
inclined support. The SOFiSTiK export rejects inclined supports.

Only one support record may exist for a node. Repeated definitions with identical restraint values are merged automatically, including when omitted degrees of freedom have their default value `true`. When saving in the GUI, conflicting definitions prompt whether to replace the earlier definition or keep it. The command-line compiler reports an error for conflicting definitions.
