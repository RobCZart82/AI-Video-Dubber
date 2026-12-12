# SPDX-License-Identifier: GPL-3.0-or-later
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from source.dub import narrate, speaker_models


class SpeakerTests(unittest.TestCase):
    def test_assignment_and_synthesis(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ("a.onnx", "b.onnx"):
                (root / name).touch()
            manifest = root / "speakers.json"
            manifest.write_text(json.dumps({"speakers": {"A": "a.onnx", "B": "b.onnx"},
                                            "cues": ["A", "B", "A"]}))
            srt = root / "text.srt"
            srt.write_text("1\n00:00:00,000 --> 00:00:01,000\nOne\n\n"
                           "2\n00:00:01,000 --> 00:00:02,000\nTwo\n\n"
                           "3\n00:00:02,000 --> 00:00:03,000\nThree\n")
            with patch("source.dub.sp.run") as run, patch("source.dub.sp.check_output", return_value=b"\\x01\\x00"):
                narrate(srt, root / "unused", root / "out.wav", root, speaker_manifest=manifest)
            self.assertEqual([Path(c.args[0][2]).name for c in run.call_args_list],
                             ["a.onnx", "b.onnx", "a.onnx"])
            for labels in (["A"], ["A", "B", "C"], ["A", "B", []]):
                manifest.write_text(json.dumps({"speakers": {"A": "a.onnx", "B": "b.onnx"},
                                                "cues": labels}))
                with self.assertRaises(ValueError), patch("source.dub.sp.run") as run:
                    narrate(srt, root / "unused", root / "bad.wav", root, speaker_manifest=manifest)
                run.assert_not_called()
                self.assertFalse((root / "bad.wav").exists())

    def test_default(self):
        default = Path("default.onnx")
        self.assertEqual(speaker_models([1, 2], default, None), [default, default])
