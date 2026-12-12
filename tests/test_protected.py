import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from source.dub import narrate, validate_protected


class ProtectedTests(unittest.TestCase):
    def test_touching_boundaries(self):
        validate_protected([(0, 100, "a"), (200, 300, "b")], [(100, 200, "demo")])

    def test_overlap(self):
        for cue in [(0, 101, "a"), (150, 180, "a"), (199, 300, "a"), (0, 300, "a")]:
            with self.subTest(cue=cue), self.assertRaisesRegex(ValueError, "cue 1"):
                validate_protected([cue], [(100, 200, "demo")])

    def test_multiple_intervals(self):
        with self.assertRaisesRegex(ValueError, "cue 2"):
            validate_protected([(200, 300, "a"), (400, 500, "b")],
                               [(0, 100, "demo"), (450, 600, "demo")])

    def test_validation_precedes_synthesis(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            srt, demo, out = (root / n for n in ("hu.srt", "demo.srt", "out.wav"))
            srt.write_text("1\n00:00:00,000 --> 00:00:02,000\nHello")
            demo.write_text("1\n00:00:01,000 --> 00:00:03,000\nDemo")
            with patch("source.dub.sp.run") as run:
                with self.assertRaisesRegex(ValueError, "protected demonstration"):
                    narrate(srt, root / "model", out, root, protected_srt=demo)
                run.assert_not_called()
            self.assertFalse(out.exists())

    def test_empty_protection(self):
        validate_protected([(0, 100, "a")], [])

    def test_export_protection(self):
        import wave
        from source.dub import validate_export_protection
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            mask, voice = root / "mask.srt", root / "voice.wav"
            protected = [(100, 200, "demo")]
            mask.write_text("1\n00:00:00,000 --> 00:00:00,100\nSpeech")
            def write_voice(samples):
                with wave.open(str(voice), "wb") as out:
                    out.setparams((1, 2, 1000, 0, "NONE", ""))
                    out.writeframes(samples)
            write_voice(b"\x01\x00" * 100 + bytes(200))
            validate_export_protection(mask, voice, protected)
            write_voice(bytes(200) + b"\x01\x00" + bytes(198))
            with self.assertRaisesRegex(ValueError, "not silent"):
                validate_export_protection(mask, voice, protected)
            mask.write_text("1\n00:00:00,000 --> 00:00:00,101\nSpeech")
            with self.assertRaisesRegex(ValueError, "overlaps protected"):
                validate_export_protection(mask, voice, protected)
