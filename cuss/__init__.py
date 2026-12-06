"""CUSS: Core Unified Studio System — shared plumbing for FUK, DAMMIT and WTF.

App-agnostic on purpose: nothing in here may import an app (`fuk`, `dammit`).
Each app pins a commit of this repo in its vendor manifest and ships a copy
inside its release archive, so end users need neither git nor PyPI.

    paths        where an app's config/data/outputs/cache live (env > cuss.toml >
                 legacy in-repo > platform default), plus shared tool lookup
    config       the shared cuss.toml (models_dir, tools, per-app sections)
    configmerge  three-way merge of shipped config templates into live configs
    doctor       check framework (PASS/WARN/FAIL + fix text, --json) and generic checks
    serve        mount a built single-page UI on a FastAPI app
    cli          shared console/--json output helpers for the app CLIs
    media        H.264 encoder choice for whatever ffmpeg is installed
    weights      truncated-download / missing-shard detection for safetensors
    stylecheck   UI convention check: CSS spacing uses the shared scale
    ui/base.css  the shared CSS base (type, form fonts, selection, scrollbars)

Licensed MIT OR Apache-2.0, so FUK (MIT), DAMMIT (Apache-2.0) and future Rust
crates can take it on either licence.
"""

__version__ = "0.1.0"
