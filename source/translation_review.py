# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare source and translated subtitle timing without an AI model."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

from .dub import cues
from .term_candidates import candidates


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


# Match explicit ASCII digit runs, retaining decimal/grouping punctuation.
# Deliberately do not guess whether a comma or dot is a thousands separator.
_NUMBER = re.compile(r"[0-9]+(?:[.,][0-9]+)*")


def number_tokens(text):
    return Counter(_NUMBER.findall(text))


def overlap_groups(source, target):
    # Connected components of the interval overlap graph; adjacent cues alone
    # are not connected, but a merged translation may connect several cues.
    events = sorted([(s, e, 0, t) for s, e, t in source] +
                    [(s, e, 1, t) for s, e, t in target])
    groups = []
    for start, end, side, content in events:
        if not groups or start >= groups[-1][1]:
            groups.append([start, end, [], []])
        group = groups[-1]
        group[1] = max(group[1], end)
        group[2 + side].append(content)
    for start, end, left, right in groups:
        yield start, end, " ".join(left), " ".join(right)


def numeric_warnings(source, target):
    result = []
    for start, end, left, right in overlap_groups(source, target):
        a, b = number_tokens(left), number_tokens(right)
        if a != b:
            result.append({
                "interval_ms": [start, end],
                "source_only": dict(a - b),
                "target_only": dict(b - a),
            })
    return result


def language_warnings(source, target):
    """Advisory EN/HU heuristics. Never rewrite an ambiguous retained word."""
    from .technical_glossary import guitar_context
    guitar = guitar_context(source)
    for start, end, left, right in overlap_groups(source, target):
        if not left or not right:
            continue
        flags = []
        if re.search(r"(?<!\w)(\$\d+(?:\.\d+)?|\d+(?:\.\d+)?)(?:,\s+|\s+)\1(?![\w.])", left) or \
                re.search(r"\b(\w+(?:\s+\w+){2,5})\b[,\s]+\1\b", left, re.I):
            flags.append("possible_source_repetition")
        if len(left.split()) >= 20 and len(right.split()) * 2 < len(left.split()):
            flags.append("possible_omission")
        if (re.search(r"\bturn (?:the gain (?:up|down)|(?:up|down) the gain)\b", left, re.I)
                and re.search(r"\b(nyeremény\w*|nyerőt)\b", right, re.I)):
            flags.append("check_term:audio_gain")
        if (re.search(r"\b(?:amp|amplifier|guitar)\b", left, re.I)
                and re.search(r"\bcleans? up\b", left, re.I)
                and re.search(r"\b(?:fel)?takarít\w*", right, re.I)):
            flags.append("check_term:clean_tone")
        # Identical digits can hide a deadline changed into an exact time.
        for clock in re.findall(r"\bby\s+(\d{1,2}(?::[0-5]\d)?)(?![\d:])", left, re.I):
            prefix = r"(?<![\d:])" + re.escape(clock)
            if (re.search(prefix + r"-kor\b", right, re.I)
                    and not re.search(prefix + r"-(?:ra|re|ig)\b", right, re.I)
                    and not re.search(r"\blegkésőbb\b", right, re.I)):
                flags.append("check_deadline")
                break
        if guitar:
            for term in ("stratocaster", "humbucker", "single-coil"):
                pattern = r"\b" + term.replace("-", "[ -]")
                if re.search(pattern + r"s?\b", left, re.I):
                    if not re.search(pattern + r"(?:-?\w{1,5})?\b", right, re.I):
                        flags.append("check_term:" + term)
                    elif term == "single-coil":
                        flags.append("review_pronunciation:" + term)
        if flags:
            yield {"interval_ms": [start, end], "flags": flags}


def review(source, target):
    """Timing and literal numeric hints; does not establish semantic accuracy."""
    a = [(s, e) for s, e, _ in source]
    b = [(s, e) for s, e, _ in target]
    missing = difference(a, b)
    extra = difference(b, a)
    total = sum(e - s for s, e in a)
    missing_ms = sum(e - s for s, e in missing)
    return {
        "numeric_token_warnings": numeric_warnings(source, target),
        "language_warnings": list(language_warnings(source, target)),
        "pronunciation_candidates": candidates(overlap_groups(source, target)),
        "source_cues": len(a),
        "target_cues": len(b),
        "source_ms": total,
        "uncovered_source_ms": missing_ms,
        "coverage_percent": round(100 * (total - missing_ms) / total, 3) if total else None,
        "target_outside_source_ms": sum(e - s for s, e in extra),
        "uncovered_source_intervals_ms": missing,
        "target_outside_source_intervals_ms": extra,
    }


def review_files(source_path, target_path):
    source = cues(source_path.read_text(encoding="utf-8-sig"))
    text = target_path.read_text(encoding="utf-8-sig")
    target = cues(text) if text.strip() else []
    return review(source, target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--strict-timing", action="store_true",
                        help="Also reject narration outside source speech intervals")
    args = parser.parse_args()
    try:
        report = review_files(args.source, args.target)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Error: {exc}\n")
    print(json.dumps(report, indent=2))
    if report["uncovered_source_ms"] or (args.strict_timing and report["target_outside_source_ms"]):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
