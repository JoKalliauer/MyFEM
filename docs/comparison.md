<!-- AI created the file -->
[//]: # (Author: Claude Opus 5.6)
[comment]: # (Created: 2026-12-26
Last Changes:
2026-12-26 12:00 CET: Claude Opus 5.6: Compares MyFEM with nine other programs
2026-12-26 14:08 CET: Claude Opus 5.6: Adds PyNite, code_aster, and CalculiX; ATENA runs on Windows only
)

# Comparison with other programs

State of 2026-12-26, written from the point of view of MyFEM. It helps to choose a program for
frames; it does not rank them. The programs have very different purposes and sizes.

**How reliable is this?** Only MyFEM, RuckZuck, IQ 100, and STIFF were run for this comparison.
PyNite is a solver of MyFEM; its column describes PyNite 3.2.1 on its own, by its description and code.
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

| Function | MyFEM | RuckZuck | IQ 100 | STIFF | PyNite | RSTAB 9 | SOFiSTiK 2027 | Abaqus | code_aster | CalculiX | ATENA | LS-DYNA | Ansys |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| Open source | ✓ | – | – | (✓) ¹ | ✓ | – | – | – | ✓ | ✓ | – | – | – |
| Runs on Linux | ✓ | – | – | – | ✓ | – | ? | ✓ | ✓ | ✓ | – | ✓ | ✓ |
| Spatial frames | ✓ | – | – | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Plates and solids | – | – | – | – | (✓) ² | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Input as a text script | ✓ | – | – | – | ✓ | (✓) ³ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Second-order theory | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Large deformations | – | ? | – | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Buckling loads | ✓ | ? | ? | ✓ | – | E | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ |
| Natural frequencies | ✓ | ? | (✓) ⁴ | ? | ✓ | E | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Plastic hinges or plasticity | ✓ | ? | ? | ✓ | (✓) ⁵ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Elastic bedding | ✓ | ✓ | ✓ | ✓ | (✓) ⁶ | ✓ | ✓ | ✓ | ✓ | (✓) ⁶ | ✓ | ✓ | ✓ |
| Construction stages | ✓ | – | – | (✓) ⁷ | – | ? | ✓ | (✓) | (✓) | (✓) | ✓ | (✓) | (✓) |
| Influence lines | ✓ ⁸ | ? | ? | ✓ | – | ? | ✓ | (✓) | ? | ? | ? | ? | (✓) |
| Moving loads | ✓ | ? | – | – | – | ? | ✓ | (✓) | ? | ? | ? | (✓) | (✓) |
| Combinations by EN 1990 | ✓ | ? | – | – | – | ✓ | ✓ | ? | ? | ? | ? | ? | ? |
| Design by Eurocodes | E ⁹ | ? | – | – | – | E | ✓ | ? | (✓) ¹⁰ | ? | ? | ? | ? |
| Cables with sag | – | ✓ | – | – | – | ? | (✓) | (✓) | ✓ | (✓) | (✓) | (✓) | (✓) |

1. The code of the Excel workbook can be viewed.
2. Plates and shear walls, but no solids.
3. By a programming interface.
4. Harmonic vibration.
5. Pushover analysis of steel members.
6. By springs at the nodes. PyNite also has mat foundations on springs.
7. The jump of a displacement or rotation between two nodes can be entered.
8. Of internal forces and reactions, not of deformations.
9. The extensions are not part of this repository.
10. Reinforcement of plates and shells by EN 1992-1-1.

## What stands out

* **MyFEM**: the only open-source program here with a graphical interface made for frames. It has
  two separate solvers (PyNite and an analytical one) that check each other, writes the combinations
  of EN 1990, and exports to six other programs: RuckZuck, IQ 100, STIFF, SOFiSTiK, ConDim, and INCA2.
* **RuckZuck**: cables with sag in a small and quick plane frame program.
* **IQ 100**: harmonic vibration in a plane frame program.
* **STIFF**: teaching in Excel; the calculation can be followed in the cells, with a diagram of the
  rigid-body displacements (Polplan).
* **PyNite**: a small Python library that other programs can build on, as MyFEM does, with ready-made
  shear walls and mat foundations.
* **RSTAB 9**: design of members and steel joints by add-ons in one program for spatial frames.
* **SOFiSTiK 2027**: bridge design, from traffic loads and construction stages to the checks.
* **Abaqus**: user-defined materials and elements for nonlinear research.
* **code_aster**: open-source research code of EDF with many material laws, such as drying and creep of
  concrete, and coupled thermal and mechanical analyses.
* **CalculiX**: open-source solver for solids whose input files resemble those of Abaqus, also with heat
  and flow networks.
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
* PyNite: [description](https://github.com/JWock82/Pynite), [manual](https://pynite.readthedocs.io/en/latest/index.html)
* code_aster: [source and license](https://gitlab.com/codeaster/src),
  [buckling](https://code-aster.org/doc/v15/fr/man_u/u2/u2.08.04.pdf),
  [excavation in steps](https://code-aster.org/doc/v15/fr/man_u/u2/u2.04.06.pdf),
  [cables](https://code-aster.org/doc/v15/fr/man_u/u3/u3.11.03.pdf),
  [reinforcement](https://code-aster.org/doc/v15/fr/man_u/u4/u4.81.42.pdf),
  [concrete](https://www.sandia.gov/app/uploads/sites/172/2022/04/EDF_2010-07-01_A.pdf)
* CalculiX: [overview and license](https://www.calculix.de/), [manual 2.22](https://www.dhondt.de/ccx_2.22.pdf)
* ATENA: [operating system](https://www.cervenka.cz/support/faq/),
  [crack models](https://typeset.io/pdf/atena-a-tool-for-engineering-analysis-of-fracture-in-1ap6j6fnqe.pdf),
  [input file format](https://www.scribd.com/document/453911802/ATENA-Input-File-Format)
* LS-DYNA: [features](https://lsdyna.ansys.com/products/features-lsdyna/),
  [implicit guideline](https://lsdyna.ansys.com/wp-content/uploads/2026/01/Ansys_LS-DYNA_implicit_guideline_2026R1.pdf)
* Ansys: [requirements on Linux](https://ansyshelp.ansys.com/public/views/secured/corp/v261/en/installation/unix_sysprereqs.html)

All product names belong to their owners, who have not reviewed this page.
