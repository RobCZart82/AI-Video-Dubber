# SPDX-License-Identifier: GPL-3.0-or-later
import importlib.util
import json
from pathlib import Path
import tempfile
import sys
import types
import unittest
from unittest.mock import patch

from source.version import DEVELOPMENT_VERSION, candidate_version, read_build_info, read_version, version_number

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("avd_installer", ROOT / "packaging/build_installer.py")
installer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(installer)


class BuildVersionTests(unittest.TestCase):
    def test_macos_spec_is_valid_and_stamped(self):
        spec = importlib.util.spec_from_file_location("avd_preview_builder", ROOT / "packaging/build.py")
        builder = importlib.util.module_from_spec(spec)
        icons = types.ModuleType("icons")
        icons.build_icon = lambda *args: None
        with patch.dict(sys.modules, {"icons": icons}):
            spec.loader.exec_module(builder)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "app.spec"
            path.write_text("app = BUNDLE(\n    coll,\n    name='app',\n)\n", encoding="utf-8")
            builder.stamp_macos_spec(path, "0.1.0-beta.1")
            content = path.read_text(encoding="utf-8")
            compile(content, str(path), "exec")
            self.assertIn("CFBundleVersion': '0.1.0'", content)
            self.assertNotEqual(builder.mac_identifier(True), builder.mac_identifier(False))
            path.write_text("unexpected = 1", encoding="utf-8")
            with self.assertRaises(ValueError):
                builder.stamp_macos_spec(path, "0.1.0")

    def test_version_number_and_invalid_values(self):
        self.assertEqual(version_number("0.1.0-beta.1"), "0.1.0")
        self.assertEqual(version_number("0.1.10-dev"), "0.1.10")
        for value in (None, "", "1.2", "../1.2.3", "1.2.3\n", "65536.0.0"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                version_number(value)
        with self.assertRaises(ValueError):
            candidate_version(DEVELOPMENT_VERSION)
        self.assertEqual(candidate_version("0.1.0-beta.1"), "0.1.0")

    def test_version_stamp_is_optional_and_validated(self):
        with tempfile.TemporaryDirectory() as folder:
            stamp = Path(folder) / "build_version.json"
            self.assertEqual(read_version(stamp), DEVELOPMENT_VERSION)
            stamp.write_text(json.dumps({"version": "0.1.0-beta.1"}), encoding="utf-8")
            self.assertEqual(read_version(stamp), "0.1.0-beta.1")
            stamp.write_text('{"version": "0.1.0-beta.1", "candidate": true}', encoding="utf-8")
            self.assertTrue(read_build_info(stamp)["candidate"])
            stamp.write_text('{"version": "bad"}', encoding="utf-8")
            with self.assertRaises(ValueError):
                read_version(stamp)

    def test_mac_installer_uses_preview_version(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "dist/AI Video Dubber.app").mkdir(parents=True)
            state = {"commit": "a" * 40, "clean": True}
            data = {"version": "0.1.0-beta.1", "platform": "macOS-arm64", "bundled": True,
                    "candidate": True, "source": state, "components": {
                        "worker": {"schema_version": 1, "source": state, "tree_sha256": "b" * 64},
                        "tools": {"tree_sha256": "c" * 64}}}
            command, env = installer.installer_command(root, data, "macOS-arm64", {})
            self.assertEqual(command, ["bash", str(root / "packaging/mac.sh")])
            self.assertEqual(env["AVD_BUILD_VERSION"], "0.1.0-beta.1")
            self.assertEqual(env["AVD_VERSION_NUMBER"], "0.1.0")
            self.assertEqual(env["AVD_INSTALLER_CANDIDATE"], "1")
            self.assertEqual(installer.installer_path(root, data).name,
                             "AI-Video-Dubber-0.1.0-beta.1-macOS-arm64.pkg")
            with self.assertRaises(ValueError):
                installer.installer_command(root, data, "Windows-x64", {})
            with self.assertRaises(ValueError):
                installer.installer_command(root, dict(data, version="bad"), "macOS-arm64", {})
            with self.assertRaises(ValueError):
                installer.installer_command(root, dict(data, bundled=False), "macOS-arm64", {})
            with self.assertRaises(ValueError):
                installer.installer_command(root, dict(data, version=DEVELOPMENT_VERSION), "macOS-arm64", {})
            with self.assertRaises(ValueError):
                installer.installer_command(root, dict(data, source={"commit": "d" * 40, "clean": True}),
                                            "macOS-arm64", {})

    def test_windows_compiler_and_missing_preview(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            compiler = root / "programs/Inno Setup 6/ISCC.exe"
            compiler.parent.mkdir(parents=True)
            compiler.touch()
            data = {"version": "1.2.3", "platform": "Windows-x64", "bundled": False,
                    "candidate": False, "source": {"commit": None, "clean": False}}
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
