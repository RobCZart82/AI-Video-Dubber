# AI Video Dubber

RobCZart · 0.1.0-dev · GPL-3.0-or-later

Create an English/Hungarian MP4 with selectable audio tracks. The command-line
prototype runs locally after setup. Review the translation before rendering.

[Magyar útmutató](HU.md) · [Dependencies and distribution](DEPENDENCIES.md)

## Setup

Use Python 3.11 or 3.12 in a virtual environment. Install FFmpeg and ffprobe
on PATH. Install the Python packages with `python -m pip install -r requirements.txt`.
For transcription, install whisper-cli or extract the pinned whisper.cpp source,
run the following in its folder and put the built executable on PATH.

```sh
cmake -S . -B build -DWHISPER_BUILD_TESTS=OFF
cmake --build build --config Release --target whisper-cli
```

Extract the two private backups alongside this README, preserving their
shared assets/ folder, or run `python assets.py fetch assets` (about 1 GB).
Use --group imre, opus, whisper or sources for a subset. Run
`python assets.py verify assets` offline to check sizes and SHA-256.
Keep a backup. Regenerated upstream ZIPs can differ even at the same commit.
Investigate mismatches before changing the manifest.

## Dub an English MP4

```sh
python dub.py transcribe input.mp4 assets/whisper/ggml-base.en.bin en.srt
python translate.py en.srt assets/opus hu.srt --phrases examples/guitar.json
# Review the Hungarian text and cue boundaries in hu.srt.
python dub.py speak hu.srt assets/imre/hu_HU-imre-medium.onnx hu.wav
python dub.py export input.mp4 hu.wav bilingual.mp4
```

Use new output filenames. An existing English or Hungarian SRT lets you skip
earlier stages. Phrase overrides match whole cues ignoring punctuation and case.
Piper starts once per cue. Overlong speech stops rendering so you can shorten
the text or extend the interval. Keep cues ordered and non-overlapping.

Export copies the first video and first English audio stream, adding Hungarian
AAC as default. Other streams and subtitles are omitted. Use MP4-compatible
inputs starting at zero. The Hungarian track contains narration only unless
you pass `--bed background.wav` with an aligned dialogue-free mix. The original
English track retains all sounds. Automatic separation, embedded subtitles,
a desktop interface and installers are future work.

## Verification

Run `python -m unittest -v` with FFmpeg available. Tests cover timing, phrase
matching, checksum rejection, stream identity, track selection and overwrite
protection. The first manual smoke test used Linux x86-64, Python 3.12,
CPU PyTorch 2.8, Piper 1.9 and two synthetic English guitar sentences.
Both sentences needed terminology review. No macOS or Windows certification yet.

Original project code is distributed under GPL version 3 or later, without
warranty. See LICENSE. External assets retain their own terms.
