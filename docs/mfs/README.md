<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12
Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Added the .mfs manual, listed nodal/point loads, and gave a concise full-span distributed-load example
2026-12-05 19:45 CET: Copilot: Updates manual to 3D model format
2026-12-21 23:27 CET: Claude Opus 5.6: Lists the analysis command and the new options
2026-12-22 00:06 CET: Claude Opus 5.6: Lists the imperfection command
2026-12-22 00:38 CET: Claude Opus 5.6: Lists influence lines, temperature, prestress, and bedding
2026-12-22 00:55 CET: Claude Opus 5.6: Lists the convention command
2026-12-22 00:59 CET: Claude Opus 5.6: Lists the plastic hinge analysis
2026-12-22 01:49 CET: Claude Opus 5.6: Lists background images and inclined supports
2026-12-22 02:11 CET: Claude Opus 5.6: Declares the example as 2D
2026-12-22 02:26 CET: Claude Opus 5.6: Documents formulas in scripts
2026-12-25 05:38 CET: Claude Opus 5.6: Adds envelopes and trains of moving loads
2026-12-25 21:36 CET: Claude Opus 5.6: Checks normal stresses and deflections
2026-12-25 21:51 CET: Claude Opus 5.6: Adds springs between nodes and at beam ends, and offset beam ends
2026-12-25 22:00 CET: Claude Opus 5.6: Calculates natural frequencies
2026-12-25 22:23 CET: Claude Opus 5.6: Designs steel by EN 1993-1-1 and timber by EN 1995-1-1
2026-12-26 10:09 CET: Claude Opus 5.6: Moves the design by EN 1992 to EN 1995 to extensions, with National Annexes
2026-12-26 12:03 CET: Claude Opus 5.6: Adds construction stages
2026-12-26 16:06 CET: Claude Opus 5.6: Adds third-order theory (large deformations)
2026-12-26 20:03 CET: Claude Opus 5.6: Adds jumps and kinks in beams
)

# MyFEM `.mfs` Command Manual

An `.mfs` file is a UTF-8 text file containing MyFEM commands, one command per line. Comments start with `#`. Commands and identifiers are case-sensitive. String identifiers must not contain whitespace unless quoted.

Every numeric value can be a formula, such as `x=3*sin(pi/4)` or `z=sqrt(2)/2`:

* `+ - * / ^`, brackets, `pi`, `tau`, `sqrt`, `sin`, `cos`, `tan`, `asin`, `acos`,
  `atan`, `abs`, `rad`, and `deg` are available. Angles are in radians, so 30° is
  `rad(30)`.
* Write formulas without spaces, or put the option in quotes: `"x=1 + 2"`.
* The script keeps the formula; the generated JSON contains its value. GUI dialogs
  keep it as long as the value is not changed. Moving, scaling, or splitting objects
  writes numbers for the values that change.

## Command overview

| Command | Purpose |
|---|---|
| [`model`](model.md) | Declares the 3D coordinate system and canvas projection |
| [`material`](material.md) | Defines elastic material properties |
| [`section`](section.md) | Defines a beam cross section |
| [`node`](node.md) | Adds a model node |
| [`beam`](beam.md) | Adds a beam between two nodes, optionally with hinges, springs, offsets, or elastic bedding |
| [`spring`](spring.md) | Connects two nodes by springs |
| [`support`](support.md) | Restrains, springs, or displaces a node, optionally in inclined directions |
| [`load`](load.md) | Adds a nodal, point, distributed, self-weight, temperature, or prestress load, or a jump or kink in a beam |
| [`combination`](combination.md) | Defines a load combination |
| [`envelope`](envelope.md) | Finds the extreme results of loads that can act, be absent, or exclude each other |
| [`stage`](stage.md) | Builds, removes, and loads parts of the structure step by step |
| [`train`](train.md) | Defines axle loads that move over beams |
| [`imperfection`](imperfection.md) | Adds sway, bow, or buckling-shape imperfections |
| [`influence`](influence.md) | Requests an influence line for a moving load |
| [`convention`](convention.md) | Selects the sign of the axial force |
| [`analysis`](analysis.md) | Selects first-, second-, or third-order analysis and requests buckling modes, natural frequencies, or plastic hinges |
| [`design`](design.md) | Sets the limits of stresses and deflections, their members, and the settings of design extensions |
| [`background`](background.md) | Shows an image behind the model |
| [`precision`](precision.md) | Configures output precision suppression |

## Minimal example

```text
model 2D xz x=right z=down
node N1 x=0 z=0
node N2 x=4 z=0
beam B1 N1 N2
support N1 DX=true DZ=true RY=false
support N2 DX=false DZ=true RY=false
load distributed B1 direction=FZ value_start=10000 value_end=10000
```

The GUI saves and opens these scripts; Calculate compiles `.mfs` to `.json`,
runs PyNite, and writes `.out`. Use `model 2D xy x=right y=up` for the x-y
plane, and `model 3D ...` for spatial models.
The load manual documents nodal forces and moments, beam point forces and
moments, and distributed beam forces.
