# SPDX-License-Identifier: GPL-3.0-or-later
import unittest

from source.translation_review import review


def scan(en, hu):
    return review(en, hu)["pronunciation_candidates"]


class TermCandidates(unittest.TestCase):
    def test_inflected_and_ranked(self):
        en = [(0, 100, "Vital release release"), (100, 200, "release")]
        hu = [(0, 100, "Vitalban release-t release"), (100, 200, "release")]
        self.assertEqual(scan(en, hu), [
            {"term": "release", "example": "release-t", "interval_ms": [0, 100], "windows": 2},
            {"term": "Vital", "example": "Vitalban", "interval_ms": [0, 100], "windows": 1},
        ])

    def test_no_match_across_adjacent_windows(self):
        self.assertEqual(scan([(0, 50, "Fender")], [(50, 100, "Fender")]), [])

    def test_merged_and_model_number(self):
        result = scan([(0, 50, "Use"), (50, 100, "DX9")], [(0, 100, "DX9-et")])
        self.assertEqual(result[0]["interval_ms"], [0, 100])
        self.assertEqual(result[0]["term"], "DX9")

    def test_known_synth_readings_are_not_candidates(self):
        self.assertEqual(scan([(0, 100, "DX7 Volca FM2")],
                              [(0, 100, "DX7-et Volca FM2-re")]), [])

    def test_ignore_known_readings_and_noise(self):
        text = "Les Paul Gibson Stratocaster 5150 BPM Van single-coil"
        self.assertEqual(scan([(0, 100, text)], [(0, 100, text + " hangszedő")]), [])

    def test_no_guessing_from_partial_words(self):
        self.assertEqual(scan([(0, 100, "Pad kick")], [(0, 100, "Padló kick")]), [])

    def test_known_phrase_and_unknown_artist(self):
        text = "Sultans of Swing, Mark Knopfler, Knopfler, Hendrix"
        result = scan([(0, 100, text)], [(0, 100, text)])
        self.assertEqual([x["term"] for x in result], ["Hendrix"])
