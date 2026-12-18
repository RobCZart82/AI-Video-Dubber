# AI Video Dubber — 0.1.0-beta.1 release notes

**Draft for the first public beta. No release has been published.**

[Magyar változat](RELEASE_NOTES_HU.md) · [User manual](USER_MANUAL_EN.md) · [Troubleshooting](TROUBLESHOOTING_EN.md)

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
- The engineering previews can connect to a separately prepared local engine.
  Models and external media tools are still required. Model preparation
  downloads approximately 1 GB from the original sources and needs internet
  access. The processing workflow runs locally after setup.
- The guided connection dialog creates a new local-runtime.json from the
  prepared paths. The external runtime and media tools still require setup.
- A separate developer workflow supports reviewing subtitles before narration.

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
Do not describe the engineering previews as complete standalone installers
until the corresponding installation and processing tests pass.
