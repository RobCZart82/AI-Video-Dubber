# SPDX-License-Identifier: GPL-3.0-or-later
"""Offline engineering test with the user's verified Imre model."""
import argparse
import io
import json
from pathlib import Path
import wave

from .assets import check
from .dub import narration_text


def generate(model, output):
    model = Path(model)
    entries = json.loads(Path(__file__).with_name("assets.json").read_text())
    for suffix in ("", ".json"):
        check(Path(str(model) + suffix), entries["imre/hu_HU-imre-medium.onnx" + suffix])
    from piper_tts import PiperVoice
    voice = PiperVoice.load(model)
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as stream:
        voice.synthesize_wav(narration_text("Magyar hangpróba. A Stratocaster és a humbucker hangszedő."), stream)
    buffer.seek(0)
    with wave.open(buffer, "rb") as stream:
        if not any(stream.readframes(stream.getnframes())):
            raise ValueError("Silent narration")
    with output.open("xb") as dst:
        dst.write(buffer.getvalue())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("model", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    generate(args.model, args.output)


if __name__ == "__main__":
    main()
