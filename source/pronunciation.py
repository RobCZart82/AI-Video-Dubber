# SPDX-License-Identifier: GPL-3.0-or-later
"""Hungarian speech spellings. Never apply these to displayed subtitles."""
import re

GUITAR_TERMS = {
    "stratocaster": "sztratokaszter",
    "humbucker": "hámbákör",
}

# Reviewed speech spellings. Each entry accepts only its own known endings.
_MUSIC = {
    "dire straits": ("Dájör Sztrétsz", ("et", "ben")),
    "les paul": ("Lesz Pól", ("t", "lal", "on")),
    "gibson": ("Gibszon", ("t", "nal", "on", "ok")),
    "sultans of swing": ("Száltönz ov Szving", ("et", "hez", "ben")),
    "romeo and juliet": ("Rómeó end Dzsúliet", ("et", "ben")),
    "true love will never fade": ("Trú Láv Vil Nevör Féjd", ("et", "ben")),
    "jazz": ("dzsessz", ("ben", "t", "hez")),
    "blues": ("blúz", ("ban", "t", "hoz", "zongorista")),
}
_LEFT = r"(?<![\w/@.\\-])"
_RIGHT = r"(?![\w/@\\-]|\.\w)"


# Only known connector types, Hungarian suffixes and hardware compounds.
_USB = re.compile(
    r"(?<![‐‑])" + _LEFT + r"USB(?:[-‐‑]([ABC]))?"
    r"(?:[-‐‑](?:(n|s|t|re|ra|ról|ről|hoz|hez|val|vel|ként|ig|nél|nál)"
    r"|((?:kábel|port|csatlakozó|aljzat|hangkártya|kapcsolat|eszköz|bemenet|kimenet)[a-záéíóöőúüű]*)))?"
    + _RIGHT + r"(?![‐‑])"
)


def _usb_speech(match):
    connector, suffix, compound = match.groups()
    letter = {None: "", "A": " á", "B": " bé", "C": " cé"}[connector]
    return "ú es bé" + letter + (suffix or "") + (" " + compound if compound else "")


def _music_pattern(name, endings):
    words = r"\s+".join(map(re.escape, name.split()))
    return re.compile(_LEFT + words + r"(?:-?(" + "|".join(endings) + r"))?" + _RIGHT, re.I)


_MUSIC_RULES = [
    (_music_pattern(name, endings), spelling)
    for name, (spelling, endings) in _MUSIC.items()
]

# Retain known Hungarian endings, including the doubled r in -rel.
_TERM = re.compile(
    r"(?<![\w/])(" + "|".join(map(re.escape, GUITAR_TERMS)) +
    r")(?:-?(eket|ekkel|ekben|ek|t|rel|re|en|ben|be|nek|hez|ből|ről|től|es|em|ed|ét|e))?(?!\w|/|\.\w)",
    re.IGNORECASE,
)


def hungarian_pronunciation(text):
    def spoken(match):
        return GUITAR_TERMS[match[1].casefold()] + (match[2] or "").lower()

    text = _USB.sub(_usb_speech, text)
    # Restrict the provisional reading to an explicit Hungarian guitar phrase.
    text = re.sub(r"(?<![\w/])single[ -]coil(?=\s+hangszedő\b|\s+hangszedő\w+)",
                  "szingöl koil", text, flags=re.I)
    # Keep unrelated uses such as National Geographic or a slide presentation.
    text = re.sub(_LEFT + r"national(?=\s+(?:acél|rezonátoros )?gitár\w*\b)",
                  "Nesönöl", text, flags=re.I)
    text = re.sub(_LEFT + r"slide(?=[ -]?gitár\w*\b)", "szlájd", text, flags=re.I)
    for pattern, spelling in _MUSIC_RULES:
        text = pattern.sub(lambda m: spelling + (m[1] or "").lower(), text)
    return _TERM.sub(spoken, text)
