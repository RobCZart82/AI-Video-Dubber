# SPDX-License-Identifier: GPL-3.0-or-later
"""Narrow, source-aware English-to-Hungarian guitar terminology corrections."""
import re


def guitar_context(items):
    text = " ".join(words for _, _, words in items)
    return bool(re.search(r"\b(?:guitars?|guitarists?|fretboards?|humbuckers?|humbucking|stratocaster)\b",
                          text, re.IGNORECASE) or
                re.search(r"\b(?:frets?|fret(?:ting|ted)|hammer-on|pull-off|double[ -]stops?)\b",
                          text, re.IGNORECASE) or
                (re.search(r"\bchords?\b", text, re.IGNORECASE) and
                 re.search(r"\bdown strokes\b", text, re.IGNORECASE)))


def fender_brand(source):
    """Identify Fender in a guitar cue without an explicit automotive context."""
    return bool(re.search(r"\bfender\b", source, re.I)
                and not re.search(r"\b(?:cars?|trucks?|vehicles?|bumpers?|automotive)\b", source, re.I))


def squier_brand(source):
    """Recognize the ASR spelling 'Squire' only with local guitar evidence."""
    if not re.search(r"\bsqui(?:er|re)s?\b", source, re.I):
        return False
    # A surname can occur in a guitar history. Leave explicitly named people alone.
    if (re.search(r"\b(?:mr\.?|mrs\.?|ms\.?|dr\.?)\s+squi(?:er|re)\b", source, re.I)
            or re.search(r"\b[A-Z][a-z]+\s+[A-Z][a-z]+\s+Squi(?:er|re)\b", source)
            or re.search(r"\b(?!(?:The|A|An|And|Fender)\b)[A-Z][a-z]+\s+Squire\s+"
                         r"(?:founded|built|made|repaired|said|was)\b", source)):
        return False
    return bool(re.search(r"\b(?:fender|stratocasters?|strats?|guitars?|pickups?|frets?|"
                          r"fretboards?|sonic|affinity|bullet|necks?|japanese|mexican)\b",
                          source, re.I))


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
    # Require local evidence of a song title as well as guitar context.
    if re.search(r"\bright[ -]hand technique (?:of|in|for) money for nothing\b", source, re.I):
        translation = re.sub(
            r"\b([Aa]) pénz jobb oldali technikájáról a semmiért\b",
            r"\1 Money for Nothing című dal jobbkéz-technikájáról", translation, count=1)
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
    if re.search(r"\b(?:hammer-on|(?:a|the|one) hammer on(?!\s+(?:the|a|an)\b))\b", source, re.I):
        replacements.update({"kalapács": "hammer-on", "kalapácsot": "hammer-ont",
                             "kalapáccsal": "hammer-onnal"})
    if re.search(r"\bdouble[ -]stops?\b", source, re.I):
        replacements.update({"dupla megállás": "kettősfogás", "dupla megállást": "kettősfogást",
                             "dupla megállások": "kettősfogások"})
    if re.search(r"\bfrets?\b", source, re.I):
        replacements.update({"fret": "bund", "freten": "bundon", "fretet": "bundot",
                             "fretek": "bundok", "fretnek": "bundnak"})
    # A guitar brand can be translated literally as a vehicle's bumper.
    # Keep the automotive meaning when the same cue discusses a vehicle.
    if fender_brand(source):
        replacements.update({
            "lökhárító": "Fender", "lökhárítót": "Fendert", "lökhárítónak": "Fendernek",
            "lökhárítóval": "Fenderrel", "lökhárítón": "Fenderen", "lökhárítóra": "Fenderre",
            "lökhárítóról": "Fenderről", "lökhárítótól": "Fendertől",
            "lökhárítók": "Fenderek", "lökhárítókat": "Fendereket",
        })
    if squier_brand(source):
        replacements["squire"] = "Squier"
        # A hunter or landowner may be a real person in the same sentence.
        # Do not replace those words when the brand is already present.
        if not re.search(r"\bsquier\b", translation, re.I):
            replacements.update({
                "vadászokat": "Squier gitárokat", "vadászgépeket": "Squier gitárokat",
                "harcosokra": "Squier gitárokra", "mestervadász": "Squier gitár",
                "földesúr": "Squier", "földesurat": "Squier-t",
            })
        # A model name followed by 'úr' is a common literal rendering of Squire.
        for model in ("Sonic Stratocaster", "Sonic", "Affinity", "Bullet"):
            if re.search(r"\bsqui(?:er|re)\s+" + re.escape(model) + r"\b", source, re.I):
                translation = re.sub(r"(?<!Squier )\b" + re.escape(model) + r"\s+úr\b",
                                     "Squier " + model, translation, flags=re.I)
    if re.search(r"\bshuffle\b", source, re.I):
        replacements.update({"csoszogás": "shuffle ritmus", "csoszogást": "shuffle ritmust",
                             "csoszogásra": "shuffle ritmusra", "csoszogással": "shuffle ritmussal"})
    if re.search(r"\bminor scale\b", source, re.I):
        # A sentence-initial 'A minor scale' can also mean any minor scale.
        note = re.search(r"(?:,\s*|\bin\s+)([A-G])\s+minor\s+scale\b", source)
        prefix = ("H" if note[1] == "B" else note[1]) + "-moll" if note else "moll"
        if note:
            replacements.update({"egy kis skála": prefix + " skála",
                                 "egy kis skálát": prefix + " skálát"})
        replacements.update({"kis skála": prefix + " skála", "kis skálát": prefix + " skálát"})
    if not replacements:
        return translation
    def replace(match):
        value = replacements[match.group().casefold()]
        before = translation[:match.start()].rstrip()
        if not before and match.group().casefold().startswith("dupla megállás"):
            return "A " + value
        return value.capitalize() if not before or before[-1] in ".!?" else value
    pattern = r"(?<!\w)(?:" + "|".join(map(re.escape, sorted(replacements, key=len, reverse=True))) + r")(?!\w)"
    return re.sub(pattern, replace, translation, flags=re.IGNORECASE)
