# SPDX-License-Identifier: GPL-3.0-or-later
import tempfile
import unittest
from pathlib import Path

from source.release_inventory import bundle_inventory
from source.installed_files import compare_installation


class InstalledFilesTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "app").write_bytes(b"app")
        (self.root / "plugins").mkdir()
        (self.root / "plugins/audio").write_bytes(b"abc")
        self.records, _ = bundle_inventory(self.root)

    def test_same_size_change_missing_and_extra(self):
        self.assertEqual(compare_installation(self.records, self.root), [])
        (self.root / "app").unlink()
        (self.root / "plugins/audio").write_bytes(b"abd")
        (self.root / "extra").touch()
        self.assertEqual(compare_installation(self.records, self.root), [
            "missing: app", "unexpected: extra", "changed: plugins/audio"])

    def test_only_inno_root_files_are_allowed_on_windows(self):
        for name in ("unins000.dat", "unins000.exe", "plugins/unins000.exe"):
            (self.root / name).touch()
        self.assertEqual(len(compare_installation(self.records, self.root)), 3)
        self.assertEqual(compare_installation(self.records, self.root, windows=True),
                         ["unexpected: plugins/unins000.exe"])

    def test_retargeted_link(self):
        link = self.root / "alias"
        try:
            link.symlink_to("app")
        except OSError as exc:
            self.skipTest(str(exc))
        records, _ = bundle_inventory(self.root)
        link.unlink()
        link.symlink_to("plugins/audio")
        self.assertEqual(compare_installation(records, self.root), ["changed: alias"])

    def test_bad_inventory_cannot_pass(self):
        for records in ([], self.records * 2, [{"path": "app", "status": "inspection_error"}]):
            with self.subTest(records=records):
                self.assertTrue(compare_installation(records, self.root))
