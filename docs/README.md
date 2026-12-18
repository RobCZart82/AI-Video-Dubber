# Documentation

**0.1.10-dev · 2026-12-17** · [English home](../README.md)

Start with the manual in your language. For release readiness and planned
translation experiments see the [current status and roadmap](development/DEVELOPMENT.md).
The [2026-12-12 audit](development/AUDIT-2026-12-12.md) describes an older revision.

## Guides

- [English user manual](user/USER_MANUAL_EN.md)
- [Magyar felhasználói kézikönyv](user/USER_MANUAL_HU.md)
- [English manual PDF (preview)](user/AI-Video-Dubber-Manual-EN.pdf)
- [Magyar kézikönyv PDF (előzetes)](user/AI-Video-Dubber-Manual-HU.pdf)
- [English troubleshooting](user/TROUBLESHOOTING_EN.md) · [Magyar hibaelhárítás](user/TROUBLESHOOTING_HU.md)
- [English beta notes (draft)](user/RELEASE_NOTES_EN.md) · [Magyar béta jegyzetek (tervezet)](user/RELEASE_NOTES_HU.md)
- [Magyar főoldal](README_HU.md)
- [Developer guide](development/DEVELOPER_GUIDE.md)
- [Magyar technikai útmutató](development/GUIDE_HU.md)
- [Development journal](development/DEVELOPMENT.md)
- [Offline translation comparison (Hungarian)](development/TRANSLATION_EVAL.md)
- [Dependencies and distribution](development/DEPENDENCIES.md)
- [Audio preservation plan](development/AUDIO_PRESERVATION.md)

## Repository layout

| Location | Purpose |
|---|---|
| [Root](../README.md) | Main page, license and Python dependency manifests |
| [source/](../source/) | Application code, CLI modules and pinned model manifest |
| `docs/user/` | End-user manuals by language |
| `docs/development/` | Developer guides, decisions, plans and journal |
| [packaging/](../packaging/) | Native preview builds, icon and installer scripts |
| [licenses/](../licenses/) | Selected external license texts and notices |
| `tests/` | Automated regression tests |
| `examples/` | Small sample inputs |
| `.github/` | GitHub automation |
| [archive/](../archive/README.md) | Retired material retained for historical reference |

Run commands from the repository root unless stated otherwise. Keep large downloaded models, generated videos and private test media outside version control. The ignored `assets/` directory remains beside `source/`, not inside it. Launch modules from the root with `python -m source.simple` (Simple Mode) or `python -m source.desktop` (developer workflow). The older root-level script commands have been replaced by module commands.
