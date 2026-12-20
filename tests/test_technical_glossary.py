# SPDX-License-Identifier: GPL-3.0-or-later
import unittest
from source.technical_glossary import guitar_context, apply_technical_glossary as apply


class GlossaryTests(unittest.TestCase):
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
