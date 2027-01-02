# SPDX-License-Identifier: GPL-3.0-or-later
import contextlib
import io
import re
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from source import pipeline

DOCS = Path(__file__).resolve().parents[1] / "docs" / "development"


class BetaDocsTests(unittest.TestCase):
    def test_dynamic_levels_in_guides_and_rendered_help(self):
        for name in ("AUDIO_PRESERVATION.md", "GUIDE_HU.md", "BETA_ROADMAP_HU.md"):
            with self.subTest(name=name):
                guide = (DOCS / name).read_text(encoding="utf-8")
                self.assertIn("10–15%", guide)
                self.assertIn("12,5%", guide)
                self.assertNotRegex(guide, r"10[–-]20%")
        output = io.StringIO()
        with patch.object(sys, "argv", ["pipeline", "--help"]), contextlib.redirect_stdout(output):
            with self.assertRaises(SystemExit) as result:
                pipeline.main()
        self.assertEqual(result.exception.code, 0)
        self.assertIn("10–15%", output.getvalue())
        self.assertIn("12.5%", output.getvalue())

    def test_roadmap_links_and_tasks(self):
        name = "BETA_ROADMAP_HU.md"
        roadmap = (DOCS / name).read_text(encoding="utf-8")
        for number in range(49, 55):
            self.assertIn(f"AVD-{number:03d}", roadmap)
        for guide in ("DEVELOPMENT.md", "BETA_ENGINE_HU.md"):
            self.assertIn(f"]({name})", (DOCS / guide).read_text(encoding="utf-8"))
        for link in re.findall(r"\]\(([^)]+\.md)\)", roadmap):
            self.assertTrue((DOCS / link).is_file(), link)
