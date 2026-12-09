# AI Video Dubber

**Watch and understand videos in your own language.**

English | [Magyar](README_HU.md)

AI Video Dubber is a free, open-source desktop application in development
that helps you create dubbed versions of videos on your own computer.
It is designed for tutorials, educational videos, interviews and demonstrations.

## Features

- Create Hungarian narration for English-language MP4 videos.
- Switch between the dubbed and original audio tracks in a compatible player.
- Keep the original video picture without re-encoding.
- Review and correct translated text before creating the narration.
- Experimentally preserve music, instrument sounds and other audio demonstrations.
- Process videos locally after setup, without a paid AI subscription.

## How it works

1. Choose a video.
2. Transcribe and translate its speech.
3. Review the translation and generate the new voice.
4. Save a new video with selectable audio tracks.

The original file remains unchanged. The current preview uses a multi-step
workflow; a simpler integrated workflow is planned.

## Download and availability

**Current status: 0.1.0-dev — early development preview.**

The project targets Windows and macOS. Ready-to-install packages are not
available yet. The preview can be run from source with the required local tools
and AI models. See the [developer guide](DEVELOPER_GUIDE.md) for setup.

Real English-to-Hungarian video tests have been completed, but translation
accuracy, voice timing and background audio separation still need improvement.
The original speech may remain audible in the experimental dubbed mix.

## Documentation

| For users | For developers |
|---|---|
| [English user manual (preview)](USER_MANUAL_EN.md) | [Developer setup and technical guide](DEVELOPER_GUIDE.md) |
| [Magyar felhasználói kézikönyv (előzetes)](USER_MANUAL_HU.md) | [Development journal (Hungarian)](DEVELOPMENT.md) |
| | [Dependencies and distribution](DEPENDENCIES.md) |
| | [Audio preservation plan](AUDIO_PRESERVATION.md) |

## Future plans

- Easier installation and a more intuitive interface.
- More accurate translations and natural-sounding voices.
- Better preservation of original music and sound effects.
- Different voices for multiple speakers.
- Support for more source and target languages.

## License

Created by **RobCZart**. Project code: [GPL-3.0-or-later](LICENSE).
External models and other assets retain their own license terms.
