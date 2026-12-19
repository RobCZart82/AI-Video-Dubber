# SPDX-License-Identifier: GPL-3.0-or-later
from pathlib import Path
import tempfile
import unittest
import wave

from source.silence_audit import adjacent_capacity, assess_fit, score_candidates, silence_windows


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

    def test_fit_prefers_later_end_and_rounds_partial_ms_up(self):
        slots = [(0, 20000), (30000, 31000)]
        room = [{"cue": 1, "before_ms": 0, "after_ms": 5000},
                {"cue": 2, "before_ms": 200, "after_ms": 100}]
        details = [{"start_ms": 0, "end_ms": 20000, "full_frames_48k": 25000 * 48},
                   {"start_ms": 30000, "end_ms": 31000, "full_frames_48k": 1300 * 48 + 1}]
        self.assertEqual(assess_fit(slots, room, details), [
            {"cue": 1, "needed_ms": 5000, "after_ms": 5000, "before_ms": 0, "shortfall_ms": 0},
            {"cue": 2, "needed_ms": 301, "after_ms": 100, "before_ms": 200, "shortfall_ms": 1},
        ])

    def test_fit_rejects_stale_or_unmeasured_cues(self):
        for item in [{"start_ms": 0, "end_ms": 100},
                     {"start_ms": 0, "end_ms": 101, "full_frames_48k": 5000}]:
            with self.assertRaises(ValueError):
                assess_fit([(0, 100)], [], [item])

    def test_noise_screen_is_opt_in_and_respects_protection(self):
        import random
        rng = random.Random(41)
        pcm = b"".join(rng.randint(-30, 30).to_bytes(2, "little", signed=True)
                       for _ in range(4800))
        with wave.open(str(self.path), "wb") as stream:
            stream.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
            stream.writeframes(pcm * 20)
        speech = [(0, 1000)]
        self.assertEqual(adjacent_capacity(self.path, speech, []), [])
        self.assertEqual(adjacent_capacity(self.path, speech, [(1800, 2000)], screen_noise=True),
                         [{"cue": 1, "before_ms": 0, "after_ms": 500}])

    def test_noise_screen_rejects_tone_and_transient_in_one_channel(self):
        import math
        from source.silence_audit import quiet_candidate
        tone = b"".join(b"\x00\x00" + int(20 * math.sin(i * 2 * math.pi * 440 / 48000))
                        .to_bytes(2, "little", signed=True) for i in range(4800))
        self.assertFalse(quiet_candidate(tone, 2, 48000))
        self.assertFalse(quiet_candidate(bytes(19198) + b"\x65\x00", 2, 48000))

    def test_reference_distinguishes_protected_and_unreviewed_extensions(self):
        slots = [(1000, 2000), (3000, 4000)]
        room = [{"cue": 1, "before_ms": 500, "after_ms": 300},
                {"cue": 2, "before_ms": 200, "after_ms": 0}]
        labels = [(0, 800, "safe"), (999, 3000, "protected")]
        self.assertEqual(score_candidates(slots, room, labels, 4000), {
            "safe_ms": 300, "protected_ms": 501, "unreviewed_ms": 199,
            "conflicts": [{"cue": 1, "start_ms": 999, "end_ms": 1000},
                          {"cue": 1, "start_ms": 2000, "end_ms": 2300},
                          {"cue": 2, "start_ms": 2800, "end_ms": 3000}]})

    def test_reference_rejects_ambiguous_labels_even_without_candidates(self):
        for labels in ([], [(0, 100, "unknown")], [(0, 101, "safe")],
                       [(0, 60, "safe"), (59, 100, "protected")]):
            with self.assertRaises(ValueError):
                score_candidates([], [], labels, 100)
