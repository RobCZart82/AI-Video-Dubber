# SPDX-License-Identifier: GPL-3.0-or-later
"""Build and smoke-test a local native dubbing worker directory."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from source.build_components import worker_record, worker_record_path
from source.release_stage import source_state, stable_source


def build_command(scratch):
    return [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--onedir", "--console",
        "--name", "avd-worker", "--paths", str(ROOT),
        "--distpath", str(scratch / "dist"), "--workpath", str(scratch / "build"),
        "--specpath", str(scratch), "--add-data", f"{ROOT / 'source/assets.json'}:source",
        "--collect-data", "piper_tts", "--collect-binaries", "onnxruntime",
        "--hidden-import", "piper_tts.espeakbridge",
        "--collect-submodules", "transformers.models.marian",
        "--copy-metadata", "piper-tts", "--copy-metadata", "torch",
        "--copy-metadata", "transformers", "--copy-metadata", "numpy",
        "--copy-metadata", "onnxruntime",
        "--exclude-module", "PySide6", str(ROOT / "packaging/worker.py"),
    ]


def build(output, *, opus_model=None, voice_model=None):
    output = output.resolve()
    receipt = worker_record_path(output)
    if output.exists() or receipt.exists() or not output.parent.is_dir():
        raise ValueError("Choose a new output directory in an existing folder")
    initial = source_state(ROOT)
    with tempfile.TemporaryDirectory(prefix="avd-worker-build-", dir=output.parent) as temp:
        scratch = Path(temp)
        subprocess.run(build_command(scratch), cwd=ROOT, check=True)
        bundle = scratch / "dist/avd-worker"
        exe = bundle / ("avd-worker.exe" if os.name == "nt" else "avd-worker")
        env = dict(os.environ)
        for key in ("PYTHONPATH", "PYTHONHOME"):
            env.pop(key, None)
        env["PYTHONNOUSERSITE"] = "1"

        def run(*args, expected=0):
            result = subprocess.run([str(exe), "-m", *map(str, args)], cwd=scratch,
                                    env=env, timeout=180)
            if result.returncode != expected:
                raise RuntimeError(f"Worker command failed with exit {result.returncode}: {args[0]}")

        run("source.unknown", expected=2)
        for module in ("pipeline", "translate", "translation_check", "dub", "model_setup"):
            run("source." + module, "--help")
        if opus_model:
            run("source.translation_check", opus_model.resolve(strict=True))
        if voice_model:
            sample = scratch / "voice.wav"
            run("source.voice_preview", voice_model.resolve(strict=True), sample)
            if not sample.is_file():
                raise RuntimeError("Worker did not create the voice sample")
        record = worker_record(bundle, stable_source(initial, source_state(ROOT)))
        created = False
        try:
            with receipt.open("x", encoding="utf-8") as stream:
                created = True
                json.dump(record, stream, indent=2)
                stream.write("\n")
        except BaseException:
            if created:
                receipt.unlink(missing_ok=True)
            raise
        try:
            shutil.move(str(bundle), str(output))
        except BaseException:
            receipt.unlink(missing_ok=True)
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="New worker directory")
    parser.add_argument("--opus-model", type=Path, help="Run an offline translation smoke test")
    parser.add_argument("--voice-model", type=Path, help="Run an offline voice smoke test")
    args = parser.parse_args()
    try:
        build(args.output, opus_model=args.opus_model, voice_model=args.voice_model)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Worker build failed: {exc}\n")
    print(f"Local worker created: {args.output}")


if __name__ == "__main__":
    main()
