# SPDX-License-Identifier: GPL-3.0-or-later
"""Collect local release evidence without downloading or executing models."""
import argparse
import hashlib
from importlib import metadata
import json
from pathlib import Path
import platform
import shutil
import stat
import subprocess
import sys

ROOT = Path(__file__).parent
GROUPS = {"imre", "opus", "vad", "whisper", "sources"}
MEDIA_TOOLS = ("ffmpeg", "ffprobe")
TOOLS = (*MEDIA_TOOLS, "whisper-cli", "whisper-vad-speech-segments")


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
            option = "-version" if name in MEDIA_TOOLS else "--version"
            version = subprocess.run([str(path), option], capture_output=True,
                                      text=True, timeout=10, check=False)
            output = (version.stdout + "\n" + version.stderr).strip()
            record["version_output"] = output[:4096] if output else None
            record["version_exit_code"] = version.returncode
        except (OSError, subprocess.TimeoutExpired) as exc:
            record["version_error"] = str(exc)
        if name in MEDIA_TOOLS:
            try:
                build = subprocess.run([str(path), "-buildconf"], capture_output=True,
                                       text=True, timeout=10, check=False)
                configuration = (build.stdout + "\n" + build.stderr).strip()
                record["build_configuration_output"] = configuration[:8192] or None
                record["build_configuration_exit_code"] = build.returncode
                options = configuration.partition("configuration:")[2].split()
                record["nonfree_enabled"] = (
                    "--enable-nonfree" in configuration.split()
                    if build.returncode == 0 and any(opt.startswith("--") for opt in options)
                    else None
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
                record["build_configuration_error"] = str(exc)
                record["nonfree_enabled"] = None
        result.append(record)
    return result


def bundle_inventory(folder):
    """Fingerprint every regular file in an expanded installer staging tree."""
    files = []
    issues = []
    if folder is None:
        return files, issues
    folder = Path(folder)
    if not folder.is_dir():
        return files, [f"Bundle path is not a directory: {folder}"]
    pending = [folder]
    regular_files = 0
    while pending:
        path = pending.pop()
        record = {"path": path.relative_to(folder).as_posix()}
        try:
            info = path.lstat()
            junction = (sys.platform == "win32" and
                        info.st_reparse_tag == stat.IO_REPARSE_TAG_MOUNT_POINT)
            if stat.S_ISLNK(info.st_mode) or junction:
                record.update(status="symlink", target=path.readlink().as_posix())
                files.append(record)
                continue
            if stat.S_ISDIR(info.st_mode):
                pending.extend(sorted(path.iterdir(), reverse=True))
                continue
            if not stat.S_ISREG(info.st_mode):
                continue
            regular_files += 1
            record["size"] = info.st_size
            checksum = hashlib.sha256()
            with path.open("rb") as stream:
                for part in iter(lambda: stream.read(1024 * 1024), b""):
                    checksum.update(part)
            record.update(status="hashed", sha256=checksum.hexdigest())
        except OSError as exc:
            record.update(status="inspection_error", inspection_error=exc.strerror or type(exc).__name__)
            issues.append(f"{record['path']}: bundle inspection failed")
        files.append(record)
    if not regular_files and not issues:
        issues.append("Bundle contains no regular files")
    return files, issues


def compare_media_tools(files, tools):
    """Match staged binaries to inspected tools without executing staged code."""
    hashes = {tool["name"]: tool.get("sha256") for tool in tools
              if tool["name"] in MEDIA_TOOLS and tool["status"] == "found"}
    issues = []
    for item in files:
        path = item["path"]
        name = Path(path).name.casefold().removesuffix(".exe")
        if name not in MEDIA_TOOLS:
            continue
        if item["status"] == "symlink":
            issues.append(f"{path}: media tool link requires review")
        elif item["status"] == "hashed":
            expected = hashes.get(name)
            item["tool_hash_match"] = item["sha256"] == expected if expected else None
            if not expected:
                issues.append(f"{path}: no inspected {name} hash")
            elif not item["tool_hash_match"]:
                issues.append(f"{path}: differs from inspected {name}")
    return issues


def inventory(entries, folder, packages, tools=None, bundle=None):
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
        usable_license = bool(license_id and license_id.strip().upper() not in {
            "UNKNOWN", "NONE", "NOASSERTION", "N/A",
        })
        package_name = info["Name"]
        if not usable_license:
            issues.append(f"{package_name}: missing or unknown license metadata")
        notices = []
        for item in package.files or ():
            if not item.name.lower().startswith(("license", "copying", "notice")):
                continue
            notice = {"path": item.as_posix()}
            try:
                path = package.locate_file(item)
                if path.is_file():
                    notice["status"] = "found"
                    notice["size"] = path.stat().st_size
                    checksum = hashlib.sha256()
                    with path.open("rb") as stream:
                        for part in iter(lambda: stream.read(1024 * 1024), b""):
                            checksum.update(part)
                    notice["sha256"] = checksum.hexdigest()
                else:
                    notice["status"] = "missing"
            except OSError as exc:
                notice["status"] = "inspection_error"
                notice["inspection_error"] = str(exc)
            notices.append(notice)
        installed.append({
            "name": package_name, "version": package.version,
            "license_metadata": license_id if usable_license and len(license_id) <= 150 else None,
            "license_metadata_status": "present" if usable_license else "missing_or_unknown",
            "notice_files": sorted(notices, key=lambda x: x["path"].casefold()),
        })
    external_tools = tool_inventory() if tools is None else tools
    for tool in external_tools:
        name = tool["name"]
        if name not in MEDIA_TOOLS or tool["status"] != "found":
            continue
        if not tool.get("sha256"):
            issues.append(f"{name}: binary hash unavailable")
        if tool.get("version_exit_code") != 0 or not tool.get("version_output"):
            issues.append(f"{name}: version unavailable")
        if tool.get("nonfree_enabled") is None:
            issues.append(f"{name}: build configuration unavailable")
        elif tool["nonfree_enabled"]:
            issues.append(f"{name}: --enable-nonfree detected")
    bundled_files, bundle_issues = bundle_inventory(bundle)
    issues.extend(bundle_issues)
    issues.extend(compare_media_tools(bundled_files, external_tools))
    return {"platform": platform.system(), "machine": platform.machine(),
            "python": platform.python_version(), "assets": assets,
            "packages": sorted(installed, key=lambda x: x["name"].casefold()),
            "bundle_files": bundled_files,
            "external_tools": external_tools,
            "issues": issues, "redistribution_review": "manual_review_required"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, help="Verify a complete offline archive")
    parser.add_argument("--bundle", type=Path,
                        help="Fingerprint files in an expanded installer staging directory")
    args = parser.parse_args()
    entries = json.loads((ROOT / "assets.json").read_text(encoding="utf-8"))
    report = inventory(entries, args.assets, metadata.distributions(), bundle=args.bundle)
    print(json.dumps(report, indent=2))
    return int(bool(report["issues"]))


if __name__ == "__main__":
    sys.exit(main())
