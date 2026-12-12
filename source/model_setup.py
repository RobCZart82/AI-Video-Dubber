# SPDX-License-Identifier: GPL-3.0-or-later
"""Prepare pinned local models for the experimental Simple Mode."""
import argparse
import json
from pathlib import Path
import shutil
import tempfile
import zipfile

from .assets import prepare_assets
from .separate_background import SOURCE_SHA, WEIGHTS_SHA, verify

ROOT = Path(__file__).resolve().parent
ARCHIVE = "sources/cocktail-fork-separation.zip"
MRX_FILES = {"mrx.py": SOURCE_SHA,
             "checkpoints/default_mrx_pre_trained_weights.pth": WEIGHTS_SHA}


def selected(name):
    return name.startswith(("whisper/", "opus/", "imre/", "vad/")) or name == ARCHIVE


def prepare_mrx(archive, destination):
    if destination.exists():
        for name, digest in MRX_FILES.items():
            verify(destination / name, digest)
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as folder:
        staged = Path(folder) / "mrx"
        staged.mkdir()
        with zipfile.ZipFile(archive) as source:
            names = source.namelist()
            for name, digest in MRX_FILES.items():
                matches = [item for item in names if item.endswith("/" + name)
                           and len(item.split("/")) == len(name.split("/")) + 1]
                if len(matches) != 1:
                    raise ValueError(f"Expected one pinned MRX member: {name}")
                target = staged / name
                target.parent.mkdir(parents=True, exist_ok=True)
                with source.open(matches[0]) as src, target.open("xb") as dst:
                    shutil.copyfileobj(src, dst)
                verify(target, digest)
        staged.rename(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assets", type=Path)
    parser.add_argument("mrx", type=Path)
    parser.add_argument("--offline", action="store_true", help="Verify existing assets only")
    args = parser.parse_args()
    entries = json.loads((ROOT / "assets.json").read_text(encoding="utf-8"))
    try:
        prepare_assets(args.assets, "verify" if args.offline else "fetch", entries, selected)
        prepare_mrx(args.assets / ARCHIVE, args.mrx)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        parser.exit(1, f"Model setup failed: {exc}\n")
    print("Local models ready", flush=True)


if __name__ == "__main__":
    main()
