# SPDX-License-Identifier: GPL-3.0-or-later
from array import array
from pathlib import Path
import random
import shutil
import sys
import tempfile
import unittest
import wave

from source.gap_quality import evaluate_media, evaluate_pcm, gap_windows, select_audio


def write_wav(path, samples, rate=1000, channels=2):
    data = array("h", samples)
    if sys.byteorder != "little":
        data.byteswap()
    with wave.open(str(path), "wb") as stream:
        stream.setparams((channels, 2, rate, 0, "NONE", "not compressed"))
        stream.writeframes(data.tobytes())


class GapQualityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.a, self.b = self.root / "a.wav", self.root / "b.wav"
        rng = random.Random(12)
        self.samples = [rng.randrange(-12000, 12000) for _ in range(20000)]
        write_wav(self.a, self.samples)

    def test_windows_exclude_speech_and_edges_and_are_bounded(self):
        self.assertEqual(gap_windows([(2000, 4000), (6000, 8000)], 10000, 1000),
                         [(250, 1750), (4250, 5750), (8250, 9750)])
        windows = gap_windows([], 12000, 1000)
        self.assertEqual(windows[0][0], 250)
        self.assertEqual(windows[-1][1], 11750)
        self.assertTrue(all(b - a <= 5000 for a, b in windows))
        with self.assertRaises(ValueError):
            gap_windows([(2000, 4000), (3000, 5000)], 10000, 1000)
        with self.assertRaises(ValueError):
            gap_windows([(9000, 11000)], 10000, 1000)
        with self.assertRaises(ValueError):
            gap_windows([], 10000, 1000, guard_ms=800)

    def test_gain_correlation_and_channels(self):
        write_wav(self.b, [x // 2 for x in self.samples])
        report = evaluate_pcm(self.a, self.b, [(2000, 4000), (6000, 8000)])
        self.assertEqual(len(report["windows"]), 3)
        self.assertAlmostEqual(report["summary"]["normalized_correlation"], 1.0, places=6)
        self.assertAlmostEqual(report["summary"]["level_change_db"], -6.0206, places=3)
        self.assertEqual(len(report["per_channel"]), 2)
        self.assertEqual(report["summary"]["dub_full_scale_samples"], 0)

    def test_silence_clipping_and_format_errors(self):
        write_wav(self.b, [0] * len(self.samples))
        report = evaluate_pcm(self.a, self.b, [])
        self.assertIsNone(report["summary"]["normalized_correlation"])
        self.assertIsNone(report["summary"]["level_change_db"])
        write_wav(self.b, [32767] * len(self.samples))
        self.assertGreater(evaluate_pcm(self.a, self.b, [])["summary"]["dub_full_scale_samples"], 0)
        write_wav(self.b, self.samples, rate=2000)
        with self.assertRaisesRegex(ValueError, "formats"):
            evaluate_pcm(self.a, self.b, [])
        write_wav(self.b, self.samples[:1000])
        with self.assertRaisesRegex(ValueError, "durations"):
            evaluate_pcm(self.a, self.b, [])

    def test_stream_selection_is_explicit_when_ambiguous(self):
        tracks = [
            {"index": 1, "codec_type": "audio", "channels": 2, "sample_rate": "44100"},
            {"index": 2, "codec_type": "audio", "channels": 2, "sample_rate": "48000",
             "tags": {"language": "hun"}},
        ]
        self.assertEqual(select_audio(tracks, None)["index"], 1)
        self.assertEqual(select_audio(tracks, None, "hun")["index"], 2)
        with self.assertRaisesRegex(ValueError, "unambiguous"):
            select_audio(tracks, None, "eng")
        with self.assertRaisesRegex(ValueError, "start at zero"):
            select_audio([dict(tracks[0], start_time="0.5")], 1)

    def test_no_eligible_gaps_is_reported(self):
        write_wav(self.b, self.samples)
        report = evaluate_pcm(self.a, self.b, [(0, 10000)])
        self.assertEqual(report["status"], "no_eligible_gaps")
        self.assertIsNone(report["summary"]["normalized_correlation"])

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg tools required")
    def test_media_decode_and_explicit_streams(self):
        write_wav(self.b, [x // 2 for x in self.samples])
        mask = self.root / "mask.srt"
        mask.write_text("1\n00:00:02,000 --> 00:00:04,000\nspeech\n", encoding="utf-8")
        report = evaluate_media(self.a, self.b, mask, source_stream=0, dub_stream=0)
        self.assertEqual(report["status"], "measured")
        self.assertEqual(report["source_stream"], 0)
        self.assertEqual(report["dub_stream"], 0)
        self.assertAlmostEqual(report["summary"]["level_change_db"], -6.0206, places=3)
