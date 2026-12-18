# SPDX-License-Identifier: GPL-3.0-or-later
from pathlib import Path
import os
import tempfile
import unittest
from unittest.mock import patch

from source.bundled_runtime import bundled_engine, smoke_bundle
from source.local_engine import TOOLS


class BundledRuntimeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.bundle = self.root / "avd-runtime"
        self.models = self.root / "models"

    def make_bundle(self, windows=None):
        if windows is None:
            windows = os.name == "nt"
        names = [self.bundle / "worker" / ("avd-worker.exe" if windows else "avd-worker")]
        names += [self.bundle / "tools" / (name + ".exe" if windows else name) for name in TOOLS]
        for path in names:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
            path.chmod(0o755)

    def test_native_paths_and_separate_model_storage(self):
        for windows in (False, True):
            with self.subTest(windows=windows):
                self.make_bundle(windows)
                config = bundled_engine(self.bundle, self.models, windows=windows)
                self.assertEqual(Path(config["python"]).parent, self.bundle / "worker")
                self.assertEqual(Path(config["assets"]), self.models / "assets")
                self.assertEqual(Path(config["mrx"]), self.models / "mrx")
                self.assertEqual(config["bins"], [str(self.bundle / "tools")])

    def test_incomplete_bundle_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "worker"):
            bundled_engine(self.bundle, self.models)
        self.make_bundle()
        (self.bundle / "tools" / ("ffprobe.exe" if os.name == "nt" else "ffprobe")).unlink()
        with self.assertRaisesRegex(ValueError, "ffprobe"):
            bundled_engine(self.bundle, self.models)

    @patch("source.bundled_runtime.subprocess.run")
    def test_smoke_checks_worker_and_every_tool(self, run):
        self.make_bundle()
        smoke_bundle(self.bundle)
        commands = [call.args[0] for call in run.call_args_list]
        self.assertEqual(commands[0][1:], ["-m", "source.translation_check", "--help"])
        suffix = ".exe" if os.name == "nt" else ""
        self.assertEqual([Path(command[0]).name for command in commands[1:]],
                         [name + suffix for name in TOOLS])
        self.assertEqual([command[1] for command in commands[1:]],
                         ["--help", "--help", "-version", "-version"])
        self.assertTrue(all(call.kwargs["check"] for call in run.call_args_list))
        self.assertTrue(all(call.kwargs["env"]["PYINSTALLER_RESET_ENVIRONMENT"] == "1"
                            for call in run.call_args_list))

    def test_window_connects_only_after_model_validation(self):
        try:
            from source import simple as ui
        except ImportError:
            self.skipTest("Qt unavailable")
        app = ui.QApplication.instance() or ui.QApplication([])
        self.make_bundle()
        config = bundled_engine(self.bundle, self.models)
        settings = ui.QSettings(str(self.root / "test.ini"), ui.QSettings.Format.IniFormat)
        with patch.object(ui, "bundled_engine", return_value=config), \
             patch.object(ui, "validate_engine", side_effect=[ValueError("models"), config]):
            window = ui.SimpleWindow(settings, preview=True, bundle=self.bundle)
            self.assertIsNone(window.runtime)
            self.assertFalse(window.setup_button.isHidden())
            window.source_edit.setText("test.mp4")
            self.assertFalse(window.start.isEnabled())
            window.state = "preparing"
            window.finished(0, ui.QProcess.ExitStatus.NormalExit)
            self.assertEqual(window.runtime, config)
            self.assertTrue(window.setup_button.isHidden())
            self.assertTrue(window.start.isEnabled())
            window.close()

    def test_window_reports_incomplete_bundle(self):
        try:
            from source import simple as ui
        except ImportError:
            self.skipTest("Qt unavailable")
        app = ui.QApplication.instance() or ui.QApplication([])
        settings = ui.QSettings(str(self.root / "test.ini"), ui.QSettings.Format.IniFormat)
        window = ui.SimpleWindow(settings, preview=True, bundle=self.bundle)
        self.assertEqual(window.state, "bundle_failed")
        self.assertTrue(window.setup_button.isHidden())
        self.assertFalse(window.start.isEnabled())
        self.assertIn("worker", window.log.toPlainText())
        window.source_edit.setText("test.mp4")
        self.assertEqual(window.state, "bundle_failed")
        window.close()

    def test_failed_model_validation_does_not_connect(self):
        try:
            from source import simple as ui
        except ImportError:
            self.skipTest("Qt unavailable")
        app = ui.QApplication.instance() or ui.QApplication([])
        self.make_bundle()
        config = bundled_engine(self.bundle, self.models)
        settings = ui.QSettings(str(self.root / "test.ini"), ui.QSettings.Format.IniFormat)
        with patch.object(ui, "bundled_engine", return_value=config), \
             patch.object(ui, "validate_engine", side_effect=ValueError("missing model")):
            window = ui.SimpleWindow(settings, preview=True, bundle=self.bundle)
            window.state = "preparing"
            window.finished(0, ui.QProcess.ExitStatus.NormalExit)
            self.assertEqual(window.state, "setup_failed")
            self.assertIsNone(window.runtime)
            self.assertIn("missing model", window.log.toPlainText())
            window.close()

    def test_candidate_identifies_the_bundled_mode(self):
        try:
            from source import simple as ui
        except ImportError:
            self.skipTest("Qt unavailable")
        app = ui.QApplication.instance() or ui.QApplication([])
        settings = ui.QSettings(str(self.root / "test.ini"), ui.QSettings.Format.IniFormat)
        settings.setValue("language", "hu")
        window = ui.SimpleWindow(settings, preview=True, runtime={"assets": "models"}, candidate=True)
        self.assertIn("Kiadási jelölt", window.notice.text())
        window.close()
