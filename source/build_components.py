# SPDX-License-Identifier: GPL-3.0-or-later
"""Record the exact local worker and media-tool inputs to a candidate build."""

import hashlib
import json
from pathlib import Path
import re

from .release_source import digest_file

SHA256 = re.compile(r"[0-9a-f]{64}")


def tree_digest(folder):
    folder = Path(folder).resolve(strict=True)
    if not folder.is_dir():
        raise ValueError(f"Expected a component directory: {folder}")
    entries = []
    for path in sorted(folder.rglob("*")):
        name = path.relative_to(folder).as_posix()
        if path.is_symlink():
            target = path.resolve(strict=True)
            if not target.is_relative_to(folder):
                raise ValueError(f"Component link leaves its directory: {name}")
            entries.append([name, "link", path.readlink().as_posix()])
        elif path.is_file():
            stat = path.stat()
            entries.append([name, "file", stat.st_size, stat.st_mode & 0o111, digest_file(path)])
    if not entries:
        raise ValueError("The component directory is empty")
    data = json.dumps(entries, ensure_ascii=True, separators=(",", ":")).encode("ascii")
    return hashlib.sha256(data).hexdigest()


def worker_record_path(worker):
    worker = Path(worker)
    return worker.with_name(worker.name + ".build.json")


def worker_record(worker, source):
    return {"schema_version": 1, "source": source, "tree_sha256": tree_digest(worker)}


def valid_components(components, source):
    if (not isinstance(source, dict) or source.get("clean") is not True
            or not isinstance(source.get("commit"), str)
            or not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", source["commit"])
            or set(source) != {"commit", "clean"}):
        return False
    if not isinstance(components, dict) or set(components) != {"worker", "tools"}:
        return False
    worker, tools = components["worker"], components["tools"]
    return (isinstance(worker, dict) and set(worker) == {"schema_version", "source", "tree_sha256"}
            and worker["schema_version"] == 1 and worker["source"] == source
            and isinstance(worker["tree_sha256"], str) and bool(SHA256.fullmatch(worker["tree_sha256"]))
            and isinstance(tools, dict) and set(tools) == {"tree_sha256"}
            and isinstance(tools["tree_sha256"], str) and bool(SHA256.fullmatch(tools["tree_sha256"])))


def candidate_components(worker, tools, source):
    path = worker_record_path(worker)
    record = json.loads(path.read_text(encoding="utf-8"))
    components = {"worker": record, "tools": {"tree_sha256": tree_digest(tools)}}
    if not valid_components(components, source):
        raise ValueError("Build the worker from the same clean source commit as the candidate")
    if record != worker_record(worker, source):
        raise ValueError("The worker files differ from their build record")
    return components
