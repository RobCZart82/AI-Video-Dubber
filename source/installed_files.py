# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare a clean installation with the file inventory captured before packaging."""
import argparse
import json
from pathlib import Path
import sys

from .release_inventory import bundle_inventory


def compare_installation(records, installed, *, windows=False):
    expected = {}
    for item in records:
        name = item["path"]
        if name in expected or item["status"] not in ("hashed", "symlink"):
            return [f"invalid staging record: {name}"]
        # The release inventory can also include PATH comparison metadata.
        expected[name] = {k: v for k, v in item.items() if k != "tool_hash_match"}
    if not expected:
        return ["empty staging inventory"]

    files, issues = bundle_inventory(installed)
    actual = {item["path"]: item for item in files}
    for name in sorted(expected.keys() | actual.keys()):
        if name not in actual:
            issues.append(f"missing: {name}")
        elif name not in expected:
            if (windows and name in ("unins000.exe", "unins000.dat")
                    and actual[name]["status"] == "hashed"):
                continue
            issues.append(f"unexpected: {name}")
        elif expected[name] != actual[name]:
            issues.append(f"changed: {name}")
    return issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("installed", type=Path)
    args = parser.parse_args()
    records = json.loads(args.inventory.read_text(encoding="utf-8"))["bundle_files"]
    issues = compare_installation(records, args.installed, windows=sys.platform == "win32")
    if issues:
        for issue in issues:
            print(issue, file=sys.stderr)
        return 1
    print(f"Verified {len(records)} staged files and links")
    return 0


if __name__ == "__main__":
    sys.exit(main())
