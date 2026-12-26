<!-- AI created the file -->
[//]: # (Author: Claude Opus 5.6)
[comment]: # (Created: 2026-12-22)
<!--Last Changes:
2026-12-22 01:49 CET: Claude Opus 5.6: Documented the background image
-->

# `background`

Shows an image behind the model on the canvas, for example a plan to draw over.
It has no influence on the calculation.

```text
background FILE x=VALUE z=VALUE width=VALUE [opacity=VALUE]
```

| Option | Meaning | Unit | Default |
|---|---|---|---:|
| `FILE` | Image file; quote paths with spaces | – | required |
| `x` | Left edge | m | required |
| `z` (`y` in the x-y view) | Top edge | m | required |
| `width` | Width in the model; the height follows from the image | m | required |
| `opacity` | Above 0 (invisible) up to 1 (opaque) | – | `1` |

```text
background "ground floor.png" x=-1 z=-6 width=12.5 opacity=0.5
```

A relative path starts at the folder of the script. A model can have one image.

In the GUI, use **Edit > Background image...**. To set the scale, let the dialog
continue with two clicks: click two points with a known distance in the image, then
enter their true distance and the coordinates of the first point. Images below
the folder of the script are stored with a relative path, so that the folder can be
moved. The image itself is not copied.
