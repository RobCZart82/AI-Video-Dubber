# SPDX-License-Identifier: GPL-3.0-or-later
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from source.release_source import build, digest_file, verify
from source.release_stage import (assemble, installer_name, record_installer, source_state,
                                  stable_source, verify_installer)


@unittest.skipUnless(shutil.which("git"), "Git is required")
class ReleaseStageTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.git("init", "-q")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "core.autocrlf", "false")
        (self.repo / "app.txt").write_text("app", encoding="utf-8")
        self.git("add", ".")
        self.git("commit", "-qm", "Initial")
        self.version = "0.1.0-beta.1"
        self.git("tag", "v" + self.version)
        self.source, _ = build(self.repo, "HEAD", self.version, self.root / "inputs", require_tag=True)
        self.commit = verify(self.source)["commit"]
        state = source_state(self.repo)
        self.components = {"worker": {"schema_version": 1, "source": state, "tree_sha256": "a" * 64},
                           "tools": {"tree_sha256": "b" * 64}}
        self.installers = []
        for platform in ("macOS-arm64", "Windows-x64"):
            path = self.source.parent / installer_name(self.version, platform)
            path.write_bytes(("fixture " + platform).encode())
            checksum = digest_file(path)
            path.with_name(path.name + ".sha256").write_text(f"{checksum}  {path.name}\n", encoding="ascii")
            metadata = {"version": self.version, "platform": platform, "candidate": True,
                        "source": state, "components": self.components}
            record_installer(path, metadata, source_state(self.repo), checksum)
            self.installers.append(path)
        self.en, self.hu, self.notes = (self.root / name for name in ("en.pdf", "hu.pdf", "notes.md"))
        self.en.write_bytes(b"%PDF-1.4\nEnglish")
        self.hu.write_bytes(b"%PDF-1.4\nHungarian")
        self.notes.write_text("Release notes\n", encoding="utf-8")
        self.output = self.root / "release"

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], stderr=subprocess.PIPE)

    def assemble(self):
        return assemble(self.source, *self.installers, self.en, self.hu, self.notes, self.output)

    def test_complete_assembly_and_checksums(self):
        self.assertEqual(self.assemble(), self.output)
        index = json.loads((self.output / "RELEASE-MANIFEST.json").read_text(encoding="utf-8"))
        self.assertEqual(index["commit"], self.commit)
        self.assertTrue(index["review_required"])
        for line in (self.output / "SHA256SUMS").read_text(encoding="ascii").splitlines():
            checksum, name = line.split("  ", 1)
            self.assertEqual(digest_file(self.output / name), checksum)
        self.assertEqual(verify(self.output / self.source.name)["commit"], self.commit)
        with self.assertRaises(ValueError):
            self.assemble()

    def test_dirty_or_different_commit_is_rejected(self):
        path = self.installers[0].with_name(self.installers[0].name + ".build.json")
        receipt = json.loads(path.read_text(encoding="utf-8"))
        receipt["source"]["clean"] = False
        path.write_text(json.dumps(receipt), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "build record"):
            self.assemble()
        self.assertFalse(self.output.exists())
        receipt["source"] = {"commit": "0" * 40, "clean": True}
        path.write_text(json.dumps(receipt), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "build record"):
            self.assemble()

    def test_changed_installer_and_untagged_source_are_rejected(self):
        self.installers[0].write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "checksum"):
            self.assemble()
        self.assertFalse(self.output.exists())
        self.source, _ = build(self.repo, "HEAD", self.version, self.root / "untagged")
        with self.assertRaisesRegex(ValueError, "matching release tag"):
            self.assemble()

    def test_source_changes_are_recorded(self):
        initial = source_state(self.repo)
        self.assertTrue(initial["clean"])
        (self.repo / "new.txt").write_text("new", encoding="utf-8")
        current = source_state(self.repo)
        self.assertFalse(current["clean"])
        self.assertFalse(stable_source(initial, current)["clean"])
        artifact = self.installers[0]
        metadata = {"version": self.version, "platform": "macOS-arm64", "candidate": True,
                    "source": initial, "components": self.components}
        with self.assertRaisesRegex(ValueError, "clean source"):
            record_installer(artifact, metadata, current, digest_file(artifact))
        receipt = artifact.with_name(artifact.name + ".build.json")
        data = json.loads(receipt.read_text(encoding="utf-8"))
        data["components"]["worker"]["source"]["clean"] = False
        receipt.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "build record"):
            verify_installer(artifact, self.version, "macOS-arm64", self.commit)

    def test_invalid_manual_does_not_create_output(self):
        self.hu.write_bytes(b"not a PDF")
        with self.assertRaisesRegex(ValueError, "PDF"):
            self.assemble()
        self.assertFalse(self.output.exists())
        self.hu.write_bytes(self.en.read_bytes())
        with self.assertRaisesRegex(ValueError, "identical"):
            self.assemble()
