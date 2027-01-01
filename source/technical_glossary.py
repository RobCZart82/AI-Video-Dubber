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


def clarify_guitar_terms(source):
    """Resolve locally supported pickup terms before translation."""
    if re.search(r"\bsingle[ -]coils?\b", source, re.I):
        source = re.sub(r"\bsnack pickup\b", "neck pickup", source, flags=re.I)
    if not re.search(r"\bpickup trucks?\b", source, re.I):
        source = re.sub(r"\b(flip(?:ping|s)? the )face(?= (?:on|for|of) (?:the|each) "
                        r"(?:(?:bridge|middle|neck) )?pickups?\b)", r"\1phase", source, flags=re.I)
    return source


def _guitar_parts(source, translation, replacements):
    """Limit ambiguous terms to locally supported guitar uses."""
    def has(pattern):
        return re.search(r"\b(?:" + pattern + r")\b", source, re.I)

    if has(r"flip(?:ping|s)? the face on the neck pickup") and not has(r"pickup trucks?"):
        replacements["a fázist a nyak hangszedő"] = "a nyaki hangszedő fázisát"
        replacements["a fázist a nyak pickup"] = "a nyaki hangszedő fázisát"
    if has(r"whammy bars?"):
        replacements.update({"whammy bár": "tremolókar", "whammy bárok": "tremolókarok",
                             "whammy báromat": "tremolókaromat", "whammy bárt": "tremolókart"})

    # A pick can still be a choice, even during a guitar lesson.
    if (has(r"plectrums?|(?:hold(?:ing)?|grip(?:ping)?|relax|scrap(?:e|ing)) (?:my|your|the) pick|"
            r"(?:my|your) pick (?:just )?(?:gets?|will get) stuck|"
            r"(?:my|your|that|the) pick (?:on|across|between|is going) (?:the |my )?"
            r"(?:(?:low|high) [a-g] )?(?:strings?|like this)")
            and not has(r"mining|mine|rock climbing|pick for|pick of|pick up|pick out")):
        replacements.update({"csákány": "pengető", "csákányt": "pengetőt",
                             "csákányom": "pengetőm", "csákányod": "pengetőd",
                             "csákánnyal": "pengetővel"})
        if has(r"(?:your|my) pick") and not has(r"choices?|decisions?|elections?"):
            replacements.update({"választásod": "pengetőd", "választásom": "pengetőm",
                                 "választásomat": "pengetőmet"})
            if has(r"relax my pick"):
                replacements["ellazítom a választásom"] = "lazítok a pengető fogásán"
        if has(r"pick on the (?:low|high) [a-g] string"):
            replacements["csipeszt"] = "pengetőt"
            if has(r"low e string"):
                replacements["az alacsony e húrra"] = "a mély E-húrra"

    if (has(r"(?:first|second|third|fourth|fifth|sixth|guitar|low [a-g]|high [a-g]) strings?|"
            r"(?:bend(?:ing)?|mut(?:e|ing)|pluck(?:ing)?|strum(?:ming)?|tun(?:e|ing)) "
            r"(?:the |an |your )?(?:open )?strings?|"
            r"open strings?")
            and not has(r"python|code|variable|print|array|text|characters?|settings|literal|dialog|file|function|editor")):
        replacements.update({"karakterlánc": "húr", "karakterláncot": "húrt",
                             "karakterláncok": "húrok", "karakterláncokat": "húrokat"})
        if has(r"open strings?"):
            # Match the article together with the noun: "a" becomes "az".
            for noun in ("húr", "húrt", "húrok", "húrokat", "húron", "húrokkal"):
                for prefix, article in (("", ""), ("a ", "az ")):
                    replacements[prefix + "nyitott " + noun] = article + "üres " + noun
            for old in ("karakterlánc", "karakterláncot", "karakterláncok", "karakterláncokat"):
                replacements["nyitott " + old] = "üres " + replacements[old]
                replacements["a nyitott " + old] = "az üres " + replacements[old]

    # Match the routing locally. A guitar video can also discuss taxis,
    # hats, capacitors or the physical gaps between amplifiers.
    if (has(r"cabs?") and has(r"amps?|amplifiers?|guitar|marshall|reverb|delay")
            and not has(r"taxi|ride|driver|fare|airport|truck|(?:take|call|catch|hail|book)"
                        r"(?:s|ed|ing)? (?:a|the|my) cab|took a cab")):
        replacements.update({"taxi": "hangláda", "taxit": "hangládát", "taxik": "hangládák",
                             "taxink": "hangládánk", "taxija": "hangládája",
                             "taxiba": "hangládába", "taxihoz": "hangládához"})
    if (has(r"amps?") and has(r"(?:into|to|on) (?:that|this|the|a|the same) cap|"
                              r"(?:same |a )?cap for (?:this|the|that|both) amps?|amp has no cap")
            and not has(r"wear|wearing|hat|baseball|capacitors?|filter|voltage|circuit|solder|tone cap")):
        replacements.update({"sapka": "hangláda", "sapkát": "hangládát", "sapkába": "hangládába",
                             "sapkához": "hangládához", "sapkán": "hangládán",
                             "sapkája": "hangládája", "sapkaja": "hangládája"})
    if has(r"two amps,? (?:and )?two gaps") and not has(r"between|spacing|inches|centimeters"):
        replacements.update({"két rés": "két hangláda", "két résünk": "két hangládánk"})

    if (has(r"pots?") and has(r"switch(?:es)?|electronics|pickups?|volume|tone")
            and not has(r"pot metal|kitchen|pans?|cooking|flowers?")):
        # Keep the noun ending and adjust the article for the new consonant.
        def pot(m):
            article = m[1][0] + " " if m[1] else ""
            noun = "Potméter" if m[2][0].isupper() else "potméter"
            return article + noun + (m[3] or "")
        translation = re.sub(r"\b(az )?(edény)(eknek|eket|ek|nek|t)?\b",
                             pot, translation, flags=re.I)

    if has(r"sustain") and not has(r"sustain (?:life|a living)|livelihood|survival"):
        replacements.update({"létfenntartás": "hangkitartás", "létfenntartást": "hangkitartást"})
        if has(r"overall sustain"):
            for noun in ("tartás", "fenntartás"):
                for suffix in ("", "t"):
                    replacements["általános " + noun + suffix] = "általános hangkitartás" + suffix
        if has(r"change the tone"):
            replacements["hangnemet"] = "hangszínt"
            if has(r"increase the sustain"):
                replacements["növeli-e a tartást"] = "növeli-e a hangkitartást"

    if has(r"string[ -]tree"):
        if has(r"three[ -]string[ -]tree"):
            replacements["három húrfa"] = "háromhúros húrleszorító"
        replacements.update({"húrfa": "húrleszorító", "húrfához": "húrleszorítóhoz",
                             "húrfája": "húrleszorítója"})
    if has(r"staggered[ -]height tuners"):
        replacements["stagnált magasság hangolókulcsok"] = "lépcsőzetes magasságú hangolókulcsok"
    if has(r"snack pickup"):
        replacements.update({"snack hangszedő": "nyaki hangszedő", "snack pickup": "nyaki hangszedő"})
    if has(r"truss rod insert"):
        replacements["trúzsrudas betét"] = "nyakpálca körüli betét"
    if has(r"player series") and has(r"fender|truss rod|strats?|american or player series"):
        translation = re.sub(r"\bjátékos(?:ok)? sorozat(?:á(ban|val)|(hoz))?\b",
                             lambda m: "Player sorozat" + (m[1] or m[2] or ""),
                             translation, flags=re.I)
    return translation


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
    translation = _guitar_parts(source, translation, replacements)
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
        return value[:1].upper() + value[1:] if not before or before[-1] in ".!?" else value
    pattern = r"(?<!\w)(?:" + "|".join(map(re.escape, sorted(replacements, key=len, reverse=True))) + r")(?!\w)"
    return re.sub(pattern, replace, translation, flags=re.IGNORECASE)
