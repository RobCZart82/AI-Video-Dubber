# SPDX-License-Identifier: GPL-3.0-or-later
import random
import tempfile
import unittest
from pathlib import Path

from source.pipeline import fallback_mask
from source.speech_mask import stamp


class MaskTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.target = Path(folder.name) / "target.srt"
        self.mask = Path(folder.name) / "mask.srt"
        self.items = [(i, i + 80, f"Őrzött {i}") for i in range(0, 10000, 100)]
        self.target.write_text(self.render(self.items), encoding="utf-8-sig")

    @staticmethod
    def render(items):
        return "\n".join(f"{i}\n{stamp(a)} --> {stamp(b)}\n{text}\n"
                         for i, (a, b, text) in enumerate(items, 1))

    def test_equivalent_to_full_search(self):
        rng = random.Random(221)
        cases = [[], [[0, 10000]], [[0, 280], [280, 400], [480, 520]]]
        for _ in range(40):
            points = sorted(rng.sample(range(10001), 40))
            cases.append(list(zip(points[::2], points[1::2])))
        for missed in cases:
            expected = [item for item in self.items
                        if not any(a <= item[0] and item[1] <= b for a, b in missed)]
            events = []
            fallback_mask(self.target, missed, self.mask, events.append)
            self.assertEqual(self.mask.read_text(encoding="utf-8"), self.render(expected))
            self.assertEqual(events, [f"AVD_ORIGINAL {stamp(a)} - {stamp(b)}" for a, b in missed])

    def test_invalid_order_stops_before_writing(self):
        for missed in ([[100, 200], [0, 80]], [[0, 150], [100, 200]], [[50, 50]], [[-1, 80]]):
            with self.assertRaises(ValueError):
                fallback_mask(self.target, missed, self.mask, self.fail)
            self.assertFalse(self.mask.exists())
