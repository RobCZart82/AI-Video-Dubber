# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the native preview installer using the completed preview's version."""
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from source.version import candidate_version, version_number
from source.build_components import valid_components
from source.release_source import digest_file
from source.release_stage import installer_name, record_installer, source_state, valid_source


def native_platform():
    machine = platform.machine().lower()
    if sys.platform == "darwin" and machine == "arm64":
        return "macOS-arm64"
    if sys.platform == "win32" and machine in ("amd64", "x86_64"):
        return "Windows-x64"
    raise ValueError("Expected native Apple Silicon or Windows x64")


def installer_command(root, metadata, target, env):
    fields = {"version", "platform", "bundled", "candidate", "source"}
    if isinstance(metadata, dict) and metadata.get("candidate") is True:
        fields.add("components")
    if (not isinstance(metadata, dict) or set(metadata) != fields
            or metadata["platform"] != target or not isinstance(metadata["bundled"], bool)
            or not isinstance(metadata["candidate"], bool)
            or not valid_source(metadata["source"])
            or (metadata["candidate"] and not metadata["bundled"])):
        raise ValueError("Preview metadata does not match this platform")
    if metadata["candidate"] and not valid_components(metadata["components"], metadata["source"]):
        raise ValueError("Candidate component records do not match the clean source")
    number = (candidate_version if metadata["candidate"] else version_number)(metadata["version"])
    env = dict(env, AVD_BUILD_VERSION=metadata["version"], AVD_VERSION_NUMBER=number,
               AVD_INSTALLER_CANDIDATE="1" if metadata["candidate"] else "0")
    if target == "macOS-arm64":
        app = root / "dist/AI Video Dubber.app"
        command = ["bash", str(root / "packaging/mac.sh")]
    elif target == "Windows-x64":
        app = root / "dist/AI Video Dubber/AI Video Dubber.exe"
        program_files = next((value for key, value in env.items()
                              if key.casefold() == "programfiles(x86)"), None)
        compiler = (Path(program_files) / "Inno Setup 6/ISCC.exe" if program_files else None)
        if not compiler or not compiler.is_file():
            compiler = shutil.which("ISCC.exe")
        if not compiler:
            raise ValueError("Inno Setup 6 compiler was not found")
        command = [str(compiler), str(root / "packaging/windows.iss")]
    else:
        raise ValueError("Unknown native platform")
    if not app.exists():
        raise ValueError("Build the native preview first")
    return command, env


def installer_path(root, metadata):
    version, target = metadata["version"], metadata["platform"]
    if metadata["candidate"]:
        return root / "dist" / installer_name(version, target)
    name = "AI-Video-Dubber-Preview-arm64.pkg" if target == "macOS-arm64" else "AI-Video-Dubber-Preview-x64.exe"
    return root / "dist" / name


def main():
    try:
        metadata = json.loads((ROOT / "dist/native-preview.json").read_text(encoding="utf-8"))
        command, env = installer_command(ROOT, metadata, native_platform(), os.environ)
        subprocess.run(command, cwd=ROOT, env=env, check=True)
        artifact = installer_path(ROOT, metadata)
        checksum = digest_file(artifact)
        artifact.with_name(artifact.name + ".sha256").write_text(
            f"{checksum}  {artifact.name}\n", encoding="ascii")
        if metadata["candidate"]:
            record_installer(artifact, metadata, source_state(ROOT), checksum)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise SystemExit(f"Installer build failed: {exc}") from exc


if __name__ == "__main__":
    main()
