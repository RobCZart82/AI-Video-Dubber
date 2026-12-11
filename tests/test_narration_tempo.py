# SPDX-License-Identifier: GPL-3.0-or-later
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from dub import narrate, narration_text


class TempoTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.srt = self.root / "text.srt"
        self.srt.write_text("1\n00:00:00,000 --> 00:00:01,000\nTest\n")
        self.voice = self.root / "voice.wav"

    def synth(self, samples, fitted=None, cap=1.0):
        with patch("dub.sp.run"), patch("dub.sp.check_output",
                side_effect=[b"\x01\x00" * samples, b"\x01\x00" * (fitted or 0)]) as ff:
            narrate(self.srt, self.root / "model", self.voice, self.root, max_tempo=cap)
            return ff

    def test_strict_default(self):
        with self.assertRaisesRegex(ValueError, "required tempo"):
            self.synth(50000)

    def test_fitting(self):
        ff = self.synth(55000, 47000, 1.25)
        self.assertIn("atempo=", str(ff.call_args.args[0]))
        with wave.open(str(self.voice), "rb") as audio:
            self.assertEqual(audio.getnframes(), 47000)

    def test_excessive_tempo_rejected(self):
        with self.assertRaisesRegex(ValueError, "exceeds"):
            self.synth(65000, 47000, 1.25)

    def test_filter_overrun_rejected(self):
        with self.assertRaisesRegex(ValueError, "Shorten"):
            self.synth(55000, 48001, 1.25)

    def test_no_acceleration_if_fits(self):
        ff = self.synth(47000, cap=1.25)
        self.assertEqual(ff.call_count, 1)

    def test_invalid_cap(self):
        for cap in (0.9, 2.1, float("nan")):
            with self.assertRaisesRegex(ValueError, "Maximum"):
                self.synth(47000, cap=cap)

    def test_ellipsis_normalization(self):
        for mark in ("...", "…", "....", "……"):
            self.assertEqual(narration_text("Várj" + mark), "Várj.")
            self.assertEqual(narration_text("Várj" + mark + " folytasd"), "Várj, folytasd")
        self.assertEqual(narration_text("1.25 dB. A. B."), "1.25 dB. A. B.")
        self.assertEqual(narration_text("pont pont pont"), "pont pont pont")
        with self.assertRaises(ValueError):
            narration_text("...")

    def test_piper_receives_normalized_text(self):
        original = "1\n00:00:00,000 --> 00:00:01,000\nVárj…\n"
        self.srt.write_text(original, encoding="utf-8")
        with patch("dub.sp.run") as piper, patch("dub.sp.check_output",
                return_value=b"\x01\x00" * 1000):
            narrate(self.srt, self.root / "model", self.voice, self.root)
        self.assertEqual(piper.call_args.kwargs["input"], "Várj.\n".encode())
        self.assertEqual(self.srt.read_text(encoding="utf-8"), original)
