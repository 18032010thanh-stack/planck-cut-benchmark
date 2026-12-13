# Planck Fruit GitHub execution

Frames are always rendered on GitHub. Local commands below only freeze source, prepare push payloads, download results or assemble existing renders. The render runner refuses to launch Blender unless `GITHUB_ACTIONS=true`.

## Contract

`blender -b --python production/render.py -- --film strawberry|watermelon --frames 0,150,480 --output DIR`

or `--start 0 --end 179`, inclusive, 0-based. Scene time is frame/60. Output must end with the source frame number (`frame_000000.png` is preferred), at 1080x1920.

The exact native totals are 3246 strawberry frames (0..3245) and 3224 watermelon frames (0..3223). User footage and audio must stay outside this public source repository.

## R03 quality and performance comparison

`canary_batch_frames: 2` splits the 24 base risk stills across 13 jobs. Optional `benchmark_profiles` adds explicit engine/sample profiles, using `benchmark_frames` for the same source frames. The prepared R03 request compares main EEVEE 64 with Cycles CPU 32 and 64 on macro and atom frames from each film: 17 jobs / 32 total native-resolution stills. Each profile has its own pixel/video identity and cannot supply frames to another profile's assembly. Production quality changes require actual A/B inspection; a faster profile alone is not an acceptance criterion.

Concurrency includes immutable commit SHA, permitting a new authorized revision's bounded QA pass to proceed while an earlier canary completes. It does not cancel earlier runs. Root must keep the combined active matrix within the intended account workload.

## R04 comparisons on the same machine

`paired_benchmarks: true` groups the main quality profile and `benchmark_profiles` on the same runner for each exact `benchmark_frames` entry. For EEVEE 64 as main, declare additional profiles at 16 and 32 samples. Samples run in ascending order: the first profile publishes immediately, and the remaining profiles use the same hosted machine. Each has its own receipt, pixel identity and output directory. Main risk frames covered by a paired job are removed from ordinary batches, preventing duplicate renders. This controls the large CPU-model variation observed in R03 without assuming that fewer samples preserve quality.

Paired stills establish appearance and timing on one machine. Production chunk sizing must use the selected profile's actual short motion range, separating startup time from subsequent frames. Persistent-data changes and every other source change require new matching motion evidence.

`benchmark_profile_frames` can restrict an additional profile to exact benchmark frames, for example Cycles 32 at the two macro cases only. The main profile always remains in every paired job. This avoids spending comparison renders on cases that were not requested.

## Explicit motion diagnostics

A canary request can include `diagnostic_ranges` alongside full-resolution stills. These bounded ranges use the same native scene at 540×960, EEVEE 8, and 60 fps, with no geometry reduction. The workflow routes by each batch's kind so diagnostic ranges render and encode normally while still jobs publish their first image immediately. Standalone `stage=diagnostic` is also supported, with explicit ranges and the same diagnostic quality contract.

`limits.max_qa_jobs` records the explicitly authorized total QA job budget (default 20). It is separate from `limits.max_parallel`, which remains capped at 20 concurrent runners. The R04 request budgets 22 jobs: 12 full-resolution still/profile jobs and 10 diagnostic clips. Eight clips contain 20 frames and two pure molecular cycle clips contain 40 frames, totaling 240 diagnostic frames.

Every diagnostic receipt states `DIAGNOSTIC_ONLY_NOT_PRODUCTION_QUALITY`, records native and output dimensions, and retains the full native per-frame receipt outside the temporary PNG directory. Diagnostic and full-quality requests can share `source_key`, which identifies source/assets/timing/pinned Blender, while their render quality gives them different `pixel_key` values. Final assembly rejects diagnostic plans and reduced resolution.

## R06 selected-quality critical motion

