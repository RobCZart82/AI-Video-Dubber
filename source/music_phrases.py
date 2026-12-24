# SPDX-License-Identifier: GPL-3.0-or-later
"""Reviewed music idioms for local English-to-Hungarian translation."""
import re

from .sentence_context import marked, neighbours

PICKUP_POSITIONS = {"neck": "nyaki", "middle": "középső", "bridge": "hídi"}
_MUSIC = re.compile(
    r"\b(?:guitars?|piano|pianist|chords?|melody|tunes?|bassline|strumming|"
    r"(?:neck|bridge|middle) pickup|fingerpicking|banjo|violin|ukulele|harmonica|keyboards)\b", re.I)
_MARKER = ("-", "–", "—", "[", "(", "♪", "♫")


def music_context(items, index):
    """Use immediate neighbours for meaning only, never merge their audio."""
    text = items[index][2]
    return not marked(text) and any(
        _MUSIC.search(line) for line in (text, *neighbours(items, index).values())
    )


def music_phrase(unit, music):
    if not music or unit.startswith(_MARKER):
        return None
    text = " ".join(unit.lower().replace("’", "'").split()).rstrip(".")
    # Match the entire command so amounts, negation and extra steps survive.
    command = text.removesuffix("!")
    pickup = re.fullmatch(r"(switch to|select|use) the (neck|middle|bridge) pickup", command)
    if pickup:
        position = PICKUP_POSITIONS[pickup[2]]
        if pickup[1] == "switch to":
            return f"Válts a {position} hangszedőre!"
        verb = "Válaszd" if pickup[1] == "select" else "Használd"
        return f"{verb} a {position} hangszedőt!"
    level = re.fullmatch(r"turn (?:(up|down) the (volume|gain)|the (volume|gain) (up|down))", command)
    if level:
        direction = "fel" if (level[1] or level[4]) == "up" else "le"
        control = "a hangerőt" if (level[2] or level[3]) == "volume" else "az erősítést"
        return f"Tekerd {direction} {control}!"
    match = re.fullmatch(
        r"((?:a |like a )?)(?:barrel[ -]?house|blues) (?:piano player|pianist)( or something)?",
        text)
    if match:
        if not match[1] and not match[2]:
            return "Blueszongorista."
        prefix = "Egy" if match[1] == "a " else "Mint egy"
        suffix = " vagy valami hasonló" if match[2] else ""
        return f"{prefix} blueszongorista{suffix}."
    match = re.fullmatch(r"(so )?you(?:'re| are) accompanying yourself", text)
    if match:
        return "Így saját magadat kíséred." if match[1] else "Saját magadat kíséred."
    if re.fullmatch(r"(?:and )?then the idea is that you can go on developing that and "
                    r"then maybe pick out (?:a little bit of )?a tune at the same time", text):
        return "Ezt aztán továbbfejlesztheted, és közben akár egy kis dallamot is játszhatsz."
    if re.fullmatch(r"(?:and )?so pretty soon you're starting to get quite rhythmic "
                    r"and get so that you're playing a little bit more like that", text):
        return "Hamar ráérzel a ritmusra, és egyre inkább így játszol."
    if re.fullmatch(r"(?:and )?it's almost like", text):
        return "Szinte olyan,"
    if re.fullmatch(r"a piano with (?:a |the )?left hand and (?:the )?right hand going "
                    r"all at once and it's getting some rhythm to it", text):
        return "mintha két kézzel zongoráznál, és ettől az egésznek lesz egy kis lüktetése."
    return None


def clarify_music_terms(unit):
    """Disambiguate idioms inside longer sentences before OPUS tokenization."""
    return re.sub(r"\bbarrel[ -]?house(?= (?:piano(?: players?)?|pianists?)\b)",
                  "blues", unit, flags=re.I)
