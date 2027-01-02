# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare source and translated subtitle timing without an AI model."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

from .dub import cues
from .numeric_text import NUMBER, SYMBOL, UNIT, expressions, normalize_symbol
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


def number_tokens(text):
    return Counter(normalize_symbol(m.group()) for m in re.finditer(NUMBER + "|" + SYMBOL, text))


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


_ENDPOINT = rf"(?<!\w)({NUMBER})(?:\s*{UNIT})?(?!\w)"
_EN_RANGE = re.compile(rf"\bfrom\s+{_ENDPOINT}\s+to\s+{_ENDPOINT}", re.I)
_HU_RANGE = re.compile(
    rf"{_ENDPOINT}-(?:ról|ről|tól|től)\s+{_ENDPOINT}-(?:ra|re|ig)\b", re.I)


def reversed_range(left, right):
    """Compare explicit endpoint pairs independently of surrounding quantities."""
    def pairs(pattern, text):
        return Counter((normalize_symbol(a), normalize_symbol(b))
                       for a, b in pattern.findall(text))

    original = pairs(_EN_RANGE, left)
    if not original:
        return False
    translated = pairs(_HU_RANGE, right)
    added = translated - original
    return any((b, a) in added for a, b in original - translated)


def numeric_warnings(source, target):
    result = []
    for start, end, left, right in overlap_groups(source, target):
        a, b = number_tokens(left), number_tokens(right)
        order_mismatch = False
        if a == b:
            a, b = Counter(expressions(left)), Counter(expressions(right))
            order_mismatch = reversed_range(left, right)
        if a != b or order_mismatch:
            warning = {
                "interval_ms": [start, end],
                "source_only": dict(a - b),
                "target_only": dict(b - a),
            }
            if order_mismatch:
                warning["order_mismatch"] = True
            result.append(warning)
    return result


def negation_markers(english, hungarian):
    """Detect explicit negation for advisory review, including contractions."""
    # These additive constructions do not negate the statement on their own.
    english = re.sub(r"\b(?:not (?:only|just|merely)|no (?:matter|doubt))\b|\bno\.\s*(?=\d)",
                     "", english, flags=re.I)
    hungarian = re.sub(r"\b(?:nemcsak|nem (?:csak|pusztán|kizárólag))\b", "", hungarian, flags=re.I)
    # A sentence-final ', nem?' is a confirmation tag, as in English 'right?'.
    hungarian = re.sub(r",\s*nem\s*\?", "?", hungarian, flags=re.I)
    left = bool(re.search(r"\b(?:not|never|no|none|neither|nor|nobody|nowhere|cannot|without|[a-z]+n['’]t)\b", english, re.I))
    right = bool(re.search(r"\b(?:nem|ne|sem|se|nincs(?:en(?:ek)?)?|sincs(?:en(?:ek)?)?|"
                           r"soha\w*|sosem|senki\w*|semmi\w*|sehol\w*|nélkül\w*|tilos)\b",
                           hungarian, re.I))
    return left, right


def obligation_mismatch(english, hungarian):
    """Compare explicit permission to skip an action with an explicit ban."""
    def markers(text, optional, forbidden):
        return tuple(bool(re.search(pattern, text, re.I)) for pattern in (optional, forbidden))

    left = markers(english, r"\b(?:do|does)(?:\s+not|n['’]t)\s+(?:have|need)\s+to\b",
                   r"\bmust(?:\s+not|n['’]t)\b(?!\s+(?:only|just|merely)\b)")
    right = markers(hungarian, r"\bnem\s+(?:kell|kötelező|szükséges)\b",
                    r"\b(?:nem\s+szabad|tilos)\b")
    if left == (False, True) and re.search(r"\bnem\s+tilos\b", hungarian, re.I):
        return True
    # Mixed instructions in one subtitle group cannot be aligned reliably.
    return sum(left) == sum(right) == 1 and left != right


def reversed_audio_level(english, hungarian):
    """Flag opposing explicit instructions for the same control only."""
    for control, target in (("volume", "hangerőt"), ("gain", "(?:erősítést|gain-?t)")):
        noun = rf"(?:the |your )?{control}"
        obj = rf"(?:a |az )?{target}"
        directions = (
            (rf"turn (?:up {noun}|{noun} up)|(?:increase|raise) {noun}",
             rf"(?:növeld|emeld|hangosítsd(?: fel)?|(?:tekerd|vedd|állítsd) fel) {obj}"),
            (rf"turn (?:down {noun}|{noun} down)|(?:decrease|lower|reduce) {noun}",
             rf"(?:csökkentsd|halkítsd(?: le)?|(?:tekerd|vedd|állítsd) le) {obj}"),
        )
        source = set()
        translated = set()
        for direction, (left, right) in enumerate(directions):
            if re.search(rf"\b(?:{left})\b", english, re.I):
                source.add(direction)
            if re.search(rf"\b(?:{right})\b", hungarian, re.I):
                translated.add(direction)
        if len(source) == len(translated) == 1 and source != translated:
            return True
    return False


