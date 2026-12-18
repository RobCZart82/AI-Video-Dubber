# SPDX-License-Identifier: GPL-3.0-or-later
"""Build a native engineering preview and exercise its embedded workers."""
from icons import build_icon
import argparse
import json
import os
from pathlib import Path
import platform
import plistlib
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
NAME = "AI Video Dubber"
sys.path.insert(0, str(ROOT))
from source.version import VERSION, candidate_version, version_number
from source.build_components import candidate_components
from source.release_stage import source_state, stable_source


def smoke(exe, *, bundled=False, version=VERSION, candidate=False):
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", PYINSTALLER_RESET_ENVIRONMENT="1")
    env["AVD_EXPECTED_BUILD_VERSION"] = version
    env["AVD_EXPECTED_BUILD_CANDIDATE"] = "1" if candidate else "0"
    env.pop("PYTHONPATH", None)
    with tempfile.TemporaryDirectory() as folder:
        def run(*args, expected=0, timeout=60):
            result = subprocess.run([exe, *args], cwd=folder, env=env, timeout=timeout)
            if result.returncode != expected:
                raise RuntimeError(f"{args} returned {result.returncode}")

        run("--smoke-test")
        if bundled:
            run("--bundle-smoke-test", timeout=180)
        run("-m", "unsupported", expected=2)
        for module in ("model_setup", "pipeline", "translate", "translation_check", "dub"):
            run("-m", "source." + module, "--help")
        sample = Path(folder) / "árvíz test.srt"
        sample.write_text("1\n00:00:00,000 --> 00:00:01,000\nGuitar\n", encoding="utf-8")
        run("-m", "source.translation_review", sample, sample, "--strict-timing")
        empty = Path(folder) / "empty.srt"
        empty.touch()
        run("-m", "source.translation_review", sample, empty, expected=1)


def stamp_macos_spec(path, version):
    number = version_number(version)
    text = path.read_text(encoding="utf-8")
    marker = "app = BUNDLE(\n    coll,"
    if text.count(marker) != 1:
        raise ValueError("Expected one macOS application bundle in the generated spec")
    text = text.replace(marker, f"{marker}\n    version={number!r},\n"
                        f"    info_plist={{'CFBundleVersion': {number!r}}},", 1)
    path.write_text(text, encoding="utf-8")


def mac_identifier(candidate):
    return "hu.robczart.aivideodubber" + ("" if candidate else ".preview")


