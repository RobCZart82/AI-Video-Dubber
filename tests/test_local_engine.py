# SPDX-License-Identifier: GPL-3.0-or-later
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from source.local_engine import load_engine, tool_path


class EngineTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        self.path = root / "local-runtime.json"
        self.config = dict(python=str(root / "python"), assets=str(root),
                           mrx=str(root), bins=[str(root)])

    def test_bad_settings(self):
        for config in ([], {}, dict(self.config, python="python"),
                       dict(self.config, bins=[]), dict(self.config, assets=None)):
            self.path.write_text(json.dumps(config))
            with self.assertRaises(ValueError):
                load_engine(self.path)

    def test_missing_and_complete(self):
        self.path.write_text(json.dumps(self.config))
        root = self.path.parent
        for name in ("python", "whisper-cli", "whisper-vad-speech-segments", "ffmpeg", "ffprobe"):
            file = root / name
            file.touch()
            file.chmod(0o755)
        with self.assertRaisesRegex(ValueError, "whisper/"):
            load_engine(self.path)
        for name in ("whisper/ggml-base.en.bin", "vad/ggml-silero-v5.1.2.bin",
                     "imre/hu_HU-imre-medium.onnx", "imre/hu_HU-imre-medium.onnx.json",
                     "opus/config.json", "opus/pytorch_model.bin", "opus/source.spm",
                     "opus/target.spm", "opus/vocab.json", "mrx.py",
                     "checkpoints/default_mrx_pre_trained_weights.pth"):
            file = root / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(b"x")
        self.assertEqual(load_engine(self.path), self.config)
        (root / "ffprobe").unlink()
        with self.assertRaisesRegex(ValueError, "ffprobe"):
            load_engine(self.path)

    def test_windows_executable_suffixes(self):
        root = self.path.parent
        config = dict(self.config, python=str(root / "python.exe"))
        self.path.write_text(json.dumps(config))
        (root / "python.exe").touch()
        (root / "python.exe").chmod(0o755)
        for name in ("whisper-cli", "whisper-vad-speech-segments", "ffmpeg", "ffprobe"):
            binary = root / (name + ".exe")
            binary.touch()
            binary.chmod(0o755)
        for name in ("whisper/ggml-base.en.bin", "vad/ggml-silero-v5.1.2.bin",
                     "imre/hu_HU-imre-medium.onnx", "imre/hu_HU-imre-medium.onnx.json",
                     "opus/config.json", "opus/pytorch_model.bin", "opus/source.spm",
                     "opus/target.spm", "opus/vocab.json", "mrx.py",
                     "checkpoints/default_mrx_pre_trained_weights.pth"):
            file = root / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(b"x")
        self.assertEqual(load_engine(self.path, windows=True), config)
        self.assertEqual(tool_path([str(root)], "ffprobe", windows=True), root / "ffprobe.exe")


class ConnectionTests(unittest.TestCase):
    def test_session(self):
        try:
            from source import simple as ui
        except ImportError:
            self.skipTest("Qt unavailable")
        app = ui.QApplication.instance() or ui.QApplication([])
        with tempfile.TemporaryDirectory() as tmp, patch.object(ui, "ROOT", Path(tmp)):
            worker = Path(tmp) / "worker/source/pipeline.py"
            worker.parent.mkdir(parents=True)
            worker.touch()
            settings = ui.QSettings(str(Path(tmp)/"test.ini"), ui.QSettings.Format.IniFormat)
            window = ui.SimpleWindow(settings, preview=True)
            self.assertFalse(window.setup_button.isHidden())
            window.source_edit.setText("test.mp4")
            self.assertFalse(window.start.isEnabled())

            def click(dialog):
                button = next(b for b in dialog.findChildren(ui.QPushButton)
                              if b.text() in (window.tr_key("connect"), window.tr_key("disconnect")))
                button.click()
                return result

            with patch.object(ui.QDialog, "exec", click), \
                 patch.object(ui.QMessageBox, "question", return_value=ui.QMessageBox.StandardButton.Yes), \
                 patch.object(ui.QFileDialog, "getOpenFileName", return_value=("local-runtime.json", "")), \
                 patch.object(ui, "load_engine", return_value={"assets": tmp}):
                result = ui.QDialog.DialogCode.Rejected
                window.preferences()
                self.assertIsNone(window.runtime)
                result = ui.QDialog.DialogCode.Accepted
                window.preferences()
                self.assertTrue(window.start.isEnabled())
                self.assertTrue(window.setup_button.isHidden())
                self.assertIsNone(ui.SimpleWindow(settings, preview=True).runtime)
                window.preferences()
                self.assertFalse(window.start.isEnabled())
                self.assertFalse(window.setup_button.isHidden())
