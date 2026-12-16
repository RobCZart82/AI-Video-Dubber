# SPDX-License-Identifier: GPL-3.0-or-later
"""Collect local release evidence without downloading or executing models."""
import argparse
import hashlib
from importlib import metadata
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys

ROOT = Path(__file__).parent
GROUPS = {"imre", "opus", "vad", "whisper", "sources"}
TOOLS = ("ffmpeg", "ffprobe", "whisper-cli", "whisper-vad-speech-segments")


def tool_inventory():
    """Record local runtime executables as release evidence, without requiring them."""
    result = []
    for name in TOOLS:
        found = shutil.which(name)
        if found is None:
            result.append({"name": name, "status": "not_found"})
            continue
        path = Path(found).resolve()
        record = {"name": name, "status": "found", "path": str(path)}
        try:
            record["size"] = path.stat().st_size
            checksum = hashlib.sha256()
            with path.open("rb") as stream:
                for part in iter(lambda: stream.read(1024 * 1024), b""):
                    checksum.update(part)
            record["sha256"] = checksum.hexdigest()
        except OSError as exc:
            record["inspection_error"] = str(exc)
        try:
            version = subprocess.run([str(path), "--version"], capture_output=True,
                                      text=True, timeout=10, check=False)
            output = (version.stdout + "\n" + version.stderr).strip()
            record["version_output"] = output[:4096] if output else None
            record["version_exit_code"] = version.returncode
        except (OSError, subprocess.TimeoutExpired) as exc:
            record["version_error"] = str(exc)
        if name == "ffmpeg":
            try:
                build = subprocess.run([str(path), "-buildconf"], capture_output=True,
                                       text=True, timeout=10, check=False)
                configuration = (build.stdout + "\n" + build.stderr).strip()
                record["build_configuration_output"] = configuration[:8192] or None
                record["build_configuration_exit_code"] = build.returncode
                record["nonfree_enabled"] = (
                    "--enable-nonfree" in configuration.split()
                    if build.returncode == 0 and configuration else None
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
                record["build_configuration_error"] = str(exc)
                record["nonfree_enabled"] = None
        result.append(record)
    return result


def inventory(entries, folder, packages, tools=None):
    assets = []
    issues = []
    for name, entry in sorted(entries.items()):
        group = name.split("/")[0]
        if group not in GROUPS:
            issues.append("Unreviewed group: " + group)
        state = "not_checked"
        if folder is not None:
            path = folder / name
            if not path.is_file():
                state = "missing"
            elif path.stat().st_size != entry["size"]:
                state = "wrong_size"
            else:
                checksum = hashlib.sha256()
                with path.open("rb") as stream:
                    for part in iter(lambda: stream.read(1024 * 1024), b""):
                        checksum.update(part)
                state = "verified" if checksum.hexdigest() == entry["sha256"] else "wrong_hash"
            if state != "verified":
                issues.append(f"{name}: {state}")
        assets.append(dict(entry, name=name, integrity=state))

    installed = []
    for package in packages:
        info = package.metadata
        license_id = info.get("License-Expression") or info.get("License")
        installed.append({
            "name": info["Name"], "version": package.version,
            "license_metadata": license_id if license_id and len(license_id) <= 150 else None,
            "notice_files": sorted(str(p) for p in package.files or ()
                                   if p.name.lower().startswith(("license", "copying", "notice"))),
        })
    return {"platform": platform.system(), "machine": platform.machine(),
            "python": platform.python_version(), "assets": assets,
            "packages": sorted(installed, key=lambda x: x["name"].casefold()),
            "external_tools": tool_inventory() if tools is None else tools,
            "issues": issues, "redistribution_review": "manual_review_required"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, help="Verify a complete offline archive")
    args = parser.parse_args()
    entries = json.loads((ROOT / "assets.json").read_text(encoding="utf-8"))
    report = inventory(entries, args.assets, metadata.distributions())
    print(json.dumps(report, indent=2))
    return int(bool(report["issues"]))


if __name__ == "__main__":
    sys.exit(main())
