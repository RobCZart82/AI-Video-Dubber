# AI Video Dubber — Developer setup and technical guide

RobCZart · 0.1.10-dev · GPL-3.0-or-later

Create an English/Hungarian MP4 with selectable audio tracks. The desktop and command-line
prototype runs locally after setup. Use the manual workflow for pre-render subtitle review.

[Magyar útmutató](GUIDE_HU.md) · [Dependencies and distribution](DEPENDENCIES.md) · [Fejlesztési napló](DEVELOPMENT.md) · [Audio preservation plan](AUDIO_PRESERVATION.md) · [Béta motorfejlesztési terv](BETA_ENGINE_HU.md)

## Setup

Run the commands from the repository root. Application code and the pinned model manifest live in `source/`; downloaded models remain in the ignored root-level `assets/` directory. Use `python -m source.<module>` instead of the former root-level script commands.

Use Python 3.11 or 3.12 in a virtual environment. Install FFmpeg and ffprobe
on PATH. Install the Python packages with `python -m pip install -r requirements.txt`.
The runtime pins PyTorch 2.8.0 for the manifest-pinned OPUS model. A local
test with PyTorch 2.16.0 could not load its legacy checkpoint with the current
Transformers version. Recheck the real model before changing this pin.

After preparing `assets/opus`, the optional offline translation smoke test can
be run with `AVD_OPUS_TEST_MODEL=assets/opus python -m unittest -v tests.test_translation_runtime`
on macOS/Linux. In PowerShell, set `$env:AVD_OPUS_TEST_MODEL = 'assets/opus'`
first, then run `python -m unittest -v tests.test_translation_runtime`.

Automatic dubbing first loads the local translation model and translates a
short sentence before transcription starts. This adds a brief model load to
each automatic run and catches incompatible runtimes early. Reviewed subtitle
inputs skip this check. To run it separately, use
`python -m source.translation_check assets/opus`.

For transcription, install whisper-cli or extract the pinned whisper.cpp source,
run the following in its folder and put the built executable on PATH.

```sh
cmake -S . -B build -DWHISPER_BUILD_TESTS=OFF
cmake --build build --config Release --target whisper-cli
```

For a complete local archive, run `python -m source.assets fetch assets` (about 1 GB).
Use --group imre, opus, whisper, vad or sources for a subset. Run
`python -m source.assets verify assets` offline to check sizes and SHA-256.
Keep a backup. Regenerated upstream ZIPs can differ even at the same commit.
Investigate mismatches before changing the manifest.

Simple Mode also requires `whisper-vad-speech-segments` on PATH and the pinned Silero model (`python -m source.model_setup assets mrx` prepares the required models). Its translation uses `--technical-glossary` and narration uses `--compact-hu --max-tempo 1.25`; both switches are optional for manual CLI use. Before shortening an eligible phrase, protected automatic narration tries the full wording if it could fit at up to 1.10× speed. It checks the resulting audio length before accepting it. The automatic pipeline can also use spare time as described below.

## Desktop interface

After setup, run `python -m pip install -r requirements-desktop.txt` and
`python -m source.simple` for the experimental Simple Mode or
`python -m source.desktop` for the developer workflow. In the latter, select a stage to start from an existing file or work
through the four steps. Each successful stage fills the next input. Review
Hungarian subtitles in a text editor before generating speech. Use a new
filename for every render. Recheck input paths when switching projects.

The UI is constructed in Python with Qt widgets and code-defined styling.
Keep the interface scalable and free of bitmap skins, generated UI files and
external layout templates. The About dialog displays the supplied light or
dark SVG artwork to match the current color scheme.
Review Qt module licenses and platform plugins before packaging.

## Dub an English MP4

```sh
python -m source.dub transcribe input.mp4 assets/whisper/ggml-base.en.bin en.srt
python -m source.translate en.srt assets/opus hu.srt --phrases examples/guitar.json
# Review the Hungarian text and cue boundaries in hu.srt.
python -m source.dub speak hu.srt assets/imre/hu_HU-imre-medium.onnx hu.wav
python -m source.dub export input.mp4 hu.wav bilingual.mp4
```

Use new output filenames. An existing English or Hungarian SRT lets you skip
earlier stages. Phrase overrides match whole cues ignoring punctuation and case.
Simple Mode uses `speak --reuse-voice` to keep one Piper model loaded across
consecutive cues and shortening attempts. Changing the model reloads it.
Without this flag, the CLI starts Piper once per synthesis attempt.
Both paths reuse a single temporary clip. By default the manual CLI rejects overlong speech so you can shorten
the text or extend the interval. Keep cues ordered and non-overlapping.

Export copies the first video and selected original audio stream, adding Hungarian
AAC as default. Other audio streams and subtitles are omitted. Use MP4-compatible
inputs starting at zero. The Hungarian track contains narration only unless
you pass `--bed background.wav` with an aligned dialogue-free mix. The original
English track retains all sounds. Experimental separation is described below. Embedded subtitles and standalone full-dubbing installers are future work.

### Custom audio language metadata (CLI)

When importing an already generated narration in another language, label the
original and dubbed tracks using lowercase three-letter ISO 639-2 codes:

```sh
python -m source.dub export input.mp4 narration.wav bilingual.mp4 --source-language deu --target-language fra
```

Defaults remain `eng` and `hun`. These options label tracks only; they do not
translate speech or enable additional language models. The exporter checks code
syntax and the resulting track metadata, not the actual spoken language.

### Automatically detect candidate speech windows (optional)

Build the additional target from the pinned whisper.cpp source:
```sh
cmake --build build --config Release --target whisper-vad-speech-segments
python -m source.assets fetch assets --group vad
python -m source.dub detect-speech input.mp4 assets/vad/ggml-silero-v5.1.2.bin speech.srt
```
Put the executable on PATH. The desktop workflow also offers an optional
mask-detection step; after detection it returns to export with the mask filled.
Review `speech.srt` before using it as `--speech-mask`. This is not a transcript,
language detector, singer classifier or separation model. A zero-cue mask is valid.

