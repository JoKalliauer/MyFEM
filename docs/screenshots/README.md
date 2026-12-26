<!-- AI created the file -->
[//]: # (Author: Claude Opus 5.6)
[comment]: # (Created: 2026-12-22)
<!--Last Changes:
2026-12-22 09:54 CET: Claude Opus 5.6: Shows screenshots of all main features
-->

# Screenshots

Click a model name to see its script; open the file in MyFEM to try it.

## Internal forces and deflections

Moments of a beam with a cantilever, [`beam.mfs`](models/beam.mfs):

![Moment diagram of a beam with a cantilever](beam_moment.png)

The same with everything shown. The **View** menu hides what you do not need:

![Moment diagram with all names, values, and points](beam_everything.png)

![View menu](view_menu.png)

Shear forces and the deflection line:

![Shear force diagram](beam_shear.png)
![Deflection line with the largest displacements](beam_deflection.png)

Axial forces of a truss, [`truss.mfs`](models/truss.mfs):

![Axial forces of a truss](truss_axial.png)

## Load combinations

One load combination of a frame and the envelope of all,
[`frame.mfs`](models/frame.mfs):

![Moments of a frame for one load combination](frame_moment.png)
![Envelope of the moments](frame_envelope.png)

## Stability, collapse, and moving loads

Buckling shape, [`buckling.mfs`](models/buckling.mfs):

![Buckling shape of a frame](buckling_shape.png)

Plastic hinges and the collapse load, [`plastic.mfs`](models/plastic.mfs):

![Collapse mechanism with plastic hinges](plastic_hinges.png)

Influence line, [`influence.mfs`](models/influence.mfs):

![Influence line of a moment](influence_line.png)

## Cross sections

T-beam made of two rectangles, [`section.mfs`](models/section.mfs):

![Dialog with the shape of a cross section](section_dialog.png)

## Taking the screenshots again

After a change of the GUI, run this from the repository root:

```shell
uv run docs/screenshots/make_screenshots.py
```

The images are created by MyFEM itself. They show toolbar icons adapted from an image
by @ndre@s on Wikimedia Commons
([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)); see the
[license notes](../../README.md#exceptions-from-gplv3).
