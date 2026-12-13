# SPDX-License-Identifier: GPL-3.0-or-later
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from source.dub import cues
from source.window_transcribe import transcribe_windows


class WindowTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.wav = self.root / "input.wav"
        self.out = self.root / "out.srt"
        with wave.open(str(self.wav), "wb") as w:
            w.setparams((1, 2, 16000, 0, "NONE", ""))
            w.writeframes(b"\x01\x00" * 48000)

    def invoke(self, windows, texts):
        lengths = []
        answers = iter(texts)
        def recognize(args, **kwargs):
            clip = Path(args[args.index("-f") + 1])
            with wave.open(str(clip)) as w:
                lengths.append(w.getnframes())
            Path(args[args.index("-of") + 1] + (".srt" if "-osrt" in args else ".txt")).write_text(next(answers))
        with patch("source.window_transcribe.detect", return_value=windows), \
             patch("source.window_transcribe.subprocess.run", side_effect=recognize):
            transcribe_windows(self.wav, self.root / "model", self.root / "vad",
                               self.out, self.root)
        return lengths

    def test_windows_preserve_gaps(self):
        lengths = self.invoke([(100, 500), (1200, 1600), (2000, 2500)],
                              ["first", "[Music]", "last"])
        self.assertEqual(lengths, [6400, 6400, 8000])
        self.assertEqual(cues(self.out.read_text()), [(100, 500, "first"),
                                                   (2000, 2500, "last")])

    def test_mixed_speech_not_omitted(self):
        self.invoke([(100, 500)], ["[Music] Hello"])
        self.assertEqual(cues(self.out.read_text()), [(100, 500, "[Music] Hello")])

    def test_no_words_fails(self):
        for windows, texts in [([], []), ([(100, 500)], ["(music)"])]:
            with self.assertRaises(ValueError):
                self.invoke(windows, texts)
            self.assertFalse(self.out.exists())

    def test_long_window_offsets_gaps_and_rounding(self):
        with wave.open(str(self.wav), "wb") as w:
            w.setparams((1, 2, 16000, 0, "NONE", ""))
            w.writeframes(bytes(16000 * 2 * 15))
        self.invoke([(1000, 14001)], [
            "1\n00:00:00,000 --> 00:00:04,000\nFirst\n\n"
            "2\n00:00:04,000 --> 00:00:07,000\n[Music]\n\n"
            "3\n00:00:07,000 --> 00:00:13,010\nLast\n"])
        self.assertEqual(cues(self.out.read_text()), [(1000, 5000, "First"),
                                                      (8000, 14001, "Last")])

    def test_zero_duration_retry_stays_within_window(self):
        with wave.open(str(self.wav), "wb") as w:
            w.setparams((1, 2, 16000, 0, "NONE", ""))
            w.writeframes(bytes(16000 * 2 * 15))
        self.invoke([(1000, 14000)], [
            "1\n00:00:12,000 --> 00:00:12,000\nInvalid", "Recovered words"])
        self.assertEqual(cues(self.out.read_text()), [(1000, 14000, "Recovered words")])
