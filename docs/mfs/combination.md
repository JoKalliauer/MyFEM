<!-- AI created the file -->
[//]: # (Author: Copilot)
[comment]: # (Created: 2026-12)
<!--Last Changes:
2026-12-03 22:22 CET: qwen3.5:9b(local): Documented the combination command
2026-12-25 05:38 CET: Claude Opus 5.6: Documented envelopes and trains
2026-12-25 20:51 CET: Claude Opus 5.6: Generates load combinations by EN 1990 and asks for the load case of loads
-->

# `combination`

Defines a load combination.

```text
combination ID CASE1=FACTOR1 CASE2=FACTOR2
```

At least one `CASE=FACTOR` option is required. Factors are dimensionless numbers. Duplicate combination IDs are rejected.

| Argument | Required | Default |
|---|---:|---|
| `ID` | yes | none |
| `CASE=FACTOR` | at least one | none |

If no combination is declared, MyFEM creates `SLS` with `default=1` only when all loads use the `default` case. A combination or an [`envelope`](envelope.md) is required for custom load cases. An envelope finds the extreme values of loads that can also be absent.

## Combinations by EN 1990

In the GUI, **Analysis > Load combinations (EN 1990)** writes the combinations for persistent and
transient design situations. MyFEM proposes a category for each load case from its loads and its
name (`G`, `Q`, `S`, `W`, `T`, ...); check it.

| Name | Limit state | Permanent | Leading variable action | Other variable actions |
|---|---|---|---|---|
| `ULS` | ultimate, STR, eq. 6.10 | 1.35 or 1.0 | 1.5 | 1.5 ψ0 |
| `CH` | characteristic, eq. 6.14b | 1.0 | 1.0 | ψ0 |
| `FR` | frequent, eq. 6.15b | 1.0 | ψ1 | ψ2 |
| `QP` | quasi-permanent, eq. 6.16b | 1.0 | ψ2 | ψ2 |

* Every variable action can be absent, and each one is the leading action once. Equal
  combinations are written only once.
* The load cases of one category are **one** action: any of them can act, for example the imposed
  load on single spans, without ψ0 between them. Those that are marked as **Excludes others**, by
  default wind, snow, and temperature, act one at a time. "Other variable load" is an action of its
  own for each load case.
* Roof loads of category H do not act together with snow or wind (EN 1991-1-1, 3.3.2).
* The ψ are the recommended values of EN 1990, table A1.1. **A National Annex can have others**;
  they can be changed in the dialog, like the partial safety factors.
* All permanent load cases have the same factor in a combination. Prestress has the factor 1.
* With **Envelopes**, MyFEM writes one [`envelope`](envelope.md) for each leading action instead. The
  extreme values are the same with one permanent load case; several ones get their factors
  independently, which is on the safe side.
* Prescribed displacements of [supports](support.md) act in every combination with the factor 1.
* Not included: equations 6.10a and 6.10b, EQU (overturning) and GEO, accidental and seismic
  situations, and fatigue.

A comment `# EN 1990:` in the script remembers the categories for the next time.
