# SPDX-License-Identifier: GPL-3.0-or-later
import unittest

from source.interview_phrases import interview_phrase
from source.narration_compact import compact_hungarian
from source.translate import key
from source.translation_units import translate_window


class InterviewPhrases(unittest.TestCase):
    def test_tick(self):
        self.assertEqual(interview_phrase("What makes her tick?"), "Mi hajtja?")
        for line in ("What makes the clock tick?", "What makes him tick faster?",
                     "I don't know what makes him tick."):
            self.assertIsNone(interview_phrase(line, True))

    def test_story(self):
        line = "You’re going to get a chance to hear her story and find out what makes her tick."
        self.assertIsNone(interview_phrase(line))
        self.assertIn("mi hajtja", interview_phrase(line, True))
        self.assertIsNone(interview_phrase(line.replace("her story", "his story"), True))

    def test_shortening(self):
        line = "I'm sure you're going to want him to be your best friend."
        self.assertIsNone(interview_phrase(line))
        self.assertIsNone(interview_phrase(line.replace("sure", "not sure"), True))
        full = interview_phrase(line, True)
        self.assertEqual(compact_hungarian(full), "Biztos őt szeretnétek legjobb barátnak.")
        quoted = f"„{full}”"
        self.assertEqual(compact_hungarian(quoted), quoted)

    def test_launch(self):
        line = ("It was at his 5150 studio, and he was rolling out a new guitar "
                "for his EVH line with Fender.")
        self.assertIn("mutatta be", interview_phrase(line))
        self.assertIsNone(interview_phrase(line.replace("5150", "5151")))

    def test_manual_priority(self):
        line = "What makes him tick?"
        self.assertEqual(translate_window(line, interview_phrase, {key(line): "Mi motiválja?"},
                                          key, lambda _, hu: hu), "Mi motiválja?")
