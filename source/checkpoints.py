# SPDX-License-Identifier: GPL-3.0-or-later
"""Local stage checkpoints for long Simple Mode jobs."""
import hashlib
import importlib.metadata
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from .file_transfer import publish_output as transfer


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def runtime_fingerprint():
    """Return a stable hash of the runtimes that can change stage output."""
    runtime = {
        "python": sys.version,
        "packages": {},
        "executables": {},
    }
    if getattr(sys, "frozen", False):
        runtime["bundle_sha256"] = digest(Path(sys.executable))
    for package in ("piper-tts", "torch", "transformers", "numpy", "onnxruntime"):
        try:
            runtime["packages"][package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            runtime["packages"][package] = None

    for name in ("ffmpeg", "ffprobe", "whisper-cli",
                 "whisper-vad-speech-segments", "piper"):
        executable = shutil.which(name)
        if executable is None:
            runtime["executables"][name] = None
            continue
        try:
            flag = "-version" if name in ("ffmpeg", "ffprobe") else "--version"
            result = subprocess.run([executable, flag], capture_output=True,
                                    encoding="utf-8", errors="replace", timeout=10, check=False)
            version = (result.stdout + "\n" + result.stderr).strip()[:4096]
            runtime["executables"][name] = {
                "path": str(Path(executable).resolve()),
                "returncode": result.returncode,
                "version": version,
            }
        except (OSError, subprocess.TimeoutExpired) as exc:
            runtime["executables"][name] = {
                "path": str(Path(executable).resolve()),
                "error": type(exc).__name__,
            }
    encoded = json.dumps(runtime, sort_keys=True, ensure_ascii=True).encode("ascii")
    return hashlib.sha256(encoded).hexdigest()


class Checkpoints:
    def __init__(self, output, inputs, *, namespace=""):
        identity = hashlib.sha256()
        identity.update(namespace.encode("utf-8") + b"\0")
        for path in inputs:
            identity.update(str(path).encode("utf-8") + b"\0")
            identity.update(digest(path).encode("ascii"))
        self.folder = output.parent / (".avd-" + hashlib.sha256(
            output.name.encode("utf-8") + identity.digest()).hexdigest()[:32])
        self.folder.mkdir(mode=0o700, exist_ok=True)
        if self.folder.is_symlink():
            raise ValueError("Invalid checkpoint directory")
        self.chain = "v1"
        self.files = []

    def select(self, target):
        self.key = self.chain + "-" + target.name
        marker = self.folder / self.key
        self.files.append(marker)
        return marker

    def restore_pair(self, audio, report):
        """A missing or corrupt report invalidates the matching voice checkpoint."""
        chain = self.chain
        if not self.restore(audio):
            return False
        if self.restore(report):
            return True
        audio.unlink()
        self.chain = chain
        self.select(audio)
        return False

    def save_pair(self, audio, report):
        self.save(audio)
        self.select(report)
        self.save(report)

    def restore(self, target):
        marker = self.select(target)
        if not marker.is_file() or marker.is_symlink() or marker.stat().st_size != 64:
            return False
        checksum = marker.read_bytes().decode("ascii", errors="replace")
        if any(c not in "0123456789abcdef" for c in checksum):
            return False
        saved = self.folder / checksum
        self.files.append(saved)
        if not saved.is_file() or saved.is_symlink() or digest(saved) != checksum:
            return False
        transfer(saved, target)
        self.advance(checksum)
        return True

    def advance(self, checksum):
        self.chain = hashlib.sha256((self.key + checksum).encode()).hexdigest()

    def save(self, target):
        if not target.stat().st_size:
            raise ValueError("Empty stage output")
        checksum = digest(target)
        saved = self.folder / checksum
        with tempfile.TemporaryDirectory(dir=self.folder) as scratch:
            staged = Path(scratch) / "checkpoint.tmp"
            transfer(target, staged)
            staged.replace(saved)
            self.files.append(saved)
            staged.write_bytes(checksum.encode("ascii"))
            staged.replace(self.folder / self.key)
        self.advance(checksum)

    def cleanup(self):
        for path in self.files:
            path.unlink(missing_ok=True)
        try:
            self.folder.rmdir()
        except OSError:
            pass
