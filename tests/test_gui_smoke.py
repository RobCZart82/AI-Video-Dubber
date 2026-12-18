# SPDX-License-Identifier: GPL-3.0-or-later
from pathlib import Path
import tempfile
import unittest

try:
    from source.gui_smoke import run
except ImportError:
    run = None


@unittest.skipIf(run is None, "Qt unavailable")
class GuiSmokeTests(unittest.TestCase):
    def test_existing_paths_are_not_modified(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            video, output = root / "source.mp4", root / "output.mp4"
            video.write_bytes(b"source")
            output.write_bytes(b"existing")
            models, report = root / "models", root / "report.json"
            self.assertEqual(run(root, video, output, models, report), 2)
            self.assertEqual(output.read_bytes(), b"existing")
            self.assertFalse(models.exists())
            self.assertFalse(report.exists())

    def test_missing_source_or_existing_model_root_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            video, models = root / "source.mp4", root / "models"
            output, report = root / "output.mp4", root / "report.json"
            self.assertEqual(run(root, video, output, models, report), 2)
            video.touch()
            models.mkdir()
            self.assertEqual(run(root, video, output, models, report), 2)
            self.assertFalse(output.exists())
            self.assertFalse(report.exists())

    def test_bundled_setup_uses_worker_and_captures_its_output(self):
        from unittest.mock import patch
        from PySide6.QtCore import QSettings
        from PySide6.QtWidgets import QApplication
        from source.simple import SimpleWindow

        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            settings = QSettings(str(root / "settings.ini"), QSettings.Format.IniFormat)
            window = SimpleWindow(settings, preview=True, model_root=root)
            window.bundled_config = {"python": str(root / "worker"), "assets": str(root / "assets"),
                                     "mrx": str(root / "mrx"), "bins": [str(root / "tools")]}
            with patch("source.simple.QMessageBox") as box, patch.object(window.process, "start") as start:
                dialog = box.return_value
                dialog.clickedButton.return_value = dialog.addButton.return_value
                window.prepare_models()
                self.assertEqual(start.call_args.args[0], window.bundled_config["python"])
                self.assertEqual(start.call_args.args[1][:2], ["-m", "source.model_setup"])
                self.assertEqual(window.process.processEnvironment().value("PYINSTALLER_RESET_ENVIRONMENT"), "1")
                self.assertEqual(window.state, "preparing")
            window.state = "ready"
            window.close()
