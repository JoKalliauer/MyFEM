# AI created the file
# Author: Copilot
# Copyright, License: GPLv3
# Created: 2026-12-05

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-05 13:50 CET: Copilot: Exposed the geometry-only converter API

"""Convert MyFEM models to SOFiSTiK TEDDY input."""

from sofistik_converter.teddy import convert_model, write_dat

__all__ = ["convert_model", "write_dat"]
