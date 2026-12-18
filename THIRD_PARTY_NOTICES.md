# Third-party notices for AI Video Dubber

This source tree includes license texts for selected external components.
The application code uses [GPL-3.0-or-later](LICENSE). External artifacts keep
their own terms. This is a working inventory for the beta.

| Component | Upstream notice | Pinned source revision |
| --- | --- | --- |
| whisper.cpp | [MIT](licenses/whisper.cpp/LICENSE) | [45acbbae](https://github.com/ggml-org/whisper.cpp/tree/45acbbae461c975622bdb6093176b6ddabd1b9ff) |
| Piper 1.9.0 | [GPL text](licenses/Piper/COPYING) | [71d01e8d](https://github.com/OHF-Voice/piper1-gpl/tree/71d01e8d40ca78e66723047d4464b445fa47e1ff) |
| MERL MRX | [MIT](licenses/MRX/LICENSE.md) and [checkpoint list](licenses/MRX/dep5) | [19b3de82](https://github.com/merlresearch/cocktail-fork-separation/tree/19b3de827ebc4bfb014570cf92dd32b4ee3b6921) |

The MRX checkpoint list explicitly includes the default weights used by Simple Mode.
The pinned Piper setup script declares 1.9.0. Matching versions alone do not
establish how a specific wheel was built.

## Reproduce the checks

Run these commands from the repository root with the complete private backup.
The second command checks archive hashes before comparing notice texts,
normalizing Windows line endings.

```sh
python -m source.release_inventory --assets PATH_TO_BACKUP
python -m source.verify_notices PATH_TO_BACKUP
```

## Remaining release work

See the [dependency inventory](docs/development/DEPENDENCIES.md) for model
cards and distribution checks. Before shipping installers, reconcile these
notices with the files actually shipped on each platform, including Qt,
FFmpeg, eSpeak NG, Python dependencies, native libraries and any models.
The [pinned Imre card](https://huggingface.co/rhasspy/piper-voices/blob/7e394cbe8861b97c4b4bccbae60f2ce57dcd916f/hu/hu_HU/imre/medium/MODEL_CARD)
names CC0 recordings and the RDH base. [Piper's commercial-use review](https://github.com/OHF-Voice/piper1-gpl/blob/a63ece9252910cea8c75013feb075c7d56097a77/docs/COMMERCIAL_USE.md)
lists Imre medium in the RDH group. This evidence does not grant a license
over the weights. Keep model archives out of the public source package pending
review of the exact distributed files.
