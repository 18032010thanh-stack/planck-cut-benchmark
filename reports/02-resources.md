# 02 · Resource consumption

Everything below is measured from the runs themselves (GitHub Actions API, artifact sizes, ffprobe on the
delivered files). Nothing here is estimated unless the word *estimate* appears.

## 1 · What was reused, what was new

| Resource | Origin | Used for |
| --- | --- | --- |
| zackd three.js render pack (vendored `three`, `headless Chrome + CDP` capture, `ffmpeg` mux) | supplied ZIP | the whole render pipeline |
| Kokoro ONNX voice model (`am_michael`) | supplied ZIP | narration, running inside CI |
| `mix.py` procedural sound design | supplied ZIP | knife, thud, bed, whooshes |
| Whisper word timings | supplied ZIP (falls back to `inline_fallback`) | caption cue times |
| Watermelon / knife / board models | **new** (`project/src/core/wm.js`) | the knife narrative |
| Cell, cellulose, molecule, atom, nucleus, quark, foam worlds | **new** (`project/src/core/micro.js`) | the scale journey |
| Shot script, HUD, captions, math model | **new** (`project/src/shots.js`, `project/src/ui`) | the film |

No paid asset, stock footage, or generative-AI video was used. Every frame is geometry, lighting and shaders
rendered by the engine at 1080x1920.

## 2 · Compute (GitHub Actions)

All rendering happens on GitHub-hosted runners - the local machine only edited text and probed the finished
files with ffprobe. There is no local 3D render at all.

| Run | Mode | Wall time | Rendered output |
| --- | --- | --- | --- |
| #1 - #4 | stills | 3.2 / 2.6 / 2.6 / 4.4 min | art direction passes |
| #5 - #10 | stills | 3.4 / 4.0 / 3.0 / 3.0 / 2.5 / 3.1 min | 11 stills each, review loop |
| #11 | preview | 45.6 min | 10 s preview, 300 frames |
| #12 | final | 172 min | 55 s master, 1648 frames (superseded) |
| #13 – #16 | stills | 2.5 – 4.4 min each | fix verification, 11 stills each |
| #17 | final | **98.3 min** | 55 s master, 1648 frames - the delivered cut |

Runner: `ubuntu-latest` (4 vCPU, 16 GB, **no GPU**), Chrome with `--use-angle=swiftshader`, `SOFTWARE_GL=1`.

## 3 · Frame budget

- Final master: 54.95 s x 30 fps = **1648 frames**, each 1080x1920, rendered one by one and piped into ffmpeg.
- The final-video step of run #17 took 5,799 s for those 1648 frames = **3.52 s per frame**.
- Per frame the engine runs: PCF-soft shadows, PMREM environment, GTAO, bokeh DOF, Unreal bloom, and the
  grade pass (vignette, grain, warm shift) - all in software OpenGL.

## 4 · Storage

| Item | Size |
| --- | --- |
| Repository (source + vendored three.js + docs) | see `git count-objects -vH` in the log |
| Preview artifact | 4.98 MB (10 s, draft encode) |
| Final artifact (run #17, `render-final-17`) | 69,838,390 B |
| Delivered file after the yuv420p / faststart re-encode | 55,908,321 B |
| Review artifacts | 3.4 MB per stills run (11 full-res JPEGs + data) |

## 5 · Third-party services

| Service | Cost | Notes |
| --- | --- | --- |
| GitHub Actions | 0 (public repository) | ~3.4 h of runner time: 1.6 h for the superseded master, 1.6 h for the delivered one, ~0.2 h for review stills |
| GitHub artifact storage | 0 (90-day retention, within free quota) | |
| Voice model | 0 | Kokoro ONNX, downloaded once and cached |
| Assets | 0 | supplied pack only |
