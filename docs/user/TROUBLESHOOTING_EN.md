# AI Video Dubber — Troubleshooting

[Magyar útmutató](TROUBLESHOOTING_HU.md) · [User manual](USER_MANUAL_EN.md)

## The Dub video button is unavailable

In the bundled candidate, select **Prepare AI models…** and wait for the
included engine to connect. Check the model preparation result and Technical
details if the button remains unavailable.

In the engineering preview, open **Settings** and check whether a local dubbing
engine is connected. Follow the [local setup guide](../development/DEVELOPER_GUIDE.md#session-only-connection-in-the-native-previews)
to prepare them, then use **Create connection file…** or connect an
existing local-runtime.json. Confirm Settings with **OK** and reconnect after
restarting. Check that the input and a new output path are selected.

## Model preparation fails

Check the details shown by **Prepare AI models…**, your internet connection,
and free disk space. The download is approximately 1 GB. Existing model files
are checked rather than overwritten. If verification fails, use the
[setup guide](../development/DEVELOPER_GUIDE.md) to investigate the model
location and manifest before retrying.

## The source or output is rejected

Choose an English MP4 with mono or stereo audio starting at zero or within 1 ms of the picture in the first second.
If there are several tracks, select the intended English track. The picture
and audio end times must be within one second. Use a new output filename and
a writable folder with enough space. The original video is kept intact.

## Processing stops or cannot resume

Open **Technical details** and note the failed stage and message. A stop
request takes effect after the current stage. To resume, use the same source
and the same unused output path. Completed stages are reused only when their
saved inputs still match. If the source or models changed, processing may
start again. Checkpoints may contain subtitles and audio beside the output;
keep them private and remove unused folders only after closing the app.

## The result contains English or missing speech

Review the timestamps listed under AVD_MISSED and AVD_ORIGINAL in Technical
details. A music label may still contain speech. Long passages can retain the
original audio if the translated narration does not fit. Compare the original
track with the Hungarian track. For manual subtitle correction use the
developer workflow described in the [manual](USER_MANUAL_EN.md). The
`AVD_REVIEW` lines in Technical details identify advisory translation checks,
including possible false positives.

## Music changes or the voice sounds wrong

Separation can reduce or distort music and leave original speech under the
new voice. Listen to the relevant passages on both tracks. Check technical
terms and numbers in the subtitles. The developer workflow offers reviewed
speech masks and background-level controls; results still need listening.
Multiple simultaneous speakers are not reliably handled.

## A long sentence stayed in English

Select a reviewed English and Hungarian subtitle pair, then **Choose shorter Hungarian alternatives…**. Copy only the affected Hungarian cues into a separate UTF-8 SRT. Keep start and end times identical to the millisecond. Shorten only the wording and check numbers, names and negation.

The shorter version is tried only if normal narration does not fit. If both fail, the original audio remains. **Remove shorter alternatives** clears the selection without deleting the file. Select it again after changing the video or subtitle pair.

## Which lines did the narrator use?

Select a video, open the gear menu and choose **Save narration report during dubbing…**. Choose a new JSON filename. The report is written when dubbing succeeds. Existing files are never replaced. Selecting another video clears the destination.

The `spoken` field shows the text sent to the speech engine. The `choice` field distinguishes manually shortened (`reviewed`), automatically shortened (`compact`) and full (`full`) lines. The value `original_audio` means the original audio was retained. Keep this report local because it can contain private text.


## Editing subtitles during processing

A running job uses the subtitles it already read. Restart to pick up later edits. Changes to reviewed text or protected intervals can cause earlier stages to run again when resuming.
