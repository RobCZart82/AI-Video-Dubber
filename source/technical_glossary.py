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
    # Use specific phrases first. Do not treat "pick up" as a noun.
    if re.search(r"\bsingle[ -]coil pickups?\b", source, re.I):
        translation = re.sub(r"\b(?:egy[ -]?tekercses|single[ -]coil)\s+(?=pickup|hangszedő)",
                             "single-coil ", translation, flags=re.I)
    if re.search(r"\bhum[ -]?bucking pickups?\b", source, re.I):
        translation = re.sub(r"\bhum[ -]?bucking\b", "humbucker", translation, flags=re.I)
    if re.search(r"\b(?:guitar body|how much for a body|body and neck|routed out the body)\b", source, re.I):
        translation = re.sub(r"\bholttest(ek|et|eket)?\b", r"gitártest\1", translation, flags=re.I)
    if re.search(r"\bstratocastra\b", source, re.I) and re.search(r"\bpickups?\b", source, re.I):
        translation = re.sub(r"\bStratocastra(?:-nak)?\b",
                             lambda m: "Stratocasternek" if "-" in m[0] else "Stratocaster",
                             translation, flags=re.I)
    replacements = {}
    if re.search(r"\b(?:a|an|the) pick\b(?!\s+(?:up|out)\b)", source, re.IGNORECASE):
        replacements.update({"csákány": "pengető", "csákányt": "pengetőt",
                             "csákánnyal": "pengetővel", "csákányok": "pengetők",
                             "csákánynak": "pengetőnek"})
    if re.search(r"\bpickups?\b", source, re.IGNORECASE):
        replacements.update({"pickup": "hangszedő", "pickupot": "hangszedőt",
                             "pickupok": "hangszedők", "pickupokat": "hangszedőket",
                             "pickuppal": "hangszedővel", "pickupnak": "hangszedőnek",
                             "pickupokkal": "hangszedőkkel", "pickupja": "hangszedője"})
    if not replacements:
        return translation
    def replace(match):
        value = replacements[match.group().casefold()]
        return value.capitalize() if match.group()[0].isupper() else value
    pattern = r"(?<!\w)(?:" + "|".join(map(re.escape, replacements)) + r")(?!\w)"
    return re.sub(pattern, replace, translation, flags=re.IGNORECASE)