To measure missed and extra speech windows, create a manually annotated reference
SRT on the same timeline and compare it with the detector output:

```sh
python -m source.vad_eval reference.srt speech.srt
```

The JSON report includes interval recall, precision, F1 and the exact missing and
extra intervals. These figures measure timing overlap only; they do not prove
that the detector distinguishes speech from singing or music. Keep private audio
and its annotation outside the repository.

### Preserve original demonstrations (experimental)

Use a reviewed **source speech** SRT, with only the intervals to be replaced:

```sh
python -m source.dub export input.mp4 hu.wav bilingual.mp4 --speech-mask en.srt
```

Outside these intervals, the original decoded mono/stereo PCM background is
copied unchanged. Inside, it fades to silence (35 ms edge crossfades), so music
under speech is not retained yet. Optionally add `--bed background.wav` for an
already separated, fully aligned dialogue-free background of matching decoded
length. Without a speech mask, the previous bed/narration-only modes still work.
The desktop export has an optional source speech mask field. Review timing and
keep the narration within the same intervals; the mask is not automatic speech
separation. AAC encoding and the export limiter can change the final samples.

### AI background separation (experimental, optional)

Extract the pinned `sources/cocktail-fork-separation.zip` from the asset backup
(or fetch the sources group). Pass its extracted repository folder, containing
`mrx.py` and `checkpoints/default_mrx_pre_trained_weights.pth`. The two files
are SHA-256 verified before loading; use the PyTorch version pinned in `requirements.txt`.

```sh
python -m source.dub separate-background input.mp4 /path/to/extracted-MRX background.wav
python -m source.dub export input.mp4 hu.wav bilingual.mp4 --speech-mask speech.srt --bed background.wav
```

The optional desktop separation step fills the background field upon success.
MRX estimates music and effects separately from speech, in 8-second windows
with 1-second context, CPU only. Output is aligned to the original PCM length
and sample rate (mono/stereo, zero-start audio). Review the speech mask and
listen before exporting; separation can remove wanted sounds or retain speech.
No trained weights or upstream code are bundled. See the dependency inventory
for attribution.

### Reduce residual speech in the separated background (experimental)

```sh
python -m source.dub export input.mp4 hu.wav bilingual.mp4 --speech-mask speech.srt --bed background.wav --bed-gain-db=-12
```

The optional CLI gain is limited to -60 through 0 dB (default 0, unchanged).
It attenuates only the separated background inside speech windows, with the
existing crossfades. The original PCM outside the mask remains unchanged.

Inside each fade, the replacement weight follows cubic smoothstep
`t²(3 − 2t)` and the original weight is its complement. This reduces the
gain step at either end while increasing the slope near the midpoint.
The default 35 ms duration and bed gain are unchanged. Test speech onset
and guitar decay by ear, especially when the separated bed contains residual
speech. PCM comparisons apply before limiting and AAC encoding.
Both a mask and a separated bed are required for nonzero gain. This is not
selective speech removal: music/effects underneath speech also become quieter.
Compare listening results before choosing a setting. The desktop export exposes the same setting as Background level during speech; it is enabled when both inputs are supplied and resets to 0 if either is cleared.

## Reference-based separation quality checks

For controlled tests, create three aligned mono/stereo 16-bit PCM WAV files:
a clean background reference, the same background mixed with speech, and
the estimated background produced by MRX. Keep sample rates, lengths and
levels identical; avoid clipping when preparing the mixture.

```sh
python -m source.audio_quality reference.wav mixture.wav background.wav
```

When controlled source stems are available, provide the clean speech stem too:

```sh
python -m source.audio_quality reference.wav mixture.wav background.wav \
  --speech-reference speech.wav --speech-windows reviewed.srt
```

The JSON report measures error reduction against the reference (positive is
better), background level change (near zero is desirable), full-scale sample
count and exact PCM identity. It also reports these measurements separately
for each channel, so a stereo problem on one side is not hidden by the combined
result. Undefined dB ratios are null, not zero.
The error includes both dialogue leakage and background distortion; it is
not an independent speech-leakage score. With `--speech-reference`, the report
also estimates the speech-correlated component of the residual relative to the
speech present in the mixture. This projection is useful only for aligned,
controlled stems; correlated background changes can affect it, and it does not
measure intelligibility or replace listening. `--speech-windows` takes a
reviewed SRT and adds the same leakage estimate per cue and channel, so a short
bad interval is not hidden by a clip-wide average. It requires the aligned
speech reference.
No AI dependency is required to run the evaluation itself.

## Compare audio in speech-free gaps

After exporting a video, compare its Hungarian audio with the original in
gaps outside a reviewed speech-mask SRT. FFmpeg and ffprobe must be on PATH.

```sh
python -m source.gap_quality input.mp4 bilingual.mp4 reviewed-speech.srt
```

By default the first original audio stream and the unique Hungarian stream
are selected. Use `--source-stream` and `--dub-stream` with absolute ffprobe
stream indices to select others. Both tracks must start at zero and have the
same mono or stereo channel count. The tool decodes temporary 16-bit PCM at
the source sample rate, so allow space for two WAV files.

The JSON reports normalized sample correlation, level change and full-scale
sample counts for each gap window and channel. By default it skips gaps shorter
than 1.5 seconds, excludes 250 ms at each edge of the remaining gaps and splits
long gaps into windows of at most 5 seconds. Adjust `--guard-ms`, `--minimum-ms` and
`--maximum-ms` when needed. A `no_eligible_gaps` result has no measurement.
Silence can produce undefined correlation or level values.

