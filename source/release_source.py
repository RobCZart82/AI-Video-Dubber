# SPDX-License-Identifier: GPL-3.0-or-later
"""Build and verify a reproducible source ZIP from a Git commit."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import tempfile
import zipfile

VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z]+(?:[.-][0-9A-Za-z]+)*)?")
COMMIT = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
MANIFEST = "RELEASE-SOURCE.json"
CHUNK = 1024 * 1024


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], stderr=subprocess.PIPE)


def digest_file(path):
    checksum = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(CHUNK), b""):
            checksum.update(chunk)
    return checksum.hexdigest()


def prefix_for(version):
    if not VERSION.fullmatch(version):
        raise ValueError("Use a version such as 0.1.0-beta.1")
    return "AI-Video-Dubber-" + version + "/"


def valid_path(name):
    path = PurePosixPath(name)
    return bool(name and "\\" not in name and not path.is_absolute()
                and all(part not in ("", ".", "..") for part in name.split("/")))


def zip_info(name, timestamp, mode):
    info = zipfile.ZipInfo(name, timestamp)
    info.create_system = 3
    info.external_attr = (stat.S_IFREG | mode) << 16
    info.compress_type = zipfile.ZIP_DEFLATED
    return info


def build(repo, ref, version, output_dir, require_tag=False):
    """Archive only committed regular files. Never overwrite output files."""
    repo, output_dir = Path(repo), Path(output_dir)
    prefix = prefix_for(version)
    commit = git(repo, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()
    if not COMMIT.fullmatch(commit):
        raise ValueError("Could not resolve a commit")
    tag = None
    if require_tag:
        tag = "v" + version
        tagged = git(repo, "rev-parse", "--verify", "refs/tags/" + tag + "^{commit}").decode().strip()
        if tagged != commit:
            raise ValueError("The release tag does not point to the selected commit")
    epoch = int(git(repo, "show", "-s", "--format=%ct", commit).strip())
    date = datetime.fromtimestamp(epoch, timezone.utc)
    if not 1980 <= date.year <= 2107:
        raise ValueError("Commit date is outside the ZIP timestamp range")
    timestamp = (date.year, date.month, date.day, date.hour, date.minute, date.second)
    entries = []
    for record in git(repo, "ls-tree", "-r", "-z", "--full-tree", commit).split(b"\0"):
        if not record:
            continue
        metadata, raw_name = record.split(b"\t", 1)
        mode, kind, oid = metadata.decode("ascii").split()
        name = raw_name.decode("utf-8")
        if kind != "blob" or mode not in ("100644", "100755"):
            raise ValueError("Source archive requires regular files: " + name)
        if not valid_path(name) or name == MANIFEST:
            raise ValueError("Invalid or reserved source path: " + name)
        entries.append((name, int(mode, 8) & 0o777, oid))
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / ("AI-Video-Dubber-" + version + "-source.zip")
    checksum_path = target.with_name(target.name + ".sha256")
    if target.exists() or checksum_path.exists():
        raise FileExistsError("Choose an output directory without the existing archive or checksum")

    with tempfile.TemporaryDirectory(dir=output_dir) as temporary:
        staged = Path(temporary) / target.name
        files = []
        with subprocess.Popen(["git", "-C", str(repo), "cat-file", "--batch"],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE) as process:
            try:
                with zipfile.ZipFile(staged, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                    for name, mode, oid in sorted(entries):
                        process.stdin.write(oid.encode("ascii") + b"\n")
                        process.stdin.flush()
                        header = process.stdout.readline().decode("ascii").strip().split()
                        if len(header) != 3 or header[0] != oid or header[1] != "blob":
                            raise ValueError("Could not read Git blob for " + name)
                        size = remaining = int(header[2])
                        checksum = hashlib.sha256()
                        with archive.open(zip_info(prefix + name, timestamp, mode), "w") as out:
                            while remaining:
                                chunk = process.stdout.read(min(CHUNK, remaining))
                                if not chunk:
                                    raise ValueError("Incomplete Git blob for " + name)
                                out.write(chunk)
                                checksum.update(chunk)
                                remaining -= len(chunk)
                        if process.stdout.read(1) != b"\n":
                            raise ValueError("Invalid Git blob separator")
                        files.append({"path": name, "size": size, "mode": format(mode, "04o"),
                                      "sha256": checksum.hexdigest()})
                    manifest = {"schema_version": 1, "version": version, "commit": commit,
                                "tag": tag, "files": files}
                    archive.writestr(zip_info(prefix + MANIFEST, timestamp, 0o644),
                                     (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode())
                process.stdin.close()
                if process.wait() != 0:
                    raise ValueError("Git could not finish reading the source tree")
            finally:
                if process.poll() is None:
                    process.terminate()
                    process.wait()
        checksum = digest_file(staged)
        created = []
        try:
            with target.open("xb") as out:
                created.append(target)
                with staged.open("rb") as stream:
                    shutil.copyfileobj(stream, out, CHUNK)
            with checksum_path.open("x", encoding="ascii", newline="\n") as out:
                created.append(checksum_path)
                out.write(checksum + "  " + target.name + "\n")
        except Exception:
            for path in created:
                path.unlink(missing_ok=True)
            raise
    return target, checksum_path


def verify(archive_path):
    """Check the sidecar checksum and each archived file against its manifest."""
    archive_path = Path(archive_path)
    sidecar = archive_path.with_name(archive_path.name + ".sha256")
    expected = sidecar.read_text(encoding="ascii").strip()
    if expected != digest_file(archive_path) + "  " + archive_path.name:
        raise ValueError("Archive checksum does not match the sidecar")
    with zipfile.ZipFile(archive_path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError("Duplicate archive entry")
        manifests = [name for name in names if name.endswith("/" + MANIFEST)]
        if len(manifests) != 1:
            raise ValueError("Expected one source manifest")
        manifest = json.loads(archive.read(manifests[0]))
        if manifest.get("schema_version") != 1 or not COMMIT.fullmatch(manifest.get("commit", "")):
            raise ValueError("Invalid source manifest")
        prefix = prefix_for(manifest["version"])
        if manifest.get("tag") not in (None, "v" + manifest["version"]):
            raise ValueError("Invalid release tag in manifest")
        if manifests[0] != prefix + MANIFEST:
            raise ValueError("Unexpected manifest location")
        expected_names = {prefix + MANIFEST}
        for entry in manifest["files"]:
            name = entry["path"]
            if not valid_path(name) or name == MANIFEST or prefix + name in expected_names:
                raise ValueError("Invalid or duplicate manifest path")
            full_name = prefix + name
            expected_names.add(full_name)
            info = archive.getinfo(full_name)
            if (not stat.S_ISREG(info.external_attr >> 16) or info.file_size != entry["size"]
                    or format((info.external_attr >> 16) & 0o777, "04o") != entry["mode"]):
                raise ValueError("File metadata mismatch: " + name)
            checksum = hashlib.sha256()
            with archive.open(info) as stream:
                for chunk in iter(lambda: stream.read(CHUNK), b""):
                    checksum.update(chunk)
            if checksum.hexdigest() != entry["sha256"]:
                raise ValueError("File checksum mismatch: " + name)
        if set(names) != expected_names:
            raise ValueError("Archive contains unlisted files")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("build")
    create.add_argument("--repo", type=Path, default=Path("."))
    create.add_argument("--ref", required=True, help="Commit, branch or tag to archive")
    create.add_argument("--version", required=True)
    create.add_argument("--output-dir", required=True, type=Path)
    create.add_argument("--require-tag", action="store_true", help="Require matching vVERSION tag")
    check = commands.add_parser("verify")
    check.add_argument("archive", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "build":
            for path in build(args.repo, args.ref, args.version, args.output_dir, args.require_tag):
                print(path)
        else:
            manifest = verify(args.archive)
            print("Verified source archive for " + manifest["commit"])
    except (OSError, ValueError, KeyError, subprocess.SubprocessError, zipfile.BadZipFile) as exc:
        parser.exit(1, f"Source archive failed: {exc}\n")


if __name__ == "__main__":
    main()
