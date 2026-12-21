<!-- AI created the file -->
[//]: # (Author: Claude Opus 5.6)
[comment]: # (Created: 2026-12-21
Last Changes:
2026-12-21 23:27 CET: Claude Opus 5.6: Documented first- and second-order analysis
)

# `analysis`

Selects the theory for all load combinations.

```text
analysis order=1
analysis order=2
```

`order=1` (default) is linear analysis. `order=2` runs PyNite's P-Delta
analysis: equilibrium is formed on the deformed structure, so compression
increases and tension reduces deflections and moments. The command may appear
once. In the GUI, use **File > Second-order analysis (P-Delta)**.

* Every beam needs a defined cross section; the assumed default is rejected.
* Beams are subdivided internally into eight elements. Where beams cross
  without a common node, they stay unconnected.
* If a load combination exceeds the critical load, the calculation stops and
  names the direction and place of the buckling mode. This check covers
  flexural buckling and St. Venant torsional buckling without warping
  stiffness. Lateral-torsional buckling is not covered.
* Initial imperfections are not added automatically. Model them with displaced
  nodes or equivalent loads.
* PyNite's statics table is only written for first-order analysis.
