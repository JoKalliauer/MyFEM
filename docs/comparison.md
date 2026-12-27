<!-- AI created the file -->
[//]: # (Author: Claude Opus 5.6)
[comment]: # (Created: 2026-12-26)
<!--Last Changes:
2026-12-26 12:00 CET: Claude Opus 5.6: Compares MyFEM with nine other programs
2026-12-26 14:08 CET: Claude Opus 5.6: Adds PyNite, code_aster, and CalculiX; ATENA runs on Windows only
2026-12-26 14:14 CET: Claude Opus 5.6: Puts the simple GUI for plane frames and the analytical calculation first
2026-12-26 14:31 CET: Claude Opus 5.6: Compares numerical and analytical calculation, and checks RuckZuck and IQ 100 in their manuals
2026-12-26 16:06 CET: Claude Opus 5.6: Adds third-order theory (large deformations)
2026-12-27 14:50 CET: Claude Opus 5.6: Adds FEBio and the exchange of files with Abaqus
-->

# Comparison with other programs

**In short: MyFEM is a very simple GUI for plane frames, beams, and trusses, and it is open source.**
Draw nodes and beams with the mouse, add supports and loads, press **Calculate**, and see N, V, M,
the deflection, and the reactions in the drawing. There is no mesh to make, and N, V, M, and the
reactions need no material or cross section; without them, MyFEM assumes the same one for all beams.
New models are 2D, so the dialogs show only what matters in the plane.

It can calculate in two ways: with finite elements (PyNite), or analytically. The
[analytical solver](mfs/analysis.md#analytical-solver) solves the differential equations of the beams
exactly. It needs a material and a cross section.

A table of functions does not show how easy a program is. The large programs below can do far more
than MyFEM, but for a plane frame most of that is in the way. RuckZuck and IQ 100 are also simple
programs for plane frames, but they are not open source and run on Windows only.

State of 2026-12-27, written from the point of view of MyFEM. It helps to choose a program for
frames; it does not rank them. The programs have very different purposes and sizes.

**How reliable is this?** Only MyFEM, RuckZuck, IQ 100, and STIFF were run for this comparison;
the functions of the last three were also looked up in their manuals. PyNite is a solver of MyFEM; its
column describes PyNite 3.2.1 on its own, by its description and code. The column of FEBio comes from its
description and source code (version 4.13); FEBio was not run. Abaqus was only run to check the
[exchange of files](../README.md#abaqus-export).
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

| Function | MyFEM | RuckZuck | IQ 100 | STIFF | PyNite | RSTAB 9 | SOFiSTiK 2027 | Abaqus | code_aster | FEBio | CalculiX | ATENA | LS-DYNA | Ansys |
| --- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| GUI made for plane frames | ✓ | ✓ | ✓ | – | – | (✓) | (✓) | – | – | – | – | – | – | – |
| Open source | ✓ | – | – | (✓) ¹ | ✓ | – | – | – | ✓ | ✓ | ✓ | – | – | – |
| Runs on Linux | ✓ | – | – | – | ✓ | – | ? | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ |
| Spatial frames | ✓ | – | – | – | ✓ | ✓ | ✓ | ✓ | ✓ | (✓) ¹² | ✓ | ✓ | ✓ | ✓ |
| Plates and solids | – | – | – | – | (✓) ² | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Input as a text script | ✓ | – | – | – | ✓ | (✓) ³ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Numerical calculation: beams divided into finite elements | ✓ | (✓) ⁴ | – | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Analytical calculation: exact solution of the beam equations | ✓ | ✓ | ✓ | ✓ | – | ? | – | – | – | – | – | – | – | – |
| Second-order theory | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Large deformations | ✓ | – | – | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Buckling loads | ✓ | ✓ | ✓ | ✓ | – | E | ✓ | ✓ | ✓ | – | ✓ | ? | ✓ | ✓ |
| Natural frequencies | ✓ | ✓ | ✓ | – | ✓ | E | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ |
| Plastic hinges or plasticity | ✓ | ✓ | – | ✓ | (✓) ⁵ | ✓ | ✓ | ✓ | ✓ | ✓ ¹³ | ✓ | ✓ | ✓ | ✓ |
| Elastic bedding | ✓ | ✓ | ✓ | ✓ | (✓) ⁶ | ✓ | ✓ | ✓ | ✓ | (✓) ⁶ | (✓) ⁶ | ✓ | ✓ | ✓ |
| Construction stages | ✓ | – | – | (✓) ⁷ | – | ? | ✓ | (✓) | (✓) | (✓) | (✓) | ✓ | (✓) | (✓) |
| Influence lines | ✓ ⁸ | ✓ | – | ✓ | – | ? | ✓ | (✓) | ? | – | ? | ? | ? | (✓) |
| Moving loads | ✓ | ✓ | – | – | – | ? | ✓ | (✓) | ? | ? | ? | ? | (✓) | (✓) |
| Combinations by EN 1990 | ✓ | ✓ | – | – | – | ✓ | ✓ | ? | ? | – | ? | ? | ? | ? |
| Design by Eurocodes | E ⁹ | (✓) ¹⁰ | – | – | – | E | ✓ | ? | (✓) ¹¹ | – | ? | ? | ? | ? |
| Cables with sag | – | ✓ | – | – | – | ? | (✓) | (✓) | ✓ | ? | (✓) | (✓) | (✓) | (✓) |

1. The code of the Excel workbook can be viewed.
2. Plates and shear walls, but no solids.
3. By a programming interface.
4. Only to find buckling loads, whose accuracy depends on the division of the beams.
5. Pushover analysis of steel members.
6. By springs at the nodes. PyNite also has mat foundations on springs.
7. The jump of a displacement or rotation between two nodes can be entered.
8. Of internal forces and reactions, not of deformations.
9. The extensions are not part of this repository.
10. Steel by EN 1993 and timber by EN 1995; concrete by the Austrian ÖNORM B 4700.
11. Reinforcement of plates and shells by EN 1992-1-1.
12. FEBio takes the sum of both moments of inertia as the torsion constant of a beam. This is only right for
    circles and round tubes.
13. In solids. The beams of FEBio are linear elastic.

## What stands out

* **MyFEM**: a very simple GUI for plane frames, and the only one here that is open source and runs on
  Linux, too. Spatial frames work in the same GUI. Every model can be calculated numerically and, within
  the [limits](mfs/analysis.md#analytical-solver) of the analytical solver, analytically for comparison.
  MyFEM exports to seven other programs: RuckZuck, IQ 100, STIFF, Abaqus, SOFiSTiK, ConDim, and INCA2.
* **RuckZuck**: cables with sag and the design of steel and timber in a small and quick plane frame
  program.
* **IQ 100**: forced harmonic vibration, and exact solutions also for beams with a varying cross section.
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
* **FEBio**: open-source solver for biomechanics, such as soft tissues with large strains, contact, and
  fluids in tissues, with the open-source GUI FEBio Studio.
* **ATENA**: cracks in concrete and reinforced concrete.
* **LS-DYNA**: crash, impact, and blast with explicit time integration.
* **Ansys**: coupled physics, such as structures, heat, fluids, and electromagnetics.

## What MyFEM cannot do

Plates, solids, cables with sag, creep and shrinkage, dynamics beyond natural
frequencies, and second- or third-order theory in construction stages. For these, use one of the other
programs. The results of MyFEM come [without warranty](../README.md#safety-and-liability) and
must be checked.

## Sources

* RuckZuck: [manual 6.0](https://download.mursoft.at/RuckZuck/RZ6Handbuch.pdf)
* IQ 100: help file of the program
* STIFF: [manual 2014](https://www.cee.ed.tum.de/fileadmin/w00cbe/st/Teachwareware/Stiff/Stiff2014_Dokumentation_20141110.pdf);
  the newer one comes with the program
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
* FEBio: [description and license](https://github.com/febiosoftware/FEBio),
  [list of its elements, materials, and loads](https://github.com/febiosoftware/FEBio/blob/develop/FEBioMech/FEBioMechModule.cpp),
  [beam material](https://github.com/febiosoftware/FEBio/blob/develop/FEBioMech/FEElasticBeamMaterial.cpp),
  [FEBio Studio](https://github.com/febiosoftware/FEBioStudio)
* ATENA: [operating system](https://www.cervenka.cz/support/faq/),
  [crack models](https://typeset.io/pdf/atena-a-tool-for-engineering-analysis-of-fracture-in-1ap6j6fnqe.pdf),
  [input file format](https://www.scribd.com/document/453911802/ATENA-Input-File-Format)
* LS-DYNA: [features](https://lsdyna.ansys.com/products/features-lsdyna/),
  [implicit guideline](https://lsdyna.ansys.com/wp-content/uploads/2026/01/Ansys_LS-DYNA_implicit_guideline_2026R1.pdf)
* Ansys: [requirements on Linux](https://ansyshelp.ansys.com/public/views/secured/corp/v261/en/installation/unix_sysprereqs.html)

All product names belong to their owners, who have not reviewed this page.
