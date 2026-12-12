# SPDX-License-Identifier: GPL-3.0-or-later
"""Regression checks for package layout, CLI entry points and documentation links."""
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit
from unittest.mock import patch

from source import assets, model_setup

ROOT = Path(__file__).resolve().parents[1]


class LayoutTests(unittest.TestCase):
    def test_cli_entry_points(self):
        for module in ("assets", "dub", "translate", "model_setup", "pipeline",
                       "translation_review", "audio_quality"):
            with self.subTest(module=module):
                result = subprocess.run([sys.executable, "-m", f"source.{module}", "--help"],
                                        cwd=ROOT, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("usage:", result.stdout)

    def test_shared_manifest(self):
        manifest = json.loads((ROOT / "source/assets.json").read_text(encoding="utf-8"))
        self.assertIn("vad/ggml-silero-v5.1.2.bin", manifest)
        with patch.object(assets, "prepare_assets") as prepare, \
                patch.object(sys, "argv", ["assets", "verify", "assets"]):
            assets.main()
            self.assertEqual(prepare.call_args.args[2], manifest)
        with patch.object(model_setup, "prepare_assets") as prepare, \
                patch.object(model_setup, "prepare_mrx"), \
                patch.object(sys, "argv", ["model_setup", "assets", "mrx", "--offline"]):
            model_setup.main()
            self.assertEqual(prepare.call_args.args[2], manifest)

    def test_relative_markdown_links(self):
        for path in [ROOT / "README.md", *ROOT.glob("docs/**/*.md"),
                     *ROOT.glob("source/*.md"), *ROOT.glob("archive/*.md")]:
            for target in re.findall(r"\]\(([^)\s]+)\)", path.read_text(encoding="utf-8")):
                url = urlsplit(target)
                if url.scheme or url.netloc or not url.path:
                    continue
                with self.subTest(document=path.relative_to(ROOT), target=target):
                    self.assertTrue((path.parent / unquote(url.path)).exists())
