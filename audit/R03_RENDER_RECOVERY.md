# R03 A+B — Render, recovery and delivery plan

## Verified takeover state

This is an infrastructure audit, not visual acceptance. The current user has authorized continuous V2 production through final QA; no separate user approval is required to proceed within that scope. The source-bound evidence gates still require real renders.

At takeover on 13 December 2026, the GitHub plugin returned:

- Branch `dream-house-dual-20261212` HEAD: `7f7662fa1b8861b978880abd73094617f9411fe6`.
- Its parent is the R02 render commit `9f1a4b776da88ba20d615af727bde2ee880bed1c`.
- The latest of 12 runs on this branch is R02 run `49064493845`, concluded `success`. No later R03 run exists in the returned branch history.
- The repository has three branches: `main`, `codex-g60-d6e3d1a`, and this Dream House branch. No separate R03 branch was found. The latest 20 commits contain no committed R03 candidate. The prior chat log names blob creation but supplies no blob SHAs; those unreferenced objects cannot be safely identified from the available log. Restore the required R03 delta from verified R02, rather than claiming that an unverified candidate has been recovered.
- R02 has 48 native frames, six very short consecutive clips, a packed scene in its delivery, and valid manifests. It is not a full 599-frame R02 video.

Read-only GitHub sources:

- [Verified branch](https://github.com/18032010thanh-stack/planck-cut-benchmark/tree/dream-house-dual-20261212)
- [R02 run](https://github.com/18032010thanh-stack/planck-cut-benchmark/actions/runs/49064493845)
- [R02 delivery artifact](https://github.com/18032010thanh-stack/planck-cut-benchmark/actions/runs/49064493845/artifacts/16655798214)
- [R02 commit](https://github.com/18032010thanh-stack/planck-cut-benchmark/commit/9f1a4b776da88ba20d615af727bde2ee880bed1c)

## Reusable pipeline and exact trigger

`.github/workflows/dream-house-render.yml` triggers on a push to the named Dream House branch **when `infra/render_request.json` changes**. It currently has no `workflow_dispatch` trigger. A source/document checkpoint that leaves the request unchanged does not start a render. Prepare coherent source, dependency declarations and the request before pushing the triggering commit. Do not touch V1 or start a historical dual request.

The workflow already provides:

1. `infra/plan.py`: validates scope and dependencies, freezes source IDs, chooses shot-contained chunks, records source hashes, and uploads an immutable plan artifact.
2. `prepare_assets`: verifies only the selected V2 asset closure, using checksum-bound downloads and a deterministic cache key.
3. `infra/render_job.py`: runs Blender 4.3.2 on `ubuntu-24.04`, records elapsed time, memory, actual frame hashes and exact source identity, then uploads per-job artifacts even after failure.
4. `infra/fetch_prior.py`: downloads only explicitly selected previous artifacts, validates archive bytes/hash/CRC and the prior frozen plan.
5. `infra/assemble.py`: verifies coverage and PNG provenance; emits real native-rate clips for consecutive probes or a complete RGB-lossless picture master for full runs.
6. `infra/finish_delivery.py` plus `shared/finish_video.py`: applies the project’s own transitions, title/captions and impact effect, then copies and verifies the supplied AAC soundtrack. The output remains a candidate until direct final QA.

The 23 shot ranges must cover frames 1–599 exactly once. The Blender frame `F` maps to decoded source index `F-1`, timestamp `(F-1)/24`.

## Measured R02 cost and practical chunking

Evidence: `handoff/meta/delivery_receipt.json` in the supplied handoff, plus GitHub job logs and job times from run `49064493845`.

| Metric | Observed R02 value | Operational consequence |
|---|---:|---|
| End-to-end run | 19 min 28 sec | Sparse 48-frame timing is not a full-render forecast. |
| Render jobs / frames | 30 / 48 | Shot grouping created many one-frame jobs and several three-frame S12/S13 jobs. |
| Sum of render-job wall time | 8,631.48 sec | Summed runner time, not elapsed user wait. |
| Sum of asset preparation within render receipts | 14.87 sec | The warm verified cache was effective. |
| Maximum child RSS | 4,058,724 KiB, about 3.87 GiB | No R02 evidence of a memory limit on these scenes; inspect new complex poses rather than lowering quality preemptively. |
| F220 image render | 4 min 57 sec | Ruin frames are slow; prioritize them early. |
| F306 image render | 4 min 09 sec | Avoid placing all cleanup risks in one long serial job. |
| F489 image render | 3 min 45 sec | Interior illumination costs matter when extrapolating full production. |
| Slowest three-frame job | 847.11 sec, frames 332/334/335 | One-frame risk jobs produce earlier independent evidence. |

Use native `1080×1920`, `24 FPS`, `32 samples`, four Blender threads and the existing render profile for the initial risk batch. Do not reduce model detail, samples or resolution to obtain a misleading fast pass.

For the first 12–16 risk frames, use `probe_frames_per_job: 1`, `chunk_by_shot: true`, `max_parallel: 20`, and a bounded render timeout such as 45 minutes. An initial 16-frame candidate set is `24,36,60,100,175,220,255,281,299,300,305,338,341,423,489,589`; root may substitute a frame to match the actual changed code and A versus A+B test. This is a risk test, not coverage of all 23 scenes.

Set `save_blend_once: true` for ordinary probe/motion batches. The current `false` setting does **not** disable scene saving: the builder saves a packed `.blend` by default in every job. R02 frame artifacts therefore range from roughly 55–144 MB. With `true`, the existing wrapper adds `--no-save-blend` to jobs after the first, while preserving one editable packed scene. This is a request-level scheduling choice and does not alter the pixel quality/source-ID inputs. Preserve code and dependencies on GitHub regardless; capture additional per-shot scenes only when useful for delivery or diagnosis.

For continuous motion, use shot-contained chunks of approximately 4–8 heavy frames and 8–12 lighter frames, adjusted from the new actual logs. Existing `chunk_frames` is global; six-frame chunks are a conservative starting point without changing infrastructure. Keep the native quality fixed so valid probe/motion frames can be reused in the full picture master.

For full production, choose a 60–90 minute per-job timeout after measuring R03, with roughly 6–10 frames per chunk and at most 20 simultaneous jobs. A 599-frame run at the R02 weighted rate would imply about 30 runner-hours before auxiliary images and overhead; dividing by 20 gives a rough 1.5-hour idealized lower estimate. Actual shot mix, scheduler capacity, repeated builds and tail jobs change this substantially. Do not promise an exact duration.

## Source closure before triggering R03

`infra/foundation_v3_dependencies.json` deliberately enumerates the scene source. New A+B modules or pose JSON files must be added to `scene_paths`; new Python modules also belong in `audited_python_paths` when applicable. `foundation_v3.audit_local_imports()` rejects undeclared local imports. Also add new authored scene inputs to `SOURCE_NAMES` in `V2/foundation/build_v3.py`, whose separate snapshot list embeds editable source in `.blend` files and frame artifacts. The dependency profile is `foundation_v3`; the builder is `V2/foundation/build_v3.py`.

Keep `variant_config.V2`, dimensions, FPS, samples and declared dependency bytes unchanged between the accepted risk/motion revision and the corresponding full render. `infra/reuse_policy.py::quality()` includes the entire variant configuration. Avoid adding a cosmetic extra command-line argument after a probe; it changes the variant ID and prevents exact-source reuse.

Asset preparation remains portable on GitHub and is already proven by R02. It downloads from the locked Poly Haven, ambientCG, model-host and approved raw-GitHub URLs; it must fail explicitly on hash or conversion mismatch. The local chat runtime’s restricted network is not evidence that a GitHub runner cannot prepare these assets. Do not run the broad local preparation test against a checkout that lacks the downloaded assets and misreport the expected absence as production corruption.

The bed duvet is a checksum-bound authored `.npz` of settled geometry, not a live cloth simulation. Scene camera/actor/environment keys are baked during shot construction and procedural geometry has fixed random seeds. The existing builder supports shot-contained chunks without splitting a live physics simulation. New B pose helpers must preserve this property.

## Real image and motion evidence

Download the first completed `dreamhouse-frames-RUN-V2-NNN-ATTEMPT` artifact as soon as it exists. Validate its receipt, show the actual PNG or clip, and continue work. Do not wait for the final assembly job just to display an early image. Label previews with frame number, source commit/request and timestamp.

After the foundation risks improve, verify the rest of the 23 shots and continuous action intervals. Relevant continuous spans include S11 `249–262`, S12 `263–335`, S13 `336–366`, the dialogue/remote/reveal shots in `367–475`, and high-five `582–599`. Sparse pairs such as R02 `299–300` do not establish a complete action’s motion quality. Under the current foundation phase, each request is bounded to 48 unique frames, so split long motion coverage into productive requests with explicit reuse. Keep every generated frame eligible for the eventual master if its source and quality still match.

Two rounds without meaningful visual improvement require a revised A+B method, not another identical render. Graphics and motion claims must describe the inspected output and remaining faults; successful job completion is technical success only.

## Scope gates and full 599-frame finishing

At takeover, `shared/production_scope.json` has `foundation_stage_only: true`; V2 graphics and motion gates are `FAIL`. These are the recorded state of the old evidence, not a request for another user approval.

When direct R03 graphics and motion evidence passes, root should record the evidence paths/URLs and exact `source_id` in `shared/quality_gate.json`, then explicitly set `foundation_stage_only: false`. `infra/scope_policy.py` requires both the PASS evidence and a source-ID match before a full preview can run. Toggling the phase alone is insufficient.

A full `stage: preview` request generates all 599 frames at the requested native quality and requires:

- `variants: ["V2"]` and `dependency_profile: "foundation_v3"`.
- Current-source graphics and motion PASS evidence.
- `auxiliary_render: true`.
- The original native hero sequence `hero_plates/frame_0141.png` through `frame_0161.png` (21 RGBA images), `park_plate_0155.png`, and warehouse continuation `warehouse_plates/frame_0155.png` through `frame_0161.png` (7 images): **29 auxiliary images total**.
- A job whose selected beauty frames include `155`, so that the existing planner requests auxiliary rendering. If reusing frame 155, deliberately choose a proven prior auxiliary job or render frame 155 again; otherwise the plates may be missing.
- All 599 exact PNG records accepted by assembly, no gaps or duplicate conflicts.

`stage: final` additionally requires `full_preview: PASS`, `quality_gate_path` and nonempty `quality_gate_evidence` in the request. Do not schedule a duplicate full render merely to change the filename after the inspected native full preview is already correct: retain the verified native picture master and finish/verify the same approved bytes under the final delivery identity. If a new request is used for recovery/finalization, the current planner requires at least one newly rendered frame per variant; empty-job assembly-only reuse is not implemented. Prefer an explicitly authorized local finishing step over unnecessary re-rendering; the image rendering remains entirely on GitHub.

At takeover, `shared/audio/REFERENCE_AUDIO.m4a` exists in the checked-out source, has 405,547 bytes and matches SHA-256 `920991e756ad45972bc2e731214ac6e107052752cef38a8fc9be766b1db50202`. Its manifest binds reference SHA-256 `edf32e522b2791bbf5b9ebe9f69cda1f0f50ab259db08e43feaff5dbadce7ac4`. Required Montserrat and Luckiest Guy font files are present. Finishing checks AAC packet payload and timing equality; direct listening is still required.

The picture timeline is exactly 599/24 = 24.958333 seconds. The supplied AAC lasts approximately 25.007891 seconds. The finisher intentionally muxes after picture encoding and preserves that short audio tail. A container slightly longer than the video track is expected; do not trim audio to force identical lengths.

## Provenance and selective recovery

- Exact-source reuse: keep the same variant source ID and quality, put prior run IDs in `reuse_run_ids`, and set `render_frames.V2` to only missing/unrendered frames. Assembly accepts verified prior artifacts after hash and receipt checks.
- Changed-source reuse: use `infra/make_reuse_proof.py` to bind the old and current dependency snapshots, the complete changed-file set, exact unchanged ranges, affected ranges and concrete visibility/material/light/camera reasoning. It produces an unapproved draft. Root must review it and explicitly approve the bounded ranges; this is technical responsibility, not a new user permission prompt.
- Do not reuse R02 frames merely because they look approximately good. Character, shared material, camera or lighting changes can affect every shot using those components. A modified source revision defaults to no reuse until the dependency proof supports it.
- If a job fails because of setup/network/transient runner failure, inspect the job log and rerun only that job or failed jobs. If the builder fails deterministically, correct its cause before retrying. The recovery stage should not wait until all healthy jobs finish to discover the failure.
- Artifact names carry `run_attempt`; plans also carry attempts. Retain them. The assembly download pattern can include multiple attempts; identical expected bytes are accepted, conflicting bytes deliberately fail.
- When a previous run is terminal and required artifacts are missing, `fetch_prior.py` fails promptly; it does not wait indefinitely. Its wait budget is bounded, and recovery should address the actual missing source job.

## Final verification and durable checkpoint

Three QA rounds mean three kinds of evidence, not three redundant full renders:

1. Native visual evidence across all 23 scenes: anatomy, view consistency, hoodie/hands/line weights, car and prop orientation, contacts, occlusion, architecture and premium interior lighting.
2. Continuous 24 FPS movement: pose transitions, held drawings versus true cuts, props, feet/hands, beam contacts and high-five contact/recoil at the observed source frames.
3. The complete finished MP4: 599 frames, native dimensions, all cuts and effects, caption timing, no missing/duplicate images, decode/playback and listened audio. Record the actual file SHA, source ID, commit, run and test evidence.

Keep source, authored pose data, implementation decisions, manifests, evidence of original renders, dependency/reuse proofs and checkpoints in the project branch. The supplied source video, reference-image composites and watermarked pose reference are private comparison material; do not newly publish them in this public repository. Store final delivery artifacts for the user with a verified receipt and rights scope. Do not call the project complete while any required visual/motion/audio issue remains unresolved.

## Changes made by this audit

This audit added this operational plan and ran the existing asset preparation command locally for non-render geometry/contact validation. `python infra/prepare_foundation_v3.py --workers 4` completed successfully in 86.01 seconds with `PREPARED_VERIFIED_FOUNDATION_ASSETS`: 23 original models, conversions, material maps, bark mesh dependencies, the sky derivative and authored cloth were verified. All original model downloads succeeded on attempt one. Pillow is 13.0.0. The preinstalled `/usr/bin/blender` reports 4.3.2 but lacks the Open Image Denoise enum, so its first build-only check stopped before creating a scene. It returned process exit code zero despite the Python exception; the missing receipt and traceback correctly identified the failure. The exact official Blender 4.3.2 archive used by GitHub was therefore downloaded and verified against pinned SHA-256 `4da1c956673c0485e63054e563ee69198cc8f80d8157dd7592dffc8a6a5592e6` for subsequent local non-render checks. Production source and quality settings were not weakened. Generated preparation receipts and binary asset caches were left at their expected local paths; they are not a new scene or visual approval. The working checkout lacks `.gitignore`, so stage intended authored files explicitly rather than indiscriminately adding downloaded caches.

The auditor registered the five new A+B input files in the dependency manifest and embedded-source list after root integration. The auditor did not change a render request, the quality gates, character/environment behavior, workflow triggers or V1. No render or GitHub mutation was initiated by the workflow auditor.

The completed official-runtime build-only check is recorded in `qa/r03/native_build_s04_s13.json`. It constructed all 15 S04 actor-frame records (54–68) and all 31 S13 records (336–366), with all 30 embedded source inputs matching the current bytes at validation. The F338 seated support has world Z `4.800000190734863`, consistent with the 4.8 m beam support. The dependency/import audit found 50 required files, 56 resolved local import records and no missing inputs. No PNGs or image renders were produced; these results establish source closure and native construction only, not visual or motion PASS.
