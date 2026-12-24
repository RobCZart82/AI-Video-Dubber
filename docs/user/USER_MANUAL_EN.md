# AI Video Dubber — User manual (English)

**0.1.10-dev · 2026-12-19 · Preview manual**

[Home](../../README.md) | [Magyar kézikönyv](USER_MANUAL_HU.md)

## 1. Before you start

The bundled beta candidate includes the local processing engine and media tools.
Choose the macOS Apple Silicon or Windows x64 installer for your computer and
follow its installation prompts. The full Windows video workflow still needs a
physical-machine test before publication.

On first launch, select **Prepare AI models…**. This downloads and verifies the
models and MRX source from their original sources, using about 1 GB of internet
data. Wait for preparation to finish. The included engine connects automatically
when the required files are ready. Keep enough free disk space for the video and
temporary processing files.

### Where are the AI models stored?

When preparing AI models, the bundled version stores models and MRX files in
your user application data folder by default. Look in the following locations.

- **macOS** `~/Library/Application Support/AI Video Dubber` — in Finder, press `Command+Shift+G` and paste the path.
- **Windows** `%LOCALAPPDATA%\AI Video Dubber` — paste the path into the File Explorer address bar.

The `whisper`, `opus`, `imre` and `vad` subfolders in `assets` contain the
models. The MRX source archive is in `assets/sources`, and the prepared MRX
files are in `mrx`. Your system may redirect the user data folder. If you connect
a separate engineering engine, its configured folders apply. The models are
needed for dubbing, so moving or deleting them may require preparation again.

**Engineering previews only**

The separate engineering preview can connect to a locally prepared engine on
Apple Silicon or Windows x64. Prepare the external Python runtime and media tools
using the [local setup guide](../development/DEVELOPER_GUIDE.md). The preview
does not install them.

In the engineering preview, open **Settings → Local dubbing engine → Create connection file…** to select
your prepared Python, model folder, MRX folder and tool folders. If the four
tools share a folder, selecting it fills the other tool fields. Choose a folder
for the new `local-runtime.json`, then confirm Settings with **OK**. You can
also use **Connect…** to select an existing file. Choose only your own trusted
locations because the selected programs run during dubbing. Reconnect after
restarting. **Disconnect** keeps your files.

Use a video you are entitled to process and keep the original.

**Voice test**

Open the gear menu and choose **Test Imre’s voice**. Click **Create voice sample…**, choose where to save the WAV file, then click **Open voice sample** to listen. No video is required.

## 2. Create a dub in Simple Mode

![Simple Mode in the bundled candidate, before selecting a video](images/simple-en.png)

1. Open **Settings** from the gear at the top right. English and Hungarian change the interface language only.
2. Enter the English MP4 path under **Source video** or use **Browse…**. Check the suggested `-HU.mp4` path under **Save as**. Edit it or use the second **Browse…** button to choose a new file. A custom path stays in place when you change the source. To use edited subtitles, select them from the gear menu before choosing **Dub video…**.
3. If one audio track is tagged English, Simple Mode selects it. If the English track is unclear or there are several candidates, choose the source track from the list. Only mono or stereo tracks are supported. Audio may start at zero or together with the picture within the first second. A temporary copy aligns a shared start to zero. The first video frame may start within the first second. Simple Mode checks the stream end times and estimated free space. If the picture and audio end times differ by more than one second, processing stops with an error. For smaller differences, the space estimate uses the longer timeline. The space figure is an approximation. Wait for all six steps. A stop request takes effect after the current step. Select **Technical details** to show or hide the log.

During recognition, the status line shows the recognized duration out of detected speech time. After translation, it shows translated time out of recognized time. These are timing coverage figures, not quality or semantic accuracy guarantees. In Technical details, intervals retried once without usable words appear with an `uncertain` or `music` label and timestamps; intervals left in original audio because they did not fit the time limit appear at the end of processing.

If **Translation checks to review** appears after processing, the count and
first timestamp point to possible number, language or pronunciation issues.
The complete `AVD_REVIEW` list remains at the end of Technical details.
These checks can flag correct paraphrases and miss errors. You can select an
edited subtitle pair in Simple Mode as described below.

If the status shows **Unrecognized intervals to review**, it gives the count and
first timestamp. The complete `AVD_MISSED` list remains at the end of Technical
details after processing, including when recognition fails. A `music` label can
also conceal speech, so check uncertain intervals against the original.
4. Select **Open video**. If you see “Original audio retained”, the number counts affected passages. The first timestamp appears in the window. Look for `AVD_ORIGINAL` in the log for all intervals.

Simple Mode keeps gaps between detected speech segments clear. More long sentences may retain the original speech as a result. After processing, the complete list of affected intervals appears at the end of Technical details.

If the video cannot be opened, check the path shown in the error message. Starting a new voice test clears the previous sample selection.

### Use reviewed subtitles

