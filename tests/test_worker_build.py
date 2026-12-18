# SPDX-License-Identifier: GPL-3.0-or-later
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("avd_build_worker", ROOT / "packaging/build_worker.py")
builder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(builder)


class WorkerBuildTests(unittest.TestCase):
    def test_worker_dispatch_without_packaging(self):
        env = dict(os.environ, PYTHONPATH=str(ROOT))
        command = [sys.executable, str(ROOT / "packaging/worker.py"), "-m"]
        result = subprocess.run([*command, "source.translation_check", "--help"],
                                env=env, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("model", result.stdout)
        unknown = subprocess.run([*command, "source.unknown"], env=env, timeout=30)
        self.assertEqual(unknown.returncode, 2)

    def test_build_only_moves_a_smoke_tested_bundle(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            output, opus, voice = root / "worker", root / "opus", root / "voice.onnx"
            opus.mkdir()
            voice.touch()
            calls = []

            def run(command, **kwargs):
                calls.append(command)
                if command[1:3] == ["-m", "PyInstaller"]:
                    bundle = Path(command[command.index("--distpath") + 1]) / "avd-worker"
                    bundle.mkdir(parents=True)
                    (bundle / "marker").touch()
                if "source.voice_preview" in command:
                    Path(command[-1]).touch()
                code = 2 if "source.unknown" in command else 0
                return subprocess.CompletedProcess(command, code)

            state = {"commit": "a" * 40, "clean": True}
            with patch.object(builder, "source_state", return_value=state), \
                    patch.object(builder.subprocess, "run", side_effect=run):
                builder.build(output, opus_model=opus, voice_model=voice)
            self.assertTrue((output / "marker").is_file())
            self.assertTrue(output.with_name("worker.build.json").is_file())
            self.assertTrue(any("source.translation_check" in c for c in calls))
            self.assertTrue(any("source.voice_preview" in c for c in calls))
            with self.assertRaises(ValueError):
                builder.build(output)

    def test_failed_smoke_leaves_no_output(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "worker"
            with patch.object(builder, "source_state", return_value={"commit": None, "clean": False}), \
                    patch.object(builder.subprocess, "run", return_value=subprocess.CompletedProcess([], 1)):
                with self.assertRaises(RuntimeError):
                    builder.build(output)
            self.assertFalse(output.exists())
