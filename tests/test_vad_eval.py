# SPDX-License-Identifier: GPL-3.0-or-later
import unittest

from source.dub import cues
from source.vad_eval import evaluate


class VadEvaluationTests(unittest.TestCase):
    def test_reports_missed_middle_window_as_recall_loss(self):
        reference = cues("""1
00:00:00,000 --> 00:00:00,900
Speech

2
00:00:01,200 --> 00:00:02,100
Speech

3
00:00:02,300 --> 00:00:03,200
Speech
""")
        detected = [reference[0], reference[2]]
        report = evaluate(reference, detected)
        self.assertEqual(report["reference_speech_ms"], 2700)
        self.assertEqual(report["detected_speech_ms"], 1800)
        self.assertEqual(report["matched_speech_ms"], 1800)
        self.assertEqual(report["missed_speech_ms"], 900)
        self.assertEqual(report["recall_percent"], 66.667)
        self.assertEqual(report["precision_percent"], 100.0)
        self.assertEqual(report["missed_intervals_ms"], [[1200, 2100]])

    def test_reports_extra_detected_intervals(self):
        reference = cues("1\n00:00:00,000 --> 00:00:00,900\nSpeech\n")
        detected = cues("""1
00:00:00,000 --> 00:00:00,900
Speech

2
00:00:01,200 --> 00:00:01,300
Speech
""")
        report = evaluate(reference, detected)
        self.assertEqual(report["extra_detected_ms"], 100)
        self.assertEqual(report["precision_percent"], 90.0)
        self.assertEqual(report["extra_intervals_ms"], [[1200, 1300]])

    def test_empty_reference_has_no_recall(self):
        self.assertIsNone(evaluate([], [])["recall_percent"])


if __name__ == "__main__":
    unittest.main()
