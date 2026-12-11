# SPDX-License-Identifier: GPL-3.0-or-later
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from pipeline import Cancelled, run_pipeline


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.video = self.root / "input.mp4"
        self.video.write_bytes(b"original")
        self.output = self.root / "output.mp4"
        self.assets = self.root / "assets"
        self.mrx = self.root / "mrx"
        (self.assets / "opus").mkdir(parents=True)
        for path in (self.assets / "whisper/ggml-base.en.bin",
                     self.assets / "imre/hu_HU-imre-medium.onnx",
                     self.assets / "imre/hu_HU-imre-medium.onnx.json",
                     self.mrx / "mrx.py",
                     self.mrx / "checkpoints/default_mrx_pre_trained_weights.pth"):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()

    def invoke(self, run):
        run_pipeline(self.video, self.assets, self.mrx, self.output,
                     progress=lambda _: None, run=run)

    def test_order_and_mask(self):
        run = Mock()
        self.invoke(run)
        commands = [c.args[0] for c in run.call_args_list]
        self.assertEqual([Path(c[1]).name for c in commands],
                         ["dub.py", "translate.py", "translation_review.py",
                          "dub.py", "dub.py", "dub.py"])
        self.assertEqual(commands[1][-1], "--group-cues")
        self.assertEqual(commands[3][-2:], ["--max-tempo", "1.25"])
        self.assertEqual(commands[-1][-4], "--speech-mask")
        self.assertEqual(commands[-1][-3], commands[0][-1])
        self.assertEqual(commands[-1][-1], commands[-2][-1])
        self.assertFalse(Path(commands[0][-1]).parent.exists())
        self.assertEqual(self.video.read_bytes(), b"original")

    def test_failure_stops_pipeline(self):
        run = Mock(side_effect=[None, subprocess.CalledProcessError(1, "translate")])
        with self.assertRaises(subprocess.CalledProcessError):
            self.invoke(run)
        self.assertEqual(run.call_count, 2)
        self.assertFalse(self.output.exists())

    def test_preflight(self):
        run = Mock()
        self.output.touch()
        with self.assertRaises(ValueError):
            self.invoke(run)
        self.output.unlink()
        (self.mrx / "mrx.py").unlink()
        with self.assertRaises(ValueError):
            self.invoke(run)
        run.assert_not_called()

    def test_cancel_at_boundary(self):
        stopped = False

        def run(*args, **kwargs):
            nonlocal stopped
            stopped = True

        with self.assertRaises(Cancelled):
            run_pipeline(self.video, self.assets, self.mrx, self.output,
                         progress=lambda _: None, run=run,
                         cancelled=lambda: stopped)
        self.assertFalse(self.output.exists())
        self.assertFalse(list(self.root.glob("avd-*")))

    def test_cancel_before_first_stage(self):
        run = Mock()
        with self.assertRaises(Cancelled):
            run_pipeline(self.video, self.assets, self.mrx, self.output,
                         progress=lambda _: None, run=run, cancelled=lambda: True)
        run.assert_not_called()
