import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from source.translation_review import review, difference, negation_markers


class TranslationReviewTests(unittest.TestCase):
    def test_grouped_cues_and_gap(self):
        report = review([(0, 100, "a"), (200, 300, "b")], [(0, 300, "c")])
        self.assertEqual(report["coverage_percent"], 100)
        self.assertEqual(report["target_outside_source_intervals_ms"], [(100, 200)])

    def test_missing_and_partial(self):
        report = review([(0, 100, "a"), (200, 300, "b")], [(25, 75, "x")])
        self.assertEqual(report["uncovered_source_ms"], 150)
        self.assertEqual(report["coverage_percent"], 25)
        self.assertEqual(report["uncovered_source_intervals_ms"], [(0, 25), (75, 100), (200, 300)])

    def test_empty_target(self):
        self.assertEqual(review([(0, 100, "a")], [])["coverage_percent"], 0)

    def test_spanning_interval(self):
        self.assertEqual(difference([(0, 10), (20, 30), (40, 50)], [(0, 45)]), [(45, 50)])

    def test_adjacent(self):
        self.assertEqual(difference([(0, 100)], [(0, 50), (50, 100)]), [])

    def test_numeric_grouped_and_repeated(self):
        report = review([(0, 100, "2"), (200, 300, "2 and 50")],
                        [(0, 300, "2 és 50")])
        self.assertEqual(report["numeric_token_warnings"],
                         [{"interval_ms": [0, 300], "source_only": {"2": 1},
                           "target_only": {}}])

    def test_numeric_not_cancelled_across_adjacent_cues(self):
        report = review([(0, 100, "12"), (100, 200, "24")],
                        [(0, 100, "24"), (100, 200, "12")])
        self.assertEqual(len(report["numeric_token_warnings"]), 2)

    def test_numeric_locale_is_advisory(self):
        report = review([(0, 100, "1.5 mm")], [(0, 100, "1,5 mm")])
        self.assertEqual(report["numeric_token_warnings"][0]["source_only"], {"1.5": 1})

    def test_numeric_matching_split(self):
        report = review([(0, 100, "12 and 50")],
                        [(0, 50, "12"), (50, 100, "50")])
        self.assertEqual(report["numeric_token_warnings"], [])

    def test_numeric_missing_target(self):
        self.assertEqual(review([(0, 100, "42")], [])["numeric_token_warnings"][0]["source_only"],
                         {"42": 1})

    def test_negation_warnings_are_advisory_and_local(self):
        cases = (
            ("Don't raise the pickup.", "Emeld meg a hangszedőt.", "possible_missing_negation"),
            ("Raise the pickup.", "Ne emeld meg a hangszedőt.", "possible_added_negation"),
            ("Don’t raise the pickup.", "Ne emeld meg a hangszedőt.", None),
            ("It is never loud.", "Sosem hangos.", None),
            ("Play without a pick.", "Pengető nélkül játssz.", None),
            ("Not only the thumb.", "Nemcsak a hüvelykujj.", None),
            ("No. 3 is here.", "A 3. itt van.", None),
            ("Practice this, right?", "Gyakorold ezt, nem?", None),
        )
        for english, hungarian, flag in cases:
            with self.subTest(english=english):
                result = review([(0, 100, english)], [(0, 100, hungarian)])
                self.assertEqual(result["language_warnings"],
                                 [{"interval_ms": [0, 100], "flags": [flag]}] if flag else [])
                self.assertEqual(result["coverage_percent"], 100)
        self.assertEqual(negation_markers("No doubt, it works.", "Kétségtelenül működik."), (False, False))

    def test_negation_is_checked_per_overlapping_group(self):
        result = review([(0, 100, "Don't play."), (100, 200, "Play now.")],
                        [(0, 100, "Játssz."), (100, 200, "Ne játssz.")])
        self.assertEqual(result["language_warnings"], [
            {"interval_ms": [0, 100], "flags": ["possible_missing_negation"]},
            {"interval_ms": [100, 200], "flags": ["possible_added_negation"]},
        ])

    def test_negation_warning_does_not_fail_or_modify_cli_inputs(self):
        with tempfile.TemporaryDirectory() as folder:
            source, target = Path(folder) / "en.srt", Path(folder) / "hu.srt"
            source.write_text("1\n00:00:00,000 --> 00:00:01,000\nDon't play.\n", encoding="utf-8")
            target.write_text("1\n00:00:00,000 --> 00:00:01,000\nJátssz.\n", encoding="utf-8")
            original = target.read_bytes()
            result = subprocess.run([sys.executable, "-m", "source.translation_review", str(source),
                                     str(target), "--strict-timing"], capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(result.stdout)["language_warnings"][0]["flags"],
                             ["possible_missing_negation"])
            self.assertEqual(target.read_bytes(), original)


class AudioReviewTests(unittest.TestCase):
    def test_literal_audio_terms(self):
        for english, hungarian, flag in (
            ("Turn down the gain.", "Vedd le a nyereményt.", "check_term:audio_gain"),
            ("The amp cleans up.", "Az erősítő feltakarít.", "check_term:clean_tone"),
            ("He cleans up.", "Feltakarít.", None),
            ("Turn the gain up.", "Növeld az erősítést.", None),
        ):
            warnings = review([(0, 100, english)], [(0, 100, hungarian)])["language_warnings"]
            self.assertEqual(warnings, [{"interval_ms": [0, 100], "flags": [flag]}] if flag else [])
