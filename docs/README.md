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
| [Root](../README.md) | Main page, license, runnable Python entry points, dependency and asset manifests |
| `docs/user/` | End-user manuals by language |
| `docs/development/` | Developer guides, decisions, plans and journal |
| `tests/` | Automated regression tests |
| `examples/` | Small sample inputs |
| `.github/` | GitHub automation |
| [archive/](../archive/README.md) | Retired material retained for historical reference |

Run commands from the repository root unless stated otherwise. Keep large downloaded models, generated videos and private test media outside version control. Future source-package and artwork folders should be introduced when needed, with runnable entry points kept compatible.
