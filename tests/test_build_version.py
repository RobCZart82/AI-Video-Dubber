# SPDX-License-Identifier: GPL-3.0-or-later
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from source.version import DEVELOPMENT_VERSION, read_version, version_number

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("avd_installer", ROOT / "packaging/build_installer.py")
installer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(installer)


class BuildVersionTests(unittest.TestCase):
    def test_version_number_and_invalid_values(self):
        self.assertEqual(version_number("0.1.0-beta.1"), "0.1.0")
        self.assertEqual(version_number("0.1.10-dev"), "0.1.10")
        for value in (None, "", "1.2", "../1.2.3", "1.2.3\n", "65536.0.0"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                version_number(value)

    def test_version_stamp_is_optional_and_validated(self):
        with tempfile.TemporaryDirectory() as folder:
            stamp = Path(folder) / "build_version.json"
            self.assertEqual(read_version(stamp), DEVELOPMENT_VERSION)
            stamp.write_text(json.dumps({"version": "0.1.0-beta.1"}), encoding="utf-8")
            self.assertEqual(read_version(stamp), "0.1.0-beta.1")
            stamp.write_text('{"version": "bad"}', encoding="utf-8")
            with self.assertRaises(ValueError):
                read_version(stamp)

    def test_mac_installer_uses_preview_version(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "dist/AI Video Dubber.app").mkdir(parents=True)
            data = {"version": "0.1.0-beta.1", "platform": "macOS-arm64", "bundled": True}
            command, env = installer.installer_command(root, data, "macOS-arm64", {})
            self.assertEqual(command, ["bash", str(root / "packaging/mac.sh")])
            self.assertEqual(env["AVD_BUILD_VERSION"], "0.1.0-beta.1")
            self.assertEqual(env["AVD_VERSION_NUMBER"], "0.1.0")
            with self.assertRaises(ValueError):
                installer.installer_command(root, data, "Windows-x64", {})
            with self.assertRaises(ValueError):
                installer.installer_command(root, dict(data, version="bad"), "macOS-arm64", {})

    def test_windows_compiler_and_missing_preview(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            compiler = root / "programs/Inno Setup 6/ISCC.exe"
            compiler.parent.mkdir(parents=True)
            compiler.touch()
            data = {"version": "1.2.3", "platform": "Windows-x64", "bundled": False}
            env = {"PROGRAMFILES(X86)": str(root / "programs")}
            with self.assertRaisesRegex(ValueError, "preview"):
                installer.installer_command(root, data, "Windows-x64", env)
            app = root / "dist/AI Video Dubber/AI Video Dubber.exe"
            app.parent.mkdir(parents=True)
            app.touch()
            command, _ = installer.installer_command(root, data, "Windows-x64", env)
            self.assertEqual(command[0], str(compiler))
            with patch.object(installer.shutil, "which", return_value=None):
                with self.assertRaisesRegex(ValueError, "compiler"):
                    installer.installer_command(root, data, "Windows-x64", {})
