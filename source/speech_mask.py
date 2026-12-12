# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate reviewable speech intervals using whisper.cpp Silero VAD."""
import re
import subprocess as sp
import wave
from decimal import Decimal
from pathlib import Path


def parse_segments(output, duration_ms):
    """The pinned whisper.cpp tool reports centiseconds, not seconds."""
    headers = re.findall(r"^Detected (\d+) speech segments:$", output, re.M)
    rows = re.findall(
        r"^Speech segment (\d+): start = (\d+(?:\.\d+)?), end = (\d+(?:\.\d+)?)$",
        output, re.M,
    )
    if len(headers) != 1 or int(headers[0]) != len(rows):
        raise ValueError("Unexpected VAD output; check whisper.cpp version")
    result = []
    previous = 0
    for i, (index, start, end) in enumerate(rows):
        a, b = [round(Decimal(t) * 10) for t in (start, end)]
        if int(index) != i or a < previous or b <= a or b > duration_ms + 100:
            raise ValueError("Invalid VAD interval")
        previous = b
        b = min(b, duration_ms)
        if a < b:
            result.append((a, b))
    return result


def stamp(ms):
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def detect(wav, model, destination):
    if not Path(model).is_file():
        raise ValueError("Select an existing Silero VAD model")
    with wave.open(str(wav), "rb") as audio:
        if (audio.getframerate(), audio.getnchannels(), audio.getsampwidth()) != (16000, 1, 2):
            raise ValueError("VAD requires 16 kHz mono PCM")
        duration_ms = audio.getnframes() * 1000 // audio.getframerate()
    stdout = sp.check_output([
        "whisper-vad-speech-segments", "-np", "-vm", str(Path(model).resolve()),
        "-f", str(Path(wav).resolve()), "-vt", "0.55", "-vsd", "650", "-vp", "80",
    ], text=True, encoding="utf-8")
    rows = parse_segments(stdout, duration_ms)
    content = "\n\n".join(
        f"{i}\n{stamp(a)} --> {stamp(b)}\nSpeech (review)"
        for i, (a, b) in enumerate(rows, 1)
    )
    Path(destination).write_text(content + ("\n" if content else ""), encoding="utf-8")
    print(f"Detected {len(rows)} speech intervals; review before export.")
    return rows
