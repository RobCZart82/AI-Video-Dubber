# SPDX-License-Identifier: GPL-3.0-or-later
"""Review anonymous speaker turns and prepare a local voice manifest."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

from .dub import audio_track, cues, probe

SAMPLE_RATE = 16000


def text_hash(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def normalize_turns(raw, duration_ms):
    """Assign stable, anonymous labels in order of first appearance."""
    turns = []
    labels = {}
    for start, end, speaker in sorted(raw, key=lambda x: (x[0], x[1], x[2])):
        a, b = round(start * 1000), round(end * 1000)
        if a < 0 or b <= a or b > duration_ms + 100 or speaker < 0:
            raise ValueError("Invalid diarization interval")
        b = min(b, duration_ms)
        if b <= a:
            continue
        label = labels.setdefault(speaker, f"speaker_{len(labels):02d}")
        turns.append({"start_ms": a, "end_ms": b, "speaker": label})
    return turns


def union_duration(intervals):
    end = total = 0
    for a, b in sorted(intervals):
        total += max(0, b - max(a, end))
        end = max(end, b)
    return total


def review_cues(items, turns, minimum_coverage=0.8):
    """Suggest a speaker only for well-covered cues with a single candidate."""
    if not 0 < minimum_coverage <= 1:
        raise ValueError("Minimum coverage must be in (0, 1]")
    rows = []
    active = []
    cursor = 0
    for index, (start, end, text) in enumerate(items, 1):
        active = [t for t in active if t["end_ms"] > start]
        while cursor < len(turns) and turns[cursor]["start_ms"] < end:
            turn = turns[cursor]
            if turn["end_ms"] > start:
                active.append(turn)
            cursor += 1
        by_speaker = {}
        spans = []
        for turn in active:
            a, b = max(start, turn["start_ms"]), min(end, turn["end_ms"])
            if a < b:
                by_speaker.setdefault(turn["speaker"], []).append((a, b))
                spans.append((a, b, turn["speaker"]))
        coverage = union_duration([(a, b) for a, b, _ in spans]) / (end - start)
        candidates = {speaker: union_duration(parts) for speaker, parts in sorted(by_speaker.items())}
        flags = []
        if not candidates:
            flags.append("no_speaker")
        if coverage < minimum_coverage:
            flags.append("low_coverage")
        if len(candidates) > 1:
            flags.append("multiple_speakers")
            latest = {}
            for a, b, speaker in sorted(spans):
                if any(other != speaker and stop > a for other, stop in latest.items()):
                    flags.append("overlapping_speech")
                    break
                latest[speaker] = max(b, latest.get(speaker, 0))
        suggestion = next(iter(candidates)) if len(candidates) == 1 and not flags else None
        rows.append({"index": index, "start_ms": start, "end_ms": end,
                     "text_sha256": text_hash(text), "candidate_ms": candidates,
                     "coverage": round(coverage, 4), "flags": flags,
                     "suggested_speaker": suggestion, "speaker": None})
    return rows


def analyze(media, segmentation, embedding, *, subtitles=None, audio_stream_index=None,
            num_speakers=-1, threshold=0.5):
    if num_speakers != -1 and num_speakers < 1:
        raise ValueError("Speaker count must be -1 or a positive integer")
    if not 0 < threshold <= 2:
        raise ValueError("Clustering threshold must be in (0, 2]")
    for path in (segmentation, embedding):
        if not Path(path).is_file():
            raise ValueError(f"Missing local model: {path}")
    try:
        import numpy as np
        import sherpa_onnx as sherpa
    except ImportError as exc:
        raise ValueError("Install the optional requirements-diarization.txt first") from exc

    track = audio_track(probe(Path(media)), audio_stream_index)
    if track is None:
        raise ValueError("No matching audio stream")
    if abs(float(track.get("start_time", 0) or 0)) > 0.001:
        raise ValueError("Speaker review requires audio starting at zero")
    config = sherpa.OfflineSpeakerDiarizationConfig(
        segmentation=sherpa.OfflineSpeakerSegmentationModelConfig(
            pyannote=sherpa.OfflineSpeakerSegmentationPyannoteModelConfig(
                model=str(Path(segmentation).resolve()), window_shift_ratio=0.1)),
        embedding=sherpa.SpeakerEmbeddingExtractorConfig(model=str(Path(embedding).resolve())),
        clustering=sherpa.FastClusteringConfig(num_clusters=num_speakers, threshold=threshold),
        min_duration_on=0.3, min_duration_off=0.5)
    if not config.validate():
        raise ValueError("Invalid speaker diarization model configuration")
    diarizer = sherpa.OfflineSpeakerDiarization(config)
    if diarizer.sample_rate != SAMPLE_RATE:
        raise ValueError("The selected models must accept 16 kHz audio")
    with tempfile.TemporaryDirectory() as folder:
        pcm = Path(folder) / "audio.f32"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(Path(media).resolve()),
                        "-map", f"0:{track['index']}", "-ac", "1", "-ar", str(SAMPLE_RATE),
                        "-f", "f32le", str(pcm)], check=True)
        size = pcm.stat().st_size
        if not size or size % 4:
            raise ValueError("Invalid decoded audio")
        duration_ms = round(size * 1000 / (4 * SAMPLE_RATE))
        audio = np.memmap(pcm, dtype="<f4", mode="r")
        try:
            result = diarizer.process(audio).sort_by_start_time()
            turns = normalize_turns([(r.start, r.end, r.speaker) for r in result], duration_ms)
        finally:
            del audio
    items = None
    if subtitles is not None:
        items = cues(Path(subtitles).read_text(encoding="utf-8-sig"))
        if items[-1][1] > duration_ms:
            raise ValueError("Subtitles extend beyond the decoded audio")
    return {"schema_version": 1, "sample_rate": SAMPLE_RATE, "duration_ms": duration_ms,
            "audio_stream": int(track["index"]), "num_speakers": num_speakers,
            "threshold": threshold, "turns": turns,
            "cues": review_cues(items, turns) if items is not None else None}


def build_manifest(source, target, report, voices, output):
    """Use explicitly reviewed labels and verify subtitle alignment."""
    original = cues(Path(source).read_text(encoding="utf-8-sig"))
    translated = cues(Path(target).read_text(encoding="utf-8-sig"))
    if [(a, b) for a, b, _ in original] != [(a, b) for a, b, _ in translated]:
        raise ValueError("Source and translated cues must have identical timings")
    data = json.loads(Path(report).read_text(encoding="utf-8-sig"))
    rows = data.get("cues") if isinstance(data, dict) and data.get("schema_version") == 1 else None
    if not isinstance(rows, list) or len(rows) != len(original):
        raise ValueError("Review must contain every source cue")
    mapping = json.loads(Path(voices).read_text(encoding="utf-8-sig"))
    if not isinstance(mapping, dict) or not mapping:
        raise ValueError("Provide a speaker-to-voice mapping")
    labels = []
    for i, ((a, b, text), row) in enumerate(zip(original, rows), 1):
        if not isinstance(row, dict) or (row.get("index"), row.get("start_ms"),
                                        row.get("end_ms"), row.get("text_sha256")) != (
                                            i, a, b, text_hash(text)):
            raise ValueError(f"Review no longer matches source cue {i}")
        label = row.get("speaker")
        if not isinstance(label, str) or not label.strip() or label not in mapping:
            raise ValueError(f"Set a reviewed speaker and voice for cue {i}")
        labels.append(label)
    output = Path(output).resolve()
    models = {}
    for label in sorted(set(labels)):
        value = mapping[label]
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Invalid voice path for {label}")
        model = (Path(voices).resolve().parent / value).resolve()
        if not model.is_file():
            raise ValueError(f"Missing voice model for {label}: {model}")
        try:
            models[label] = os.path.relpath(model, output.parent)
        except ValueError:
            # Windows paths on different drives cannot be made relative.
            models[label] = str(model)
    return {"speakers": models, "cues": labels}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    a = commands.add_parser("analyze", help="Detect turns and suggest cue assignments")
    for name in ("media", "segmentation", "embedding", "output"):
        a.add_argument(name, type=Path)
    a.add_argument("--cues", type=Path, help="Reviewed source subtitles to align")
    a.add_argument("--audio-stream-index", type=int)
    a.add_argument("--num-speakers", type=int, default=-1)
    a.add_argument("--threshold", type=float, default=0.5)
    m = commands.add_parser("manifest", help="Convert reviewed assignments to a voice manifest")
    for name in ("source", "target", "report", "voices", "output"):
        m.add_argument(name, type=Path)
    args = parser.parse_args()
    try:
        if args.output.exists():
            raise ValueError("Choose an unused output path")
        if args.action == "analyze":
            result = analyze(args.media, args.segmentation, args.embedding, subtitles=args.cues,
                             audio_stream_index=args.audio_stream_index,
                             num_speakers=args.num_speakers, threshold=args.threshold)
        else:
            result = build_manifest(args.source, args.target, args.report, args.voices, args.output)
        with args.output.open("x", encoding="utf-8") as out:
            json.dump(result, out, ensure_ascii=False, indent=2, allow_nan=False)
            out.write("\n")
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Speaker review failed: {exc}\n")


if __name__ == "__main__":
    main()
