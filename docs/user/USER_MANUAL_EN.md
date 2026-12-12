# AI Video Dubber — User manual (English)

**Draft for the 0.1.0-dev preview.** This manual will be expanded before the first
public installer release. The current application is not a one-click product yet.

[Home](../../README.md) | [Magyar kézikönyv](USER_MANUAL_HU.md)

## 1. Before you start

You need a computer with the preview and its local AI models configured.
Windows and macOS are the target platforms. There is no installer yet;
the [developer guide](../development/DEVELOPER_GUIDE.md) explains the technical setup.
Use a video you are entitled to process, and keep the original file.

## 2. Create a dubbed video

Open the desktop application after setup. In the Workflow menu:

1. Select your English video and create its speech transcript.
2. Translate the transcript into Hungarian.
3. Review the translated subtitle file in a text editor. Check names, numbers,
   technical terms and missing sentences.
   In stage 3, optionally select both SRT files and press **Check translation timing and numbers**. Review the timing gaps and number warnings in the details panel; this does not verify meaning or edit files.
4. Generate the Hungarian voice. If a sentence does not fit its time slot,
   shorten it without changing its meaning or carefully adjust the timing.
5. Export to a new MP4 filename. The original file is not overwritten.

Optional steps detect speech windows and estimate a separate background track.
They are experimental. Review the speech mask and listen to the result;
otherwise, the new track may contain only narration or unwanted speech residue.

In the export step, with both a reviewed speech mask and separated background selected, you can adjust **Background level during speech** (0 to −60 dB). Start at 0 dB and compare a quieter setting, such as −12 dB, if the original voice remains audible. Music under speech also becomes quieter; sounds outside the mask are preserved in the intermediate background.

### Experimental Simple Mode


The local Silero model detects separate speech windows; it can miss or misclassify sounds. A limited guitar terminology glossary corrects selected terms. When Hungarian narration exceeds its time slot, selected equivalent shorter phrases are tried before acceleration; the subtitle remains unchanged. This is not a general semantic summarizer.
Simple Mode automatically joins touching unfinished sentence fragments for translation, without extending narration into gaps detected by the transcript. It may speed up longer narration by up to 25% without changing pitch; if it still does not fit, processing stops rather than truncating speech. These are experimental defaults, not a guarantee of correct translation or preservation of undetected sound demonstrations.

Simple Mode provisionally reduces the separated background by 6 dB during detected speech to reduce original voice leakage. Music under speech is also quieter. The speech-free regions remain unchanged in the intermediate PCM background; imperfect speech detection and final audio encoding can affect the result.

### Protect a sound demonstration (optional)

In stages 3 and 4, select the same **Protected demonstrations (optional)** SRT
file. Use **Edit protected demonstrations…** to enter SRT start/end times and a short label for each speech-free example. Save to a new filename; existing files are not overwritten. Export also requires a reviewed speech
mask excluding those intervals. Overlapping narration or mask intervals are
rejected rather than silently edited. Listen to the finished result.

## 3. Watch the finished video

Open the exported MP4 in a player that supports multiple audio tracks, such as VLC.
Use the player's Audio menu to switch between Hungarian and the original English
track. Hungarian is the default in the current workflow.

## 4. Troubleshooting

- If the output filename already exists, choose another name.
- If translation is incorrect, correct the subtitle file before generating audio.
- If the program stops because a sentence is too long, adjust its wording or timing.
- If music is missing or original speech is audible, check the optional background
  and speech-mask settings. Keep the original track for comparison.
- If a processing tool or model is missing, see the developer setup guide.

## 5. What AI dubbing can and cannot do

When speech, music and sound effects are already mixed together, AI can only
estimate their separate sources. Perfect separation is not guaranteed.

| Situation | What you may hear |
|---|---|
| Music or instrument demonstrations without speech | Usually easier to preserve; incorrect speech detection can still affect them. |
| Speech over music, guitar playing or environmental noise | Some original speech may remain; background sounds may become quieter, distorted or disappear. |
| Reverberant, noisy or heavily compressed recordings | Ringing, metallic or intermittent artifacts and less accurate speech recognition. |
| Several people speaking at once | Words or speaker assignments may be missed or confused. |

Speech recognition, translation and synthetic pronunciation can also make
mistakes, especially with names, numbers and technical terminology. The dubbed
voice may not match the original person's expression or lip movements.

Keep the original audio track. Compare the result with it, review the transcript
and speech mask, protect speech-free demonstrations, and try a different
background level if needed. Lowering the background also lowers wanted sounds
during speech; it cannot recover sounds already lost during separation.
If a result is unsuitable, retain the original or revise the settings rather
than assuming the AI has recovered every sound. The present preview does not
automatically recognize multiple speakers or reliably separate overlapping voices.

## 6. Planned manual additions

Installer instructions for Windows/macOS, first-run model setup, illustrated
screen-by-screen walkthrough, audio-preservation controls, voice and language
selection, accessibility, troubleshooting and a glossary. Only released and
tested functionality will be described as available. Publish a separate English PDF from the reviewed manual at release, retaining the limitations section.

## Multiple speakers (experimental CLI)

Use `python -m source.dub speak translated.srt fallback.onnx narration.wav --speaker-manifest speakers.json`. The JSON contains a speaker-to-local-model map and one speaker ID per translated subtitle cue, in file order. Relative model paths are resolved beside the JSON. The fallback model is unused in manifest mode. No automatic speaker recognition yet.

```json
{"speakers":{"A":"voice-a.onnx","B":"voice-b.onnx"},"cues":["A","B","A"]}
```

## Resuming interrupted work

In Simple Mode, select the same input and the same unused output filename. Completed stages are checked before reuse. An interrupted stage starts over.

Subtitles and audio may remain in a hidden folder starting with `.avd-` beside the output. Choose a private folder for sensitive videos. Successful export removes the checkpoints used. Older checkpoints may remain after video or model changes. With the app closed you may delete checkpoint folders you no longer need.
