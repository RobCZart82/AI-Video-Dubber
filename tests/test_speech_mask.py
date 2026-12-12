import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from source.speech_mask import detect, parse_segments
from source.dub import cues


class SpeechMaskTests(unittest.TestCase):
    def test_units_and_clamp(self):
        self.assertEqual(parse_segments("Detected 2 speech segments:\nSpeech segment 0: start = 830.00, end = 1496.00\nSpeech segment 1: start = 3570.00, end = 4502.00\n", 45000), [(8300, 14960), (35700, 45000)])

    def test_empty(self):
        self.assertEqual(parse_segments("Detected 0 speech segments:\n", 1000), [])

    def test_bad_output(self):
        for text in ["", "Detected 1 speech segments:", "Detected 1 speech segments:\nSpeech segment 0: start = 40, end = 20", "Detected 1 speech segments:\nSpeech segment 7: start = 1, end = 2"]:
            with self.assertRaises(ValueError):
                parse_segments(text, 1000)

    def test_detect(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            wav, model, out = [root / n for n in ("in.wav", "model.bin", "mask.srt")]
            model.touch()
            with wave.open(str(wav), "wb") as w:
                w.setparams((1, 2, 16000, 0, "NONE", ""))
                w.writeframes(bytes(32000))
            with patch("source.speech_mask.sp.check_output", return_value="Detected 1 speech segments:\nSpeech segment 0: start = 10.00, end = 90.00\n"):
                detect(wav, model, out)
            self.assertEqual(cues(out.read_text()), [(100, 900, "Speech (review)")])
