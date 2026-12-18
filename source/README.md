# Application source

Run modules from the repository root:

- `python -m source.simple` — experimental Simple Mode
- `python -m source.desktop` — developer desktop workflow
- `python -m source.pipeline --help` — automatic CLI pipeline
- `python -m source.dub --help` — transcription, speech and export CLI
- `python -m source.model_setup assets mrx` — prepare local Simple Mode models and MRX files
- `python -m source.translate --help` — local translation, phrase overrides and optional glossary
- `python -m source.blind_review --help` — prepare a randomized translation review
- `python -m source.translation_review_scores --help` — summarize completed human ratings
- `python -m source.assets --help` — model download and verification

The pinned `assets.json` manifest is shipped with this package. Downloaded models are stored separately in the ignored repository-root `assets/` folder or in the user-selected models directory. See the [developer guide](../docs/development/DEVELOPER_GUIDE.md) for setup and all commands.