def language_warnings(source, target):
    """Advisory EN/HU heuristics. Never rewrite an ambiguous retained word."""
    from .music_phrases import PICKUP_POSITIONS
    from .technical_glossary import fender_brand, guitar_context, squier_brand
    guitar = guitar_context(source)
    for start, end, left, right in overlap_groups(source, target):
        if not left or not right:
            continue
        flags = []
        # A requirement to want something can lose the motivation entirely.
        if (re.search(r"\b(?:have to|got to|must|need to)\s+(?:really\s+)?want to\b", left, re.I)
                and re.search(r"\b(?:muszáj|kell|kötelező)\b", right, re.I)
                and not re.search(r"\b(?:akar|szeretné|vágy|kedv|szándék|motivál)\w*", right, re.I)):
            flags.append("check_motivation")
        if re.search(r"(?<!\w)(\$\d+(?:\.\d+)?|\d+(?:\.\d+)?)(?:,\s+|\s+)\1(?![\w.])", left) or \
                re.search(r"\b(\w+(?:\s+\w+){2,5})\b[,\s]+\1\b", left, re.I):
            flags.append("possible_source_repetition")
        if len(left.split()) >= 20 and len(right.split()) * 2 < len(left.split()):
            flags.append("possible_omission")
        source_negative, target_negative = negation_markers(left, right)
        pickup = re.fullmatch(r"(?:switch to|select|use) the (neck|middle|bridge) pickup[.!]?",
                              left.strip(), re.I)
        translated = re.fullmatch(
            r"(?:válts|válaszd|használd) (?:a )?(nyaki|középső|hídi) hangszedő(?:re|t)[.!]?",
            right.strip(), re.I)
        if pickup and translated:
            expected = PICKUP_POSITIONS[pickup[1].lower()]
            if translated[1].lower() != expected:
                flags.append("possible_wrong_pickup_position")
        # Restrict this hint to single, unambiguous commands.
        command = re.fullmatch(r"(?:please\s+)?(?:turn|switch)\s+(?:it\s+)?(on|off)[.!]?", left.strip(), re.I)
        action = re.fullmatch(r"(?:kapcsold?\s+(be|ki)|(be|ki)kapcsol)(?:\s+azt)?[.!]?", right.strip(), re.I)
        if command and action and not (source_negative or target_negative):
            expected = "be" if command[1].lower() == "on" else "ki"
            if (action[1] or action[2]).lower() != expected:
                flags.append("possible_reversed_switch")
        if source_negative and not target_negative:
            flags.append("possible_missing_negation")
        elif target_negative and not source_negative:
            flags.append("possible_added_negation")
        if source_negative and target_negative and obligation_mismatch(left, right):
            flags.append("check_obligation")
        if not (source_negative or target_negative) and reversed_audio_level(left, right):
            flags.append("possible_reversed_audio_level")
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
            # A song title can contain an apparent negative without negating the sentence.
            title = r"\bmoney\s+for\s+nothing\b"
            if re.search(title, left, re.I) and not re.search(title, right, re.I):
                flags.append("check_term:money_for_nothing")
            for term in ("stratocaster", "humbucker", "single-coil"):
                pattern = r"\b" + term.replace("-", "[ -]")
                if re.search(pattern + r"s?\b", left, re.I):
                    if not re.search(pattern + r"(?:-?\w{1,5})?\b", right, re.I):
                        flags.append("check_term:" + term)
                    elif term == "single-coil":
                        flags.append("review_pronunciation:" + term)
            # These literal translations can be plausible Hungarian words
            # while changing the meaning of guitar terminology.
            checks = (
                ("musical_note",
                 r"\b(?:sustained|fretted|played|single|high|low|sharp|flat)\s+notes?\b|\bnotes?\s+(?:at|on|rings?|wavers?)\b",
                 r"\b(?:jegyzet|megjegyzés)\w*"),
                ("guitar_nut", r"\bnuts?\b", r"\bdió\w*"),
                ("neck_relief", r"\brelief\b", r"\bmegkönnyebbül\w*"),
                ("untranslated_pickups", r"\bpickups\b", r"\bpickups\b"),
                ("untranslated_frets", r"\bfrets\b", r"\bfrets\b"),
            )
            for term, source_pattern, target_pattern in checks:
                if term == "neck_relief" and not re.search(
                        r"\b(?:neck|frets?|guitars?|check|measure|measuring)\b", left, re.I):
                    continue
                if re.search(source_pattern, left, re.I) and re.search(target_pattern, right, re.I):
                    flags.append("check_term:" + term)
            if fender_brand(left) and re.search(r"\blökhárít\w*", right, re.I):
                flags.append("check_term:fender_brand")
            if squier_brand(left):
                literal = re.search(
                    r"\b(?:vadász(?:ok(?:at)?|t)?|vadászgép\w*|harcos\w*|földesúr\w*|mestervadász\w*)\b|"
                    r"\b(?:sonic(?: stratocaster)?|affinity|bullet)\s+úr\b", right, re.I)
                if re.search(r"\bsquire\b", right, re.I) or (literal and not re.search(r"\bsquier\b", right, re.I)):
                    flags.append("check_term:squier_brand")
        if flags:
            yield {"interval_ms": [start, end], "flags": flags}


