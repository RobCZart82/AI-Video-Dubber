# SPDX-License-Identifier: GPL-3.0-or-later
"""Build native icon containers from RobCZart's vector symbol."""
from pathlib import Path
import struct

from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer


def build_icon(root, mac):
    svg = QSvgRenderer(str(root / "packaging/icon.svg"))
    if not svg.isValid():
        raise ValueError("Invalid application icon")
    folder = root / "build/icon.iconset"
    folder.mkdir(parents=True, exist_ok=True)
    images = []
    for size in (16, 32, 128, 256, 512) if mac else (16, 32, 48, 64, 128, 256):
        for scale in ((1, 2) if mac else (1,)):
            path = folder / (f"icon_{size}x{size}" + ("@2x" if scale == 2 else "") + ".png")
            image = QImage(size * scale, size * scale, QImage.Format.Format_ARGB32)
            image.fill(0)
            painter = QPainter(image)
            svg.render(painter)
            painter.end()
            if not image.save(str(path)):
                raise OSError("Icon generation failed")
            images.append((size, path.read_bytes()))
    if mac:
        icon = folder.with_suffix(".icns")
        types = (b"icp4", b"ic11", b"icp5", b"ic12", b"ic07", b"ic13", b"ic08", b"ic14", b"ic09", b"ic10")
        body = b"".join(struct.pack(">4sI", kind, len(data) + 8) + data
                        for kind, (_, data) in zip(types, images))
        icon.write_bytes(struct.pack(">4sI", b"icns", len(body) + 8) + body)
    else:
        icon = folder.with_suffix(".ico")
        offset = 6 + 16 * len(images)
        with icon.open("wb") as out:
            out.write(struct.pack("<HHH", 0, 1, len(images)))
            for size, data in images:
                out.write(struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(data), offset))
                offset += len(data)
            for _, data in images:
                out.write(data)
    return str(icon)
