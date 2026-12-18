# SPDX-License-Identifier: GPL-3.0-or-later
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import unittest
import zipfile

from source.release_source import MANIFEST, build, digest_file, verify


@unittest.skipUnless(shutil.which("git"), "Git is required")
class ReleaseSourceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.git("init", "-q")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "core.autocrlf", "false")
        (self.repo / "script.py").write_text("print('hello')\n", encoding="utf-8")
        (self.repo / "data.bin").write_bytes(bytes(range(256)))
        self.git("add", ".")
        self.git("commit", "-qm", "Initial")
        self.commit = self.git("rev-parse", "HEAD").strip()

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], text=True,
                                       stderr=subprocess.PIPE)

    def test_committed_tree_is_repeatable_and_excludes_working_files(self):
        (self.repo / "script.py").write_text("uncommitted", encoding="utf-8")
        (self.repo / "private.txt").write_text("private", encoding="utf-8")
        first, _ = build(self.repo, "HEAD", "0.1.0-beta.1", self.root / "one")
        second, _ = build(self.repo, self.commit, "0.1.0-beta.1", self.root / "two")
        self.assertEqual(first.read_bytes(), second.read_bytes())
        manifest = verify(first)
        self.assertEqual(manifest["commit"], self.commit)
        self.assertIsNone(manifest["tag"])
        self.assertEqual({f["path"] for f in manifest["files"]}, {"script.py", "data.bin"})
        with zipfile.ZipFile(first) as archive:
            prefix = "AI-Video-Dubber-0.1.0-beta.1/"
            self.assertEqual(archive.read(prefix + "script.py"), b"print('hello')\n")
            self.assertIn(prefix + MANIFEST, archive.namelist())
            self.assertTrue(all(stat.S_ISREG(info.external_attr >> 16) for info in archive.infolist()))

    def test_matching_tag_is_required_for_release_build(self):
        self.git("tag", "v0.1.0-beta.1")
        target, _ = build(self.repo, "HEAD", "0.1.0-beta.1", self.root / "out", require_tag=True)
        self.assertEqual(verify(target)["tag"], "v0.1.0-beta.1")
        (self.repo / "next.txt").write_text("next", encoding="utf-8")
        self.git("add", ".")
        self.git("commit", "-qm", "Next")
        with self.assertRaisesRegex(ValueError, "tag does not point"):
            build(self.repo, "HEAD", "0.1.0-beta.1", self.root / "other", require_tag=True)
        self.assertFalse((self.root / "other").exists())

    def test_no_overwrite_and_invalid_version(self):
        target, sidecar = build(self.repo, "HEAD", "0.1.0", self.root / "out")
        original = target.read_bytes(), sidecar.read_bytes()
        with self.assertRaises(FileExistsError):
            build(self.repo, "HEAD", "0.1.0", self.root / "out")
        self.assertEqual(original, (target.read_bytes(), sidecar.read_bytes()))
        with self.assertRaises(ValueError):
            build(self.repo, "HEAD", "../bad", self.root / "bad")

    def test_checksum_and_manifest_detect_changed_content(self):
        target, sidecar = build(self.repo, "HEAD", "0.1.0", self.root / "out")
        sidecar.write_text("wrong", encoding="ascii")
        with self.assertRaisesRegex(ValueError, "sidecar"):
            verify(target)
        with zipfile.ZipFile(target) as archive:
            contents = [(info, archive.read(info)) for info in archive.infolist()]
        with zipfile.ZipFile(target, "w") as archive:
            for info, data in contents:
                if info.filename.endswith("/script.py"):
                    data = data.replace(b"hello", b"world")
                archive.writestr(info, data)
        sidecar.write_text(digest_file(target) + "  " + target.name + "\n", encoding="ascii")
        with self.assertRaisesRegex(ValueError, "checksum mismatch"):
            verify(target)

    @unittest.skipIf(os.name == "nt", "Creating symbolic links may require extra permissions")
    def test_non_regular_files_are_rejected(self):
        (self.repo / "link").symlink_to("script.py")
        self.git("add", "link")
        self.git("commit", "-qm", "Add link")
        with self.assertRaisesRegex(ValueError, "regular files"):
            build(self.repo, "HEAD", "0.1.0", self.root / "out")
