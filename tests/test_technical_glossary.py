# SPDX-License-Identifier: GPL-3.0-or-later
import unittest
from source.technical_glossary import guitar_context, apply_technical_glossary as apply


class GlossaryTests(unittest.TestCase):
    def test_lesson_terms(self):
        for en, hu, expected in (
                ("Your pick gets stuck.", "A választásod elakad.", "A pengetőd elakad."),
                ("Relax my pick.", "Ellazítom a választásom.", "Lazítok a pengető fogásán."),
                ("Put your pick on the low E string.", "Tedd a csipeszt az alacsony E húrra.",
                 "Tedd a pengetőt a mély E-húrra."),
                ("The open strings.", "A nyitott húrok.", "Az üres húrok."),
                ("My whammy bar.", "A whammy báromat.", "A tremolókaromat."),
                ("Two whammy bars.", "Whammy bárok.", "Tremolókarok."),
                ("Flip the face on the neck pickup.", "Megfordítja a fázist a nyak pickup.",
                 "Megfordítja a nyaki hangszedő fázisát."),
                ("Flip the face on the neck pickup.", "Megfordítja a fázist a nyak hangszedő.",
                 "Megfordítja a nyaki hangszedő fázisát."),
                ("Hold your pick lightly.", "Fogd a csákányt.", "Fogd a pengetőt."),
                ("A metal plectrum.", "Fém csákány.", "Fém pengető."),
                ("My pick gets stuck.", "A csákányom elakad.", "A pengetőm elakad."),
                ("Mute the open string.", "Némítsd a nyitott karakterláncot.", "Némítsd az üres húrt."),
                ("The fourth string.", "A negyedik karakterlánc.", "A negyedik húr."),
                ("Bend the strings.", "Nyújtsd a karakterláncokat.", "Nyújtsd a húrokat.")):
            with self.subTest(en=en):
                self.assertEqual(apply(en, hu, True), expected)
                self.assertEqual(apply(en, hu, False), hu)
                self.assertEqual(apply(en, expected, True), expected)

    def test_nonmusical_uses_inside_lesson(self):
        for en, hu in (
                ("My pick for the winner.", "A csákányom."),
                ("Your pick for the winner.", "A választásod."),
                ("Hold your pick while mining.", "Fogd a csákányt."),
                ("Pick up the strings.", "Csákány és karakterláncok."),
                ("Print the fourth string in Python.", "A negyedik karakterlánc."),
                ("The plectrum was my choice.", "A pengető a választásom volt."),
                ("Hold your pick. Your choice.", "Fogd a pengetőt. A te választásod."),
                ("Open string settings.", "Nyitott karakterlánc."),
                ("A string of pearls.", "Karakterlánc.")):
            with self.subTest(en=en):
                self.assertEqual(apply(en, hu, True), hu)

    def test_pickup_phase_recognition(self):
        from source.technical_glossary import clarify_guitar_terms as clarify
        self.assertEqual(clarify("Flip the face on the bridge pickup."),
                         "Flip the phase on the bridge pickup.")
        self.assertEqual(clarify("Switches for flipping the face for each pickup."),
                         "Switches for flipping the phase for each pickup.")
        for text in ("Flip the face of the watch.", "Face the pickup.",
                     "Flip the face on the pickup truck.", "Flip the phase on the neck pickup."):
            self.assertEqual(clarify(text), text)

    def test_speaker_cabinet_in_signal_path(self):
        for en, hu, expected in (
                ("Guitar cab with reverb", "Taxi zengetéssel", "Hangláda zengetéssel"),
                ("An amp and a cab", "Egy erősítő és egy taxi", "Egy erősítő és egy hangláda"),
                ("A cab by Marshall", "A Marshall taxija", "A Marshall hangládája"),
                ("Route the amp into that cap", "Az erősítőt abba a sapkába", "Az erősítőt abba a hangládába"),
                ("Same cap for both amps", "Ugyanahhoz a sapkához", "Ugyanahhoz a hangládához"),
                ("Amp has no cap", "Nincs sapkaja", "Nincs hangládája"),
                ("Two amps, two gaps", "Két erősítőnk, két résünk", "Két erősítőnk, két hangládánk")):
            with self.subTest(en=en):
                self.assertEqual(apply(en, hu, True), expected)
                self.assertEqual(apply(en, hu, False), hu)
                self.assertEqual(apply(en, expected, True), expected)

    def test_cabinet_false_friends(self):
        for en, hu in (
                ("A cab", "Egy taxi"), ("Take a cab with the amp", "Taxi"),
                ("Marshall called a cab", "Taxi"), ("Wear a cap by the amp", "Sapka"),
                ("Replace the filter cap in an amp", "Sapka"),
                ("The two gaps between amps", "Két rés"),
                ("A cab and a cap", "Taxi és sapka"),
                ("Amp and cab", "Taxióra és sapka")):
            with self.subTest(en=en):
                self.assertEqual(apply(en, hu, True), hu)

    def test_context(self):
        self.assertTrue(guitar_context([(0, 1000, "Two guitars")]))
        self.assertTrue(guitar_context([(0, 1000, "A chord"), (2000, 3000, "Down strokes")]))
        self.assertFalse(guitar_context([(0, 1000, "A mining tool")]))

    def test_no_domain_or_verb(self):
        self.assertEqual(apply("A pick", "Egy csákány.", False), "Egy csákány.")
        self.assertEqual(apply("Pick up a note", "Egy csákány.", True), "Egy csákány.")

    def test_guitar_terms(self):
        self.assertEqual(apply("It's all down strokes.", "Ez mind leütés.", True), "Csak lefelé pengetek.")
        self.assertEqual(apply("And you could do it much better with a pick.", "Egy választással.", True),
                         "És pengetővel ezt sokkal jobban meg lehet csinálni.")
        self.assertEqual(apply("With a pick", "Csákánnyal", True), "Pengetővel")
        self.assertEqual(apply("2 pickups", "2 pickupok", True), "2 hangszedők")
        self.assertEqual(apply("A pick up truck", "Csákány", True), "Csákány")

    def test_other_terms_unchanged(self):
        self.assertEqual(apply("It costs 20 dollars", "Nem 20 dollár.", True), "Nem 20 dollár.")

    def test_playing_techniques_and_keys(self):
        self.assertTrue(guitar_context([(0, 1000, "Use a hammer-on.")]))
        self.assertTrue(guitar_context([(0, 1000, "On the seventh fret.")]))
        self.assertEqual(apply("And then a hammer on.", "Aztán egy kalapácsot.", True),
                         "Aztán egy hammer-ont.")
        self.assertEqual(apply("Double stops are easy.", "A dupla megállások könnyűek.", True),
                         "A kettősfogások könnyűek.")
        self.assertEqual(apply("Double stops on the seventh fret.", "Dupla megállás a Hetedik Freten.", True),
                         "A kettősfogás a Hetedik bundon.")
        self.assertEqual(apply("Let's get to the shuffle.", "Térjünk a csoszogásra.", True),
                         "Térjünk a shuffle ritmusra.")
        self.assertEqual(apply("Let's do a scale, A minor scale.", "Játsszunk egy kis skálát.", True),
                         "Játsszunk A-moll skálát.")
        self.assertEqual(apply("A minor scale uses these notes.", "Egy kis skála ezekből áll.", True),
                         "Egy moll skála ezekből áll.")

    def test_technique_corrections_require_source_and_guitar_context(self):
        self.assertEqual(apply("Hammer on the door.", "Kalapáccsal az ajtón.", True),
                         "Kalapáccsal az ajtón.")
        self.assertEqual(apply("A hammer-on.", "Egy kalapács.", False), "Egy kalapács.")
        self.assertEqual(apply("The dance shuffle.", "A csoszogás.", False), "A csoszogás.")
        self.assertEqual(apply("A short scale.", "Egy kis skála.", True), "Egy kis skála.")

    def test_fender_brand_is_preserved_in_guitar_context(self):
        self.assertEqual(apply("Fender's pickups", "A lökhárító hangszedői.", True),
                         "A Fender hangszedői.")
        self.assertEqual(apply("Compare a Fender", "Hasonlítsd a lökhárítóval.", True),
                         "Hasonlítsd a Fenderrel.")
        self.assertEqual(apply("A fender on a car", "Egy lökhárító az autón.", True),
                         "Egy lökhárító az autón.")
        self.assertEqual(apply("Fender", "A lökhárító.", False), "A lökhárító.")
        self.assertEqual(apply("A guitar pickup", "A lökhárító.", True), "A lökhárító.")

    def test_squier_brand_and_asr_spelling_in_guitar_context(self):
        cases = (
            ("The factory built the first Mexican Squires.", "Az első mexikói vadászgépeket.",
             "Az első mexikói Squier gitárokat."),
            ("The factory built squires and Fender Stratocasters.", "Az első vadászokat.",
             "Az első Squier gitárokat."),
            ("A Squire Sonic Stratocaster.", "Egy Sonic Stratocaster úr.",
             "Egy Squier Sonic Stratocaster."),
            ("The squire and the Fender differ.", "A földesúr és a Fender eltér.",
             "A Squier és a Fender eltér."),
            ("Compare Squier guitars.", "Hasonlítsd össze a Squire-t.",
             "Hasonlítsd össze a Squier-t."),
        )
        for source, target, expected in cases:
            with self.subTest(source=source):
                self.assertEqual(apply(source, target, True), expected)

    def test_squire_is_left_alone_without_local_brand_evidence(self):
        for source in ("The squire served the knight.", "Victor Carroll Squire founded a guitar company.",
                       "Victor Squire repaired a Fender guitar.",
                       "Mr Squire repaired a Fender guitar."):
            with self.subTest(source=source):
                self.assertEqual(apply(source, "A földesúr.", True), "A földesúr.")
        self.assertEqual(apply("Squire Sonic guitar", "A Sonic úr.", False), "A Sonic úr.")
        self.assertEqual(apply("The Squier guitar attracted hunters.",
                               "A Squier gitár vadászokat vonzott.", True),
                         "A Squier gitár vadászokat vonzott.")
        self.assertEqual(apply("The Squier Sonic guitar.", "A Squier Sonic úr.", True),
                         "A Squier Sonic úr.")

    def test_title_repair_needs_both_local_and_domain_evidence(self):
        source = "A lesson on the right-hand technique in Money for Nothing."
        literal = "A pénz jobb oldali technikájáról a semmiért."
        fixed = "A Money for Nothing című dal jobbkéz-technikájáról."
        self.assertEqual(apply(source, literal, True), fixed)
        self.assertEqual(apply(source, fixed, True), fixed)
        self.assertEqual(apply(source, literal, False), literal)
        self.assertEqual(apply("They got money for nothing.", literal, True), literal)
        self.assertEqual(apply("Right hand technique of another song.", literal, True), literal)

    def test_title_repair_preserves_surrounding_negation_and_numbers(self):
        source = "I did not make 2 videos about the right hand technique of money for nothing."
        target = "Nem készítettem 2 videót a pénz jobb oldali technikájáról a semmiért."
        self.assertEqual(apply(source, target, True),
                         "Nem készítettem 2 videót a Money for Nothing című dal jobbkéz-technikájáról.")

    def test_guitar_parts_and_sustain(self):
        for source, target, fixed in (
            ("Check both volume pots.", "Nézd meg az edényeket.", "Nézd meg a potmétereket."),
            ("Pots and switches.", "Az edények és kapcsolók.", "A potméterek és kapcsolók."),
            ("No extra sustain.", "Nincs több létfenntartás.", "Nincs több hangkitartás."),
            ("Compare the sustain.", "Hasonlítsd össze a létfenntartást.",
             "Hasonlítsd össze a hangkitartást."),
            ("The string tree.", "A húrfa.", "A húrleszorító."),
            ("A three-string tree.", "Egy három húrfa.", "Egy háromhúros húrleszorító."),
            ("Snack pickup.", "Snack hangszedő.", "Nyaki hangszedő."),
            ("Staggered height tuners.", "Stagnált magasság hangolókulcsok.",
             "Lépcsőzetes magasságú hangolókulcsok."),
        ):
            with self.subTest(source=source):
                self.assertEqual(apply(source, target, True), fixed)
                self.assertEqual(apply(source, fixed, True), fixed)
                self.assertEqual(apply(source, target, False), target)

    def test_no_guitar_terms_for_unrelated_objects(self):
        for source, target in (
            ("Kitchen pots and pans.", "Az edények és serpenyők."),
            ("Sustain life.", "Létfenntartás."),
            ("Snack pickup at noon.", "A rágcsálnivalók átvétele délben."),
            ("A tree in the yard.", "Egy húrfa."),
            ("Pot metal saddles.", "Az edények."),
        ):
            self.assertEqual(apply(source, target, True), target)

    def test_components_preserve_context_and_grammar(self):
        for source, target, fixed in (
            ("Volume pots and switches.", "Az edényeknek.", "A potmétereknek."),
            ("The tone pot.", "Ez az edény.", "Ez a potméter."),
            ("Not 2 tone pots.", "Nem 2 edény.", "Nem 2 potméter."),
            ("The string tree.", "A húrfához.", "A húrleszorítóhoz."),
            ("Overall sustain.", "Az általános tartást.", "Az általános hangkitartást."),
            ("Change the tone and sustain.", "A hangnemet.", "A hangszínt."),
            ("The truss rod insert.", "A trúzsrudas betét.", "A nyakpálca körüli betét."),
            ("Change the tone or increase the sustain?", "Növeli-e a tartást?",
             "Növeli-e a hangkitartást?"),
            ("Fender Player Series.", "A játékosok sorozatában.", "A Player sorozatban."),
            ("Player Series Strat.", "A játékos sorozathoz.", "A Player sorozathoz."),
            ("Player Series tournament.", "A játékos sorozat.", "A játékos sorozat."),
        ):
            with self.subTest(source=source):
                self.assertEqual(apply(source, target, True), fixed)
                self.assertEqual(apply(source, target, False), target)

    def test_pickup_recognition_needs_local_evidence_before_translation(self):
        from source.technical_glossary import clarify_guitar_terms
        self.assertEqual(clarify_guitar_terms("Single-coil: snack pickup."),
                         "Single-coil: neck pickup.")
        self.assertEqual(clarify_guitar_terms("Snack pickup after class."),
                         "Snack pickup after class.")
