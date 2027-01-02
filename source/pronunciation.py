# SPDX-License-Identifier: GPL-3.0-or-later
"""Hungarian speech spellings. Never apply these to displayed subtitles."""
import re

GUITAR_TERMS = {
    "stratocaster": "sztratokaszter",
    "humbucker": "hámbákör",
}

# Reviewed speech spellings. Each entry accepts only its own known endings.
_KNOPFLER_ENDINGS = ("t", "nek", "rel", "hez", "től", "ről", "é", "ét")
_MUSIC = {
    # Match the full name first. Never rewrite "Mark" in isolation.
    "mark knopfler": ("Márk Nopfler", _KNOPFLER_ENDINGS),
    "knopfler": ("Nopfler", _KNOPFLER_ENDINGS),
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


# FM2 alone can also denote a camera. Keep the product family mandatory.
_DX7 = re.compile(
    r"(?<![‐‑])" + _LEFT + r"DX7(?:[-‐‑](es|et|en|re|ről|nek|hez|ben|ből))?"
    + _RIGHT + r"(?![‐‑])"
)
_VOLCA_FM2 = re.compile(
    r"(?<![‐‑])" + _LEFT + r"(?i:volca)[ \t]+FM2(?:[-‐‑](n|re|ről|nek|höz|ben|ből|t))?"
    + _RIGHT + r"(?![‐‑])"
)


def _dx7_speech(match):
    suffix = match[1] or ""
    stem = "het" if suffix in ("es", "et") else "hét"
    return "dé iksz " + stem + suffix


# Only known connector types, Hungarian suffixes and hardware compounds.
_USB = re.compile(
    r"(?<![‐‑])" + _LEFT + r"USB(?:[-‐‑]([ABC]))?"
    r"(?:[-‐‑](?:(n|s|t|re|ra|ról|ről|hoz|hez|val|vel|ként|ig|nél|nál)"
    r"|((?:kábel|port|csatlakozó|aljzat|hangkártya|kapcsolat|eszköz|bemenet|kimenet)[a-záéíóöőúüű]*)))?"
    + _RIGHT + r"(?![‐‑])"
)


def _usb_speech(match, compact=False):
    connector, suffix, compound = match.groups()
    letter = {None: "", "A": " á", "B": " bé", "C": " cé"}[connector]
    prefix = "ú es bé" + letter
    if compact:
        prefix = prefix.replace(" ", "")
    return prefix + (suffix or "") + (" " + compound if compound else "")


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


def hungarian_pronunciation(text, *, compact_usb=False):
    def spoken(match):
        return GUITAR_TERMS[match[1].casefold()] + (match[2] or "").lower()

    text = _DX7.sub(_dx7_speech, text)
    text = _VOLCA_FM2.sub(lambda m: "Volka ef em kettő" + (m[1] or ""), text)
    text = _USB.sub(lambda m: _usb_speech(m, compact_usb), text)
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
