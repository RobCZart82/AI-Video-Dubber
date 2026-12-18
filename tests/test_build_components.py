# SPDX-License-Identifier: GPL-3.0-or-later
import json
import os
from pathlib import Path
import tempfile
import unittest

from source.build_components import candidate_components, tree_digest, valid_components, worker_record, worker_record_path


class BuildComponentTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.worker, self.tools = self.root / "worker", self.root / "tools"
        self.worker.mkdir()
        self.tools.mkdir()
        (self.worker / "worker.bin").write_bytes(b"worker")
        (self.tools / "tool.bin").write_bytes(b"tool")
        self.source = {"commit": "a" * 40, "clean": True}
        self.record = worker_record(self.worker, self.source)
        worker_record_path(self.worker).write_text(json.dumps(self.record), encoding="utf-8")

    def test_candidate_tracks_inputs_and_requires_matching_worker(self):
        components = candidate_components(self.worker, self.tools, self.source)
        self.assertTrue(valid_components(components, self.source))
        (self.tools / "tool.bin").write_bytes(b"changed tool")
        self.assertNotEqual(candidate_components(self.worker, self.tools, self.source), components)
        (self.worker / "worker.bin").write_bytes(b"changed worker")
        with self.assertRaisesRegex(ValueError, "worker files"):
            candidate_components(self.worker, self.tools, self.source)
        with self.assertRaisesRegex(ValueError, "same clean source"):
            candidate_components(self.worker, self.tools, {"commit": "b" * 40, "clean": True})

    def test_dirty_and_incomplete_records_are_rejected(self):
        components = candidate_components(self.worker, self.tools, self.source)
        self.assertFalse(valid_components(components, dict(self.source, clean=False)))
        self.assertFalse(valid_components({"worker": self.record}, self.source))
        components["tools"]["tree_sha256"] = "invalid"
        self.assertFalse(valid_components(components, self.source))
        worker_record_path(self.worker).unlink()
        with self.assertRaises(FileNotFoundError):
            candidate_components(self.worker, self.tools, self.source)

    @unittest.skipIf(os.name == "nt", "Creating symlinks may require Windows privileges")
    def test_links_must_stay_inside_component(self):
        before = tree_digest(self.worker)
        link = self.worker / "link"
        link.symlink_to("worker.bin")
        self.assertNotEqual(tree_digest(self.worker), before)
        link.unlink()
        link.symlink_to(self.tools / "tool.bin")
        with self.assertRaisesRegex(ValueError, "leaves"):
            tree_digest(self.worker)
