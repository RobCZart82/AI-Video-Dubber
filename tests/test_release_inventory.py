# SPDX-License-Identifier: GPL-3.0-or-later
import hashlib
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

from source.release_inventory import inventory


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
                report = inventory(entries, root, [])
                self.assertEqual(report["assets"][0]["integrity"], state)
                self.assertEqual(bool(report["issues"]), state != "verified")
                self.assertEqual(report["redistribution_review"], "manual_review_required")

    def test_unknown_group_and_metadata(self):
        package = SimpleNamespace(metadata={"Name": "demo", "License-Expression": "MIT"},
                                  version="1", files=[Path("demo/LICENSE.txt")])
        report = inventory({"new/model": {}}, None, [package])
        self.assertTrue(report["issues"])
        self.assertEqual(report["assets"][0]["integrity"], "not_checked")
        self.assertEqual(report["packages"][0]["notice_files"], ["demo/LICENSE.txt"])


class NoticeTests(unittest.TestCase):
    def test_notice_files_are_present_and_indexed(self):
        from source.verify_notices import NOTICES, ROOT
        index = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
        for members in NOTICES.values():
            for relative in members.values():
                self.assertIn(f"(licenses/{relative})", index)
                self.assertTrue((ROOT / "licenses" / relative).read_bytes().strip())
