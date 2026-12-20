# SPDX-License-Identifier: GPL-3.0-or-later
import hashlib
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from source.release_inventory import inventory, tool_inventory


class InventoryTests(unittest.TestCase):
    def test_hash_and_missing(self):
        entries = {"imre/demo": {"size": 1, "sha256": hashlib.sha256(b"a").hexdigest()}}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "imre").mkdir()
            for data, state in [(None, "missing"), (b"", "wrong_size"),
                                (b"b", "wrong_hash"), (b"a", "verified")]:
                if data is not None:
                    (root / "imre/demo").write_bytes(data)
                report = inventory(entries, root, [], tools=[])
                self.assertEqual(report["assets"][0]["integrity"], state)
                self.assertEqual(bool(report["issues"]), state != "verified")
                self.assertEqual(report["redistribution_review"], "manual_review_required")

    def test_unknown_group_and_metadata(self):
        package = SimpleNamespace(metadata={"Name": "demo", "License-Expression": "MIT"},
                                  version="1", files=[Path("demo/LICENSE.txt")],
                                  locate_file=lambda item: Path("/missing/LICENSE.txt"))
        report = inventory({"new/model": {}}, None, [package])
        self.assertTrue(report["issues"])
        self.assertEqual(report["assets"][0]["integrity"], "not_checked")
        self.assertEqual(report["packages"][0]["notice_files"], [
            {"path": "demo/LICENSE.txt", "status": "missing"}
        ])

    def test_notice_files_include_size_and_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            notice = Path(tmp) / "LICENSE.txt"
            notice.write_bytes(b"MIT License\n")
            package = SimpleNamespace(
                metadata={"Name": "demo", "License": "MIT"}, version="1",
                files=[Path("demo/LICENSE.txt")], locate_file=lambda item: notice,
            )
            report = inventory({}, None, [package])
        record = report["packages"][0]["notice_files"][0]
        self.assertEqual(record["status"], "found")
        self.assertEqual(record["size"], len(b"MIT License\n"))
        self.assertEqual(record["sha256"], hashlib.sha256(b"MIT License\n").hexdigest())

    def test_unknown_license_metadata_is_a_release_inventory_issue(self):
        package = SimpleNamespace(metadata={"Name": "demo", "License": "UNKNOWN"},
                                  version="1", files=[], locate_file=lambda item: None)
        report = inventory({}, None, [package])
        self.assertIsNone(report["packages"][0]["license_metadata"])
        self.assertEqual(report["packages"][0]["license_metadata_status"],
                         "missing_or_unknown")
        self.assertIn("demo: missing or unknown license metadata", report["issues"])

    def test_expanded_bundle_fingerprints_files_with_relative_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "Contents" / "Frameworks").mkdir(parents=True)
            payload = b"staged binary"
            (root / "Contents" / "Frameworks" / "engine.dylib").write_bytes(payload)
            report = inventory({}, None, [], tools=[], bundle=root)
        self.assertEqual(report["bundle_files"], [{
            "path": "Contents/Frameworks/engine.dylib", "size": len(payload),
            "status": "hashed", "sha256": hashlib.sha256(payload).hexdigest(),
        }])
        self.assertFalse(report["issues"])

    def test_each_bundled_media_binary_needs_matching_evidence(self):
        tool = {"name": "ffmpeg", "status": "found", "version_exit_code": 0,
                "version_output": "ffmpeg version 7", "nonfree_enabled": False,
                "sha256": hashlib.sha256(b"checked").hexdigest()}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "bin").mkdir()
            (root / "bin/FFmpeg.EXE").write_bytes(b"checked")
            (root / "ffmpeg").write_bytes(b"different")
            (root / "ffprobe.exe").write_bytes(b"checked")
            (root / "ffmpeg.txt").write_bytes(b"notes")
            with patch("source.release_inventory.subprocess.run") as run:
                report = inventory({}, None, [], tools=[tool], bundle=root)
                run.assert_not_called()
        self.assertEqual(report["issues"], [
            "ffmpeg: differs from inspected ffmpeg",
            "ffprobe.exe: no inspected ffprobe hash",
        ])
        self.assertEqual([item.get("tool_hash_match") for item in report["bundle_files"]],
                         [True, False, None, None])

    def test_bundled_media_link_is_not_verified_by_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "program").write_bytes(b"payload")
            try:
                (root / "ffprobe").symlink_to("program")
            except OSError as exc:
                self.skipTest(str(exc))
            report = inventory({}, None, [], tools=[], bundle=root)
        self.assertEqual(report["issues"], ["ffprobe: media tool link requires review"])

    def test_empty_bundle_is_not_equivalent_to_omitting_bundle(self):
        self.assertFalse(inventory({}, None, [], tools=[])["issues"])
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "empty").mkdir()
            report = inventory({}, None, [], tools=[], bundle=tmp)
        self.assertIn("Bundle contains no regular files", report["issues"])

    def test_unreadable_directory_does_not_hide_partial_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app").write_bytes(b"engine")
            blocked = root / "plugins"
            blocked.mkdir()
            original = Path.iterdir

            def listing(path):
                if path == blocked:
                    raise PermissionError("unreadable")
                return original(path)

            with patch.object(Path, "iterdir", listing):
                report = inventory({}, None, [], tools=[], bundle=root)
        self.assertEqual(report["issues"], ["plugins: bundle inspection failed"])
        self.assertEqual(report["bundle_files"][0]["status"], "hashed")
        self.assertEqual(report["bundle_files"][1]["status"], "inspection_error")

    def test_bundle_does_not_follow_directory_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            staged = root / "staged"
            staged.mkdir()
            (root / "outside").write_bytes(b"not bundled")
            try:
                (staged / "link").symlink_to("..", target_is_directory=True)
            except OSError as exc:
                self.skipTest(str(exc))
            report = inventory({}, None, [], tools=[], bundle=staged)
        self.assertEqual(report["bundle_files"], [
            {"path": "link", "status": "symlink", "target": ".."}])
        self.assertIn("Bundle contains no regular files", report["issues"])

    def test_non_directory_bundle_is_an_issue(self):
        with tempfile.TemporaryDirectory() as tmp:
            file_path = Path(tmp) / "installer.pkg"
            file_path.write_bytes(b"not expanded")
            report = inventory({}, None, [], tools=[], bundle=file_path)
        self.assertEqual(report["bundle_files"], [])
        self.assertIn(f"Bundle path is not a directory: {file_path}", report["issues"])

    def test_external_tool_fingerprint_and_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            binary = Path(tmp) / "ffmpeg"
            binary.write_bytes(b"sample executable")
            completed = SimpleNamespace(stdout="ffmpeg version 7.0\n", stderr="", returncode=0)
            build = SimpleNamespace(stdout="configuration: --enable-gpl\n", stderr="",
                                    returncode=0)
            with patch("source.release_inventory.shutil.which",
                       side_effect=lambda name: str(binary) if name == "ffmpeg" else None), \
                 patch("source.release_inventory.subprocess.run",
                       side_effect=[completed, build]) as run:
                records = tool_inventory()
        ffmpeg = records[0]
        self.assertEqual(ffmpeg["status"], "found")
        self.assertEqual(ffmpeg["sha256"], hashlib.sha256(b"sample executable").hexdigest())
        self.assertEqual(ffmpeg["version_output"], "ffmpeg version 7.0")
        self.assertIn("--enable-gpl", ffmpeg["build_configuration_output"])
        self.assertFalse(ffmpeg["nonfree_enabled"])
        self.assertEqual(run.call_args_list[1].args[0][-1], "-buildconf")
        self.assertTrue(all(item["status"] == "not_found" for item in records[1:]))

    def test_media_tool_options_and_whisper_version(self):
        version = SimpleNamespace(stdout="version 1", stderr="", returncode=0)
        config = SimpleNamespace(stdout="", stderr="configuration: --enable-gpl", returncode=0)
        with patch("source.release_inventory.shutil.which", return_value=__file__), \
             patch("source.release_inventory.subprocess.run",
                   side_effect=[version, config, version, config, version, version]) as run:
            records = tool_inventory()
        self.assertEqual([call.args[0][-1] for call in run.call_args_list],
                         ["-version", "-buildconf", "-version", "-buildconf",
                          "--version", "--version"])
        self.assertFalse(records[1]["nonfree_enabled"])
        self.assertFalse(inventory({}, None, [], tools=records)["issues"])

    def test_failed_or_unrecognized_build_is_not_a_clean_result(self):
        version = SimpleNamespace(stdout="version 1", stderr="", returncode=0)
        for code, output in [(1, "configuration: --enable-gpl"), (0, "banner only"), (0, "configuration:"), (0, "")]:
            with self.subTest(code=code, output=output):
                build = SimpleNamespace(stdout=output, stderr="", returncode=code)
                with patch("source.release_inventory.shutil.which",
                           side_effect=lambda name: __file__ if name == "ffprobe" else None), \
                     patch("source.release_inventory.subprocess.run", side_effect=[version, build]):
                    report = inventory({}, None, [])
                self.assertEqual(report["issues"], ["ffprobe: build configuration unavailable"])

    def test_media_tool_evidence_must_be_complete(self):
        record = {"name": "ffmpeg", "status": "found", "nonfree_enabled": False,
                  "version_exit_code": 1, "version_output": "error"}
        self.assertEqual(inventory({}, None, [], tools=[record])["issues"],
                         ["ffmpeg: binary hash unavailable", "ffmpeg: version unavailable"])
        self.assertFalse(inventory({}, None, [], tools=[
            {"name": "ffmpeg", "status": "not_found"}])["issues"])

    def test_external_tool_marks_nonfree_ffmpeg_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            binary = Path(tmp) / "ffmpeg"
            binary.write_bytes(b"sample executable")
            version = SimpleNamespace(stdout="ffmpeg version 7.0", stderr="", returncode=0)
            build = SimpleNamespace(stdout="configuration: --enable-nonfree", stderr="",
                                    returncode=0)
            with patch("source.release_inventory.shutil.which",
                       side_effect=lambda name: str(binary) if name == "ffmpeg" else None), \
                 patch("source.release_inventory.subprocess.run",
                       side_effect=[version, build]):
                records = tool_inventory()
        self.assertTrue(records[0]["nonfree_enabled"])
        self.assertEqual(inventory({}, None, [], tools=records)["issues"],
                         ["ffmpeg: --enable-nonfree detected"])


class NoticeTests(unittest.TestCase):
    def test_notice_files_are_present_and_indexed(self):
        from source.verify_notices import NOTICES, ROOT
        index = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
        for members in NOTICES.values():
            for relative in members.values():
                self.assertIn(f"(licenses/{relative})", index)
                self.assertTrue((ROOT / "licenses" / relative).read_bytes().strip())