A canary can also declare `motion_ranges`, which use its main native quality and resolution. These clips remain candidates for actual visual and temporal review. Risk frames covered by a clip are removed from standalone still groups, retained as clip PNG evidence, and rendered exactly once. The final R06 request uses Cycles16 at1080×1920 and60fps:40 requested risk cases and nine20-frame chunks produce211 unique native frames across20 jobs. The adjacent1470–1489 and1490–1509 chunks cover one40-frame molecular boundary window.

Each bounded native motion job publishes its first frame immediately. The continuation checks the first receipt's source, pixel, video, manifest, commit, run, quality and runtime identities, verifies the PNG/native-receipt hashes, and imports that PNG. It then renders the remaining frames and encodes the complete contiguous clip. The combined receipt records the first frame's provenance, all per-frame hashes, and the19 newly rendered frames separately. No frame is rerendered merely to publish a preview. Production batches do not publish separate first-frame artifacts.

Accepted critical-motion clips can supply final video frames only when the production plan has the exact same pixel/video identities and runtime. Use explicit production ranges that exclude accepted clip coverage, and explicitly selected delivery-cache directories during assembly. A matching identity proves source/settings consistency; visual acceptance still requires reviewing the actual images and motion.

After diagnostic continuity and full-resolution quality are reviewed, render the selected production quality for frames 0–59 of each film at 1080×1920 and 60 fps. Those two one-second chunks provide the final motion gate and measured subsequent-frame cost; they can be reused in final assembly. Production may record `diagnostic_gate.source_key` and `quality_gate.pixel_key`, and still requires its actual accepted full-resolution motion key. A diagnostic clip alone cannot authorize production.

Actual R02 first-frame logs measured 132.456 seconds for strawberry and 146.394 seconds for watermelon at 64 EEVEE samples, using 4 CPU threads. Rendering samples after the first sample accounts for most of this time. The later tissue/cell stills took 89–130 seconds; sparse late-stage stills took 43–55 seconds. These measured frames do not establish the cost of every animation frame. R03 receipts record child CPU time and mean busy cores; CPU model/quota and OpenGL renderer diagnostics are also retained. A diagnostic-only command failure does not block an actual render. Mirror URL and machine-description strings are evidence, not pixel identity; exact Blender and Mesa package versions remain in runtime identity.

## Request file

`production/pipeline.json` is the sole push-trigger path. Source changes can be pushed without running jobs; changing request_id in this file makes the next intentional request observable. The isolated branch is `planck-fruit-dual-20261213`. Existing main, other branches, workflows and runs remain untouched.

`stage=canary` groups each film's exact risk frames according to `canary_batch_frames` and adds any requested benchmark profiles. Each runner publishes its first rendered frame before its remaining frames. Full canary artifacts and first-frame artifacts have separate names. `stage=motion` requires explicit short ranges, e.g. `ranges: {"strawberry": [[120,239]], "watermelon": [[60,179]]}`. `stage=production` requires `motion_gate.accepted=true`, actual evidence paths/IDs, and `motion_gate.pixel_key` matching the current frozen source and quality. It also requires `frame_independent=true` established by the author and explicit `approved_risk_frames` for each film. Empty `ranges` gives all frames. Explicit `ranges` can recover only missing ranges. Max parallel is capped at 20, not a promise of 20 available slots.

Quality and source are frozen in render-plan.json. An identity excludes request/run/attempt and includes all production source dependencies, native timing, engine/settings and pinned Blender. Artifacts include run ID and run_attempt. Actual Blender/Mesa versions are recorded, and assembly refuses mixed runtime identities. No technical receipt claims visual acceptance.

## Push without CLI credentials

`python3 production/pipeline_tools/prepare_push.py --out /tmp/fruit-push.json`

The payload contains text Git-tree entries and binary blob records. Root can call GitHub connector create_blob for each binary, replace with returned SHA, then create_tree (base_tree_sha is current branch commit.tree.sha), create_commit (parent is current branch head), update_ref (with expected_sha=current head). Mutation calls stay sequential. Tool responses should be checked before the next call. Do not print base64 assets.

