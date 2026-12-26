<!-- AI created the file -->
[//]: # (Author: Claude Opus 5.6)
[comment]: # (Created: 2026-12-22)
<!--Last Changes:
2026-12-22 00:55 CET: Claude Opus 5.6: Documented the sign of the axial force
-->

# `convention`

Selects the sign of the axial force `N` in the results.

```text
convention axial=tension
convention axial=compression
```

| Option | Meaning | Default |
|---|---|---|
| `axial` | the positive axial force: `tension` or `compression` | `tension` |

The command may appear once. It changes `N` in the result file, in the
diagrams, and in influence lines, but no input: a positive
[`prestress`](load.md#load-prestress) is always a tension.

The default is the right-handed convention for all
[internal forces](../conventions.md#internal-forces-and-influence-lines). The
GUI can write `convention axial=compression` into every new model; choose this
in **Settings > Preferences**. Files without the command always use `tension`,
so a file gives the same results for every user.
