# Documentation

- [English user manual](user/USER_MANUAL_EN.md)
- [Magyar felhasználói kézikönyv](user/USER_MANUAL_HU.md)
- [Magyar főoldal](README_HU.md)
- [Developer guide](development/DEVELOPER_GUIDE.md)
- [Magyar technikai útmutató](development/GUIDE_HU.md)
- [Development journal](development/DEVELOPMENT.md)
- [Dependencies and distribution](development/DEPENDENCIES.md)
- [Audio preservation plan](development/AUDIO_PRESERVATION.md)

## Repository layout

| Location | Purpose |
|---|---|
| [Root](../README.md) | Main page, license and Python dependency manifests |
| [source/](../source/) | Application code, CLI modules and pinned model manifest |
| `docs/user/` | End-user manuals by language |
| `docs/development/` | Developer guides, decisions, plans and journal |
| `tests/` | Automated regression tests |
| `examples/` | Small sample inputs |
| `.github/` | GitHub automation |
| [archive/](../archive/README.md) | Retired material retained for historical reference |

Run commands from the repository root unless stated otherwise. Keep large downloaded models, generated videos and private test media outside version control. The ignored `assets/` directory remains beside `source/`, not inside it. Launch modules from the root with `python -m source.simple` (Simple Mode) or `python -m source.desktop` (developer workflow). The older root-level script commands have been replaced by module commands.
