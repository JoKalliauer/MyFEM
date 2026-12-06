<!-- AI created the file -->
<!-- Author: Copilot -->
<!-- Created: 2026-12-05 -->
<!--
Last Changes:
YYYY-MM-DD HH:mm CET: Author: Changes
2026-12-05 13:50 CET: Copilot: Documented standalone converter usage and scope
2026-12-05 19:45 CET: Copilot: Documents 3D geometry export
-->

# MyFEM SOFiSTiK Converter

This independent Python project provides the `myfem-convert` command and a
Python API that the MyFEM GUI uses. It has no GUI or MyFEM application runtime
dependency.

Install this project's environment and run its tests from this directory:

```shell
uv sync
uv run pytest
```

Convert a MyFEM JSON model from the terminal:

```shell
uv run myfem-convert path/to/model.json
```

The output defaults to the same path with a `.dat` suffix. An output path may
be supplied as the second argument.

The current scope exports 3D node and beam geometry only from either the x-z or
x-y view plane. Coordinates outside the selected view plane are preserved. The
generated Teddy source contains an explicit
warning and a placeholder section number; it is not ready for structural
analysis. Define and independently verify material and section properties,
supports, loads, and combinations in Teddy before use.
