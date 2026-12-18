# SPDX-License-Identifier: GPL-3.0-or-later
"""Shuffle translations per cue for a human reviewer. Keep the answer key separate."""
import argparse
import csv
from pathlib import Path
import random

from .dub import cues
from .translate import group_cues, stamp


def prepare(source, translations, rng):
    groups = group_cues(source)
    windows = [(a, b) for a, b, _ in groups]
    if not 2 <= len(translations) <= 26:
        raise ValueError("Provide 2 to 26 translations")
    for name, items in translations.items():
        if [(a, b) for a, b, _ in items] != windows:
            raise ValueError(f"Timing mismatch in {name}")
    rows, key = [], []
    for i, (start, end, text) in enumerate(groups):
        names = list(translations)
        rng.shuffle(names)
        for letter, name in zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", names):
            rows.append([i+1, stamp(start), stamp(end), text, letter,
                         translations[name][i][2], "", "", "", ""])
            key.append([i+1, letter, name])
    return rows, key


def write_review(folder, key_path, rows, key):
    """Write a new review folder and optionally keep its key outside the folder."""
    folder = folder.resolve()
    key_path = key_path.resolve() if key_path else folder / "key.csv"
    if folder.exists() or key_path.exists() or (key_path.is_relative_to(folder) and key_path != folder / "key.csv"):
        raise ValueError("Choose a new review folder and a new key path")
    if not folder.parent.is_dir() or (key_path.parent != folder and not key_path.parent.is_dir()):
        raise ValueError("The output parent directories must exist")
    folder.mkdir()
    created = []
    try:
        for path, header, data in (
            (folder / "review.csv", "id start end source option translation meaning naturalness critical_errors notes", rows),
            (key_path, "id option file", key),
        ):
            with path.open("x", encoding="utf-8-sig", newline="") as out:
                created.append(path)
                writer = csv.writer(out)
                writer.writerow(header.split())
                for row in data:
                    writer.writerow(["'" + v if isinstance(v, str) and v.lstrip().startswith(
                        ("=", "+", "-", "@")) else v for v in row])
    except BaseException:
        for path in created:
            path.unlink(missing_ok=True)
        folder.rmdir()
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("translations", nargs="+", type=Path)
    parser.add_argument("--key", type=Path, help="New key file outside the review folder")
    args = parser.parse_args()
    def read(path):
        return cues(path.read_text(encoding="utf-8-sig"))
    inputs = {p.name: read(p) for p in args.translations}
    if len(inputs) != len(args.translations):
        parser.error("Use distinct filenames")
    rows, key = prepare(read(args.source), inputs, random.SystemRandom())
    if args.key and args.key.resolve().is_relative_to(args.folder.resolve()):
        parser.error("Keep the key outside the review folder")
    try:
        write_review(args.folder, args.key, rows, key)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
