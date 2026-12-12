# SPDX-License-Identifier: GPL-3.0-or-later
"""Hungarian speech spellings. Never apply these to displayed subtitles."""
import re

GUITAR_TERMS = {
    "stratocaster": "sztratokaszter",
    "humbucker": "hámbákör",
}

# Retain known Hungarian endings, including the doubled r in -rel.
_TERM = re.compile(
    r"(?<![\w/])(" + "|".join(map(re.escape, GUITAR_TERMS)) +
    r")(?:-?(eket|ekkel|ekben|ek|t|rel|re|en|ben|be|nek|hez|ből|ről|től|es|em|ed|ét|e))?(?!\w|/|\.\w)",
    re.IGNORECASE,
)


def hungarian_pronunciation(text):
    def spoken(match):
        return GUITAR_TERMS[match[1].casefold()] + (match[2] or "").lower()

    # Restrict the provisional reading to an explicit Hungarian guitar phrase.
    text = re.sub(r"(?<![\w/])single[ -]coil(?=\s+hangszedő\b|\s+hangszedő\w+)",
                  "szingöl koil", text, flags=re.I)
    return _TERM.sub(spoken, text)