After selecting the video, choose **Prepare subtitle drafts…** from the gear
menu. Choose a private parent folder and a new folder name. The program creates
English and Hungarian SRT drafts and two review reports locally. Select **Open
review folder** when it finishes. Preparation needs the local speech recognition
and translation models and may take some time. No video is exported at this step.
Existing folders are never overwritten. If saving fails, inspect any partial
folder and choose a new name for the retry.

Select the source video, then open the gear menu and choose **Choose reviewed
subtitles…**. Select the English SRT followed by the Hungarian SRT. Edit the
files in a text editor beforehand. Both must cover the same speech intervals
and match the selected source audio track. The application checks their timing
and uses them for the next dub. It checks the video duration when processing
starts. Changing the source video clears the selection. Choose **Use automatic
subtitles** to return to automatic transcription and translation. The selection
lasts only for the current application session.

Compare `source-en-grouped.srt` with the original audio and edit it alongside
`target-hu.srt`. The reports flag intervals to inspect. The
[developer guide](../development/DEVELOPER_GUIDE.md#preparing-local-review-drafts)
also explains command-line preparation. Keep private subtitles in a private folder.

To keep the subtitles from the automatic dub itself, choose **Save review files
during dubbing…** from the gear menu and select a new private folder. The files
and reports come from the same run. `narration-fallback.json` lists intervals
left in the original audio in milliseconds. Use **Open saved review folder** to
open the folder. It can be created after narration even if a later stage fails.
For another attempt, choose a new folder or clear the selected destination.
This option is available with automatic subtitles.

### Protect speech-free demonstrations

After selecting the video, choose **Edit protected intervals…** to enter start
and end times and a label for each speech-free guitar demonstration. Use SRT
timestamps and separate entries with blank lines. Save to a new SRT file.
You can also choose an existing file with **Choose protected intervals…**.
The selection lasts for this video and session. Use **Clear protected intervals**
to remove it. If detected or reviewed speech overlaps a marked interval,
processing stops. Correct the reviewed English and Hungarian subtitles to leave
that interval clear before retrying. The original sound is preserved in the gap.

### Why might I hear English?

Simple Mode protects pauses between speech segments. It can shorten wording
and speed up speech by up to 25%. If a passage still does not fit,
you hear the original audio there. The final summary shows the total duration
of these intervals and their percentage of Hungarian subtitle time, excluding
gaps between subtitles. Processing stops if no passage fits.
Faint English behind Hungarian speech can also come from imperfect separation.

A small music glossary uses nearby speech for some expressions. For example,
“barrel house piano player” can become “blueszongorista”. The program cannot
verify the meaning of the whole translation. It lowers the separated background
by 6 dB during speech, which may also reduce the music.

### Manual review in the separate developer interface

The steps below use the separate developer interface with the **Workflow** menu.
Simple Mode can also select or edit protected intervals as described above.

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

See the [troubleshooting guide](TROUBLESHOOTING_EN.md) for setup,
resuming work and reviewing the output.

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
If a result is unsuitable, retain the original or revise the settings. Simple
Mode uses the same Hungarian voice for every speaker. The experimental command-line tool can suggest
anonymous speaker turns for review. It can misclassify music and overlapping
speech, and cannot reliably separate voices speaking at the same time.

## 6. Further help

See the [troubleshooting guide](TROUBLESHOOTING_EN.md) and
[release notes](RELEASE_NOTES_EN.md) for known limitations.

## Multiple speakers (experimental CLI)

An optional local tool can suggest speaker turns for reviewed subtitles. It does
not identify people. Review every suggestion against the audio and assign
each cue a speaker manually. Music can produce incorrect suggestions. The
models and optional dependencies are prepared separately. See the
[developer guide](../development/DEVELOPER_GUIDE.md#reviewing-multiple-speakers)
for setup and the full pipeline command.

For narration alone, use `python -m source.dub speak translated.srt fallback.onnx narration.wav --speaker-manifest speakers.json`. The JSON contains a speaker-to-local-model map and one speaker ID per translated subtitle cue, in file order. Relative model paths are resolved beside the JSON. The fallback model is unused in manifest mode. In the full pipeline, source and translated cues must have identical timings. Multi-voice narration stops if a cue cannot fit the time limit.

```json
{"speakers":{"A":"voice-a.onnx","B":"voice-b.onnx"},"cues":["A","B","A"]}
```

## Resuming interrupted work

In Simple Mode, select the same input and the same unused output filename. Completed stages are checked before reuse. An interrupted stage starts over.

Completed narration can be reused even when some lines stayed in the original language. The app verifies the audio and its list of retained intervals together. Choose a new review folder name if the previous one already exists.

Subtitles and audio may remain in a hidden folder starting with `.avd-` beside the output. Choose a private folder for sensitive videos. Successful export removes the checkpoints used. Older checkpoints may remain after video or model changes. With the app closed you may delete checkpoint folders you no longer need.

## Long videos and translation hints

If an intermediate WAV would be too large, split the video into shorter clips. The limit depends on sample rate and channel count. Draft subtitles may still fit because they use a smaller audio file.

Coverage measures time. For a possible_reversed_switch warning, listen again to check whether an on/off instruction was reversed. The text is left unchanged.
