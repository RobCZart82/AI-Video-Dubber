# SPDX-License-Identifier: GPL-3.0-or-later
import unittest

from source.translation_units import translation_units, translate_window
from source.translation_review import review
from source.technical_glossary import apply_technical_glossary as fix
from source.translate import key


class InterviewTests(unittest.TestCase):
    def test_long_unpunctuated(self):
        text = "first, " + "word " * 300 + "last"
        parts = list(translation_units(text))
        self.assertEqual(" ".join(parts), text)
        self.assertTrue(all(0 < len(s) <= 200 for s in parts))

    def test_names_and_numbers(self):
        self.assertEqual(list(translation_units('Dr. A. Smith paid 1.25 dollars. "Really?" Yes.')),
                         ['Dr. A. Smith paid 1.25 dollars.', '"Really?"', 'Yes.'])

    def test_manual_priority(self):
        self.assertEqual(translate_window("One. Two.", self.fail, {"one two": "Kész."},
                                         key, self.fail), "Kész.")

    def test_empty_middle_fails(self):
        with self.assertRaises(ValueError):
            translate_window("One. Two. Three.", lambda t: "" if t == "Two." else t,
                             {}, key, lambda a, b: b)

    def test_all_sentences(self):
        self.assertEqual(translate_window("One. Two.", str.upper, {"one": "Egy."},
                                         key, lambda a, b: b), "Egy. TWO.")

    def test_preserved_terms(self):
        self.assertEqual(fix("single coil pickups", "egytekercses pickupokkal", True),
                         "single-coil hangszedőkkel")
        self.assertEqual(fix("hum-bucking pickups", "hum-bucking pickupok", True),
                         "humbucker hangszedők")
        self.assertEqual(fix("How much for a body?", "Egy holttestet?", True), "Egy gitártestet?")
        self.assertEqual(fix("A body", "Egy holttest", False), "Egy holttest")
        self.assertEqual(fix("pick up the guitar", "Vedd fel a gitárt", True), "Vedd fel a gitárt")

    def test_omission_despite_timing(self):
        report = review([(0, 100, "word " * 30)], [(0, 100, "Rövid.")])
        self.assertEqual(report["coverage_percent"], 100)
        self.assertIn("possible_omission", report["language_warnings"][0]["flags"])

    def test_terms_and_adjacent_windows(self):
        report = review([(0, 10, "guitar single coil"), (10, 20, "Stratocaster")],
                        [(0, 10, "single-coil hangszedő"), (10, 20, "gitár")])
        self.assertEqual([w["flags"] for w in report["language_warnings"]],
                         [["review_pronunciation:single-coil"], ["check_term:stratocaster"]])
