# SPDX-License-Identifier: GPL-3.0-or-later
import unittest
from source.dub import pool_short_cues, narration_text
from source.translation_review import review


class InterviewTimingTests(unittest.TestCase):
    def test_pool_and_keep_gaps(self):
        items = [(0, 2000, "A"), (2000, 4500, "B"), (4501, 6000, "C")]
        self.assertEqual(pool_short_cues(items), [(0, 4500, "A B"), items[-1]])

    def test_duration_and_turn_boundaries(self):
        items = [(0, 11000, "A"), (11000, 13000, "B"), (13000, 14000, "– C")]
        self.assertEqual(pool_short_cues(items), items)

    def test_repeated_prices_and_phrases_are_advisory(self):
        for text in ("I paid $50, $50 for it", "I was there I was there"):
            flags = review([(0, 5000, text)], [(0, 5000, "Fordítás")])["language_warnings"]
            self.assertIn("possible_source_repetition", flags[0]["flags"])
        self.assertFalse(review([(0, 5000, "50 and 75")], [(0, 5000, "50 és 75")])["language_warnings"])

    def test_contextual_pronunciation(self):
        self.assertEqual(narration_text("Single-coil hangszedőkkel."), "szingöl koil hangszedőkkel.")
        self.assertEqual(narration_text("single coil motor"), "single coil motor")
