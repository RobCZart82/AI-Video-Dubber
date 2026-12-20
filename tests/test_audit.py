# SPDX-License-Identifier: GPL-3.0-or-later
import contextlib
import io
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from source.audio_preserve import build_background
from source.dub import cues
from source.translation_review import main

FIRST = "1\n00:00:00,000 --> 00:00:01,000\nHello"
SECOND = "2\n00:00:02,000 --> 00:00:03,000\nAgain"


class AuditTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_windows_subtitles_with_extra_spacing(self):
        text = (FIRST + "\n\n\n\n" + SECOND).replace("\n", "\r\n")
        self.assertEqual(cues(text), [(0, 1000, "Hello"), (2000, 3000, "Again")])

    def test_missing_separator_is_not_spoken(self):
        with self.assertRaises(ValueError):
            cues(FIRST + "\n" + SECOND)

    def test_narration_cannot_bridge_music_in_strict_mode(self):
        en, hu = self.root / "en.srt", self.root / "hu.srt"
        en.write_text(FIRST + "\n\n" + SECOND)
        hu.write_text(FIRST.replace("01,000", "03,000"))
        for options, status in [([], 0), (["--strict-timing"], 1)]:
            with patch("sys.argv", ["review", str(en), str(hu), *options]), \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(), status)

    def test_incomplete_pcm_is_not_accepted(self):
        original, bed = self.root / "input.wav", self.root / "bed.wav"
        for damaged in (original, bed):
            for path in (original, bed):
                with wave.open(str(path), "wb") as w:
                    w.setparams((2, 2, 8000, 0, "NONE", ""))
                    w.writeframes(bytes(32000))
            damaged.write_bytes(damaged.read_bytes()[:-16])
            for windows in ([], [(0, 1000)]):
                with self.subTest(damaged=damaged, windows=windows):
                    with self.assertRaisesRegex(ValueError, "Truncated"):
                        build_background(original, self.root / "out.wav", windows, bed)

    def test_partial_copy_and_existing_output(self):
        from source.dub import publish_output
        staged, out = self.root / "staged", self.root / "out"
        staged.write_bytes(b"finished")
        with patch("source.file_transfer.os.link", side_effect=OSError("unsupported")):
            with patch("source.file_transfer.shutil.copyfileobj", side_effect=OSError("disk full")):
                with self.assertRaisesRegex(OSError, "disk full"):
                    publish_output(staged, out)
            self.assertFalse(out.exists())
            publish_output(staged, out)
            with self.assertRaises(FileExistsError):
                publish_output(staged, out)
        with self.assertRaises(FileExistsError):
            publish_output(staged, out)
        self.assertEqual(out.read_bytes(), b"finished")

    def test_annotations_isolate_both_boundaries(self):
        from source.dub import pool_short_cues
        for marker in ("[Music]", "♪", "— Hello"):
            items = [(0, 100, "A"), (100, 200, marker), (200, 300, "B")]
            self.assertEqual(pool_short_cues(items), items)

    def test_manual_override_must_be_one_nonempty_cue(self):
        from source.translation_units import translate_window
        def apply(value):
            return translate_window("Hello", self.fail, {"hello": value}, str.lower, self.fail)
        for value in (42, None, "  "):
            with self.assertRaises(ValueError):
                apply(value)
        self.assertEqual(apply("Első.\n\nMásodik."), "Első. Második.")

    def test_audio_tail_fits_original_track(self):
        from source.dub import ff, export, probe
        video, voice, out = [self.root / name for name in ("in.mp4", "voice.wav", "out.mp4")]
        ff("-f", "lavfi", "-i", "color=s=128x72:d=1",
           "-f", "lavfi", "-i", "sine=d=1.12", "-c:v", "mpeg4", "-c:a", "aac", video)
        ff("-f", "lavfi", "-i", "sine=d=1.12", voice)
        export(video, voice, out)
        tracks = [t for t in probe(out) if t["codec_type"] == "audio"]
        self.assertAlmostEqual(float(tracks[1]["duration"]), 1.12, delta=0.025)
        too_long = self.root / "long.wav"
        ff("-f", "lavfi", "-i", "sine=d=1.5", too_long)
        with self.assertRaisesRegex(ValueError, "fit"):
            export(video, too_long, self.root / "rejected.mp4")
