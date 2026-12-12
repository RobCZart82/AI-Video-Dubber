# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare checked-in notices with the exact pinned source archives."""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile

from .assets import check

ROOT = Path(__file__).resolve().parents[1]
NOTICES = {
    "whisper.cpp": {"LICENSE": "whisper.cpp/LICENSE"},
    "piper1-gpl": {"COPYING": "Piper/COPYING"},
    "cocktail-fork-separation": {
        "LICENSE.md": "MRX/LICENSE.md",
        ".reuse/dep5": "MRX/dep5",
    },
}


def verify(folder, destination=ROOT / "licenses"):
    entries = json.loads((ROOT / "source/assets.json").read_text(encoding="utf-8"))
    for name, members in NOTICES.items():
        key = f"sources/{name}.zip"
        archive = folder / key
        check(archive, entries[key])
        revision = entries[key]["url"].split("/")[-1]
        with ZipFile(archive) as source:
            for member, relative in members.items():
                original = source.read(f"{name}-{revision}/{member}")
                if original.replace(b"\r\n", b"\n") != (destination / relative).read_bytes().replace(b"\r\n", b"\n"):
                    raise ValueError(f"Notice mismatch: {relative}")
                print("OK", relative)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    verify(parser.parse_args().folder)
