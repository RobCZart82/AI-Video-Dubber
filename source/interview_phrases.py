# SPDX-License-Identifier: GPL-3.0-or-later
"""Full-sentence English interview expressions with Hungarian equivalents."""
import re


def interview_phrase(unit, audience=False):
    text = " ".join(unit.lower().replace("’", "'").split())
    if text == ("it was at his 5150 studio, and he was rolling out a new guitar "
                "for his evh line with fender."):
        return ("Az 5150 stúdiójában voltunk, ahol a Fenderrel közösen "
                "mutatta be az EVH sorozat új gitárját.")
    if re.fullmatch(r"what makes (him|her) tick\?", text):
        return "Mi hajtja?"
    if re.fullmatch(r"(?:and )?(?:i have to say that )?you guys are (?:really )?in for a treat tonight[.!]?", text):
        intro = "Meg kell mondanom, " if "i have to say" in text else ""
        line = intro + "ma este nagy élmény vár rátok"
        return line.capitalize() + ("!" if text.endswith("!") else ".")
    if not audience:
        return None
    if text in ("have a seat.", "please have a seat."):
        return "Foglaljatok helyet!"
    if text == "and at the end of the night.":
        return "És az est végén."
    if re.fullmatch(
        r"you(?:'re| are) going to get a chance to hear (?:(his)|her) story and "
        r"(?:also )?find out (?:a little bit of )?what makes (?(1)him|her) tick\.?", text
    ):
        if "a little bit of" in text:
            return ("Meghallgathatjátok a történetét, és egy kicsit azt is "
                    "megérthetitek, hogy mi hajtja.")
        return "Meghallgathatjátok a történetét, és azt is megtudjátok, mi hajtja."
    if re.fullmatch(
        r"i(?:'m| am) sure you(?:'re| are) going to want (him|her) to be your best friend\.?", text
    ):
        return "Biztos vagyok benne, hogy őt szeretnétek a legjobb barátotoknak."
    return None
