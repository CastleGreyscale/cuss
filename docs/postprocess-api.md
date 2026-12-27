# Sending work to another CUSS app: the post-processing API

Dec 25, 2026

The models stay where they live: FUK owns GPU post-processing (SDR → HDR,
upscaling), with its subprocess isolation, out-of-memory ladder and GPU lease.
Other apps don't carry copies of the models; they send FUK the work over HTTP and
collect the files. WTF is the first such client (Tasks → "SDR → HDR (FUK)" and
"Upres (FUK)"). This page is the contract between them.

## Finding the app

1. Read `cuss.toml` → `[apps.<app>] port`. FUK's default is 8000; its own
   `FUK_PORT` overrides it for FUK, but a client only sees `cuss.toml`. The host
   is `127.0.0.1`: the apps run on the same machine, so paths mean the same on
   both sides.
2. `GET /health` must answer `{"status": "healthy", "app": "<app>", ...}`
   within a second or two. Anything else (refused, timeout, another `app`)
   means "not running": the client greys its entries out and says so. A client
   never starts another app.

## What it can do

`GET /api/postprocess/capabilities`:

| Key | Use |
| --- | --- |
| `hdr_conversion.available` | SDR → HDR can run. If false, `missing` and `hint` say why (weights not downloaded…), for the client to show. |
| `hdr_conversion.exr_colorspaces` | The EXR colour spaces to offer (`acescg`, `srgb_linear`, `acescct`). |
| `upscaling.video_models` | Video upscalers present: `realesrgan`, and `seedvr2` when its weights are. |
| `upscaling.scales` | Factors offered (2, 4, 8). |
| `video_restoration` | SeedVR2's state: `available`, and `missing` and `hint` when its weights aren't downloaded. |

## Running a job

1. `POST /api/task/start` with `{"task_type": ..., "payload": {...}}` →
   `{"generation_id": ...}`. Task types and payloads:
   - `hdr_video`: `source_path` (absolute), `exr_colorspace`, `high_quality`,
     `seed`, `memory_mode` ("auto").
   - `upscale_video`: `source_path`, `scale`, `model` ("realesrgan" |
     "seedvr2"), `output_mode` ("mp4" | "sequence").
2. Poll `GET /api/status/{generation_id}` (once a second is plenty):
   `status` is `queued`, `running`, `complete`, `failed` or `cancelled`;
   `progress` is 0–1 and `phase` says what it's doing. Once `complete`,
   `result` holds the outputs. A `failed` job has `error`.
3. To stop: `POST /api/cancel/{generation_id}`. The job ends `cancelled`
   (FUK kills its subprocess within about half a second).

## Sharing the GPU

The apps share one GPU, so whoever is about to use it says so, and whoever is
only holding on to it lets go.

- **A client's own models go first.** Before it starts a job, a client frees
  the GPU of any models it keeps loaded.
- **FUK asks too**, before anything it runs on this machine, its own UI's jobs
  and LoRA training included. It only asks what's on this machine, and goes on
  whatever the answer, or without one:
  - **WTF's AI backend** (`[ai] service` in WTF's `config.toml`,
    `http://127.0.0.1:8485` by default) **and DAMMIT** (`[apps.dammit] port` in
    `cuss.toml`, 8001 by default): `POST /unload` with `{"wait": seconds}`, how
    long to let work in progress finish. The answer is
    `{"done": bool, "loaded": [...]}`; with `done` false the models go when
    that work ends. An app that keeps models loaded offers the same route.
  - **Ollama** (`OLLAMA_HOST`): every model it has on the GPU, whoever loaded
    it, with `keep_alive: 0`. Models running on the CPU stay.
- **`GET /health` has `gpu_busy`**: true while FUK uses this machine's GPU
  (jobs on a pod don't count). A client holds its own long GPU work while it's
  true. Missing (an older FUK) means false; a FUK that accepts the connection
  but doesn't answer in time counts as busy.

## Results

All paths are absolute, in FUK's output folders. The client copies or hard-links
what it wants where it wants; FUK's copy stays in FUK's history.

| Task | `result` fields |
| --- | --- |
| `hdr_video` | `exr_dir` (EXR sequence folder) and `hlg_path` (BT.2020 HLG master); for a still, `is_still: true` and `exr_path` (one EXR). |
| `upscale_video` | `output_path`: the MP4, or the frame folder with `output_mode: "sequence"`. |

## Errors

Every error answer is JSON `{"detail": "..."}`, a sentence to show as it is.

`POST /api/task/start` refuses straight away only for:

| Status | Means |
| --- | --- |
| 409 | The GPU is busy with another job or a LoRA training: try later. `detail` says which; show it. |
| 400 / 422 | A malformed request: the client's bug. |

Anything that goes wrong once the job runs, such as a missing source, a format
FUK can't read or running out of memory, ends the job `failed`, with the
reason in `error`. `GET /api/status/{id}` answers 404 for a job FUK doesn't
know, for example after FUK restarted: treat it as failed.

## Changing it

Add fields freely; clients ignore what they don't know. Renaming or removing a
field, a task type or a status means updating every client in the same
release.
