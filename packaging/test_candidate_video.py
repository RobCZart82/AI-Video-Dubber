# SPDX-License-Identifier: GPL-3.0-or-later
"""Run an installed candidate worker on a disposable video and inspect its output."""

import argparse
from array import array
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile


def streams(probe, video):
    result = subprocess.run(
        [probe, "-v", "error", "-show_streams", "-of", "json", video],
        check=True, capture_output=True, timeout=60,
    )
    return json.loads(result.stdout)["streams"]


def check_tracks(source, output):
    source_audio = [s for s in source if s["codec_type"] == "audio"]
    output_audio = [s for s in output if s["codec_type"] == "audio"]
    if len(source_audio) != 1 or len(output_audio) != 2:
        raise ValueError("Expected one source and two output audio tracks")
    for collection in (source, output):
        if len([s for s in collection if s["codec_type"] == "video"]) != 1:
            raise ValueError("Expected one video track")
    for track, language, default in zip(output_audio, ("eng", "hun"), (0, 1)):
        if (track.get("tags", {}).get("language") != language
                or track.get("disposition", {}).get("default") != default):
            raise ValueError("Unexpected output audio language or default track")


def stream_hash(ffmpeg, video, selector):
    result = subprocess.run(
        [ffmpeg, "-nostdin", "-v", "error", "-i", video, "-map", selector,
         "-c", "copy", "-f", "hash", "-hash", "sha256", "-"],
        check=True, capture_output=True, timeout=120,
    )
    return result.stdout.strip()


def audio_summary(ffmpeg, video, selector):
    """Decode the disposable sample strictly, with bounded memory even on longer inputs."""
    digest = hashlib.sha256()
    frames = active = 0
    with tempfile.TemporaryFile() as pcm:
        subprocess.run([ffmpeg, "-nostdin", "-v", "error", "-xerror", "-i", video,
                        "-map", selector, "-ac", "2", "-ar", "8000", "-f", "s16le", "-"],
                       stdout=pcm, check=True, timeout=120)
        pcm.seek(0)
        # 100 ms of stereo PCM. Require sustained signal rather than a single click.
        while block := pcm.read(3200):
            digest.update(block)
            frames += len(block) // 4
            samples = array("h", block)
            if len(block) == 3200 and sum(x * x for x in samples) >= len(samples) * 100 ** 2:
                active += 1
    return frames, active, digest.digest()


def check_dub_audio(ffmpeg, output):
    original, _, source_hash = audio_summary(ffmpeg, output, "0:a:0")
    dubbed, active, dub_hash = audio_summary(ffmpeg, output, "0:a:1")
    # Allow 250 ms for encoder padding and rounding between sample rates.
    if not original or not dubbed or abs(original - dubbed) > 2000:
        raise ValueError("Hungarian track duration differs from the original")
    if active < 2:
        raise ValueError("Hungarian track is silent or has insufficient signal")
    if source_hash == dub_hash:
        raise ValueError("Hungarian track is a duplicate of the original")


def check_output(tools, source, output):
    suffix = ".exe" if os.name == "nt" else ""
    probe, ffmpeg = (tools / (name + suffix) for name in ("ffprobe", "ffmpeg"))
    original, result = streams(probe, source), streams(probe, output)
    check_tracks(original, result)
    for selector in ("0:v:0", "0:a:0"):
        if stream_hash(ffmpeg, source, selector) != stream_hash(ffmpeg, output, selector):
            raise ValueError(f"Original encoded stream changed: {selector}")
    check_dub_audio(ffmpeg, output)


def run_test(tools, worker, source, assets, mrx, output):
    if output.exists() or output.with_suffix(".log").exists():
        raise ValueError("Choose a new test output and log")
    suffix = ".exe" if os.name == "nt" else ""
    probe = tools / ("ffprobe" + suffix)
    audio = [s for s in streams(probe, source) if s["codec_type"] == "audio"]
    if len(audio) != 1:
        raise ValueError("Expected one source audio track")
    env = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1", HF_HUB_OFFLINE="1",
               TRANSFORMERS_OFFLINE="1", OMP_NUM_THREADS="4", MKL_NUM_THREADS="4")
    for name in ("PYTHONPATH", "PYTHONHOME"):
        env.pop(name, None)
    env["PATH"] = str(tools) + os.pathsep + env.get("PATH", "")
    command = [worker, "-m", "source.pipeline", source, assets, mrx, output,
               "--audio-stream-index", str(audio[0]["index"])]
    log = output.with_suffix(".log")
    with log.open("xb") as stream:
        try:
            subprocess.run(command, cwd=output.parent, env=env, stdout=stream,
                           stderr=subprocess.STDOUT, check=True, timeout=3600)
        except (OSError, subprocess.SubprocessError):
            stream.flush()
            print(log.read_text(encoding="utf-8", errors="replace")[-12000:])
            raise
    check_output(tools, source, output)
    print("Candidate video passed track, language, default, encoded-stream and decoded audio checks.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("tools", "source", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    for name in ("worker", "assets", "mrx"):
        parser.add_argument("--" + name, type=Path)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    if not args.verify_only and not all((args.worker, args.assets, args.mrx)):
        parser.error("Running the worker requires --worker, --assets and --mrx")
    try:
        if args.verify_only:
            check_output(args.tools.resolve(), args.source.resolve(), args.output.resolve())
            print("Candidate video passed track, language, default, encoded-stream and decoded audio checks.")
        else:
            run_test(*(getattr(args, name).resolve() for name in
                       ("tools", "worker", "source", "assets", "mrx", "output")))
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Candidate video test failed: {exc}\n")


if __name__ == "__main__":
    main()
