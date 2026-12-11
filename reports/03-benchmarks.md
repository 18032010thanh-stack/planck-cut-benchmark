# 03 · Benchmarks

Measured, not claimed. Each number is reproducible from the run log lines quoted next to it.

## 1 · Render throughput (1080x1920, software OpenGL)

| Measurement | Value | Source |
| --- | --- | --- |
| 11 review stills | 68.3 s wall (incl. Chrome boot) = **6.2 s / frame** | run #10, step `frames` 19:45:21.7 -> 19:46:30.0 |
| 300 preview frames | 2568.6 s = **8.56 s / frame** | run #11, video step 19:52:18.8 -> 20:35:10.4 |
| 1648 master frames | 5,799 s = **3.52 s / frame** | run #17 (`47602437545`), step `18 Final video` 03:18:28Z -> 04:55:07Z |
| Whole job (setup + narration + mix + render + upload) | 5,896 s = **98.3 min** | run #17, job `render` 03:16:57Z -> 04:55:13Z |

The preview rate is the honest one: it includes shader compilation on the first frames, scene rebuilds for
each of the 13 shots, and the per-frame readback over CDP. The final run is faster per frame (3.52 s) because
the 300-frame preview paid shader compilation and warm-up over the same shot list.

## 2 · Encode

| Property | Value |
| --- | --- |
| Container / codec | MP4 / H.264 (libx264) |
| Resolution | 1080 x 1920 (9:16) |
| Frame rate | 30 / 1 (constant) |
| Preview size | 4,984,259 B for 10.000 s = 3.99 Mbit/s (draft encode) |
| Master (from CI) | 69,838,390 B for 54.950 s = 10.17 Mbit/s, yuvj420p (full range) |
| Delivered file | 55,908,321 B for 54.950 s = 8.14 Mbit/s, yuv420p (tv range), moov at byte 36 |
| Audio | AAC LC, 48 kHz, 2 channels, 191 kbit/s |
| Loudness (master, ebur128) | **-15.1 LUFS integrated**, LRA 2.4 LU, true peak -1.1 dBFS |
| Delivery re-encode time (local CPU) | 970 s for 1648 frames |

## 3 · Narration

| Property | Value |
| --- | --- |
| Voice | Kokoro ONNX `am_michael`, speed 1.05 |
| Lines | 13 |
| Words | 147 |
| Speech span | 0.35 s -> 53.65 s (54.95 s of programme incl. music tail) |
| Delivery rate | 147 words / 53.3 s = **165 words per minute** |

## 4 · Model

| Quantity | Value |
| --- | --- |
| Fruit size | 0.320 m |
| Halvings per axis | 114 |
| Cuts | 3 x 114 = **342** |
| Final piece | 0.320 / 2^114 = **1.540e-35 m** |
| Planck length (CODATA 2022) | 1.616255e-35 m |
| Ratio final piece / Planck length | 0.953 |

## 5 · Environment

| Item | Version / value |
| --- | --- |
| Runner | GitHub-hosted `ubuntu-latest`, 4 vCPU, no GPU |
| GL | SwiftShader via `--use-angle=swiftshader` |
| Node | 22 |
| Python | 3.11 |
| ffmpeg | 8.0.1-3ubuntu2 |
| Chrome | installed by `browser-actions/setup-chrome@v1` |
| three.js | vendored in the pack, no npm install |
