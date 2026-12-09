import unittest
from translation_review import review, difference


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
