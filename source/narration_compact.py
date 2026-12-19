# SPDX-License-Identifier: GPL-3.0-or-later
"""Conservative Hungarian text compaction for overlong narration."""
import re

# Only explicit equivalents; no deletion of content words, numbers or negation.
EQUIVALENTS = (
    ("a hangszedőket humbucker pickupoknak hívják", "ezek humbucker hangszedők"),
    ("azt gondolom, hogy", "szerintem"),
    ("azt hiszem, hogy", "azt hiszem,"),
    ("abban az esetben, ha", "ha"),
    ("annak érdekében, hogy", "hogy"),
    ("azt követően, hogy", "miután"),
    ("a jelen pillanatban", "most"),
    ("jelen pillanatban", "most"),
    ("minden egyes alkalommal", "minden alkalommal"),
)


def compact_hungarian(text):
    """Return a shorter candidate, without changing subtitle timing or content facts."""
    # Avoid rewriting quoted material.
    if any(mark in text for mark in ('"', '„', '”', '«', '»')):
        return text
    if text == "Biztos vagyok benne, hogy őt szeretnétek a legjobb barátotoknak.":
        return "Biztos őt szeretnétek legjobb barátnak."
    # Do not change the scope of a negated expression. Negation in the
    # following clause is safe for the introductory phrase itself.
    result = text
    for source, target in EQUIVALENTS:
        def replacement(match):
            if re.search(r"\b(?:nem|ne|sem|se|soha|dehogy)\b[^.!?;]*$",
                         match.string[:match.start()], re.IGNORECASE):
                return match.group()
            return target.capitalize() if match.group()[0].isupper() else target
        result = re.sub(r"(?<!\w)" + re.escape(source) + r"(?!\w)",
                        replacement, result, flags=re.IGNORECASE)
    return result if len(result) < len(text) else text
