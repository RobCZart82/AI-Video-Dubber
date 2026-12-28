# Dependency inventory · 2026-12-17

The repository includes project sources, examples and selected third-party
notices. Model weights and private backups are separate. See the
[pinned manifest](../../source/assets.json) and [notices](../../THIRD_PARTY_NOTICES.md).
A checksum identifies bytes. Distribution review is a separate step.

The 0.1.5-dev translation rules use the existing OPUS-MT model. No local
LLM editor has been selected. For each candidate, record exact runtime and
weight revisions, license evidence, memory use, offline operation and results
on previously unseen samples before proposing a new dependency.

| Component | Role and current decision |
|---|---|
| [Whisper](https://github.com/openai/whisper) and [whisper.cpp](https://github.com/ggml-org/whisper.cpp) | MIT. Preserve notices for code and converted base.en weights. |
| [Silero VAD GGML](https://huggingface.co/ggml-org/whisper-vad) | Modellkártya: MIT; 5.1.2, rögzített revízió és SHA-256. A továbbterjesztés előtt a teljes származási lánc és licencek ellenőrizendők. |
| [OPUS-MT](https://huggingface.co/Helsinki-NLP/opus-mt-en-hu) | Model marked Apache-2.0. Preserve license, notices and modification records. Load only trusted weights. |
| [Piper](https://github.com/OHF-Voice/piper1-gpl) | GPL-3.0-or-later. Retain corresponding source for the exact distributed binary. The source snapshot may differ from the installed wheel. |
| [Imre](https://huggingface.co/rhasspy/piper-voices/blob/7e394cbe8861b97c4b4bccbae60f2ce57dcd916f/hu/hu_HU/imre/medium/MODEL_CARD) | The manifest pins the model card, ONNX weights and config at this revision. The pinned card names the RDH base and CC0 recordings. [Piper's commercial-use review](https://github.com/OHF-Voice/piper1-gpl/blob/a63ece9252910cea8c75013feb075c7d56097a77/docs/COMMERCIAL_USE.md) lists Imre medium in the RDH group. Review the exact weights and packaging before public bundling. |
| [MERL MRX](https://github.com/merlresearch/cocktail-fork-separation) | Required by the current Simple Mode pipeline. Source archive includes four MIT checkpoints per .reuse/dep5. Experimental runtime integration: separately extracted, SHA-256 checked source and default SNR weights; PyTorch 2.8 CPU. No upstream files bundled. |
| [FFmpeg](https://ffmpeg.org/legal.html) | External executable. Review exact build, codec terms and source obligations before shipping. Exclude nonfree builds. |

Before distributing installers, inventory platform wheels and native libraries,
including PyTorch, Transformers, SentencePiece, sacremoses, ONNX Runtime and
eSpeak NG. Record licenses, notices, build flags and corresponding sources.
The Python runtime pins PyTorch 2.8.0. On Apple Silicon with Python 3.11,
PyTorch 2.16.0 and Transformers 4.57.3 could not load the pinned OPUS legacy
checkpoint. The offline translation smoke test covers this compatibility when
the model is available. Revalidate it before changing the pin.
Avoid bundling unreviewed weights. Confirm rights to publish each input video.
The archive is a partial backup. Rebuild and test on Apple Silicon and Windows
before release. Compare separated guitar attacks and fret noise against the
original on real recordings. Keep source audio selectable.


MRX attribution: D. Petermann, G. Wichern, Z.-Q. Wang and J. Le Roux,
“The Cocktail Fork Problem: Three-Stem Audio Separation for Real-World
Soundtracks,” ICASSP 2022, [paper](https://arxiv.org/abs/2110.09958).
Copyright (c) 2023 Mitsubishi Electric Research Laboratories (MERL), MIT.
Retain upstream license and notices with any future distribution.


## Beta distribution review

Run `python -m source.release_inventory > inventory.json` in a clean build
environment on each target platform. Add `--assets PATH` before redirection
to check the complete offline archive including source backups. Missing files,
size or digest mismatches and unknown groups produce exit status 1. Without
that option all asset bytes are explicitly marked unchecked. A successful
run does not authorize distribution. Review local paths before sharing reports.

| Evidence | Open task before bundling |
| --- | --- |
| [Imre card at the pinned revision](https://huggingface.co/rhasspy/piper-voices/blob/7e394cbe8861b97c4b4bccbae60f2ce57dcd916f/hu/hu_HU/imre/medium/MODEL_CARD) | The repository is labeled MIT. The pinned card describes CC0 recordings and an RDH base. [Piper's commercial-use review](https://github.com/OHF-Voice/piper1-gpl/blob/a63ece9252910cea8c75013feb075c7d56097a77/docs/COMMERCIAL_USE.md) lists this medium voice in the RDH group and requires the card to name RDH. The local card, ONNX and config match the manifest hashes. Piper grants no license over voice models. Retain the card and review the terms for the exact distributed files and intended use before bundling. |
| [Piper 1.9.0](https://pypi.org/project/piper-tts/1.9.0/) | Match the GPL wheel to its exact source, local patches, native components and build instructions. |
| [Qt for Python](https://doc.qt.io/qtforpython-6/licenses.html) | Inventory the actual Qt libraries and plugins shipped, their selected license options and third-party notices. |
| [FFmpeg](https://ffmpeg.org/legal.html) | Record both executable hashes, version and build configuration. Reject nonfree builds. Review enabled libraries individually. |
| MRX, Whisper, VAD and OPUS | Archive pinned license texts and notices alongside the applicable weights, converted files and source revisions. |

The inventory covers the active Python environment and records whether the
local `ffmpeg`, `ffprobe`, `whisper-cli` and
`whisper-vad-speech-segments` executables are available. For each found tool it
captures the resolved path, file size, SHA-256 and version output (`-version` for
FFmpeg and FFprobe, `--version` for Whisper). Missing
tools are reported as `not_found` evidence and do not fail the inventory;
compare this report with the actual staged installer contents on each target
platform. For FFmpeg and FFprobe it also records `-buildconf` output. A found
media tool with a missing hash, failed or empty version query, unavailable
build configuration or `--enable-nonfree` triggers an inventory issue and a
nonzero exit status. Reports
contain local absolute paths, so review them before sharing.
This evidence does not establish license compliance or prove that a binary is
included in an installer. Keep private backups and test videos out of it.
Recognized license and notice files in installed Python packages include their
relative package path, presence status, size and SHA-256. This fingerprints the
files available in the inspected environment; it does not prove which files or
native libraries an installer contains, nor establish redistribution rights.
Packages with missing or placeholder license metadata are listed as inventory
issues and make the command return a nonzero status, so they receive explicit
review before a report is treated as complete. Metadata presence alone is not
license approval.
Pass `--bundle PATH` with an expanded installer staging directory to include a
relative-path, size and SHA-256 manifest of its regular files. An empty or link-only tree and incomplete directory scans are inventory issues.
Links are recorded without following them. Readable files remain in the report.
For each staged ffmpeg or ffprobe file (case insensitive, optional .exe),
`tool_hash_match` compares its SHA-256 with the same tool inspected on PATH.
A mismatch, missing reference hash (null), or a link under those names raises
an issue. The scan does not run binaries discovered in the tree. Use a trusted
PATH matching the target build. Renamed binaries require manual review.
Expand package formats such as `.pkg` first. This records the staged bytes for comparison; it
does not identify every component's license or prove that staging matches an
installed application.
The native preview build writes this manifest beside the app and the CI
packaging workflow writes a SHA-256 file beside each preview installer. On
macOS, CI also installs the PKG, checks its installer receipt and launches the
installed app's smoke check; Windows CI installs the EXE, launches its smoke
check and verifies that the uninstaller removes the app executable. These are
engineering-preview evidence artifacts, not release authorization or
substitutes for clean physical-machine testing.

Before first launch the installer tests run
`python -m source.installed_files INVENTORY_JSON INSTALLED_APP_DIRECTORY`
against the build's staging inventory. Missing, changed or unexpected files
and changed symlink targets fail the test. On Windows only the regular
unins000.exe and unins000.dat files added at the install root are allowed.
The comparison covers file contents and link targets, not permissions or
extended attributes.

## Beta engine candidates (2026-12-28)

The internal SpeechEngine interface adds no runtime dependency. Piper remains the default. The [Supertonic 3 model card](https://huggingface.co/Supertone/supertonic-3) distinguishes MIT sample code from [OpenRAIL-M model terms](https://huggingface.co/Supertone/supertonic-3/blob/main/LICENSE). No assets or third-party code were imported. Before any distribution, record the precise revision, provenance, checksums, usage restrictions, notice requirements and offline test results for each component. See the [beta plan](BETA_ENGINE_HU.md).