The comparison assumes aligned audio and does not fit a delay or gain.
Resampling and AAC can change samples. These measurements cover selected
speech-free gaps only. They do not establish preservation of music under
speech, translation accuracy or listening quality. Review the actual audio
on both tracks as well.

## Translation timing review

Before generating narration from reviewed subtitles, run:

```sh
python -m source.translation_review en.srt hu.srt
```

The JSON report lists uncovered source intervals and translated intervals outside
the original speech timing, in milliseconds. It accepts merged or split cues;
exit status 1 indicates uncovered source timing, 2 invalid input. A complete
timing match does not establish semantic accuracy or actual speech coverage.
Simple Mode passes `--strict-timing` to also stop with status 1 when a translated
cue extends outside source speech, including across a gap between cues.
For manual review without that option, inspect gaps for demonstrations. The
report does not change either file.

Language warnings also flag possible missing or added negation in overlapping
English and Hungarian cue groups. They are advisory and can miss paraphrases
or mismatches within a group. Review the sentence in context before editing.
In guitar material, term warnings can also identify likely literal translations
of musical notes, the nut, neck relief and the Fender brand, plus untranslated
English plurals such as `pickups` and `frets`. The technical glossary corrects
literal Fender-to-bumper translations in guitar context when the cue has no
explicit automotive wording. It also corrects selected literal renderings of
Squier and the ASR spelling `Squire` when the cue contains guitar-brand context.
Explicitly named people and honorifics are excluded. Review warnings flag
remaining selected literal renderings. These checks cover selected terms only and do
not validate the whole sentence.

