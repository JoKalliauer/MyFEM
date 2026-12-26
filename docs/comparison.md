<!-- AI created the file -->
[//]: # (Author: Claude Opus 5.6)
[comment]: # (Created: 2026-12-26
Last Changes:
2026-12-26 12:00 CET: Claude Opus 5.6: Compares MyFEM with nine other programs
)

# Comparison with other programs

State of 2026-12-26, written from the point of view of MyFEM. It helps to choose a program for
frames; it does not rank them. The programs have very different purposes and sizes.

**How reliable is this?** Only MyFEM, RuckZuck, IQ 100, and STIFF were run for this comparison.
The other columns come from the [public documentation](#sources) and general knowledge of the
programs and were not tested. The functions depend on the version and the license. Corrections
are welcome as an [issue](https://github.com/JoKalliauer/MyFEM/issues).

| Sign | Meaning |
|---|---|
| ✓ | yes |
| (✓) | partly, or with more effort |
| E | with an extension or add-on |
| – | no, or not found in the program |
| ? | not checked |

| Function | MyFEM | RuckZuck | IQ 100 | STIFF | RSTAB 9 | SOFiSTiK 2027 | Abaqus | ATENA | LS-DYNA | Ansys |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| Open source | ✓ | – | – | (✓) ¹ | – | – | – | – | – | – |
| Runs on Linux | ✓ | – | – | – | – | ? | ✓ | ? | ✓ | ✓ |
| Spatial frames | ✓ | – | – | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Plates and solids | – | – | – | – | – | ✓ | ✓ | ✓ | ✓ | ✓ |
| Input as a text script | ✓ | – | – | – | (✓) ² | ✓ | ✓ | ✓ | ✓ | ✓ |
| Second-order theory | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Large deformations | – | ? | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Buckling loads | ✓ | ? | ? | ✓ | E | ✓ | ✓ | ? | ✓ | ✓ |
| Natural frequencies | ✓ | ? | (✓) ³ | ? | E | ✓ | ✓ | ✓ | ✓ | ✓ |
| Plastic hinges or plasticity | ✓ | ? | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Elastic bedding | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Construction stages | ✓ | – | – | (✓) ⁴ | ? | ✓ | (✓) | ✓ | (✓) | (✓) |
| Influence lines | ✓ ⁵ | ? | ? | ✓ | ? | ✓ | (✓) | ? | ? | (✓) |
| Moving loads | ✓ | ? | – | – | ? | ✓ | (✓) | ? | (✓) | (✓) |
| Combinations by EN 1990 | ✓ | ? | – | – | ✓ | ✓ | ? | ? | ? | ? |
| Design by Eurocodes | E ⁶ | ? | – | – | E | ✓ | ? | ? | ? | ? |
| Cables with sag | – | ✓ | – | – | ? | (✓) | (✓) | (✓) | (✓) | (✓) |

1. The code of the Excel workbook can be viewed.
2. By a programming interface.
3. Harmonic vibration.
4. The jump of a displacement or rotation between two nodes can be entered.
5. Of internal forces and reactions, not of deformations.
6. The extensions are not part of this repository.

## What stands out

* **MyFEM**: open source on Linux and Windows, with two separate solvers (PyNite and an analytical
  one) that check each other, scripts that diff well in Git, and exports to six other programs:
  RuckZuck, IQ 100, STIFF, SOFiSTiK, ConDim, and INCA2.
* **RuckZuck**: cables with sag in a small and quick plane frame program.
* **IQ 100**: harmonic vibration in a plane frame program.
* **STIFF**: teaching in Excel; the calculation can be followed in the cells, with a diagram of the
  rigid-body displacements (Polplan).
* **RSTAB 9**: design of members and steel joints by add-ons in one program for spatial frames.
* **SOFiSTiK 2027**: bridge design, from traffic loads and construction stages to the checks.
* **Abaqus**: user-defined materials and elements for nonlinear research.
* **ATENA**: cracks in concrete and reinforced concrete.
* **LS-DYNA**: crash, impact, and blast with explicit time integration.
* **Ansys**: coupled physics, such as structures, heat, fluids, and electromagnetics.

## What MyFEM cannot do

Plates, solids, cables with sag, large deformations, creep and shrinkage, dynamics beyond natural
frequencies, and second-order theory in construction stages. For these, use one of the other
programs. The results of MyFEM come [without warranty](../README.md#safety-and-liability) and
must be checked.

## Sources

* RSTAB 9: [add-ons](https://dlubal.com/en/products/rstab-frame-and-truss-structures/add-ons-for-rstab-9),
  [stability](https://www.dlubal.com/en/products/rstab-frame-and-truss-structures/add-ons-for-rstab-9/additional-analyses/structure-stability),
  [steel joints](https://www.dlubal.com/en/products/add-ons-for-rfem-6-and-rstab-9/connections/steel-joints/steel-joints-features),
  [system requirements](https://dlubal.com/en/support-and-learning/support/faq/005117)
* SOFiSTiK: [highlights 2027](https://www.sofistik.com/en/highlights-sofistik-2027),
  [calculation tasks](https://docs.sofistik.com/2025/en/fea/ssd/tasks/_tasks_calculation.html),
  [traffic loader](https://docs.sofistik.com/2023/en/tutorials/listoftutorials/general-workflows/traffic_loader.html)
* Abaqus: [buckling](https://abaqus-docs.mit.edu/2017/English/SIMACAEANLRefMap/simaanl-c-eigenbuckling.htm),
  [user subroutines](https://docs.software.vt.edu/abaqusv2025/English/SIMACAESUBRefMap/simasub-c-gen-idxusubroutinelist.htm),
  [use on Linux](https://doku.lrz.de/dassault-systems-software-on-hpc-systems-10746501.html)
* ATENA: [crack models](https://typeset.io/pdf/atena-a-tool-for-engineering-analysis-of-fracture-in-1ap6j6fnqe.pdf),
  [input file format](https://www.scribd.com/document/453911802/ATENA-Input-File-Format)
* LS-DYNA: [features](https://lsdyna.ansys.com/products/features-lsdyna/),
  [implicit guideline](https://lsdyna.ansys.com/wp-content/uploads/2026/01/Ansys_LS-DYNA_implicit_guideline_2026R1.pdf)
* Ansys: [requirements on Linux](https://ansyshelp.ansys.com/public/views/secured/corp/v261/en/installation/unix_sysprereqs.html)

All product names belong to their owners, who have not reviewed this page.
