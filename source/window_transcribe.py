# SPDX-License-Identifier: GPL-3.0-or-later
"""Experimental transcription constrained to detected speech windows."""
import re
import json
import subprocess
import wave
from pathlib import Path

from .audio_preserve import read_pcm16
from .speech_mask import detect, stamp


def _music_label(text):
    return bool(re.fullmatch(r"(?:\[[^\]]*(?:music|instrumental|singing|song)[^\]]*\]|"
                             r"\([^)]*(?:music|instrumental|singing|song)[^)]*\)|[♪♫\s]+)[.!?]*",
                             text, re.IGNORECASE))


def _uncertain_label(text):
    return bool(re.fullmatch(r"(?:\[(?:unclear|inaudible|unintelligible)\]|"
                             r"\((?:unclear|inaudible|unintelligible)\))[.!?]*",
                             text, re.IGNORECASE))


def _duration(intervals):
    total = 0
    end = -1
    for start, stop in sorted(intervals):
        start = max(start, end)
        if stop > start:
            total += stop - start
        end = max(end, stop)
    return total


def transcribe_windows(wav, model, vad_model, destination, tmp, audit_report=None):
    """Recognize each VAD window separately; never extend its time boundaries."""
    windows = detect(wav, vad_model, tmp / "vad.srt")
    if not windows:
        raise ValueError("No speech detected")
    from .dub import cues
    result = []
    accepted = 0
    window_report = []
    with wave.open(str(wav), "rb") as source:
        for i, (start, end) in enumerate(windows, 1):
            clip = tmp / "speech-window.wav"
            prefix = tmp / "speech-window"
            timed = end - start > 12000
            options = ["-osrt", "-ml", "180", "-sow"] if timed else ["-nt", "-otxt"]
            with wave.open(str(clip), "wb") as audio:
                audio.setparams(source.getparams())
                source.setpos(start * 16)
                audio.writeframes(read_pcm16(source, (end - start) * 16))
            parts = []
            music = False
            attempts = 0
            for attempt in range(2):
                attempts += 1
                retry_as_unit = attempt > 0 or not timed
                command_options = (["-nt", "-otxt"] if retry_as_unit else options)
                output_path = prefix.with_suffix(".txt" if retry_as_unit else ".srt")
                output_path.unlink(missing_ok=True)
                subprocess.run(["whisper-cli", "-m", str(Path(model).resolve()),
                                "-l", "en", *command_options, "-of", str(prefix),
                                "-f", str(clip)], check=True)
                if not output_path.is_file():
                    raise ValueError(f"Whisper produced no {output_path.suffix} file for window {i} "
                                     f"on attempt {attempts}")
                raw = output_path.read_text(encoding="utf-8-sig").strip()
                try:
                    parts = cues(raw) if not retry_as_unit and raw else [
                        (0, end - start, raw)] if raw else []
                except ValueError:
                    parts = []
                usable = [(a, b, " ".join(words.split())) for a, b, words in parts
                          if " ".join(words.split())
                          and not _music_label(" ".join(words.split()))
                          and not _uncertain_label(" ".join(words.split()))]
                if usable:
                    parts = parts if not retry_as_unit else usable
                    break
                music = bool(raw) and all(_music_label(" ".join(words.split()))
                                          for _, _, words in parts or [(0, 0, raw)])
                if attempt == 0:
                    print(f"Speech window {i}: empty recognition; retrying", flush=True)
            before = len(result)
            for a, b, words in parts:
                text = " ".join(words.split())
                if not text or _music_label(text) or _uncertain_label(text):
                    continue
                if start + a >= end:
                    raise ValueError(f"Whisper cue outside speech window {i}")
                result.append((start + a, min(end, start + b), text))
            recognized = len(result) > before
            if recognized:
                accepted += 1
            else:
                label = "music" if music else "uncertain"
                print(f"AVD_MISSED {label} {stamp(start)} - {stamp(end)} "
                      f"(window {i}, {attempts} attempts)", flush=True)
            window_report.append({"index": i, "start_ms": start, "end_ms": end,
                                  "status": "recognized" if recognized else label,
                                  "attempts": attempts})
    if not result:
        detected_ms = sum(b - a for a, b in windows)
        if audit_report is not None:
            empty_report = {
                "detected_duration_ms": detected_ms,
                "recognized_duration_ms": 0,
                "detected_windows": [[a, b] for a, b in windows],
                "windows": window_report,
            }
            Path(audit_report).write_text(json.dumps(empty_report, indent=2) + "\n",
                                          encoding="utf-8")
        print(f"AVD_COVERAGE recognized 0/{detected_ms} ms (0.0%)", flush=True)
        raise ValueError("No transcribed speech in detected windows")
    content = "\n\n".join(f"{i}\n{stamp(a)} --> {stamp(b)}\n{t}"
                             for i, (a, b, t) in enumerate(result, 1))
    destination.write_text(content + "\n", encoding="utf-8")
    print(f"Transcribed {accepted} of {len(windows)} detected windows", flush=True)
    if audit_report is not None:
        recognized_ms = _duration([(a, b) for a, b, _ in result])
        report = {
            "detected_duration_ms": sum(b - a for a, b in windows),
            "recognized_duration_ms": recognized_ms,
            "detected_windows": [[a, b] for a, b in windows],
            "windows": window_report,
        }
        Path(audit_report).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
