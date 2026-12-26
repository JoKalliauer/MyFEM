<!-- AI created the file -->
[//]: # (Author: Claude Opus 5.6)
[comment]: # (Created: 2026-12-25)
<!--Last Changes:
2026-12-25 21:51 CET: Claude Opus 5.6: Documented springs between two nodes
2026-12-26 20:03 CET: Claude Opus 5.6: Explains beam ends that slide across the axis in second-order theory
-->

# `spring`

Connects two nodes by springs.

```text
spring ID NODE_START NODE_END [k_DX=K] [k_DY=K] [k_DZ=K] [k_RX=K] [k_RY=K] [k_RZ=K] [k_axial=K]
```

| Argument | Required | Meaning |
|---|---:|---|
| `ID` | yes | name that no beam or other spring has |
| `NODE_START`, `NODE_END` | yes | two different nodes |
| `k_DX`, `k_DY`, `k_DZ` | no | stiffness along a global axis in N/m |
| `k_RX`, `k_RY`, `k_RZ` | no | stiffness about a global axis in N·m/rad |
| `k_axial` | no | stiffness along the line between the nodes in N/m |

At least one stiffness is needed. Directions without a stiffness are free.

```text
node N2 x=6 z=0
node N3 x=6 z=0
spring S1 N2 N3 k_DX=1E8 k_DZ=5E6 k_RY=2E6
```

* Both nodes may lie at the same place, as above, for example for a bearing. `k_axial`
  needs a distance.
* If the nodes are apart, all springs except `k_axial` sit in the middle between them, on
  rigid arms. So their forces also turn the nodes, and equilibrium is kept.
* `k_axial` acts like a truss member and does not turn the nodes.
* At a [hinged node](node.md#hinged-nodes), only springs without a moment are possible.
* The results list the forces that the second node exerts on the first one, along the
  global axes.
* Second-order and buckling analysis include the forces of the springs. **They leave out the moment
  of the axial force if a spring lets two nodes at the same place move sideways** (`N` times the
  distance that arises). This can be on the unsafe side. For a joint in a beam, use a
  [spring at the beam end](beam.md#springs-at-the-beam-ends) with `solver=analytic` instead.
* Springs act in tension and compression. For springs to the ground, use
  [`support`](support.md); for springs in the hinge of a beam, use
  [`beam`](beam.md#springs-at-the-beam-ends).

In the GUI, use **Edit > Springs between nodes...**. Two selected nodes are already filled in.

The analytical solver, plane exports (IQ 100, STIFF), and SOFiSTiK do not support springs
between nodes.
