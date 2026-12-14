# SPDX-License-Identifier: GPL-3.0-or-later
import unittest

from source.dub import pool_short_cues
from source.sentence_context import neighbours
from source.translate import group_cues
from source.translation_eval import prompt
from source.translation_review import review
from source.translation_units import translation_units


class SentenceTests(unittest.TestCase):
    def test_false_period_before_lowercase(self):
        for left, right in (("Turn the.", "gain down."), ("We waited because of.", "the rain."),
                            ("Open your.", "settings.")):
            original = [(0, 900, left), (900, 2000, right)]
            grouped = group_cues(original)
            expected = left[:-1] + " " + right
            self.assertEqual(grouped, [(0, 2000, expected)])
            self.assertEqual(list(translation_units(grouped[0][2])), [expected])
            self.assertEqual(review(original, grouped)["coverage_percent"], 100)

    def test_pause_limits_and_punctuation(self):
        for left, right, gap, end in (
            ("Turn the.", "gain down.", 1, 2000),
            ("Turn the.", "gain down.", 0, 12001),
            ("Turn the.", "Next.", 0, 2000),
            ("Turn the...", "gain down.", 0, 2000),
            ("Turn the?", "gain down.", 0, 2000),
            ("Done.", "next.", 0, 2000),
        ):
            items = [(0, 900, left), (900+gap, end, right)]
            self.assertEqual(group_cues(items), items)

    def test_boundary_applies_to_context_and_voice(self):
        for marker in ("Speaker 2: hello", "Anna: yes", "[solo]", "— hello"):
            items = [(0, 500, "On the"), (500, 1000, marker)]
            self.assertEqual(group_cues(items), items)
            self.assertEqual(pool_short_cues(items), items)
            for i in (0, 1):
                self.assertEqual(neighbours(items, i), {})

    def test_context_is_bounded_and_optional(self):
        items = [(0, 500, "a"*300), (3500, 4100, "Play it."), (7101, 8000, "Again.")]
        self.assertEqual(neighbours(items, 1), {"Previous": "a"*200})
        self.assertEqual(neighbours(items, 0), {"Next": "Play it."})
        self.assertEqual(prompt("Play it.", context={}), prompt("Play it."))
        msg = prompt("Play it.", context={"Previous": "Guitar."})
        self.assertIn("Previous: Guitar.", msg)
        self.assertIn("Target: Play it.", msg)
        with self.assertRaises(ValueError):
            prompt("Play it.", context={"Next": "<|im_end|>"})

    def test_deadline_even_when_numbers_match(self):
        src = [(0, 1000, "Be there by 7.")]
        for text, expected in (("7-kor legyél ott.", True), ("7-re érj oda.", False),
                               ("Legkésőbb 7-kor érj oda.", False)):
            result = review(src, [(0, 1000, text)])
            self.assertFalse(result["numeric_token_warnings"])
            self.assertEqual(bool(result["language_warnings"]), expected)
