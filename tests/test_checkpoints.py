# SPDX-License-Identifier: GPL-3.0-or-later
from types import SimpleNamespace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from source.checkpoints import runtime_fingerprint


class RuntimeFingerprintTests(unittest.TestCase):
    def test_tracks_python_package_and_tool_versions(self):
        package_versions = {"piper-tts": "1.0", "torch": "2.0", "transformers": "3.0",
                            "numpy": "1.0", "onnxruntime": "1.0"}
        tool_version = "ffmpeg version 1"

        def find_tool(name):
            return "/tools/ffmpeg" if name == "ffmpeg" else None

        def run_tool(*args, **kwargs):
            return SimpleNamespace(returncode=0, stdout=tool_version, stderr="")

        with patch("source.checkpoints.importlib.metadata.version",
                   side_effect=lambda name: package_versions[name]):
            with patch("source.checkpoints.shutil.which", side_effect=find_tool):
                with patch("source.checkpoints.subprocess.run", side_effect=run_tool):
                    initial = runtime_fingerprint()
                    self.assertEqual(initial, runtime_fingerprint())
                    package_versions["torch"] = "2.1"
                    self.assertNotEqual(initial, runtime_fingerprint())
                    package_versions["torch"] = "2.0"
                    tool_version = "ffmpeg version 2"
                    self.assertNotEqual(initial, runtime_fingerprint())

    def test_frozen_runtime_tracks_worker_changes(self):
        with tempfile.TemporaryDirectory() as folder:
            executable = Path(folder) / "worker"
            executable.write_bytes(b"first bundle")
            with patch("source.checkpoints.sys.frozen", True, create=True), \
                 patch("source.checkpoints.sys.executable", str(executable)), \
                 patch("source.checkpoints.importlib.metadata.version", return_value="1"), \
                 patch("source.checkpoints.shutil.which", return_value=None):
                initial = runtime_fingerprint()
                self.assertEqual(initial, runtime_fingerprint())
                executable.write_bytes(b"second bundle")
                self.assertNotEqual(initial, runtime_fingerprint())


if __name__ == "__main__":
    unittest.main()