For a randomized human comparison of translations, use the
[translation evaluation guide](TRANSLATION_EVAL.md#új-elkülönített-szöveges-próba--2026-12-18).
Keep the answer key separate until the ratings are complete. The score summary
reports critical errors separately from mean scores.

`numeric_token_warnings` compares literal ASCII digit sequences (including
internal decimal/grouping punctuation), with multiplicity, within connected
overlapping cue groups. Differences are advisory, not errors: localized decimal
notation, spelled-out numbers and unit conversions may be legitimate. Matching
tokens do not prove that the numbers have the same meaning. Exit status remains
based on timing and input validity.

To review turns that exceeded the narration time limit, keep the fallback
report from a standalone narration run:

```sh
python -m source.dub speak hu.srt assets/imre/hu_HU-imre-medium.onnx hu.wav --reuse-voice --share-time --protect-gaps --max-tempo 1.25 --compact-hu --fallback-report fallback.json
python -m source.translation_review en.srt hu.srt --narration-fallbacks fallback.json > review.json
```

The optional `narration_fallbacks` field pairs each fallback interval with
all overlapping source and target cues, including their full timestamps and
text. An empty cue list means no subtitle overlaps that interval. Review the
phrasing in context before regenerating narration. The report can contain
private subtitle text, so keep it with the local project. The pipeline uses a
temporary fallback report and logs its intervals; use the standalone command
above when you need to retain the JSON file.

## Protect demonstration intervals (experimental CLI)

Create a separate ordered SRT containing manually reviewed speech-free
demonstration windows, using a label such as "Guitar example" for each cue:

```sh
python -m source.dub speak hu.srt assets/imre/hu_HU-imre-medium.onnx hu.wav --protected-srt demo.srt
```

Any positive-duration overlap rejects narration before synthesis. Touching
boundaries are allowed. No automatic shortening or shifting is performed.
An empty protection file is allowed. This checks subtitle timing only. For export, use the same file:

```sh
python -m source.dub export input.mp4 hu.wav bilingual.mp4 --speech-mask speech.srt --protected-srt demo.srt
```

The mask must exclude all protected intervals, and the zero-start 16-bit PCM
mono/stereo narration must contain only zero samples there (or end earlier).
Intervals must fit original audio. The intermediate background retains original
PCM there; final AAC encoding and limiting can change samples. No automatic
cutting or shifting is performed.

## Verification

From the repository root, run `python -m unittest -v` with FFmpeg and the desktop dependency installed. Tests cover timing, phrase
matching, checksum rejection, stream identity, track selection and overwrite
protection. The first manual smoke test used Linux x86-64, Python 3.12,
CPU PyTorch 2.8, Piper 1.9 and two synthetic English guitar sentences.
Both sentences needed terminology review. No macOS or Windows certification yet.

Original project code is distributed under GPL version 3 or later, without
warranty. See [LICENSE](../../LICENSE). External assets retain their own terms.

## Experimental automatic pipeline

`python -m source.pipeline input.mp4 assets /path/to/extracted-MRX bilingual.mp4`

Before loading models or restoring checkpoints, Simple Mode probes the MP4 and
checks for a video stream, a selected mono/stereo audio stream starting at zero,
a first picture frame within one second, stream end times and approximate
free-space needs beside the output. Full runs estimate the larger of separation and export storage,
including narration and the new AAC track. A temporary hard-link test in the
output directory determines whether to budget extra copies of checkpoints and
the final MP4. This estimate is approximate. The six stages are transcription, translation, timing review, narration,
background separation and export. Simple Mode uses a single Hungarian voice.
Simple Mode uses the only English-tagged mono/stereo track when there is one.
When the choice is ambiguous, the desktop asks you to select a track. The
selected absolute ffprobe stream index is passed through transcription,
separation and export. `source.pipeline` accepts `--audio-stream-index INDEX`;
without it, the pipeline requires exactly one English-tagged mono/stereo
track. For an untagged or ambiguous input, check the audio and supply the
absolute index explicitly. The pipeline preserves three-letter source tags,
including und. Selecting a track does not change the English recognition model. Individual `source.dub` commands also accept
the option and default to the first audio track. Other audio tracks and
subtitles are omitted from export.
There is no automatic speaker recognition.

- Within one transcription job, the last 32 distinct successful short clips
  (up to 12 seconds, at most 12,288,000 bytes of cached PCM) are kept in
  memory in least-recently-used order. Only byte-identical decoded audio
  reuses first-pass text. Each repeat gets its own timestamps and counts
  toward coverage. In transcription-audit.json a hit has reused=true and
  attempts=0. Long windows, music-only labels and retries are not cached.
  Re-encoding, gain changes or shifted boundaries can prevent a match.
- With the technical glossary and music context, standalone commands such as
  "Switch to the bridge pickup" and "Turn the gain down" use Hungarian templates.
  Explicit neck, middle and bridge pickup references establish music context.
  Questions, negated commands, extra instructions and dB amounts do not match
  these templates. Manual phrase overrides take precedence. Review reports flag
  possible_wrong_pickup_position for conflicting explicit positions in simple
  commands, including manually edited subtitles. This is advisory only.
- Translation uses `--group-cues --technical-glossary`. Touching unfinished
  fragments can share a window. Some music rules consult the adjacent cue
  on either side across gaps up to three seconds without merging timestamps.
  Manual phrase overrides take precedence. OPUS-MT remains the translator.
  Timing coverage does not measure meaning or naturalness.
- Narration uses `--share-time --compact-hu --reuse-voice --max-tempo 1.25`
  with `--protect-gaps` and a temporary `--fallback-report`. Only manual runs
  with that report and without gap protection can use up to 300 ms on either
  side. If a turn still exceeds the
  limit, the pipeline excludes it from the replacement mask and logs
  `AVD_ORIGINAL` with its interval. If nothing fits, processing fails.
  Simple Mode also retains `AVD_MISSED` intervals from recognition, shows their
  count after completion or failure, and restores the list at the end of the
  technical log after the rolling buffer has moved on. It also retains
  `AVD_REVIEW` checks for possible numeric, language and pronunciation issues,
  including when reviewed subtitles were supplied. The status shows the count
  and first time after completion or failure. These are advisory signals and
  can include correct paraphrases. A `music` label can still contain speech.
  A standalone WAV lacks the original sound. Use the pipeline for this fallback.
- The MRX background is reduced by 6 dB in replacement windows. Check the
  resulting mix for English leakage and instrument attacks.
- Simple Mode passes `--resume` and `--cancel-file`. Cancellation takes effect
  between stages. Reuse requires matching inputs and the same unused output
  path. Single-voice narration and its detailed report are cached together.
  On resume the verified intervals rebuild the export mask and progress messages.
  If either file is missing or fails verification, narration is regenerated. Runtime versions and, for a frozen worker, the executable
  hash also participate in checkpoint identity. Treat adjacent `.avd-*`
  directories as private media.

### Preparing local review drafts

In Simple Mode, select the video and choose **Prepare subtitle drafts…** from
the gear menu. Select a private parent folder and enter a new folder name.
The two-stage job opens no video export and does not use the voice or MRX model.
Use **Open review folder** after completion, edit the grouped English and
Hungarian SRTs, then select the pair with **Choose reviewed subtitles…**.
The source audio track is selected with the same rules as for dubbing. A stop
request takes effect at the next stage boundary. Draft preparation from the
interface starts a fresh job; the command line supports checkpoint reuse.

To review the actual automatic transcript and translation before synthesis, run

```sh
python -m source.pipeline input.mp4 assets . unused-output.mp4 \
  --prepare-review-dir review-drafts --resume
```

The fourth argument must be an unused MP4 path. No video is exported in this
mode, and the third argument is unused, so `.` is sufficient. Whisper, VAD and
the local translation model are required. The voice and MRX models are not used.
For multiple tracks, pass `--audio-stream-index INDEX`.

The new directory contains `source-en.srt`, `source-en-grouped.srt`, `target-hu.srt`,
`translation-review.json` and `transcription-audit.json`. The reports show
timing and advisory checks, including any gaps to inspect. Review the English
against the audio and the Hungarian against the English. Correct the timing
and text before using the pair with `--reviewed-source` and `--reviewed-target`
as shown below. This step does not synthesize narration or report which turns
will fit the voice. Keep the directory private when the material is private.
The grouped English draft uses the same grouping as translation. The report's
`grouped_source_matches_target` field checks whether its cue times match the
Hungarian draft. Use the grouped version when preparing speaker assignments,
and split and correct both tracks together at speaker changes. The raw English
draft remains available for comparison.
Existing directories are never overwritten. A failed write may leave a partial
directory; inspect it and choose a new directory for the retry. With `--resume`,
completed transcription and translation stages can be reused after interruption.

For an automatic dub, add `--save-review-dir review-files` to retain the exact
generated subtitles, review reports and `narration-fallback.json` from that run.
The directory must be new. It is saved after narration, so it can remain if a
later stage fails. Choose a new directory when resuming. This option cannot be
combined with reviewed subtitles or `--prepare-review-dir`.

If no narration fits, the job fails before export. With review saving enabled,
`translation-review.json` records `narration_status` as `no_narration_fits`
alongside the failed intervals and required tempo ratios.

In `translation-review.json`, `narration_adjustments` lists only inserted
clips that used acceleration or shorter wording. Check `tempo` for the
requested filter factor and `shortened` for wording changes. Durations use
48 kHz frames and timestamps use milliseconds. Cached single-voice narration retains this list.

For fresh and restored single-voice narration, `narration_fallback_details` in `translation-review.json`
lists the original audio intervals and required and maximum tempo ratios.
In adaptive narration with protected gaps, if the primary tempo filter returns
non-silent audio longer than the cue and its speed was below the configured
cap, retry once at the cap from the same unaccelerated samples. Accept only
non-silent audio that fits. This does not move timestamps, trim audio or
raise the cap. The same filter retry applies to eligible reviewed alternatives.

`tempo_limit` means the required ratio exceeded the cap. `still_too_long`
means the processed audio still exceeded its window after acceleration.

```sh
python -m source.pipeline input.mp4 assets mrx output.mp4 \
  --save-review-dir review-files --resume
python -m source.translation_review review-files/source-en-grouped.srt \
  review-files/target-hu.srt --narration-fallbacks review-files/narration-fallback.json
```

### Using reviewed subtitles

Simple Mode can also use the pair. Select the video, then choose **Choose
reviewed subtitles…** from the gear menu. The selection is session-only and
clears when the source video changes. Choose **Use automatic subtitles** to
switch back. The pipeline checks the selected audio duration when processing starts.

Simple Mode also offers **Edit protected intervals…** and **Choose protected
intervals…**. These accept a local SRT of speech-free demonstrations. The
selection clears when the video changes. Reviewed subtitles must leave the
marked intervals clear. Automatic recognition that overlaps a marked interval
causes the pipeline to stop before narration. Review both subtitle tracks and
retry. Draft preparation remains independent of protection settings.

To prepare draft files with the local models, use

```sh
python -m source.dub transcribe input.mp4 assets/whisper/ggml-base.en.bin draft-en.srt \
  --vad-model assets/vad/ggml-silero-v5.1.2.bin
python -m source.translate draft-en.srt assets/opus draft-hu.srt --group-cues --technical-glossary
```

For multiple tracks, pass the same `--audio-stream-index INDEX` to transcription
and the pipeline below. Check the transcript against the audio and edit the
translation before using the reviewed files. Then run

```sh
python -m source.pipeline input.mp4 assets /path/to/extracted-MRX bilingual.mp4 \
  --reviewed-source reviewed-en.srt --reviewed-target reviewed-hu.srt --resume
```

Supply both UTF-8 SRT files. The source must mark the actual speech intervals
of the selected audio track, and the target must cover exactly those intervals
without gaps or extra time. Both must have ordered, non-overlapping cues and
fit within the selected audio. Use `--audio-stream-index` when needed. The
pipeline skips automatic transcription and translation and still checks timing,
generates narration, separates the background and exports the video. The voice
and MRX models remain required. Turns that cannot fit may retain original audio
as described above. Reviewed input changes invalidate resume checkpoints.

Timing checks cannot verify speech boundaries or translation meaning. Review
the source against the audio and the Hungarian text against the source before
running. The reviewed path does not produce a VAD recognition-coverage report.
Keep subtitle files and output private when the source material is private.

For manually protected, speech-free demonstrations, add an SRT of their
intervals with `--protected-srt`:

```sh
python -m source.pipeline input.mp4 assets /path/to/extracted-MRX bilingual.mp4 \
  --reviewed-source reviewed-en.srt --reviewed-target reviewed-hu.srt \
  --protected-srt demonstrations.srt --resume
```

The source and translated cues must both avoid the marked intervals. An
overlap stops the job before narration so you can review the timings.
Export also checks that the narration is silent in the marked intervals.
The protection file is included in resume checks. Mark only intervals that
are genuinely free of speech. Music played under speech still depends on
background separation and listening review.

### Reviewing multiple speakers

The optional offline speaker tool proposes anonymous speaker turns. It does
not identify people. Install its separate dependencies in the project
environment and obtain compatible local segmentation and embedding models.
The [upstream model instructions](https://k2-fsa.github.io/sherpa/onnx/speaker-diarization/index.html)
describe the model choices. Review their terms before redistribution. No
diarization models are bundled or downloaded by this tool.

The local trial used the INT8 `model.int8.onnx` from the
[segmentation archive](https://github.com/k2-fsa/sherpa-onnx/releases/tag/speaker-segmentation-models)
and `3dspeaker_speech_eres2net_base_sv_zh-cn_3dspeaker_16k.onnx` from the
[embedding releases](https://github.com/k2-fsa/sherpa-onnx/releases/tag/speaker-recongition-models).
The tested SHA-256 values were `d582f4b4c6b48205de7e0643c57df0df5615a3c176189be3fc461e9d18827b5d`
and `f1ee61be04000b50392a63442e5dd9feaea7e81dddd494d3647cf1c3d88a1498`
respectively. Model provenance and redistribution terms need separate review.

```sh
python -m pip install -r requirements-diarization.txt
python -m source.speaker_diarization analyze input.mp4 segmentation.onnx embedding.onnx review.json \
  --cues reviewed-en.srt
```

FFmpeg and ffprobe must be on PATH. The first audio stream is used unless
`--audio-stream-index` selects an absolute stream index. Use
`--num-speakers 2` when the count is known. The default `-1` estimates
the count and can split or merge speakers incorrectly. Labels are anonymous
within this run and can change on another run. Music and overlapping speech
can affect the result. Long recordings require temporary disk space and
additional memory for inference.

Review the turns against the audio. Each cue has a suggested label when
one speaker covers at least 80% of its duration. Multiple speakers, overlap
and low coverage are flagged for review. Set the `speaker` field for every
cue after listening. A suggestion alone is never used as an assignment.
If a cue crosses a speaker change, split the source and translation at the
same time and analyze the revised source again.

Create a local `voices.json` mapping each reviewed label to a Piper ONNX
file. Paths are relative to that JSON file. For example

```json
{
  "speaker_00": "voices/first.onnx",
  "speaker_01": "voices/second.onnx"
}
```

```sh
python -m source.speaker_diarization manifest reviewed-en.srt reviewed-hu.srt review.json voices.json speakers.json
python -m source.pipeline input.mp4 assets /path/to/extracted-MRX bilingual.mp4 \
  --reviewed-source reviewed-en.srt --reviewed-target reviewed-hu.srt \
  --speaker-manifest speakers.json --resume
```

The two subtitle files must have identical cue times. Each selected voice
needs its matching `.onnx.json` file. The pipeline uses strict timing for
multiple voices and stops if a cue cannot fit within the 1.25× limit.
Shorten the translation or review the timing and assignments before retrying.
The manifest and voice files participate in resume checks. Automatic speaker
selection in Simple Mode and quality validation on real multi-speaker
recordings remain open.

## User manual PDFs

The English and Hungarian preview PDFs in `docs/user/` are generated from the
corresponding Markdown manuals. Install the optional documentation dependencies
and rebuild both after editing either source or the PDF builder:

```sh
python -m pip install -r requirements-docs.txt
python -m source.manual_pdf
python -m source.manual_pdf --check
```

The check compares each PDF's source fingerprint with the Markdown, builder,
dependency manifest, screenshots, fonts and font notice. The builder embeds DejaVu Sans for
Hungarian characters and includes its notice. Review rendered pages after
changes, especially tables, page breaks and links. These PDFs are previews.
Final release review, installer screenshots and platform verification remain open.

To refresh the Simple Mode screenshots, install the desktop dependencies and
run `python -m source.manual_screenshots --candidate-bundle /path/to/avd-runtime`.
Use the runtime directory from a native candidate build. The capture shows the
candidate window before model setup with empty paths. For a headless capture,
set `QT_QPA_PLATFORM=offscreen` and `QT_SCALE_FACTOR=2`. Use `--output` to write
to a separate folder for review. Review the images visually before rebuilding
the PDFs. Physical installer screenshots and final platform walkthroughs remain pending.

## Reproducible source archive

From a Git checkout, build a preview archive from a specific commit and
verify the archive and its adjacent SHA-256 file.

```sh
python -m source.release_source build --ref HEAD --version 0.1.0-beta.1 --output-dir /path/to/new-output
python -m source.release_source verify /path/to/new-output/AI-Video-Dubber-0.1.0-beta.1-source.zip
```

For the final release, use the actual release tag as the reference and add
`--require-tag`. This checks that `v0.1.0-beta.1` points to the selected commit.
The archive contains the committed regular files, including build scripts,
manifests, documentation and notices. Untracked files, local models and private
media are excluded. The embedded manifest records the commit, file sizes,
modes and hashes. The sidecar covers the complete ZIP. Verification checks the
archive against these records; it does not independently prove who published it.
Builds refuse to overwrite existing output files. Symlinks and submodules
require a separate review and are rejected.

## Native engineering preview

Use native 64-bit Python 3.12 on Windows x64 or Apple Silicon in a fresh environment.

```sh
python -m pip install -r requirements-desktop.txt pyinstaller==6.22.3 piper-tts==1.9.0
python packaging/build.py
```

This rebuilds the preview in dist and replaces previous build output of the
same name. The preview exercises the Simple Mode window, the worker dispatch
table, and a real subtitle review from a separate working directory. Pinned
models and MRX source can be prepared from the original sources in the preview,
but external media tools and the Python runtime are not bundled. Piper is
included for a local voice test.
Do not distribute it as an installer. Manual workflow runs and main pushes retain installer artifacts for three days.

After building the preview, run `python packaging/build_installer.py` on the
same platform. Windows requires Inno Setup 6. Test only on a
development machine. Do not publish these unsigned engineering previews.
Open **Test Imre’s voice** from the gear menu. If prompted, select the verified Imre ONNX file beside its matching
.onnx.json and choose a new WAV filename. The video picker is available
for UI testing only until a local engine is connected in Settings.

An optional `--build-version 0.1.0-beta.1` sets the version displayed by the
application and recorded in the native preview metadata. The installer builder
reads that metadata. macOS package receipts use the numeric part of the version,
while the Windows installer displays the full version. This stamp alone does
not create a release tag or establish release readiness.

### Local native worker bundle (experimental)

The optional builder creates a console worker with the Python runtime and its
translation and voice dependencies. Build on the target operating system and
architecture in a fresh Python 3.11 or 3.12 environment. Install
`requirements.txt` and `requirements-packaging.txt` first. The output must be
a new directory inside an existing folder.

```sh
python packaging/build_worker.py --output dist/avd-worker \
  --opus-model assets/opus \
  --voice-model assets/imre/hu_HU-imre-medium.onnx
```

The model arguments run real local smoke tests. Without them, the builder checks
only worker dispatch and command help. The resulting `avd-worker` executable
accepts `-m source.pipeline` and the worker commands it launches. It can be used
as the `python` executable in a machine-local connection file for a private
preview. The media tools and model files remain separate. This does not create
a complete installer or establish that the bundled dependencies may be distributed.
Review the exact bundle and its third-party notices before any distribution.
The builder also writes `avd-worker.build.json` beside the worker directory.
Keep this record with the directory when moving it.

### Optional native preview with a bundled worker

For a machine-local integration test, the native preview can include the worker
and media tools. Build the worker on the target platform first. Prepare a
separate tools directory containing `ffmpeg`, `ffprobe`, `whisper-cli` and
`whisper-vad-speech-segments` (with `.exe` on Windows), together with any
libraries those tools require. The tools must match the target architecture.

```sh
python packaging/build.py --worker-dir dist/avd-worker --tools-dir /path/to/native-tools
```

The build checks the embedded worker and starts each tool. The preview offers
model preparation on first launch and connects the included worker after the
required files are present. Models are downloaded separately into the user's
application data folder. The normal preview build remains available without
these options. Do not combine them with `AVD_LOCAL_RUNTIME`.

The bundled preview is for local testing. A successful build does not verify
the full installer on a clean machine or establish redistribution rights for
the particular worker, tools and libraries. Review the actual package before
any distribution.

### Native release candidate

To assemble the planned beta installer locally, supply the native worker and
real media tools described above. Build the worker and application from the same
clean checkout and keep the worker's adjacent build record. Build with an
explicit version.

```sh
python packaging/build.py --worker-dir dist/avd-worker --tools-dir /path/to/native-tools --build-version 0.1.0-beta.1 --candidate
python packaging/build_installer.py
```

The candidate uses the product installer identity and creates a versioned
macOS or Windows package in `dist`. The models are prepared separately on
first use. The installer tests recognize the candidate from the build metadata.
The candidate builder compares the worker record and files with the checkout,
and records fingerprints of the worker and media-tool input directories. The
installer record carries these values into release assembly. Rebuild the worker
after changing the source commit or its files. The records describe build inputs
and do not establish redistribution rights or independently authenticate the builder.
The macOS CI packaging test uses tool fixtures that cannot process video.
Windows CI builds with real tools and runs the installed worker on a disposable
video made from a pinned upstream speech sample and a generated picture. The
installed application starts with an empty model folder, confirms model
preparation through Simple Mode, and starts processing from the interface. It
checks the original encoded picture and audio, output languages and the
default Hungarian track. The tools and sample are prepared by
`packaging/prepare_windows_video_test.ps1` using pinned [Whisper](https://github.com/ggml-org/whisper.cpp/releases/tag/b5907)
and [FFmpeg](https://github.com/GyanD/codexffmpeg/releases/tag/9.1) archives.
These CI inputs are not a distribution approval or a physical Windows test.
Candidate construction does not publish a release or create a tag. Clean-machine
video tests, listening review, distribution review and final source archive
verification remain necessary before publication.

For a physical Windows test, the **Native worker smoke** workflow can retain
the Windows candidate. After reviewing the distribution terms for the actual
components, run the workflow manually for the intended source ref and enable
**Upload the Windows candidate for local testing after distribution review**.
The `windows-candidate-<commit>` artifact contains the installer, checksum,
build record and inventory. Repository readers may be able to download it.
It is retained for seven days. The macOS CI fixture bundle is unsuitable for
video processing, so it is not included. The upload is off by default and no
GitHub release is created. Build the macOS candidate with real tools from the
same commit for release assembly.

### Assemble release files locally

Build each native candidate from a clean checkout of the same commit. The
installer builder writes a `.sha256` file and a `.build.json` record beside each
installer. Keep both when transferring the files between machines. Build the
source archive from the matching release tag using `--require-tag` as described
above. The tag and final publication are separate steps.

Generate candidate manuals in a separate folder and review the rendered pages,
links and screenshots in both languages. The version must match the installers
and intended source tag. Relative links in the PDFs point to that tag.

```sh
python -m source.manual_pdf --candidate-version 0.1.0-beta.1 --output-dir /path/to/new-manuals
python -m source.manual_pdf --candidate-version 0.1.0-beta.1 --output-dir /path/to/new-manuals --check
```

With the reviewed English and Hungarian PDFs and release notes available, run
the following from the checkout. The output folder must be new.

```sh
python -m source.release_stage \
  --source /path/to/AI-Video-Dubber-0.1.0-beta.1-source.zip \
  --mac /path/to/AI-Video-Dubber-0.1.0-beta.1-macOS-arm64.pkg \
  --windows /path/to/AI-Video-Dubber-0.1.0-beta.1-Windows-x64.exe \
  --manual-en /path/to/manual-en.pdf --manual-hu /path/to/manual-hu.pdf \
  --notes /path/to/release-notes.md --output /path/to/new-release-folder
```

The assembler checks the source archive, installer checksums and recorded commit
and writes `SHA256SUMS` and a release manifest. Build records describe the local
checkout observed during construction. They do not authenticate the builder or
verify the contents of the supplied manuals and notes. Review the exact tools,
licenses, platform results and listening results before publishing any files.
The assembler never uploads or publishes them.

### Native installer checks

The preview workflows install the generated package on a clean CI runner and
run the installed application's smoke tests. For the optional bundled layout,
the worker workflow also tests the installed worker and tool entry points.
On macOS its media-tool fixtures check packaging and invocation only. On
Windows the workflow prepares real media tools and passes `-VideoRoot` to the
installer test. The installed application prepares its own models in a new
test folder, processes a disposable video and writes a workflow report. The
test checks encoded streams and track metadata. The generated picture and
speech sample do not test guitar audio quality or replace a physical-machine
installation and listening review.

For a bundled candidate, `--workflow-smoke-test VIDEO OUTPUT MODEL_ROOT REPORT`
exercises the first-run interface. Use new paths in a disposable test folder.
It downloads the pinned models into `MODEL_ROOT` and writes the video and
report to their supplied paths. Existing output, model and report paths are
rejected. The test is intended for automated validation and needs a working
network connection for the initial download.

After building the preview, create the package with
`python packaging/build_installer.py`. Windows requires Inno Setup 6.
On a clean test machine, run `bash packaging/test_installer.sh` or
`./packaging/test_installer.ps1` respectively. Add `--bundled` or `-Bundled`
when testing the optional bundled preview. These scripts install the package
and remove the test installation afterward. They refuse an existing preview
installation. The macOS test removes the app and its package receipt.

### Machine-local integration test on Apple Silicon

The default installer stays in voice-preview mode. For a private build, set
`AVD_LOCAL_RUNTIME` to an absolute path ending in `local-runtime.json` before
running the build. Its JSON keys are `python` (absolute venv interpreter),
`assets` (verified model root), `mrx` (prepared model directory) and `bins`
(ordered list of absolute directories for whisper-cli, whisper-vad-speech-segments,
ffmpeg and ffprobe). Only use trusted directories. This config runs local
executables and embeds machine-specific paths. Never publish that package.
The worker modules are staged in worker/source inside the app. Keep the
external runtime and models in place for the lifetime of the test.

### Session-only connection in the native previews

The Mac and Windows packages include the Python worker sources. Prepare a
separate Python environment with `requirements.txt`, and install or build
`whisper-cli`, `whisper-vad-speech-segments`, `ffmpeg` and `ffprobe`. The
preview's **Prepare AI models…** action downloads only the pinned model files
and MRX source; it does not install this environment or these tools.

In Settings, **Create connection file…** guides selection of the Python
executable, model and MRX folders, and the folders containing each of the four
tools. A shared tools folder fills the remaining fields when browsed. Choose
a folder for the new `local-runtime.json`, then accept Settings. Existing
files can still be connected with **Connect…**. Creation checks the selected
paths and refuses to overwrite an existing file. The connection is active
only for the current session.

Alternatively, create a trusted `local-runtime.json` with absolute paths.
For example, on Windows:

```json
{
  "python": "C:/avd/.venv/Scripts/python.exe",
  "assets": "D:/avd/assets",
  "mrx": "D:/avd/mrx",
  "bins": ["C:/avd/tools/bin"]
}
```

The `bins` folder must contain all four tools; Windows names normally end in
`.exe`. In Settings, connect this file and confirm with **OK**. Paths are read
once and remain in memory. Cancel discards changes. Disconnect or quit to clear
them. The file check covers presence and executable permissions, not
authenticity or Python dependency versions. Verify the model set separately.
The optional private Mac build still uses its embedded configuration. Full
Windows processing still requires a physical-machine integration test.

### CI triggers

Core tests and Native preview run for pull requests and pushes to main.
For a branch without a PR, choose Run workflow and select the branch.
A new commit supersedes the older run of the same workflow on that PR.
Manual and main runs are independent. Only manual and main native runs
upload installers. Check the run and commit before using any preview.

### Experimental synthesized tail retry

For `source.dub speak`, add `--retry-quiet-tail` only with
`--protect-gaps --fallback-report report.json --explain-fallbacks`.
An individual cue exceeding the tempo cap can lose up to 150 ms of quiet
synthesized tail. Check `quiet_tail_frames_removed` in the adjustments
(48 kHz frames). Listen for lost endings, since quiet audio can contain
speech. This experiment is disabled in Simple Mode.

### Experimental approved silence

Add `--gap-audio original.wav --gap-labels labels.srt` to `source.dub speak`
with `--protect-gaps --fallback-report timing.json --explain-fallbacks`.
Use aligned zero-start original 16-bit PCM and SRT labels `safe` or
`protected`. Only adjacent digital silence explicitly marked safe may extend
a cue, up to 5 s after and 2 s before, with a 300 ms guard. Protected labels also block
overlapping input cues before synthesis. The rendered narration must be silent
in protected windows. Verify file alignment separately.
The report records `approved_before_ms` and `approved_after_ms`.

### Reviewed wording for a missed cue

For a local narration trial, supply a second UTF-8 Hungarian SRT with only
the alternatives you have checked against the English audio. Each interval
must match an original target cue exactly. Review names, numbers, negation
and intent first. The command cannot establish equivalent meaning.

```sh
python -m source.dub speak target-hu.srt imre.onnx voice.wav \
  --fallback-report attempts.json --explain-fallbacks --protect-gaps \
  --max-tempo 1.25 --reuse-voice --reviewed-short alternatives.srt
```

The standard rendering runs first. An overlong cue gets one alternative
synthesis within the same boundaries and tempo cap. If the first tempo
filter overruns below the cap, the unaccelerated alternative audio gets
one more filter pass at the cap. This does not run Piper again. A silent or still overlong
alternative leaves the interval in the fallback list. A successful adjustment
records `reviewed_alternative_frames_48k` before tempo processing. Keep the
alternative SRT with the report. Do not combine with gap extension or quiet
tail removal. In Simple Mode select a reviewed English/Hungarian pair first, then
choose **Choose shorter Hungarian alternatives…**. The pipeline also accepts
`--reviewed-short alternatives.srt` alongside `--reviewed-source` and
`--reviewed-target` for single-voice jobs. The app snapshots the validated
text and includes its digest in checkpoint identity. Switching the input,
changing the reviewed pair or enabling automatic subtitles clears the choice.
The advisory `check_motivation` flag highlights a possible change from wanting
to doing something under obligation. It never rewrites subtitles.

## Windows and media regression checks (2026-12-23)

Use an MP4 with a Unicode title such as Árvíztűrő 🎸. Compare probe_audio_tracks with Python -X utf8=0 and -X utf8=1 on a Windows machine using CP1250. The results should match. ffprobe JSON is read as bytes to avoid locale-dependent pipe decoding.

Full jobs check each intermediate against the classic RIFF limit before processing. Draft jobs only need 16 kHz mono PCM. Test seven hours at 48 kHz stereo with synthetic metadata. Full processing should reject it and draft preparation should pass the size check. This estimate uses declared durations and cannot account for malformed timestamps or decoder padding.

The export check requires one non-cover picture, the expected language pair and audio default flags [0, 1]. Verify stream hashes separately for release acceptance. Run python -m unittest -v and python -m source.manual_pdf --check after a fresh checkout. The PDF inputs use LF on both Windows and Unix.

Manual phrase keys now retain question marks and colons before numbers. Review existing --phrases dictionaries for entries that relied on ignoring those characters. The possible_reversed_switch advisory only checks short, isolated on/off commands. Review warnings by ear before publication.

## Fallback mask regression check

Run `python -m unittest tests.test_fallback_mask`. Ordered, non-overlapping fallback windows are scanned in O(cues + windows) time after parsing. Only fully contained cues leave the mask. Verify both the renumbered SRT and the original-audio events against the exhaustive reference. For a timing comparison use 6000 cues spaced 500 ms apart, each 400 ms long, retaining the original audio for every third cue starting at zero. Compare median time over five runs and verify identical output bytes.
