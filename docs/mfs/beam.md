<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12
Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented the beam command and duplicate beam handling
2026-12-21 23:27 CET: Claude Opus 5.6: Documents end releases and one-sided axial behavior
)

# `beam`

Adds a beam between existing nodes.

```text
beam ID NODE_START NODE_END [material=MATERIAL_ID] [section=SECTION_ID] [release_start=DIRECTIONS] [release_end=DIRECTIONS] [tension_only=true] [compression_only=true]
```

| Argument | Required | Default |
|---|---:|---|
| `ID` | yes | none |
| `NODE_START` | yes | none |
| `NODE_END` | yes | none |
| `material` | no | `default` |
| `section` | no | `default` |
| `release_start`, `release_end` | no | rigid connection |
| `tension_only`, `compression_only` | no | `false` |

The endpoints must exist and must be different. With `default`, MyFEM uses an explicitly named `default` record if present. Otherwise, it uses the first declared named material or section; if none exists, it generates the fallback property.

Identical repeated definitions are merged. If a beam ID is repeated with different endpoints or properties, the GUI asks whether to replace the earlier definition or keep it; the command-line compiler reports an error.

## End releases (hinges)

`release_start` and `release_end` take a comma-separated list of **local**
directions: `Dx`, `Dy`, `Dz` (translations) and `Rx`, `Ry`, `Rz` (rotations).
The usual hinge is `Ry` in the x-z plane and `Rz` in the x-y plane.

```text
beam B1 N1 N2 release_end=Ry
```

At least one member or support must still hold the rotation of each node. If
every beam end at a node is released, use a rigid end for one of them;
otherwise the calculation stops with an unstable-structure error. Releasing
`Dx` or `Rx` at both ends is rejected.

## Tension-only and compression-only beams

The solver removes such a beam from a load combination while its axial force
has the wrong sign. It then also carries no bending. These beams cannot be
split at an inner node. In a second-order analysis they are not subdivided, so
buckling of the beam itself between its nodes is not captured accurately. The
separate [buckling analysis](analysis.md#buckling-loads-and-shapes) does
capture it.
