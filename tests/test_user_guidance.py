# SPDX-License-Identifier: GPL-3.0-or-later
"""Check links and draft status of the bilingual beta guidance."""
from pathlib import Path
import re
import unittest

USER_DOCS = Path(__file__).resolve().parents[1] / "docs/user"


class UserGuidanceTests(unittest.TestCase):
    def test_local_links_resolve(self):
        for kind in ("RELEASE_NOTES", "TROUBLESHOOTING"):
            for language in ("EN", "HU"):
                document = USER_DOCS / f"{kind}_{language}.md"
                text = document.read_text(encoding="utf-8")
                for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", text):
                    if "://" in target:
                        continue
                    with self.subTest(document=document.name, target=target):
                        self.assertTrue((document.parent / target.split("#", 1)[0]).is_file())

    def test_release_notes_remain_drafts(self):
        for language, marker in (("EN", "Draft"), ("HU", "tervezete")):
            text = (USER_DOCS / f"RELEASE_NOTES_{language}.md").read_text(encoding="utf-8")
            self.assertIn("0.1.0-beta.1", text)
            self.assertIn(marker, text)
