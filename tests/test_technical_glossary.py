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