def narration_fallback_details(source, target, windows):
    """Pair original-audio fallback windows with overlapping subtitle cues."""
    if not isinstance(windows, list):
        raise ValueError("Narration fallbacks must be a list of millisecond intervals")
    previous_end = 0
    for window in windows:
        if (not isinstance(window, list) or len(window) != 2
                or any(not isinstance(value, int) or isinstance(value, bool) for value in window)
                or window[0] < previous_end or window[1] <= window[0]):
            raise ValueError("Narration fallback intervals must be ordered, positive and non-overlapping")
        previous_end = window[1]

    def matching(items):
        result = []
        cursor = 0
        for start, end in windows:
            while cursor < len(items) and items[cursor][1] <= start:
                cursor += 1
            matches = []
            index = cursor
            while index < len(items) and items[index][0] < end:
                a, b, text = items[index]
                matches.append({"interval_ms": [a, b], "text": text})
                index += 1
            result.append(matches)
        return result

    return [{"interval_ms": window, "source_cues": left, "target_cues": right}
            for window, left, right in zip(windows, matching(source), matching(target))]


def review(source, target, *, narration_fallbacks=None):
    """Timing and literal numeric hints; does not establish semantic accuracy."""
    a = [(s, e) for s, e, _ in source]
    b = [(s, e) for s, e, _ in target]
    missing = difference(a, b)
    extra = difference(b, a)
    total = sum(e - s for s, e in a)
    missing_ms = sum(e - s for s, e in missing)
    report = {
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
    if narration_fallbacks is not None:
        report["narration_fallbacks"] = narration_fallback_details(source, target, narration_fallbacks)
        # Subtitle windows measure scheduling coverage, not audible speech.
        target_ms = sum(end - start for start, end in b)
        narrated_ms = sum(end - start for start, end in difference(b, narration_fallbacks))
        outside_ms = sum(end - start for start, end in difference(narration_fallbacks, b))
        report["narration_coverage"] = {
            "target_ms": target_ms,
            "narrated_window_ms": narrated_ms,
            "retained_window_ms": target_ms - narrated_ms,
            "fallback_outside_target_ms": outside_ms,
            "percent": round(100 * narrated_ms / target_ms, 3) if target_ms else None,
        }
    return report


def review_files(source_path, target_path, *, narration_fallbacks=None):
    source = cues(source_path.read_text(encoding="utf-8-sig"))
    text = target_path.read_text(encoding="utf-8-sig")
    target = cues(text) if text.strip() else []
    return review(source, target, narration_fallbacks=narration_fallbacks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--strict-timing", action="store_true",
                        help="Also reject narration outside source speech intervals")
    parser.add_argument("--narration-fallbacks", type=Path,
                        help="Include source and target cues overlapping a speak fallback report")
    args = parser.parse_args()
    try:
        fallbacks = None
        if args.narration_fallbacks is not None:
            fallbacks = json.loads(args.narration_fallbacks.read_text(encoding="utf-8-sig"))
            if isinstance(fallbacks, dict):
                fallbacks = fallbacks.get("intervals")
            if fallbacks is None:
                raise ValueError("Narration fallbacks must be a list of millisecond intervals")
        report = review_files(args.source, args.target, narration_fallbacks=fallbacks)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Error: {exc}\n")
    print(json.dumps(report, indent=2))
    if report["uncovered_source_ms"] or (args.strict_timing and report["target_outside_source_ms"]):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
