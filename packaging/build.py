# SPDX-License-Identifier: GPL-3.0-or-later
"""Build a native engineering preview and exercise its embedded workers."""
from icons import build_icon
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
NAME = "AI Video Dubber"


def smoke(exe):
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", PYINSTALLER_RESET_ENVIRONMENT="1")
    env.pop("PYTHONPATH", None)
    with tempfile.TemporaryDirectory() as folder:
        def run(*args, expected=0):
            result = subprocess.run([exe, *args], cwd=folder, env=env, timeout=60)
            if result.returncode != expected:
                raise RuntimeError(f"{args} returned {result.returncode}")

        run("--smoke-test")
        run("-m", "unsupported", expected=2)
        for module in ("model_setup", "pipeline", "translate", "translation_check", "dub"):
            run("-m", "source." + module, "--help")
        sample = Path(folder) / "árvíz test.srt"
        sample.write_text("1\n00:00:00,000 --> 00:00:01,000\nGuitar\n", encoding="utf-8")
        run("-m", "source.translation_review", sample, sample, "--strict-timing")
        empty = Path(folder) / "empty.srt"
        empty.touch()
        run("-m", "source.translation_review", sample, empty, expected=1)


def main():
    mac = sys.platform == "darwin" and platform.machine().lower() == "arm64"
    win = sys.platform == "win32" and platform.machine().lower() in ("amd64", "x86_64")
    if not (mac or win) or sys.maxsize <= 2**32:
        raise SystemExit("Expected native Apple Silicon or Windows x64 Python")
    icon = build_icon(ROOT, mac)
    args = [sys.executable, "-m", "PyInstaller", "--onedir", "--windowed", "--name", NAME,
            "--icon", icon, "--paths", str(ROOT), "--specpath", "build", "--noconfirm",
            "--add-data", str(ROOT / "source/branding") + ":source/branding",
            "--add-data", str(ROOT / "source/assets.json") + ":source"]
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
    subprocess.run([*args, "packaging/launcher.py"], cwd=ROOT, check=True)
    exe = (ROOT / "dist" / (NAME + ".app") / "Contents/MacOS" / NAME if mac
           else ROOT / "dist" / NAME / (NAME + ".exe"))
    smoke(exe)
    bundle = ROOT / "dist" / (NAME + ".app" if mac else NAME)
    platform_tag = "macOS-arm64" if mac else "Windows-x64"
    report = ROOT / "dist" / f"AI-Video-Dubber-Preview-{platform_tag}-inventory.json"
    with report.open("w", encoding="utf-8") as output:
        inventory = subprocess.run(
            [sys.executable, "-m", "source.release_inventory", "--bundle", str(bundle)],
            cwd=ROOT, stdout=output, check=False)
    if inventory.returncode not in (0, 1):
        raise RuntimeError(f"Release inventory failed with exit code {inventory.returncode}")
    if inventory.returncode:
        print(f"Release inventory needs manual review: {report.name}", flush=True)


if __name__ == "__main__":
    main()
