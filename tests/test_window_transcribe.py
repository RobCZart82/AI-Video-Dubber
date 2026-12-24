# SPDX-License-Identifier: GPL-3.0-or-later
import json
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
            # Default windows must differ when mocking distinct recognition outputs.
            w.writeframes(b"".join(i.to_bytes(2, "little") * 1600 for i in range(40)))

    def invoke(self, windows, texts, report=None):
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
                               self.out, self.root, audit_report=report)
        return lengths

    def test_cache_evicts_least_recently_used_window(self):
        samples = list(range(32)) + [0, 32, 0, 1]
        with wave.open(str(self.wav), "wb") as w:
            w.setparams((1, 2, 16000, 0, "NONE", ""))
            w.writeframes(b"".join(i.to_bytes(2, "little") * 1600 for i in samples))
        windows = [(i * 100, i * 100 + 100) for i in range(len(samples))]
        self.assertEqual(len(self.invoke(windows, ["Word"] * 34)), 34)

    def test_exact_repeat_reuses_text_but_not_timestamps(self):
        report = self.root / "audit.json"
        with wave.open(str(self.wav), "wb") as w:
            w.setparams((1, 2, 16000, 0, "NONE", ""))
            clip = bytes([1, 0]) * 16000
            w.writeframes(clip + clip[:-2] + bytes(2) + clip)
        windows = [(0, 1000), (1000, 2000), (2000, 3000)]
        self.assertEqual(self.invoke(windows, ["First", "Different"], report), [16000, 16000])
        self.assertEqual(cues(self.out.read_text()), [(0, 1000, "First"),
                         (1000, 2000, "Different"), (2000, 3000, "First")])
        data = json.loads(report.read_text())
        self.assertEqual(data["recognized_duration_ms"], 3000)
        self.assertEqual(data["windows"][2]["attempts"], 0)
        self.assertTrue(data["windows"][2]["reused"])
        self.assertEqual(self.invoke([(0, 1000)], ["New job"]), [16000])

    def test_repeated_music_and_retries_are_not_cached(self):
        with wave.open(str(self.wav), "wb") as w:
            w.setparams((1, 2, 16000, 0, "NONE", ""))
            w.writeframes(bytes(96000))
        windows = [(0, 1000), (1000, 2000), (2000, 3000)]
        calls = self.invoke(windows, ["[Music]", "[Music]", "", "Recovered", "Again"])
        self.assertEqual(calls, [16000] * 5)
        self.assertEqual(cues(self.out.read_text()), [(1000, 2000, "Recovered"),
                                                      (2000, 3000, "Again")])

    def test_retry_cannot_reuse_previous_window_text(self):
        with wave.open(str(self.wav), "wb") as w:
            w.setparams((1, 2, 16000, 0, "NONE", ""))
            w.writeframes(bytes(16000 * 2 * 15))
        replies = iter(["First.", "", None])

        def recognize(args, **kwargs):
            reply = next(replies)
            if reply is not None:
                suffix = ".srt" if "-osrt" in args else ".txt"
                Path(args[args.index("-of") + 1] + suffix).write_text(reply)

        with patch("source.window_transcribe.detect", return_value=[(0, 1000), (1500, 14500)]), \
                patch("source.window_transcribe.subprocess.run", side_effect=recognize), \
                self.assertRaisesRegex(ValueError, "Whisper.*window 2"):
            transcribe_windows(self.wav, "model", "vad", self.out, self.root)
        self.assertFalse(self.out.exists())

    def test_truncated_window_stops_before_recognition(self):
        self.wav.write_bytes(self.wav.read_bytes()[:-2])
        with self.assertRaisesRegex(ValueError, "Truncated PCM"):
            self.invoke([(3000, 4000)], ["unexpected"])
        self.assertFalse(self.out.exists())

    def test_windows_preserve_gaps(self):
        lengths = self.invoke([(100, 500), (1200, 1600), (2000, 2500)],
                              ["first", "[Music]", "[Music]", "last"])
        self.assertEqual(lengths, [6400, 6400, 6400, 8000])
        self.assertEqual(cues(self.out.read_text()), [(100, 500, "first"),
                                                   (2000, 2500, "last")])

    def test_mixed_speech_not_omitted(self):
        self.invoke([(100, 500)], ["[Music] Hello"])
        self.assertEqual(cues(self.out.read_text()), [(100, 500, "[Music] Hello")])

    def test_no_words_fails(self):
        for windows, texts in [([], []), ([(100, 500)], ["(music)", "(music)"])]:
            with self.assertRaises(ValueError):
                self.invoke(windows, texts)
            self.assertFalse(self.out.exists())

    def test_partial_window_keeps_exact_missing_spans_on_resume(self):
        from source.window_transcribe import missed_messages
        with wave.open(str(self.wav), "wb") as w:
            w.setparams((1, 2, 16000, 0, "NONE", ""))
            w.writeframes(bytes(16000 * 2 * 15))
        report = self.root / "audit.json"
        with patch("builtins.print") as output:
            self.invoke([(0, 15000)], [
                "1\n00:00:00,000 --> 00:00:03,000\nHello\n\n"
                "2\n00:00:03,000 --> 00:00:15,000\n[inaudible]"], report)
        data = json.loads(report.read_text())
        self.assertEqual(data["recognized_duration_ms"], 3000)
        row = data["windows"][0]
        self.assertEqual(row["status"], "partial")
        messages = list(missed_messages(row))
        self.assertEqual(messages, ["AVD_MISSED uncertain 00:00:03,000 - 00:00:15,000 (window 1, 1 attempt)"])
        output.assert_any_call(messages[0], flush=True)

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

    def test_empty_recognition_retries_and_writes_coverage_report(self):
        report = self.root / "audit.json"
        self.invoke([(100, 1000), (1200, 2100), (2300, 3200)],
                    ["first", "", "recovered middle", "second"], report)
        self.assertEqual(cues(self.out.read_text()), [
            (100, 1000, "first"), (1200, 2100, "recovered middle"),
            (2300, 3200, "second")])
        data = json.loads(report.read_text())
        self.assertEqual(data["detected_duration_ms"], 2700)
        self.assertEqual(data["recognized_duration_ms"], 2700)
        self.assertEqual([row["status"] for row in data["windows"]],
                         ["recognized", "recognized", "recognized"])

    def test_music_and_uncertain_windows_are_reported_separately(self):
        report = self.root / "audit.json"
        self.invoke([(100, 1000), (1200, 2100), (2300, 3200)],
                    ["first", "[Music]", "[Music]", "(unclear)", "(unclear)"], report)
        data = json.loads(report.read_text())
        self.assertEqual([row["status"] for row in data["windows"]],
                         ["recognized", "music", "uncertain"])

    def test_persists_three_window_coverage_when_retry_stays_empty(self):
        report = self.root / "audit.json"
        self.invoke([(100, 1000), (1200, 2100), (2300, 3200)],
                    ["first", "", "", "last"], report)
        data = json.loads(report.read_text())
        self.assertEqual(data["detected_duration_ms"], 2700)
        self.assertEqual(data["recognized_duration_ms"], 1800)
        self.assertEqual(data["windows"][1]["status"], "uncertain")

    def test_all_unrecognized_windows_still_write_zero_coverage_report(self):
        report = self.root / "audit.json"
        with self.assertRaises(ValueError):
            self.invoke([(100, 1000)], ["", ""], report)
        data = json.loads(report.read_text())
        self.assertEqual(data["detected_duration_ms"], 900)
        self.assertEqual(data["recognized_duration_ms"], 0)
        self.assertFalse(self.out.exists())
