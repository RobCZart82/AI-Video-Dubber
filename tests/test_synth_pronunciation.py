# SPDX-License-Identifier: GPL-3.0-or-later
import unittest

from source.dub import cues, narration_text
from source.pronunciation import hungarian_pronunciation


class SynthPronunciationTests(unittest.TestCase):
    def test_only_narration_changes(self):
        line = "A DX7-es hangját a Volca FM2-re másolom."
        item = cues("1\n00:00:00,000 --> 00:00:05,000\n" + line)[0]
        self.assertEqual(narration_text(item[2]),
                         "A dé iksz hetes hangját a Volka ef em kettőre másolom.")
        self.assertEqual(item[2], line)

    def test_model_endings(self):
        for written, spoken in [
            ("DX7.", "dé iksz hét."), ("DX7‑et", "dé iksz hetet"),
            ("DX7-en", "dé iksz héten"), ("DX7-re", "dé iksz hétre"),
            ("volca FM2", "Volka ef em kettő"), ("Volca FM2-n", "Volka ef em kettőn"),
        ]:
            with self.subTest(written=written):
                self.assertEqual(hungarian_pronunciation(written), spoken)
                self.assertEqual(hungarian_pronunciation(spoken), spoken)

    def test_ambiguous_names_and_identifiers(self):
        line = (r"FM2 Nikon FM2 DX7II DX7-X DX7‑pro DX7.syx /DX7 C:\DX7\bin "
                r"X_DX7 DX7@example.org Volca FM2.wav Volca FM2-X")
        self.assertEqual(hungarian_pronunciation(line), line)
