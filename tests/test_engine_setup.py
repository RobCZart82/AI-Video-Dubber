# SPDX-License-Identifier: GPL-3.0-or-later
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from source.local_engine import TOOLS, create_engine, load_engine

try:
    from PySide6.QtWidgets import QApplication, QDialog
    from source.engine_setup_dialog import EngineSetupDialog
    from source.simple import SimpleWindow
except ImportError:
    EngineSetupDialog = None


def make_runtime(root):
    python = root / "python"
    python.touch()
    python.chmod(0o755)
    bins = root / "tools"
    bins.mkdir()
    for name in TOOLS:
        tool = bins / (name + ".exe" if os.name == "nt" else name)
        tool.touch()
        tool.chmod(0o755)
    assets, mrx = root / "models", root / "mrx"
    for folder, files in (
        (assets, ("whisper/ggml-base.en.bin", "vad/ggml-silero-v5.1.2.bin",
                  "imre/hu_HU-imre-medium.onnx", "imre/hu_HU-imre-medium.onnx.json",
                  "opus/config.json", "opus/pytorch_model.bin", "opus/source.spm",
                  "opus/target.spm", "opus/vocab.json")),
        (mrx, ("mrx.py", "checkpoints/default_mrx_pre_trained_weights.pth")),
    ):
        for name in files:
            path = folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"x")
    return {"python": str(python), "assets": str(assets), "mrx": str(mrx), "bins": [str(bins)]}


class EngineFileTests(unittest.TestCase):
    def test_create_validates_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            config = make_runtime(root)
            path = root / "local-runtime.json"
            create_engine(path, config)
            self.assertEqual(load_engine(path), config)
            original = path.read_bytes()
            with self.assertRaises(FileExistsError):
                create_engine(path, config)
            self.assertEqual(path.read_bytes(), original)
            with self.assertRaises(ValueError):
                create_engine(root / "other.json", config)
            with self.assertRaises(ValueError):
                create_engine(root / "bad/local-runtime.json", dict(config, bins=[]))
            self.assertFalse((root / "bad/local-runtime.json").exists())


@unittest.skipIf(EngineSetupDialog is None, "Qt unavailable")
class EngineSetupDialogTests(unittest.TestCase):
    def test_browse_and_create(self):
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            config = make_runtime(root)
            window = SimpleWindow()
            dialog = EngineSetupDialog(window, window.tr_key, config["assets"], config["mrx"])
            dialog.fields["python"].setText(config["python"])
            with patch("source.engine_setup_dialog.QFileDialog.getExistingDirectory",
                       return_value=config["bins"][0]):
                dialog.browse(TOOLS[0], False)
            for tool in TOOLS:
                self.assertEqual(dialog.fields[tool].text(), config["bins"][0])
            with patch("source.engine_setup_dialog.QFileDialog.getExistingDirectory", return_value=folder):
                dialog.create_connection_file()
            self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)
            self.assertEqual(load_engine(dialog.created_path), config)
            window.close()

    def test_existing_file_is_reported_without_overwrite(self):
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            config = make_runtime(root)
            path = root / "local-runtime.json"
            path.write_text("existing", encoding="utf-8")
            window = SimpleWindow()
            dialog = EngineSetupDialog(window, window.tr_key, config["assets"], config["mrx"])
            dialog.fields["python"].setText(config["python"])
            for tool in TOOLS:
                dialog.fields[tool].setText(config["bins"][0])
            with patch("source.engine_setup_dialog.QMessageBox.warning") as warning, \
                 patch("source.engine_setup_dialog.QFileDialog.getExistingDirectory", return_value=folder):
                dialog.create_connection_file()
                warning.assert_called_once()
            self.assertEqual(path.read_text(encoding="utf-8"), "existing")
            self.assertIsNone(dialog.created_path)
            window.close()

    def test_invalid_paths_do_not_create_a_file(self):
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            window = SimpleWindow()
            dialog = EngineSetupDialog(window, window.tr_key, folder, folder)
            with patch("source.engine_setup_dialog.QMessageBox.warning") as warning, \
                 patch("source.engine_setup_dialog.QFileDialog.getExistingDirectory") as choose:
                dialog.create_connection_file()
                warning.assert_called_once()
                choose.assert_not_called()
            self.assertIsNone(dialog.created_path)
            window.close()

    def test_settings_apply_only_after_accepting(self):
        app = QApplication.instance() or QApplication([])
        from unittest.mock import MagicMock
        from source import simple as ui
        with tempfile.TemporaryDirectory() as folder, patch.object(ui, "ROOT", Path(folder)):
            worker = Path(folder) / "worker/source/pipeline.py"
            worker.parent.mkdir(parents=True)
            worker.touch()
            window = SimpleWindow(preview=True)
            wizard = MagicMock()
            wizard.exec.return_value = QDialog.DialogCode.Accepted
            wizard.created_path = Path(folder) / "local-runtime.json"

            def settings_dialog(dialog):
                button = next(b for b in dialog.findChildren(ui.QPushButton)
                              if b.text() == window.tr_key("create_engine"))
                button.click()
                self.assertFalse(button.isEnabled())
                return result

            with patch.object(ui, "EngineSetupDialog", return_value=wizard), \
                 patch.object(ui, "load_engine", return_value={"assets": folder}), \
                 patch.object(QDialog, "exec", settings_dialog):
                result = QDialog.DialogCode.Rejected
                window.preferences()
                self.assertIsNone(window.runtime)
                result = QDialog.DialogCode.Accepted
                window.preferences()
                self.assertEqual(window.runtime, {"assets": folder})
            window.close()
