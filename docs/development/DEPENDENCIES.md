# Dependency inventory · 2026-12-08

Only original code and examples are included in the repository. Keep the two
backup archives private pending review. Each `source/assets.json` URL pins a revision.
SHA-256 identifies the downloaded bytes. A checksum does not grant rights.

| Component | Role and current decision |
|---|---|
| [Whisper](https://github.com/openai/whisper) and [whisper.cpp](https://github.com/ggml-org/whisper.cpp) | MIT. Preserve notices for code and converted base.en weights. |
| [Silero VAD GGML](https://huggingface.co/ggml-org/whisper-vad) | Modellkártya: MIT; 5.1.2, rögzített revízió és SHA-256. A továbbterjesztés előtt a teljes származási lánc és licencek ellenőrizendők. |
| [OPUS-MT](https://huggingface.co/Helsinki-NLP/opus-mt-en-hu) | Model marked Apache-2.0. Preserve license, notices and modification records. Load only trusted weights. |
| [Piper](https://github.com/OHF-Voice/piper1-gpl) | GPL-3.0-or-later. Retain corresponding source for the exact distributed binary. The source snapshot may differ from the installed wheel. |
| [Imre](https://huggingface.co/rhasspy/piper-voices) | Pinned card names RDH and CC0 recordings. Hold public model bundling until weight redistribution rights are clear. |
| [MERL MRX](https://github.com/merlresearch/cocktail-fork-separation) | Optional research candidate. Source archive includes four MIT checkpoints per .reuse/dep5. Experimental runtime integration: separately extracted, SHA-256 checked source and default SNR weights; PyTorch 2.8 CPU. No upstream files bundled. |
| [FFmpeg](https://ffmpeg.org/legal.html) | External executable. Review exact build, codec terms and source obligations before shipping. Exclude nonfree builds. |

Before distributing installers, inventory platform wheels and native libraries,
including PyTorch, Transformers, SentencePiece, sacremoses, ONNX Runtime and
eSpeak NG. Record licenses, notices, build flags and corresponding sources.
Avoid bundling unreviewed weights. Confirm rights to publish each input video.
The archive is a partial backup. Rebuild and test on Apple Silicon and Windows
before release. Compare separated guitar attacks and fret noise against the
original on real recordings. Keep source audio selectable.


MRX attribution: D. Petermann, G. Wichern, Z.-Q. Wang and J. Le Roux,
“The Cocktail Fork Problem: Three-Stem Audio Separation for Real-World
Soundtracks,” ICASSP 2022, [paper](https://arxiv.org/abs/2110.09958).
Copyright (c) 2023 Mitsubishi Electric Research Laboratories (MERL), MIT.
Retain upstream license and notices with any future distribution.
