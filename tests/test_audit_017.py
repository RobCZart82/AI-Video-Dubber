# SPDX-License-Identifier: GPL-3.0-or-later
import json
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from source.dub import cues, narrate, narration_text
from source.music_phrases import music_phrase
from source.translate import key, load_phrases
from source.translation_review import number_tokens, review
from source.translation_units import translate_window


class AuditTests(unittest.TestCase):
    def test_signed_gain(self):
        self.assertEqual(key("Gain −6 dB"), key("Gain -6 dB"))
        self.assertEqual(len({key(f"Gain {sign}6 dB") for sign in "+- "}), 3)
        self.assertEqual(number_tokens("20-40 Hz"), number_tokens("20–40 Hz"))
        self.assertEqual(number_tokens("−6.5 dB"), {"-6.5": 1})
        result = review([(0, 100, "+6 dB")], [(0, 100, "−6 dB")])
        self.assertEqual(result["numeric_token_warnings"][0]["target_only"], {"-6": 1})
        self.assertEqual(translate_window("+6 dB", str.upper, {key("-6 dB"): "wrong"},
                                          key, lambda a, b: b), "+6 DB")

    def test_collisions(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "phrases.json"
            for other in ("Gain -6", "gain −6."):
                path.write_text('{"Gain -6":"a","' + other + '":"b"}', encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "duplicate"):
                    load_phrases(path)

    def test_comparison(self):
        text = '<font color="red"><b>A < B and C > D</b></font> <custom>'
        self.assertEqual(cues("00:00:00,000 --> 00:00:01,000\n" + text)[0][2],
                         "A < B and C > D <custom>")

    def test_words(self):
        self.assertEqual(narration_text("Ez . . . jó. . ."), "Ez, jó.")
        self.assertEqual(music_phrase("Blues pianist.", True), "Blueszongorista.")
        self.assertEqual(music_phrase("Like a blues pianist.", True), "Mint egy blueszongorista.")

    def test_voice_entry(self):
        command = [sys.executable, "-m", "source.voice_preview"]
        self.assertIn("model", subprocess.check_output(command + ["--help"], text=True))
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "new.wav"
            result = subprocess.run(command + [Path(folder) / "missing.onnx", out],
                                    capture_output=True, check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(out.exists())

    def test_gap_and_fallback(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            text, report, audio = root/"test.srt", root/"report", root/"out.wav"
            text.write_text("00:00:00,000 --> 00:00:01,000\nOne\n\n"
                            "00:00:02,000 --> 00:00:03,000\nTwo\n\n"
                            "00:00:04,000 --> 00:00:05,000\nThree\n")
            samples = [b"\x01\x00" * n for n in (60000, 47000, 65000, 48000)]
            with patch("source.dub.sp.run"), patch("source.dub.sp.check_output", side_effect=samples):
                narrate(text, root/"model", audio, root, fallback_report=report,
                        max_tempo=1.25, protect_gaps=True)
            self.assertEqual(json.loads(report.read_text()), [[2000, 3000]])
            with wave.open(str(audio)) as stream:
                self.assertTrue(any(stream.readframes(48000)))
                self.assertFalse(any(stream.readframes(3 * 48000)))
                self.assertTrue(any(stream.readframes(48000)))
