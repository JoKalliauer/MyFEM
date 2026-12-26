<!-- AI created the file -->
[//]: # (Author: Claude Opus 5.6)
[comment]: # (Created: 2026-12-26)
<!--Last Changes:
2026-12-26 12:00 CET: Claude Opus 5.6: Documented construction stages
-->

# `stage`

Calculates a structure that is built, propped, and loaded step by step.

```text
stage ID [beams=B1,B2] [supports=N1] [removed_beams=B3] [removed_supports=N2] [CASE=FACTOR]
```

The order of the commands is the order of construction:

```text
stage S1 G=1
stage S2 beams=BC
stage S3 removed_supports=P Q=1.5
```

| Option | Meaning |
|---|---|
| `beams=` | beams that are built in this stage |
| `supports=` | nodes whose supports are built in this stage |
| `removed_beams=`, `removed_supports=` | what is taken away in this stage |
| `CASE=FACTOR` | factor of a load case from this stage on |

* Beams and supports that no stage builds exist from the first stage on; a support as soon as
  a beam reaches its node.
* A load case keeps its factor in later stages until it changes. `G=0` removes the load.
* Loads on beams act as soon as the beam exists, and disappear with it.

The results are the state at the end of each stage, not only its change. In the GUI, choose the
stage in the toolbar like a load combination, and edit stages with
**Analysis > Construction stages...**. Beams that are selected in the drawing are suggested as
new beams. A model with stages needs no [`combination`](combination.md).

## Example

A beam over two spans of 8 m carries 1 kN/m. The second span is added later:

```text
model 2D xz x=right z=down
node A x=0 z=0
node B x=8 z=0
node C x=16 z=0
beam AB A B
beam BC B C
support A DX=true DZ=true RY=false
support B DX=false DZ=true RY=false
support C DX=false DZ=true RY=false
load distributed AB direction=FZ value_start=1000 value_end=1000 case=G
load distributed BC direction=FZ value_start=1000 value_end=1000 case=G
stage S1 G=1
stage S2 beams=BC
```

This needs a `material` and a `section` for both beams. In `S1`, the first span is a simply
supported beam with 8 kNm at midspan. In `S2`, the moment above the middle support is -4 kNm.
If both spans were built at once, it would be -8 kNm.

## How it works

Each stage calculates only what changes, on the structure that exists then, and adds it to the
stages before.

* New beams are free of stress. They are straight between the nodes in their displaced positions,
  and their deflections are measured from the original axis.
* A support that is built later holds its node where it is then. A prescribed displacement `u_`
  acts in the stage that builds the support, for example to jack up a beam.
* The forces of removed beams and supports pass to the rest of the structure.
* If a stage is unstable, MyFEM names it and what can move.

## Limits

* Only first-order analysis: no `order=2`, no imperfections, and no beams that act in tension or
  compression only. Every beam needs a defined cross section.
* Creep, shrinkage, and changes of the material with time are not considered. In concrete and
  composite structures, creep redistributes the forces between the stages.
* [Combinations](combination.md) and [envelopes](envelope.md) in the same model act on the
  complete structure at once. MyFEM warns about this. Trains cannot act in stages.
* Buckling loads, natural frequencies, and influence lines also belong to the complete structure.
* The forces of springs between nodes are not listed for stages.
* The exports to IQ 100, STIFF, and SOFiSTiK refuse stages. The exports to ConDim and INCA2
  contain the forces of every stage.
