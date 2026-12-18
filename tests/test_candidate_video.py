# SPDX-License-Identifier: GPL-3.0-or-later
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("avd_candidate_video", ROOT / "packaging/test_candidate_video.py")
candidate = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(candidate)


class CandidateVideoTests(unittest.TestCase):
    def setUp(self):
        self.source = [{"codec_type": "video"}, {"codec_type": "audio", "index": 1}]
        self.output = [
            {"codec_type": "video"},
            {"codec_type": "audio", "tags": {"language": "eng"}, "disposition": {"default": 0}},
            {"codec_type": "audio", "tags": {"language": "hun"}, "disposition": {"default": 1}},
        ]

    def test_tracks_require_both_languages_and_hungarian_default(self):
        candidate.check_tracks(self.source, self.output)
        self.output[2]["disposition"]["default"] = 0
        with self.assertRaisesRegex(ValueError, "default"):
            candidate.check_tracks(self.source, self.output)
        with self.assertRaisesRegex(ValueError, "audio tracks"):
            candidate.check_tracks(self.source, self.output[:2])

    def test_encoded_source_streams_are_compared(self):
        with patch.object(candidate, "streams", side_effect=[self.source, self.output]), \
             patch.object(candidate, "stream_hash", side_effect=[b"v", b"v", b"a", b"changed"]):
            with self.assertRaisesRegex(ValueError, "0:a:0"):
                candidate.check_output(Path("tools"), Path("source.mp4"), Path("output.mp4"))

    def test_existing_output_is_never_reused(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            output = root / "output.mp4"
            output.touch()
            with self.assertRaisesRegex(ValueError, "new test output"):
                candidate.run_test(root, root / "worker", root / "source.mp4", root, root, output)
