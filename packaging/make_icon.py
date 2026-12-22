# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 17:08 CET: Claude Opus 5.6: Converts the SVG icon to a Windows icon

"""Create ``myfem.ico`` from ``myfem.svg``."""

import struct
from pathlib import Path

from PySide6.QtCore import QBuffer, QIODevice, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

ICONS = Path(__file__).parents[1] / "myfem" / "gui" / "icons"
SIZES = (16, 20, 24, 32, 40, 48, 64, 128, 256)


def _png(renderer: QSvgRenderer, size: int) -> bytes:
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer.render(painter)
    painter.end()
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    return buffer.data().data()


def main() -> None:
    renderer = QSvgRenderer(str(ICONS / "myfem.svg"))
    if not renderer.isValid():
        raise SystemExit("myfem.svg is not a valid SVG file.")
    images = [_png(renderer, size) for size in SIZES]
    # An .ico file is a header, one 16-byte entry per image, and the PNG images.
    header = struct.pack("<HHH", 0, 1, len(SIZES))
    offset = len(header) + 16 * len(SIZES)
    entries = b""
    for size, image in zip(SIZES, images, strict=True):
        # The size 256 is stored as 0.
        entries += struct.pack(
            "<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(image), offset
        )
        offset += len(image)
    (ICONS / "myfem.ico").write_bytes(header + entries + b"".join(images))


if __name__ == "__main__":
    main()
