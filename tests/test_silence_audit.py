# SPDX-License-Identifier: GPL-3.0-or-later
from pathlib import Path
import tempfile
import unittest
import wave

from source.silence_audit import adjacent_capacity, silence_windows


class SilenceAuditTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "original.wav"

    def write(self, data):
        with wave.open(str(self.path), "wb") as stream:
            stream.setparams((2, 2, 1000, 0, "NONE", "not compressed"))
            stream.writeframes(data)

    def test_overlapping_masks_and_partial_blocks(self):
        self.write(bytes(4000 * 4))
        self.assertEqual(silence_windows(self.path, [(1510, 2550), (1201, 1900)]),
                         [(300, 900), (2900, 3700)])

    def test_one_quiet_sample_in_right_channel_breaks_silence(self):
        data = bytearray(3000 * 4)
        data[1500 * 4 + 2] = 1
        self.write(data)
        self.assertEqual(silence_windows(self.path, []), [(300, 1200), (1900, 2700)])

    def test_short_gap_and_out_of_range_mask(self):
        self.write(bytes(2000 * 4))
        self.assertEqual(silence_windows(self.path, [(600, 2000)]), [])
        with self.assertRaises(ValueError):
            silence_windows(self.path, [(500, 2001)])

    def test_truncated_audio_fails(self):
        self.write(bytes(2000 * 4))
        self.path.write_bytes(self.path.read_bytes()[:-4])
        with self.assertRaises(ValueError):
            silence_windows(self.path, [])

    def test_adjacent_capacity_reserves_shared_gap_once(self):
        self.write(bytes(30000 * 4))
        self.assertEqual(adjacent_capacity(self.path, [(0, 20000), (26000, 30000)], []), [
            {"cue": 1, "before_ms": 0, "after_ms": 5000},
            {"cue": 2, "before_ms": 700, "after_ms": 0},
        ])

    def test_adjacent_capacity_stops_at_protected_or_audible_content(self):
        data = bytearray(10000 * 4)
        data[5300 * 4 + 2] = 1
        self.write(data)
        speech = [(3000, 4000)]
        self.assertEqual(adjacent_capacity(self.path, speech, [(0, 2000)]),
                         [{"cue": 1, "before_ms": 700, "after_ms": 1000}])
        self.assertEqual(adjacent_capacity(self.path, speech, [(3900, 5000)]), [])

    def test_adjacent_capacity_cannot_skip_a_sound_to_reach_silence(self):
        data = bytearray(5000 * 4)
        data[1000 * 4] = 1
        self.write(data)
        self.assertEqual(adjacent_capacity(self.path, [(0, 1000)], []), [])
