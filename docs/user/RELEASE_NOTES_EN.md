# AI Video Dubber — 0.1.0-beta.1 release notes

**Draft for the first public beta. No release has been published.**

[Magyar változat](RELEASE_NOTES_HU.md) · [User manual](USER_MANUAL_EN.md) · [Troubleshooting](TROUBLESHOOTING_EN.md)

Unicode MP4 metadata works independently of the Windows code page. Long jobs now check intermediate WAV sizes. Export verifies the default audio track. Short on/off instructions can trigger a review warning.

## Intended scope

Simple Mode is intended for English MP4 videos dubbed into Hungarian with one
synthetic voice. The output keeps the selected original audio track alongside
the Hungarian track. The original file is left intact. The Hungarian track is
the default in the current export; use your player’s audio menu to compare.

## What to expect

- Choose a source video and a new output filename, then start the six processing
  stages. You can request a stop after the current stage and resume a compatible
  interrupted job using the same input and unused output path.
- English and Hungarian interface languages are available. The interface
  language does not change the supported dubbing language pair.
- The bundled candidate includes the local engine and media tools. Select
  **Prepare AI models…** on first launch. The download is approximately 1 GB
  from the original sources and requires internet access. The engine connects
  when the models are ready. Processing then runs locally.
- The separate engineering preview can connect to an externally prepared engine
  through the guided connection dialog.
- A separate developer workflow supports reviewing subtitles before narration.
- Simple Mode can save the subtitles and review reports from an automatic dub.
  The saved `narration-fallback.json` lists intervals left in the original audio.
  Choose a new private folder from the gear menu before starting.

## Known limitations

Recognition and translation can miss speech, names, numbers and technical
terms. Unrecognized or original-audio intervals need review. Music and effects
under speech may change, and original speech may remain audible. Long passages
may retain original audio when they cannot fit. Automatic speaker recognition
and reliable handling of overlapping voices are not available in Simple Mode.
Listen to the result and compare it with the original before sharing it.

## Before publishing these notes

Confirm the actual release tag, downloadable files and checksums, supported
platforms, installation instructions and license notices against the final
artifacts. The Windows video workflow still needs a physical-machine test.
Check the actual candidate packages and their build records. The native worker
CI uses real media tools for its Windows video test and fixtures for the macOS
bundle layout test. Complete clean-machine processing and listening results
still need review before publication.
