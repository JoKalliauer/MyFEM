# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 14:44 CET: Claude Opus 5.6: Checks that the packed program can calculate
# 2026-12-26 21:13 CET: Claude Opus 5.6: Expects results with three decimals

"""Let the packed program calculate like the Calculate button: ``myfem check_calculation.py``.

The packed program starts itself again for the calculation, which can fail although
the same calculation works when it is started directly.
"""

import json
import tempfile
from pathlib import Path

from myfem.pynite_export import generate_and_run
from myfem.script import compile_commands
from myfem.updater import is_packed

BEAM = """
material M E=210E9 G=81E9 nu=0.3 rho=78500
section S A=0.01 I_yy=1E-4 I_zz=1E-4 I_T=1E-5
node A x=0 z=0
node B x=6 z=0
beam AB A B material=M section=S
support A DX=true DZ=true RY=false
support B DX=false DZ=true RY=false
load distributed AB direction=FZ value_start=10000 value_end=10000
"""

if not is_packed():
    raise SystemExit("Run this file with the packed program")
with tempfile.TemporaryDirectory() as folder:
    for solver in ("pynite", "analytic"):
        model = Path(folder, f"{solver}.json")
        commands = f"{BEAM}analysis solver={solver}\n"
        model.write_text(json.dumps(compile_commands(commands)), encoding="utf-8")
        result = model.with_suffix(".out")
        generate_and_run(model, model.with_suffix(".py"), result)
        # q * L^2 / 8
        if "My max/min: 45.000 / 0.000 kNm" not in result.read_text(encoding="utf-8"):
            raise SystemExit(f"Wrong result of solver={solver}")
print("The packed program calculates correctly.")