def build_application(args, stamp, *, mac, version, candidate):
    options = [*args[3:], "--add-data", str(stamp) + ":source", "packaging/launcher.py"]
    if not mac:
        subprocess.run([*args[:3], *options], cwd=ROOT, check=True)
        return
    options.remove("--noconfirm")
    options.extend(["--osx-bundle-identifier", mac_identifier(candidate)])
    subprocess.run([sys.executable, "-m", "PyInstaller.utils.cliutils.makespec", *options],
                   cwd=ROOT, check=True)
    spec = ROOT / "build" / (NAME + ".spec")
    stamp_macos_spec(spec, version)
    subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", str(spec)],
                   cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker-dir", type=Path, help="Native onedir worker directory")
    parser.add_argument("--tools-dir", type=Path, help="Native media tools and their libraries")
    parser.add_argument("--build-version", default=VERSION, help="Version shown in the native preview")
    parser.add_argument("--candidate", action="store_true", help="Build a bundled release candidate")
    options = parser.parse_args()
    try:
        (candidate_version if options.candidate else version_number)(options.build_version)
    except ValueError as exc:
        parser.error(str(exc))
    if bool(options.worker_dir) != bool(options.tools_dir):
        parser.error("--worker-dir and --tools-dir must be supplied together")
    if options.candidate and not options.worker_dir:
        parser.error("A candidate needs a bundled worker and tools")
    if options.worker_dir and os.environ.get("AVD_LOCAL_RUNTIME"):
        parser.error("Choose either a bundled worker or AVD_LOCAL_RUNTIME")
    mac = sys.platform == "darwin" and platform.machine().lower() == "arm64"
    win = sys.platform == "win32" and platform.machine().lower() in ("amd64", "x86_64")
    if not (mac or win) or sys.maxsize <= 2**32:
        raise SystemExit("Expected native Apple Silicon or Windows x64 Python")
    metadata = ROOT / "dist/native-preview.json"
    metadata.unlink(missing_ok=True)
    initial_source = source_state(ROOT)
    if options.candidate and not initial_source["clean"]:
        parser.error("A candidate needs a clean source checkout")
    components = None
    icon = build_icon(ROOT, mac)
    args = [sys.executable, "-m", "PyInstaller", "--onedir", "--windowed", "--name", NAME,
            "--icon", icon, "--paths", str(ROOT), "--specpath", "build", "--noconfirm",
            "--add-data", str(ROOT / "source/branding") + ":source/branding",
            "--add-data", str(ROOT / "source/assets.json") + ":source"]
    if options.worker_dir:
        from source.local_engine import TOOLS, tool_path
        worker = options.worker_dir.resolve(strict=True)
        tools = options.tools_dir.resolve(strict=True)
        executable = worker / ("avd-worker.exe" if win else "avd-worker")
        if not executable.is_file() or not os.access(executable, os.X_OK):
            parser.error(f"Missing native worker: {executable}")
        for name in TOOLS:
            if tool_path([tools], name, windows=win) is None:
                parser.error(f"Missing native media tool: {name}")
        if options.candidate:
            try:
                components = candidate_components(worker, tools, initial_source)
            except (OSError, ValueError) as exc:
                parser.error(str(exc))
        args.extend(["--add-data", str(worker) + ":avd-runtime/worker",
                     "--add-data", str(tools) + ":avd-runtime/tools"])
    if os.environ.get("AVD_LOCAL_RUNTIME"):
        config = Path(os.environ["AVD_LOCAL_RUNTIME"]).resolve(strict=True)
        if config.name != "local-runtime.json" or not mac:
            raise ValueError("Expected private macOS local-runtime.json")
        args.extend(["--add-data", str(config) + ":."])
    for path in (ROOT / "source").glob("*.py"):
        args.extend(["--add-data", str(path) + ":worker/source"])
    for item in ("LICENSE", "THIRD_PARTY_NOTICES.md", "licenses"):
        args.extend(["--add-data", str(ROOT / item) + ":notices/" + item if item == "licenses"
                     else str(ROOT / item) + ":notices"])
    for package in ("torch", "transformers"):
        args.extend(["--exclude-module", package])
    args.extend(["--collect-data", "piper_tts", "--collect-binaries", "onnxruntime", "--hidden-import", "piper_tts.espeakbridge"])
    if mac:
        args.extend(["--target-arch", "arm64"])
    else:
        args.extend(["--add-data", icon + ":."])
    with tempfile.TemporaryDirectory() as folder:
        stamp = Path(folder) / "build_version.json"
        stamp.write_text(json.dumps({"version": options.build_version, "candidate": options.candidate}),
                         encoding="utf-8")
        build_application(args, stamp, mac=mac, version=options.build_version, candidate=options.candidate)
    exe = (ROOT / "dist" / (NAME + ".app") / "Contents/MacOS" / NAME if mac
           else ROOT / "dist" / NAME / (NAME + ".exe"))
    if mac:
        info_path = exe.parents[1] / "Info.plist"
        with info_path.open("rb") as stream:
            info = plistlib.load(stream)
        number = version_number(options.build_version)
        if (info.get("CFBundleIdentifier") != mac_identifier(options.candidate)
                or info.get("CFBundleShortVersionString") != number
                or info.get("CFBundleVersion") != number):
            raise RuntimeError("Unexpected macOS application metadata")
    smoke(exe, bundled=bool(options.worker_dir), version=options.build_version, candidate=options.candidate)
    if options.candidate and candidate_components(worker, tools, initial_source) != components:
        raise RuntimeError("Candidate component inputs changed during the build")
    bundle = ROOT / "dist" / (NAME + ".app" if mac else NAME)
    platform_tag = "macOS-arm64" if mac else "Windows-x64"
    label = options.build_version if options.candidate else "Preview"
    report = ROOT / "dist" / f"AI-Video-Dubber-{label}-{platform_tag}-inventory.json"
    with report.open("w", encoding="utf-8") as output:
        inventory = subprocess.run(
            [sys.executable, "-m", "source.release_inventory", "--bundle", str(bundle)],
            cwd=ROOT, stdout=output, check=False)
    if inventory.returncode not in (0, 1):
        raise RuntimeError(f"Release inventory failed with exit code {inventory.returncode}")
    if inventory.returncode:
        print(f"Release inventory needs manual review: {report.name}", flush=True)
    final_source = stable_source(initial_source, source_state(ROOT))
    if options.candidate and final_source != initial_source:
        raise RuntimeError("Candidate source changed during the build")
    record = {"version": options.build_version, "platform": platform_tag, "bundled": bool(options.worker_dir),
              "candidate": options.candidate, "source": final_source}
    if components:
        record["components"] = components
    metadata.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
