<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12)
<!--Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented the JSON format_version field
2026-12-05 19:45 CET: Copilot: Documents breaking 0.3 model format
2026-12-22 09:37 CET: Claude Opus 5.6: Dates the optional analysis, support, and section fields
2026-12-23 22:26 CET: Claude Opus 5.6: Dates the bars of circles, and snow and wind loads
2026-12-25 08:16 CET: Claude Opus 5.6: Dates model RuckZuck, hinged nodes, varying sections, envelopes, and the solver field
2026-12-26 16:31 CET: Claude Opus 5.6: Dates third-order theory and model IQ100; connects beams only at their ends
2026-12-29 01:12 CET: Claude Opus 5.6: Adds beams and loads that are switched off
-->

# `format_version`

Identifies the model schema.

```json
"format_version": "0.3.2026-12-29_01-12"
```

| Type | Required | Default |
|---|---:|---|
| string or legacy numeric `0.3` | yes | none |

New files are written with the canonical `0.3` version string. The 0.3 format
is incompatible with 0.2 models and `.mfs` scripts; only 0.3 versions are
accepted. Format-breaking changes require a new major/minor base.

Version `0.3.2026-12` adds optional fields for beam releases, one-sided beams,
support springs, prescribed displacements, self-weight, and second-order
analysis. Version `0.3.2026-12-21` adds `buckling_modes` to `analysis`.
Version `0.3.2026-12-22` adds `imperfections`, `I_w` of sections, and `height` of
beam loads. Version `0.3.2026-12-22_00` adds `alpha` of materials, `bedding` of
beams, temperature and prestress loads, and `influence_lines`.
Version `0.3.2026-12-22_00-55` adds `conventions` and names shear forces `Vy` and
`Vz` in influence lines. Version `0.3.2026-12-22_00-59` adds `f_y`, `W_pl_y`,
`W_pl_z`, and `plastic` of `analysis`. Version `0.3.2026-12-22_01-09` adds
`A_web` of sections. Version `0.3.2026-12-22_01-17` adds `A_Vy` and `A_Vz` of
sections. Version `0.3.2026-12-22_01-49` adds `rotation` of supports and
`background`. Version `0.3.2026-12-22_09-37` adds `shape` and `I_yz` of
sections. Version `0.3.2026-12-23_00-50` adds `bars`, `bar_d`, and `bar_distance` to circular
shapes. Version `0.3.2026-12-23_22-26` adds `reference` and the local directions `Fy` and
`Fz` of distributed loads. Version `0.3.2026-12-25_02-52` adds `shear_drawing` to `conventions`; its only
value `axes` draws positive shear forces along the local axis. Version
`0.3.2026-12-25_03-15` adds `hinge` of nodes. Version
`0.3.2026-12-25_05-16` adds bedding along (`Dx`, `Dy`, `Dz`) and about
(`Rx`, `Ry`, `Rz`) the local axes of beams. Version
`0.3.2026-12-25_05-25` adds `section_end` and `sections_between` of beams. Version
`0.3.2026-12-25_05-38` adds `envelopes` and `trains`. Version
`0.3.2026-12-25_08-16` adds `solver` to `analysis`. Version
`0.3.2026-12-25_14-44` changes only the program, not the format. Version
`0.3.2026-12-25_18-19` keeps an explicit `solver` `pynite` in `analysis`. Version
`0.3.2026-12-25_20-24` changes only the program, not the format. Version
`0.3.2026-12-25_20-41` changes only the program, not the format. Version
`0.3.2026-12-25_20-51` changes only the program, not the format. Version
`0.3.2026-12-25_21-02` changes only the program, not the format. Version
`0.3.2026-12-25_21-36` adds `design`, and `W_el_y` and `W_el_z` of sections. Version
`0.3.2026-12-25_21-51` adds `springs`, and `springs_start`, `springs_end`, `offset_start`, and `offset_end` of beams. Version
`0.3.2026-12-25_22-00` adds `vibration_modes` and `mass` to `analysis`. Version
`0.3.2026-12-25_22-23` adds `profile` to sections, the timber strengths to materials, and partial factors, buckling lengths, and load durations to `design`. Version
`0.3.2026-12-26_10-09` adds `annex` and the slab of composite beams to `design`. Version
`0.3.2026-12-26_11-33` adds the export to STIFF and the import from it; the format did not change. Version
`0.3.2026-12-26_12-03` adds `stages`. Version
`0.3.2026-12-26_15-48` adds `signs` to `conventions` (`model IQ100`). Version
`0.3.2026-12-26_16-06` adds the value 3 (third-order theory) to `order` of `analysis`. Version
`0.3.2026-12-26_16-22` changes only the program, not the format. Version
`0.3.2026-12-26_16-31` changes the results of PyNite where a node lies on a beam without being one of its ends: they are no longer connected. The format did not change. Version
`0.3.2026-12-26_19-40` lists the governing loads of each beam in the results of envelopes. Version
`0.3.2026-12-26_20-03` adds the load type `beam_jump` for jumps and kinks in beams. Version
`0.3.2026-12-27_00-19` holds all nodes of a plane `model IQ100` out of its plane, with every solver. The format did not change. Version
`0.3.2026-12-28_23-46` adds `rigid` of beams. Version
`0.3.2026-12-29_01-12` adds `active` of beams and loads. Older 0.3 files stay valid. Older MyFEM versions ignore most of these
fields, so do not calculate newer models with them.
