# SPDX-License-Identifier: GPL-3.0-or-later
"""Narrow, source-aware English-to-Hungarian guitar terminology corrections."""
import re


def guitar_context(items):
    text = " ".join(words for _, _, words in items)
    return bool(re.search(r"\b(?:guitars?|guitarists?|fretboards?|humbuckers?|humbucking|stratocaster)\b",
                          text, re.IGNORECASE) or
                (re.search(r"\bchords?\b", text, re.IGNORECASE) and
                 re.search(r"\bdown strokes\b", text, re.IGNORECASE)))


def apply_technical_glossary(source, translation, guitar):
    if not guitar:
        return translation
    key = " ".join(re.findall(r"\w+", source.casefold()))
    if key == "it s all down strokes":
        return "Csak lefelé pengetek."
    if key == "a pick is actually the biggest amplifier that there is":
        return "A pengető valójában a legnagyobb erősítő."
    if key == "and you just got to do that an awful lot a pick is actually the biggest amplifier that there is":
        return "És ezt nagyon sokat kell gyakorolni. A pengető valójában a legnagyobb erősítő."
    if key == "and you could do it much better with a pick":
        return "És pengetővel ezt sokkal jobban meg lehet csinálni."
    replacements = {}
    if re.search(r"\b(?:a|an|the) pick\b(?!\s+(?:up|out)\b)", source, re.IGNORECASE):
        replacements.update({"csákány": "pengető", "csákányt": "pengetőt",
                             "csákánnyal": "pengetővel", "csákányok": "pengetők",
                             "csákánynak": "pengetőnek"})
    if re.search(r"\bpickups?\b", source, re.IGNORECASE):
        replacements.update({"pickup": "hangszedő", "pickupot": "hangszedőt",
                             "pickupok": "hangszedők", "pickupokat": "hangszedőket",
                             "pickuppal": "hangszedővel", "pickupnak": "hangszedőnek"})
    if not replacements:
        return translation
    def replace(match):
        value = replacements[match.group().casefold()]
        return value.capitalize() if match.group()[0].isupper() else value
    pattern = r"(?<!\w)(?:" + "|".join(map(re.escape, replacements)) + r")(?!\w)"
    return re.sub(pattern, replace, translation, flags=re.IGNORECASE)
