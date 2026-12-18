# AI Video Dubber

**Watch and understand videos in your own language.**

English | [Magyar](docs/README_HU.md)

AI Video Dubber is a free, open-source desktop application in development
that helps you create dubbed versions of videos on your own computer.
It is designed for tutorials, educational videos, interviews and demonstrations.

## What can I try?

**0.1.10-dev · Development preview**

With the local tools and models set up, Simple Mode creates a Hungarian dub
of an English MP4 on your computer. No paid AI subscription is required.

1. Browse for an English MP4 and check the suggested output path.
2. Select **Dub video…** and let the six steps finish.
3. Open the video. Hungarian plays by default. Switch to the original
   English track in a compatible player to compare.

The original file stays intact. The picture and selected original audio track are copied.
Check names, numbers and technical terms by ear. Translation can sound literal.
Music may change under speech, and short passages may remain in English.
Use the separate developer workflow to edit subtitles before narration.

## Availability

The Apple Silicon and Windows x64 engineering previews can connect to a
trusted, prepared local engine in Settings. Models and external tools are still
required, and the complete Windows workflow has not yet been validated on a
physical machine. See [setup](docs/development/DEVELOPER_GUIDE.md).

## Documentation

| For users | For developers |
|---|---|
| [English manual (preview)](docs/user/USER_MANUAL_EN.md) · [PDF](docs/user/AI-Video-Dubber-Manual-EN.pdf) | [Developer setup and technical guide](docs/development/DEVELOPER_GUIDE.md) |
| [Magyar kézikönyv (előzetes)](docs/user/USER_MANUAL_HU.md) · [PDF](docs/user/AI-Video-Dubber-Manual-HU.pdf) | [Development journal (Hungarian)](docs/development/DEVELOPMENT.md) |
| | [Dependencies and distribution](docs/development/DEPENDENCIES.md) |
| | [Audio preservation plan](docs/development/AUDIO_PRESERVATION.md) |

See the [repository layout](docs/README.md).

## Future plans

- Easier installation and a more intuitive interface.
- More accurate translations and natural-sounding voices.
- Better preservation of original music and sound effects.
- Automatic speaker recognition and assigning different voices to speakers.
- Support for more source and target languages.

## License

Created by **RobCZart**. Project code: [GPL-3.0-or-later](LICENSE).
External models and other assets retain their own license terms.