Initial branch head is `aeb8b4803423c107da1d17b6d967bfdd04de4b81`, initial tree `aae10b32047531215c7842ee019d650b4dc7a8e3`; read again before committing. Remote branch creation succeeded; no workflow was started by this audit.

## Watch and retrieve

Use connector fetch_commit_workflow_runs with exact committed SHA and event=push. Then fetch_workflow_run_jobs and fetch_workflow_run_artifacts at meaningful checkpoints. First artifacts are `fruit-first-BATCH_ID-RUN-ATTEMPT`, followed by `fruit-BATCH_ID-RUN-ATTEMPT`. Plan artifact is `fruit-plan-RUN-ATTEMPT`. Each batch ID includes its profile, film and group or frame range.

Call connector download_workflow_artifact using the real artifact ID; write its complete returned JSON to a temporary receipt file, then:

`python3 production/pipeline_tools/download_artifact.py --receipt /tmp/download.json --out artifacts/ARTIFACT_ID --expected-sha256 API_DIGEST`

Omit expected-sha256 only if GitHub did not return a digest. Signed transfer URLs stay in the private temporary receipt, never in public source/logs. The helper downloads, verifies the ZIP digest when supplied, checks safe member paths, extracts, and emits only local file metadata. It never guesses an endpoint or authenticates independently.

## Full ranges and audio

Each range artifact contains its H.264 CRF16 video, all source frame SHA256 hashes, encode command, full decode verification, frame count, timing, logs and runtime receipt. Motion clips retain their endpoints and global risk PNGs. Production retains only approved global risk PNGs and whole-film endpoints, avoiding redundant PNGs per chunk. Source PNGs are deleted only after chunk decode and frame count pass. On render/encode failure, partial PNGs remain available for diagnosis/recovery.

R04 and later workflow artifacts use one-day retention. Track actual project artifact bytes and estimate production video size from motion encodes before submitting the full render. Project usage is not proof of pooled account headroom. Do not change billing, use paid runners or remove unrelated artifacts to satisfy this project budget.

For final assembly after every full-range chunk is downloaded:

`python3 production/pipeline_tools/assemble.py --plan render-plan.json --film strawberry --cache artifacts --out delivery/STRAWBERRY_FINAL.mp4 --audio-source /private/path/reference.mp4`

Run analogously for watermelon. The script rejects missing/overlapping coverage, mismatched quality/runtime, changed videos, and contradictory duplicates. It stream-copies the common encoded video chunks and the complete original user-supplied audio, preserving the original short audio tail, then fully decodes and counts frames. Visual status stays NOT_REVIEWED until actual full-video inspection is recorded.

## Runtime provenance

Blender4.3.2 Linux x64 official archive SHA256: `4da1c956673c0485e63054e563ee69198cc8f80d8157dd7592dffc8a6a5592e6`. Retrieved from `https://download.blender.org/release/Blender4.3/blender-4.3.2.sha256`. The installer verifies exact bytes and reported version. Setup follows the supplied OPTIMIZED guide with Xvfb/Mesa for EEVEE; no quality downgrade is implicit.


## Focused correction requests

An optional `canary_frames` mapping selects an explicit subset of each film's broader `risk_frames` catalogue. Every selected frame must belong to that catalogue, occur once, and fit the source frame count. The catalogue remains authoritative for retained risk PNGs and later full-production review. Omitting the selector preserves the full catalogue pass. This permits a compact evidence-backed correction review after earlier whole-film risk passes without adding unrelated stills.

The proposed R07 correction gate requests18 strawberry and8 watermelon stills, two per job, with immediate first previews. Separate same-source motion requests follow only after visual review. The request ID and selection do not enter pixel identity, so accepted motion clips can be reused with unchanged native source, pipeline dependencies, renderer settings, encode contract and runtime.
