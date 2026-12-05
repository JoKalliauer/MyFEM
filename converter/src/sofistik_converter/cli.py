# AI created the file
# Author: Copilot
# Copyright, License: GPLv3
# Created: 2026-12-05

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-05 13:50 CET: Copilot: Added standalone JSON-to-TEDDY command line

"""Command-line entry point for the standalone MyFEM to TEDDY converter."""

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

from sofistik_converter.teddy import convert_json_file


def main(argv: Sequence[str] | None = None) -> int:
    """Convert a MyFEM JSON model to a geometry-only TEDDY file."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path, help="MyFEM JSON model")
    parser.add_argument(
        "output",
        nargs="?",
        type=Path,
        help="Output .dat path (defaults to the model path with a .dat suffix)",
    )
    args = parser.parse_args(argv)
    output = args.output or args.model.with_suffix(".dat")
    try:
        convert_json_file(args.model, output)
    except (
        OSError,
        UnicodeError,
        json.JSONDecodeError,
        TypeError,
        ValueError,
    ) as error:
        parser.error(str(error))

    print(f"Generated geometry-only TEDDY file: {output}")
    print(
        "Not ready for structural analysis: add and verify materials, sections, "
        "supports, loads, and combinations in TEDDY."
    )
    return 0
