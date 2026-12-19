# SPDX-License-Identifier: GPL-3.0-or-later
import csv
import json
from pathlib import Path
import random
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import wave

from source.audio_blind_review import prepare


def write_wave(path, value):
    with wave.open(str(path), "wb") as out:
        out.setparams((2, 2, 48000, 0, "NONE", "not compressed"))
        out.writeframes(value.to_bytes(2, "little", signed=True) * 2 * 24000
                        + (value + 100).to_bytes(2, "little", signed=True) * 2 * 24000)


class AudioBlindReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.folder, self.key = self.root / "listen", self.root / "key.json"
        self.media = {}
        for name, value in (("first", 1000), ("second", 2000), ("reference", 3000)):
            path = self.root / (name + ".wav")
            write_wave(path, value)
            self.media[name] = (path, 0)
        self.windows = [(100, 300, "one"), (600, 850, "two")]

    def test_key_must_be_separate_and_existing_outputs_are_preserved(self):
        with self.assertRaises(ValueError):
            prepare(self.windows, self.media, self.folder, self.folder / "key.json")
        self.key.write_text("existing", encoding="utf-8")
        with self.assertRaises(ValueError):
            prepare(self.windows, self.media, self.folder, self.key)
        self.assertEqual(self.key.read_text(encoding="utf-8"), "existing")
        self.assertFalse(self.folder.exists())

    def test_invalid_windows_are_rejected_before_output(self):
        with self.assertRaises(ValueError):
            prepare([(100, 400, "one"), (300, 500, "two")], self.media, self.folder, self.key)
        self.assertFalse(self.folder.exists())
        self.assertFalse(self.key.exists())

    def test_timeout_removes_completed_and_partial_clips(self):
        def run(command, **options):
            if command[0] == "ffprobe":
                self.assertEqual(options["encoding"], "utf-8")
                info = {"streams": [{"index": 0, "codec_type": "audio",
                                     "channels": 2, "duration": "1"}]}
                return subprocess.CompletedProcess(command, 0, stdout=json.dumps(info))
            self.assertEqual(options["timeout"], 61)
            path = Path(command[-1])
            if path.name == "001-A.wav":
                write_wave(path, 500)
                return subprocess.CompletedProcess(command, 0)
            path.write_bytes(b"partial")
            raise subprocess.TimeoutExpired(command, options["timeout"])

        with patch("source.audio_blind_review.subprocess.run", side_effect=run):
            with self.assertRaises(subprocess.TimeoutExpired):
                prepare([(0, 1000, "one")], self.media, self.folder, self.key)
        self.assertFalse(self.folder.exists())
        self.assertFalse(self.key.exists())
        self.assertTrue(all(path.is_file() for path, _ in self.media.values()))

    def test_failed_extraction_removes_only_generated_files(self):
        def fail(_path, _index, _start, _end, destination):
            destination.write_bytes(b"partial")
            (self.folder / "other.txt").write_text("keep", encoding="utf-8")
            raise ValueError("test failure")

        with patch("source.audio_blind_review.inspect_audio"), \
             patch("source.audio_blind_review.extract", side_effect=fail):
            with self.assertRaisesRegex(ValueError, "test failure"):
                prepare(self.windows, self.media, self.folder, self.key)
        self.assertEqual(list(self.folder.iterdir()), [self.folder / "other.txt"])
        self.assertFalse(self.key.exists())

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg tools required")
    def test_invalid_stream_or_short_audio_does_not_create_outputs(self):
        for media, windows in ((dict(self.media, first=(self.media["first"][0], 3)), self.windows),
                               (self.media, [(800, 1200, "too long")])):
            with self.assertRaises(ValueError):
                prepare(windows, media, self.folder, self.key)
            self.assertFalse(self.folder.exists())
            self.assertFalse(self.key.exists())

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg tools required")
    def test_real_excerpts_have_matching_duration_and_hidden_mapping(self):
        prepare(self.windows, self.media, self.folder, self.key, random.Random(42))
        key = json.loads(self.key.read_text(encoding="utf-8"))
        self.assertEqual(set(key["input_sha256"]), {"first", "second", "reference"})
        self.assertEqual(key["stream_indices"], dict.fromkeys(self.media, 0))
        self.assertNotIn(str(self.root), self.key.read_text(encoding="utf-8"))
        with (self.folder / "review.csv").open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 2)
        for number, (start, end, _) in enumerate(self.windows, 1):
            mapping = key["clips"][number - 1]
            self.assertEqual({mapping["A"], mapping["B"]}, {"first", "second"})
            for label in ("A", "B", "reference"):
                name = "reference" if label == "reference" else mapping[label]
                value = {"first": 1000, "second": 2000, "reference": 3000}[name]
                if start >= 500:
                    value += 100
                with wave.open(str(self.folder / f"{number:03d}-{label}.wav"), "rb") as clip:
                    self.assertEqual(clip.getnframes(), (end - start) * 48)
                    self.assertEqual(clip.readframes(1), value.to_bytes(2, "little", signed=True) * 2)
        self.assertEqual({p.name for p in self.folder.iterdir()},
                         {"001-A.wav", "001-B.wav", "001-reference.wav", "002-A.wav", "002-B.wav",
                          "002-reference.wav", "review.csv", "instructions.txt"})
