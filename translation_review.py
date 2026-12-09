# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare source and translated subtitle timing without an AI model."""
import argparse
import json
from pathlib import Path

from dub import cues


def difference(left, right):
    """Return sections of ordered, non-overlapping left intervals not covered by right."""
    result = []
    j = 0
    for start, end in left:
        pos = start
        while j < len(right) and right[j][1] <= pos:
            j += 1
        k = j
        while k < len(right) and right[k][0] < end:
            a, b = right[k]
            if a > pos:
                result.append((pos, min(a, end)))
            pos = max(pos, b)
            if pos >= end:
                break
            k += 1
        if pos < end:
            result.append((pos, end))
        j = k
    return result


def review(source, target):
    """Timing coverage only: does not assess meaning, recognition or actual speech."""
    a = [(s, e) for s, e, _ in source]
    b = [(s, e) for s, e, _ in target]
    missing = difference(a, b)
    extra = difference(b, a)
    total = sum(e - s for s, e in a)
    missing_ms = sum(e - s for s, e in missing)
    return {
        "source_cues": len(a),
        "target_cues": len(b),
        "source_ms": total,
        "uncovered_source_ms": missing_ms,
        "coverage_percent": round(100 * (total - missing_ms) / total, 3) if total else None,
        "target_outside_source_ms": sum(e - s for s, e in extra),
        "uncovered_source_intervals_ms": missing,
        "target_outside_source_intervals_ms": extra,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    try:
        source = cues(args.source.read_text(encoding="utf-8-sig"))
        text = args.target.read_text(encoding="utf-8-sig")
        target = cues(text) if text.strip() else []
        report = review(source, target)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Error: {exc}\n")
    print(json.dumps(report, indent=2))
    return 0 if not report["uncovered_source_ms"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
