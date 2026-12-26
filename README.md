# CUSS

**Core Unified Studio System**: the plumbing that [FUK](https://github.com/CastleGreyscale/FUK)
(images and video), [DAMMIT](https://github.com/CastleGreyscale/dammit) (sound) and WTF
(files) share, so they install, configure, diagnose and look the same while staying
separate apps.

| Module | What it does |
|---|---|
| `cuss.paths` | Where an app's config, data, outputs and cache live: env var, then `cuss.toml`, then a git checkout's legacy in-repo folder, then the platform default (`~/.config/cuss/<app>`, `%APPDATA%\cuss\<app>`, …). Also shared tool lookup (`ffmpeg`, …). |
| `cuss.config` | The shared `cuss.toml`: `models_dir`, tool paths, per-app sections. How the apps find each other. |
| `cuss.configmerge` | Three-way merge of a new version's config templates into a live config: new settings added, untouched defaults follow, your changes kept. |
| `cuss.doctor` | The check framework behind `<app> doctor`: PASS/WARN/FAIL with a fix for every problem, `--json` for the Tauri shell, plus generic checks (platform, GPU, torch, disk, ports, Ollama). |
| `cuss.serve` | Serves a built single-page UI from FastAPI, with client-side routes and real 404s for `/api`. |
| `cuss.cli` | Shared console and `--json` output for the app CLIs. |
| `cuss.media` | Picks an H.264 encoder that the installed ffmpeg actually has (libx264, NVENC, OpenH264, then MPEG-4). |
| `cuss.weights` | Catches truncated safetensors and missing shards before a model fails to load. |
| `cuss.stylecheck` | `python -m cuss.stylecheck <styles> --check`: CSS spacing uses the shared scale. |
| `cuss/ui/base.css` | The shared CSS base. Apps keep a copy and test that it matches. |

## Apps talking to each other

The models live in the app that owns them; another app sends it work over HTTP.
[docs/postprocess-api.md](docs/postprocess-api.md) is the contract: how one app
finds another, runs a job, cancels it and collects the files. WTF uses it to send
SDR → HDR and upscaling to FUK.

## Rules

- **Nothing here imports an app.** Apps import `cuss`, never the other way round. A test enforces it.
- **Apps pin a commit.** Each app lists this repo in its vendor manifest at an exact SHA. Its release archive ships that copy, so end users need neither git nor PyPI. Bump the pin in each app deliberately.

## Develop

```bash
uv run --extra dev pytest
uv run --extra dev ruff check cuss tests
```

## Licence

MIT OR Apache-2.0, at your option ([LICENSE-MIT](LICENSE-MIT), [LICENSE-APACHE](LICENSE-APACHE)).
