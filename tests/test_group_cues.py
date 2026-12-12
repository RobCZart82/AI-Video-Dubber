# SPDX-License-Identifier: GPL-3.0-or-later
import unittest

from source.translate import group_cues
from source.translation_review import review


class GroupTests(unittest.TestCase):
    def test_fragment_and_demo_gap(self):
        items = [(0, 1000, "The pickup has"), (1000, 3000, "2 coils."),
                 (5000, 6000, "Listen to"), (6000, 7000, "the guitar.")]
        grouped = group_cues(items)
        self.assertEqual(grouped, [(0, 3000, "The pickup has 2 coils."),
                                   (5000, 7000, "Listen to the guitar.")])
        report = review(items, grouped)
        self.assertEqual(report["coverage_percent"], 100)
        self.assertEqual(report["target_outside_source_ms"], 0)
        self.assertEqual(report["numeric_token_warnings"], [])

    def test_even_one_ms_gap_is_preserved(self):
        items = [(0, 1000, "Listen"), (1001, 2000, "now.")]
        self.assertEqual(group_cues(items), items)

    def test_sentence_ends_and_quotes(self):
        for text in ("Done.", "Really?", "Yes!", "Wait…", 'He said "yes."'):
            items = [(0, 1000, text), (1000, 2000, "Next.")]
            self.assertEqual(group_cues(items), items)

    def test_duration_and_character_limits(self):
        for items in ([(0, 6000, "A"), (6000, 12001, "B")],
                      [(0, 1000, "a" * 239), (1000, 2000, "b")]):
            self.assertEqual(group_cues(items), items)

    def test_annotation_and_speaker_boundaries(self):
        for marker in ("[Music]", "(noise)", "♪ melody", "— hello", "- hello"):
            for words in ((marker, "next"), ("unfinished", marker)):
                items = [(0, 1000, words[0]), (1000, 2000, words[1])]
                self.assertEqual(group_cues(items), items)

    def test_empty_and_single(self):
        self.assertEqual(group_cues([]), [])
        self.assertEqual(group_cues([(0, 500, "Hello")]), [(0, 500, "Hello")])
