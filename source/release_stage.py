# SPDX-License-Identifier: GPL-3.0-or-later
"""Assemble local release files after checking their recorded source and checksums."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

from .release_source import COMMIT, digest_file, git, verify as verify_source
from .build_components import valid_components
from .version import candidate_version

PLATFORMS = {"macOS-arm64": ".pkg", "Windows-x64": ".exe"}


def source_state(root):
    try:
        commit = git(root, "rev-parse", "--verify", "HEAD^{commit}").decode().strip()
        status = git(root, "status", "--porcelain", "--untracked-files=normal")
        if COMMIT.fullmatch(commit):
            return {"commit": commit, "clean": not bool(status)}
    except (OSError, subprocess.SubprocessError, UnicodeError):
        pass
    return {"commit": None, "clean": False}


def stable_source(initial, current):
    return initial if initial == current else {"commit": initial["commit"], "clean": False}


def valid_source(state):
    return (isinstance(state, dict) and set(state) == {"commit", "clean"}
            and isinstance(state["clean"], bool)
            and (state["commit"] is None or isinstance(state["commit"], str)
                 and bool(COMMIT.fullmatch(state["commit"])))
            and (not state["clean"] or state["commit"] is not None))


def installer_name(version, platform):
    return f"AI-Video-Dubber-{version}-{platform}{PLATFORMS[platform]}"


def record_installer(artifact, metadata, current_source, checksum):
    """Record build observations. A changed checkout is marked unclean."""
    artifact = Path(artifact)
    source = stable_source(metadata["source"], current_source)
    components = metadata.get("components")
    if not valid_components(components, source):
        raise ValueError("Candidate component records must match the clean source commit")
    receipt = {"schema_version": 2, "version": metadata["version"], "platform": metadata["platform"],
               "candidate": metadata["candidate"], "source": source, "filename": artifact.name,
               "sha256": checksum, "components": components}
    path = artifact.with_name(artifact.name + ".build.json")
    path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return path


def verify_installer(artifact, version, platform, commit):
    artifact = Path(artifact)
    if artifact.name != installer_name(version, platform):
        raise ValueError(f"Unexpected {platform} installer name")
    checksum = digest_file(artifact)
    sidecar = artifact.with_name(artifact.name + ".sha256")
    if sidecar.read_text(encoding="ascii").strip() != f"{checksum}  {artifact.name}":
        raise ValueError(f"Installer checksum mismatch: {platform}")
    receipt = json.loads(artifact.with_name(artifact.name + ".build.json").read_text(encoding="utf-8"))
    source = {"commit": commit, "clean": True}
    components = receipt.get("components") if isinstance(receipt, dict) else None
    if not valid_components(components, source):
        raise ValueError(f"Installer build record mismatch: {platform}")
    expected = {"schema_version": 2, "version": version, "platform": platform, "candidate": True,
                "source": source, "filename": artifact.name, "sha256": checksum, "components": components}
    if receipt != expected:
        raise ValueError(f"Installer build record mismatch: {platform}")
    return receipt


def assemble(source, mac, windows, manual_en, manual_hu, notes, output):
    source, mac, windows, manual_en, manual_hu, notes, output = map(
        Path, (source, mac, windows, manual_en, manual_hu, notes, output))
    manifest = verify_source(source)
    version, commit = manifest["version"], manifest["commit"]
    candidate_version(version)
    if source.name != f"AI-Video-Dubber-{version}-source.zip":
        raise ValueError("Unexpected source archive name")
    if manifest.get("tag") != "v" + version:
        raise ValueError("The source archive must be built from the matching release tag")
    receipts = [verify_installer(mac, version, "macOS-arm64", commit),
                verify_installer(windows, version, "Windows-x64", commit)]
    for manual in (manual_en, manual_hu):
        with manual.open("rb") as stream:
            if stream.read(5) != b"%PDF-":
                raise ValueError(f"Expected a PDF manual: {manual.name}")
    if digest_file(manual_en) == digest_file(manual_hu):
        raise ValueError("The English and Hungarian manuals are identical")
    if not notes.read_text(encoding="utf-8").strip():
        raise ValueError("Release notes are empty")
    if output.exists() or not output.parent.is_dir():
        raise ValueError("Choose a new output directory in an existing folder")
    prefix = f"AI-Video-Dubber-{version}"
    inputs = [(source, source.name), (mac, mac.name), (windows, windows.name),
              (manual_en, prefix + "-Manual-EN.pdf"), (manual_hu, prefix + "-Manual-HU.pdf"),
              (notes, prefix + "-Release-Notes.md")]
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        staged = Path(temp) / "release"
        staged.mkdir()
        for path, name in inputs:
            shutil.copyfile(path, staged / name)
        for path in (source, mac, windows):
            sidecar = path.with_name(path.name + ".sha256")
            shutil.copyfile(sidecar, staged / sidecar.name)
        files = {path.name: digest_file(path) for path in sorted(staged.iterdir())}
        if verify_source(staged / source.name)["commit"] != commit:
            raise ValueError("Source archive changed during assembly")
        if any(files[receipt["filename"]] != receipt["sha256"] for receipt in receipts):
            raise ValueError("An installer changed during assembly")
        index = {"schema_version": 1, "version": version, "tag": manifest["tag"], "commit": commit,
                 "installers": receipts, "files": files, "review_required": True}
        (staged / "RELEASE-MANIFEST.json").write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
        files["RELEASE-MANIFEST.json"] = digest_file(staged / "RELEASE-MANIFEST.json")
        (staged / "SHA256SUMS").write_text("".join(f"{sha}  {name}\n" for name, sha in files.items()),
                                         encoding="ascii")
        if output.exists():
            raise FileExistsError(output)
        staged.rename(output)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "mac", "windows", "manual-en", "manual-hu", "notes", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    try:
        print(assemble(args.source, args.mac, args.windows, args.manual_en, args.manual_hu,
                       args.notes, args.output))
    except (OSError, ValueError, KeyError, subprocess.SubprocessError, zipfile.BadZipFile) as exc:
        parser.exit(1, f"Release assembly failed: {exc}\n")


if __name__ == "__main__":
    main()
