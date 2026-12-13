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
                         translations[name][i][2], "", "", ""])
            key.append([i+1, letter, name])
    return rows, key


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("translations", nargs="+", type=Path)
    args = parser.parse_args()
    def read(path):
        return cues(path.read_text(encoding="utf-8-sig"))
    inputs = {p.name: read(p) for p in args.translations}
    if len(inputs) != len(args.translations):
        parser.error("Use distinct filenames")
    rows, key = prepare(read(args.source), inputs, random.SystemRandom())
    args.folder.mkdir()
    for name, header, data in (
        ("review.csv", "id start end source option translation meaning naturalness notes", rows),
        ("key.csv", "id option file", key),
    ):
        with (args.folder / name).open("x", encoding="utf-8-sig", newline="") as out:
            writer = csv.writer(out)
            writer.writerow(header.split())
            for row in data:
                writer.writerow(["'" + v if isinstance(v, str) and v.lstrip().startswith(
                    ("=", "+", "-", "@")) else v for v in row])


if __name__ == "__main__":
    main()
