# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 08:23 CET: Claude Opus 5.6: Starts the packed program
# 2026-12-25 14:44 CET: Claude Opus 5.6: Lets the packed program calculate from its window
# 2026-12-26 21:13 CET: Claude Opus 5.6: Starts extensions in the packed program

"""Start the packed MyFEM: the window, a calculation script, or an extension.

The packed program has no Python interpreter for generated scripts. MyFEM therefore
calls itself with the script (``sys.executable model.py``), and this file runs it.
"""

import multiprocessing
import os
import runpy
import sys
import traceback


def _prepare_streams() -> None:
    """Give a Windows program without console somewhere to print."""
    for name in ("stdout", "stderr"):
        if getattr(sys, name) is None:
            setattr(sys, name, open(os.devnull, "w", encoding="utf-8"))  # noqa: SIM115


def _prepare_environment() -> None:
    """Keep the packed libraries away from other programs, such as the web browser.

    MyFEM starts itself again for calculations. That process must find its libraries
    anew instead of expecting the environment of this one.
    """
    os.environ["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    if sys.platform != "linux":
        return
    original = os.environ.pop("LD_LIBRARY_PATH_ORIG", None)
    if original:
        os.environ["LD_LIBRARY_PATH"] = original
    else:
        os.environ.pop("LD_LIBRARY_PATH", None)


def _run_script(path: str) -> int:
    """Run a script like Python does: with its arguments, and its folder for imports."""
    sys.argv = sys.argv[1:]
    sys.path.insert(0, os.path.dirname(os.path.abspath(path)))
    try:
        runpy.run_path(path, run_name="__main__")
    except SystemExit as stop:
        if stop.code is None or isinstance(stop.code, int):
            return stop.code or 0
        print(stop.code, file=sys.stderr)
        return 1
    except Exception:  # noqa: BLE001 - Windows would show a message box.
        traceback.print_exc()
        return 1
    return 0


def main() -> int:
    multiprocessing.freeze_support()
    _prepare_streams()
    _prepare_environment()
    if len(sys.argv) > 1 and sys.argv[1].lower().endswith(".py"):
        return _run_script(sys.argv[1])

    from myfem.gui.__main__ import main as start_window

    return start_window()


if __name__ == "__main__":
    raise SystemExit(main())
