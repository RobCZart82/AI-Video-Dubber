# SPDX-License-Identifier: GPL-3.0-or-later
import importlib.util
from pathlib import Path
import tempfile
import unittest

DOCS_AVAILABLE = all(importlib.util.find_spec(name) for name in ("reportlab", "markdown_it", "pypdf"))


@unittest.skipUnless(DOCS_AVAILABLE, "Install requirements-docs.txt to check manual PDFs")
class ManualPdfTests(unittest.TestCase):
    def test_committed_manuals_are_current_and_readable(self):
        from pypdf import PdfReader
        from source.manual_pdf import MANUALS, check
        for language, (source, filename, _, _) in MANUALS.items():
            with self.subTest(language=language):
                output = source.parent / filename
                check(source, output)
                pdf = PdfReader(str(output))
                text = "\n".join(page.extract_text() for page in pdf.pages)
                self.assertIn("AI Video Dubber", text)
                if language == "HU":
                    self.assertIn("ő", text)
                else:
                    self.assertIn("User manual", text)
                self.assertIn("Bitstream", text)
                self.assertTrue(any(page.get("/Annots") for page in pdf.pages))
                images = [item.get_object() for page in pdf.pages
                          for item in (page["/Resources"].get("/XObject") or {}).values()]
                self.assertTrue(any(item.get("/Subtype") == "/Image" for item in images))

    def test_build_is_repeatable_and_detects_stale_source(self):
        from source.manual_pdf import MANUALS, build, check
        source = MANUALS["HU"][0]
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            first, second = root / "first.pdf", root / "second.pdf"
            build(source, first, "HU")
            build(source, second, "HU")
            self.assertEqual(first.read_bytes(), second.read_bytes())
            check(source, first)
            changed = root / "changed.md"
            changed.write_text(source.read_text(encoding="utf-8") + "\nUpdated.\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "stale"):
                check(changed, first)

    def test_candidate_manual_uses_version_and_tagged_links(self):
        from pypdf import PdfReader
        from source.manual_pdf import MANUALS, build, check, fingerprint
        source = MANUALS["HU"][0]
        version = "0.1.0-beta.1"
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "candidate.pdf"
            build(source, output, "HU", version)
            check(source, output, version)
            self.assertNotEqual(fingerprint(source), fingerprint(source, version))
            with self.assertRaisesRegex(ValueError, "stale"):
                check(source, output, "0.1.0-beta.2")
            with self.assertRaisesRegex(ValueError, "non-development"):
                fingerprint(source, "0.1.10-dev")
            pdf = PdfReader(str(output))
            self.assertIn(version, "\n".join(page.extract_text() for page in pdf.pages))
            urls = []
            for page in pdf.pages:
                for annotation in page.get("/Annots", []):
                    action = annotation.get_object().get("/A") or {}
                    if action.get("/URI"):
                        urls.append(action["/URI"])
            self.assertTrue(any("/blob/v0.1.0-beta.1/" in url for url in urls))
