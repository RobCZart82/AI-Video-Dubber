# SPDX-License-Identifier: GPL-3.0-or-later
"""Summarize a completed human translation review after revealing its key."""

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
import re

CRITICAL_ERRORS = ("negation", "direction", "number", "name", "omission", "addition", "terminology", "other")


def read_rows(path, required):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        headers = reader.fieldnames or []
        if len(set(headers)) != len(headers) or not set(required).issubset(headers):
            raise ValueError(f"{path.name}: expected columns {', '.join(required)}")
        rows = list(reader)
    if not rows or any(None in row or any(value is None for value in row.values()) for row in rows):
        raise ValueError(f"{path.name}: empty or malformed rows")
    return rows


def item_key(row):
    number, option = row["id"].strip(), row["option"].strip()
    if not re.fullmatch(r"[1-9][0-9]*", number) or not re.fullmatch(r"[A-Z]", option):
        raise ValueError("Invalid review id or option")
    return int(number), option


def critical_errors(value, notes):
    parts = [part.strip().lower() for part in value.split("|")]
    if parts in (["none"], ["nincs"]):
        return []
    if not parts or any(part not in CRITICAL_ERRORS for part in parts) or len(set(parts)) != len(parts):
        raise ValueError("Enter none or unique critical error names separated by |")
    if "other" in parts and not notes.strip():
        raise ValueError("An other critical error needs a note")
    return sorted(parts)


def summarize(review_path, key_path):
    key = {}
    groups = defaultdict(dict)
    for row in read_rows(key_path, ("id", "option", "file")):
        pair, name = item_key(row), row["file"].strip()
        if pair in key or not name:
            raise ValueError("Duplicate key entry or empty candidate name")
        key[pair] = name
        groups[pair[0]][pair[1]] = name
    ids = sorted(groups)
    names = sorted(set(key.values()))
    if ids != list(range(1, len(ids) + 1)) or not 2 <= len(names) <= 26:
        raise ValueError("Expected consecutive ids and 2 to 26 candidates")
    options = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ"[:len(names)])
    for number in ids:
        entries = groups[number]
        if set(entries) != options or set(entries.values()) != set(names):
            raise ValueError(f"Incomplete or repeated candidates in key for id {number}")

    reviews = {}
    columns = ("id", "option", "meaning", "naturalness", "critical_errors", "notes")
    for row in read_rows(review_path, columns):
        pair = item_key(row)
        if pair not in key or pair in reviews:
            raise ValueError("Unknown or duplicate review entry")
        scores = [row[name].strip() for name in ("meaning", "naturalness")]
        if any(score not in ("1", "2", "3", "4", "5") for score in scores):
            raise ValueError(f"Enter both scores from 1 to 5 for id {pair[0]}, option {pair[1]}")
        errors = critical_errors(row["critical_errors"], row["notes"])
        reviews[pair] = (int(scores[0]), int(scores[1]), errors)
    if set(reviews) != set(key):
        raise ValueError("The review does not cover every entry in the key")

    by_name = defaultdict(list)
    for pair, name in sorted(key.items()):
        by_name[name].append((pair[0], reviews[pair]))
    candidates = {}
    for name in names:
        items = by_name[name]
        cases = [{"id": number, "errors": scores[2]} for number, scores in items if scores[2]]
        candidates[name] = {
            "items": len(items),
            "mean_meaning": round(sum(scores[0] for _, scores in items) / len(items), 2),
            "mean_naturalness": round(sum(scores[1] for _, scores in items) / len(items), 2),
            "critical_items": len(cases),
            "critical_by_type": {error: sum(error in case["errors"] for case in cases)
                                 for error in CRITICAL_ERRORS},
            "critical_cases": cases,
        }
    return {"schema_version": 1, "paired_items": len(ids), "candidates": candidates}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("review", type=Path, help="Completed review.csv")
    parser.add_argument("key", type=Path, help="Separate key.csv, opened after review")
    args = parser.parse_args()
    try:
        result = summarize(args.review, args.key)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
