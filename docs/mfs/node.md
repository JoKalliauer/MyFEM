<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12)
<!--Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented the node command and duplicate node handling
2026-12-25 03:17 CET: Claude Opus 5.6: Documents hinged nodes
-->

# `node`

Adds a node.

```text
node ID x=X z=Z [y=Y] [hinge=true]
```

| Argument | Unit | Required | Default |
|---|---:|---:|---|
| `ID` | text | yes | none |
| `x` | m | yes | none |
| `z` | m | yes | none |
| `y` | m | no | `0` |
| `hinge` | `true` or `false` | no | `false` |

Identical repeated definitions are merged. If an ID is repeated with different coordinates, the GUI asks whether to replace the earlier definition or keep it; the command-line compiler reports an error.

## Hinged nodes

`hinge=true` connects all beams at the node by a hinge, also beams that are added
later. With such nodes everywhere, the model is an ideal truss.

```text
node N1 x=0 z=0 hinge=true
```

* In the GUI, right-click a node and choose **Hinge**; with several selected nodes, it
  changes all of them. The canvas draws a hinged node as an open circle.
* In a 2D model, the hinge turns in the drawing plane. In a 3D model (something leaves the
  plane), it is a ball joint that also transfers no torsion.
* A support at the node still acts. With a restrained or elastic rotation, it takes
  moments on the node, but the beams stay hinged.
* **A moment on the node** ([`load node`](load.md#load-node) with `MY`, or `MZ` in the
  x-y plane) has no beam that takes it. In a 2D model, MyFEM applies it in equal parts to the
  ends of all beams at the node, beside the hinge, and shows a warning. Beams that act in
  tension or compression only get no part. In a 3D model, MyFEM rejects such a moment;
  use [`load point`](load.md#load-point) at a beam end instead.
* The rotation of the node itself has no meaning.
