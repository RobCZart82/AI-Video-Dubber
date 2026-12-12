# SPDX-License-Identifier: GPL-3.0-or-later
"""Fetch pinned assets or verify an offline backup. No model is executed."""

import argparse
import hashlib
import json
import shutil
import tempfile
import urllib.request
from pathlib import Path


def check(path, entry):
    if path.stat().st_size != entry["size"]:
        raise ValueError(f"Wrong size: {path}")
    with path.open("rb") as f:
        digest = hashlib.sha256()
        for block in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(block)
        if digest.hexdigest() != entry["sha256"]:
            raise ValueError(f"Wrong SHA-256: {path}")


def prepare_assets(folder, action, entries, select=lambda name: True):
    for name, e in entries.items():
        if not select(name):
            continue
        path = folder / name
        if action == "fetch" and not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
                part = Path(tmp) / "download"
                with (
                    urllib.request.urlopen(e["url"], timeout=120) as src,
                    part.open("wb") as dst,
                ):
                    shutil.copyfileobj(src, dst)
                check(part, e)
                part.rename(path)
        check(path, e)
        print("OK", name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["fetch", "verify"])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--group", choices=["imre", "opus", "whisper", "vad", "sources"])
    args = parser.parse_args()
    entries = json.loads(Path(__file__).with_name("assets.json").read_text())
    prepare_assets(args.folder, args.action, entries,
                   lambda name: not args.group or name.startswith(args.group + "/"))


if __name__ == "__main__":
    main()
