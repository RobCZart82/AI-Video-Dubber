# SPDX-License-Identifier: GPL-3.0-or-later
from types import SimpleNamespace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from source.checkpoints import runtime_fingerprint


class RuntimeFingerprintTests(unittest.TestCase):
    def test_media_version_flags_and_decoding(self):
        def run(args, **kwargs):
            self.assertEqual(args[1], "-version")
            self.assertEqual(kwargs["encoding"], "utf-8")
            self.assertEqual(kwargs["errors"], "replace")
            return SimpleNamespace(returncode=0, stdout="ok", stderr="")

        with patch("source.checkpoints.shutil.which",
                   side_effect=lambda n: n if n in ("ffmpeg", "ffprobe") else None), \
                patch("source.checkpoints.subprocess.run", side_effect=run) as call:
            runtime_fingerprint()
            self.assertEqual(call.call_count, 2)

    def test_stale_scratch_file_is_untouched(self):
        from source.checkpoints import Checkpoints
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            stale = root / "checkpoint.tmp"
            stale.write_bytes(b"keep")
            target = root / "voice.wav"
            cache = Checkpoints(root / "output.mp4", [])
            self.assertFalse(cache.restore(target))
            target.write_bytes(b"audio")
            cache.save(target)
            cache.cleanup()
            self.assertFalse(cache.folder.exists())
            self.assertEqual(stale.read_bytes(), b"keep")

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


class RestoreTests(unittest.TestCase):
    def test_interrupted_copy_can_retry_from_intact_checkpoint(self):
        from source.checkpoints import Checkpoints

        def fail_copy(src, dst):
            dst.write(src.read(3))
            raise OSError("disk full")

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            output, target = root / "out.mp4", root / "voice.wav"
            original = Checkpoints(output, [])
            self.assertFalse(original.restore(target))
            target.write_bytes(b"complete narration")
            original.save(target)
            target.unlink()
            resumed = Checkpoints(output, [])
            with patch("os.link", side_effect=OSError("unsupported")):
                with patch("shutil.copyfileobj", side_effect=fail_copy):
                    with self.assertRaisesRegex(OSError, "disk full"):
                        resumed.restore(target)
                self.assertFalse(target.exists())
                self.assertTrue(resumed.restore(target))
            self.assertEqual(target.read_bytes(), b"complete narration")
            resumed.cleanup()
            self.assertFalse(resumed.folder.exists())
