# SPDX-License-Identifier: GPL-3.0-or-later
"""Bound model input without changing the enclosing subtitle window."""
import re

_END = re.compile(r"""[.!?]+["'”’)]*$""")
_ABBREVIATION = re.compile(r"(?i)(?:\b(?:mr|mrs|ms|dr|prof|jr|sr|vs|etc)|\b[A-Z]|(?:[A-Z]\.)+[A-Z])\.$")


def translation_units(text, limit=200):
    """Split at sentence boundaries, then at commas or spaces. Keep every word."""
    words = text.split()
    pending = []
    for word in words:
        if len(word) > limit:
            raise ValueError("Single token exceeds translation limit")
        while pending and len(" ".join(pending + [word])) > limit:
            cut = next((i for i in range(len(pending), 0, -1)
                        if pending[i - 1].endswith((",", ";", ":"))), len(pending))
            yield " ".join(pending[:cut])
            pending = pending[cut:]
        pending.append(word)
        if _END.search(word) and not _ABBREVIATION.search(word):
            yield " ".join(pending)
            pending = []
    if pending:
        yield " ".join(pending)


def translate_window(text, translate, phrases, key, correct):
    """Manual whole-cue overrides take precedence over automatic segmentation."""
    if key(text) in phrases:
        return phrases[key(text)]
    result = []
    for unit in translation_units(text):
        if key(unit) in phrases:
            hu = phrases[key(unit)]
        else:
            hu = translate(unit).strip()
            if hu:
                hu = correct(unit, hu)
        if not hu or not hu.strip():
            raise ValueError("Empty translation unit")
        result.append(hu)
    return " ".join(result)
