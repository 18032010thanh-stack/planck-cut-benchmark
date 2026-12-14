> Current repair includes cameras plus the source-observed hero translation/spin correction within F380–396. The immutable measurement records exact changed motion frames and preserved-state hashes; no non-camera equality is claimed for those declared frames. All other owners, control local transforms, geometry, assets, finishing and audio remain unchanged. Final scope is read from the actual measurement/request.

# Uphill environment freeze utility — prepared, not invoked

`freeze_environment.py` creates a separate **ENVIRONMENT_MASTER native ZIP** only after one actual whole-film review passes for the exact rendered candidate. It does not build a Blender scene, render, fetch artifacts, publish, change a checkout, or grant visual approval. No full production movie exists at this preparation stage, so no PASS review or environment master has been created.

## Inputs from the actual assembly run

Keep these files from the same `uphill/assemble_run.py` output together:

| File | Purpose |
|---|---|
| `ENVIRONMENT_CANDIDATE.json` | Producer identity, native scene/timeline hashes and worker artifact ZIP digests |
| `UPHILL_ENVIRONMENT_CANDIDATE_SOURCE.zip` | Packed native scene, all-frame interaction export, environment source, fonts and rights |
| `UPHILL_ENVIRONMENT_REVIEW.mp4` | The exact movie that will be reviewed; its full-file hash includes any muxed audio |
| `UPHILL_ENVIRONMENT_REVIEW.json` | Assembly identity and 454-entry finished-frame hash inventory |

The optional `ENCODED_STREAMS.json` is not required because the utility probes the actual MP4. Worker PNGs and receipts do not need to be downloaded again. Their artifact ZIP digests and the assembly's frame hash inventory are preserved; this utility does not claim to rehash PNGs it does not receive.

The candidate currently omits the source-ZIP hash, source hash map and run attempt. The utility computes the ZIP hash, verifies the source map in `INTERACTION_TIMELINE.json`, and derives the attempt from the exact `uphill-RUN-JOB-ATTEMPT` artifact names. It requires the bundled request to be the authorized **production** request covering F1–F454, not a canary or scoped-repair request.

## 1. Prepare a pinned review template after assembly

Python 3.11+ and `ffprobe` are the only utility dependencies. No Blender import is used.

```bash
python freeze_environment.py \
  --candidate /path/to/assembly/ENVIRONMENT_CANDIDATE.json \
  --source-zip /path/to/assembly/UPHILL_ENVIRONMENT_CANDIDATE_SOURCE.zip \
  --video /path/to/assembly/UPHILL_ENVIRONMENT_REVIEW.mp4 \
  --prepare-review /path/to/reviews/UPHILL_ENVIRONMENT_REVIEW.json
```

The assembled manifest defaults to the MP4 path with a `.json` suffix. Use `--assembled PATH` if it has been renamed. The new review template has exact source, run, attempt, request, candidate, source-ZIP, source-map, scene, timeline, assembled-manifest and video hashes. Its status is **PENDING_ACTUAL_FILM_REVIEW**, `whole_film_viewed` and `actor_free_confirmed` are false, and `reviewed_frame_range` is empty. Preparing the template does not approve anything.

`REVIEW_TEMPLATE.json` in this directory is only an unpinned shape example. Prefer the command above to populate actual identities. Do not fill identities from a draft request or an older canary.

## 2. Record the single actual whole-film review

After the root's actual review of that exact movie, retain every identity/hash field and fill:

- `status`: `PASS` only if that review passes; otherwise keep pending or record `FAIL`.
- `whole_film_viewed`: `true` and `reviewed_frame_range`: `[1, 454]` after the whole film was actually reviewed.
- `actor_free_confirmed`: `true` when confirmed in that review.
- `reviewer`, `reviewed_at_utc` (ISO 8601 with `Z` or `+00:00`) and concrete `notes` describing the review result and any accepted limitations.
- `blocking_defects`: an empty list only when none remain.

There is one review record. No mandatory extra review rounds, perceptual metric, similarity score or new motion audit is introduced. The utility verifies a concrete declaration; it cannot observe or perform the review itself.

**Audio audition is not a freeze condition.** The optional adapted track serves as a timing reference for this environment stage. The native master declares `audio_not_auditioned` and contains no audio bytes. Do not infer sound approval from cue timing, length, peak measurements or a successful job.

## 3. Freeze the reviewed native environment

```bash
python freeze_environment.py \
  --candidate /path/to/assembly/ENVIRONMENT_CANDIDATE.json \
  --source-zip /path/to/assembly/UPHILL_ENVIRONMENT_CANDIDATE_SOURCE.zip \
  --video /path/to/assembly/UPHILL_ENVIRONMENT_REVIEW.mp4 \
  --review /path/to/reviews/UPHILL_ENVIRONMENT_REVIEW.json \
  --output /path/to/masters/ENVIRONMENT_MASTER.zip
```

The output path and its `.sha256` sidecar must not exist. The utility refuses overwrite, uses a temporary staging directory, and publishes the completed ZIP without clobbering an existing file. The ZIP and hash sidecar are made read-only. These are content integrity protections, not WORM storage or access-control claims. A different reviewed version needs a new output path.

The native master contains:

- `ENVIRONMENT_MASTER.blend` — the exact original packed scene bytes, renamed only; the original candidate filename remains in the unchanged timeline receipt and is mapped in the master manifest.
- `INTERACTION_TIMELINE.json` — exact original 454-frame export, including camera/control matrices and potential contact targets.
- Environment `uphill/` source and text evidence, `fonts/Lilita.ttf`, `fonts/Montserrat.ttf`, both font licenses, and `uphill/asset_manifest.json` with asset authors, links, licenses and modification notices.
- `evidence/ENVIRONMENT_CANDIDATE.json`, `evidence/ASSEMBLED_FILM.json`, and the exact completed `evidence/WHOLE_FILM_REVIEW.json`.
- `MANIFEST.json`, with separate frozen status, review and input identities, file SHA-256/byte inventory, content hash, worker artifact evidence and explicit verification limits.
- `CHECKSUMS.sha256` covering payload files and `MANIFEST.json`; the outside ZIP sidecar covers the entire archive, including that checksum file.

The original candidate/timeline/assembly status fields remain unchanged. A later whole-film review is recorded by the separate master manifest; historical pending evidence is not rewritten as if it had originally been approved.

### Explicit same-source recovery inputs

The recovery collector may combine successful workers from explicitly selected runs/attempts of the same render source. Such a candidate must declare `SAME_RENDER_SOURCE_EXPLICIT_SELECTION` and include hash-paired `RECOVERY_PROVENANCE.json`, `RECOVERY_SELECTION.json`, `RENDER_SOURCE_CONTRACT.json`, and the original per-worker receipts/attestations. The utility verifies each logical job's identity, source hashes, request and coverage. The review additionally pins the producer-provenance SHA and the real collector workflow identity. No producer run/attempt is rewritten as the collector's run.

A later backfill workflow can check out the original source while its legacy receipt/timeline source field contains the workflow SHA. Only an exact byte-bound render-source attestation can explain that distinction; original evidence stays unchanged. The source/font snapshot must still match the same render-source contract.

### Explicit proven camera replacement inputs

The separately declared `DECLARED_CAMERA_AND_LAUNCH_REPAIR` mode accepts only the exact matching replacement scope in the authorized scoped request, immutable measurement and bound proof. No frame range or count is hardcoded. Keep the included `camera_replacement_contract.py` beside this utility. It validates the pinned old audit, immutable raw measurements and generator, exact camera diff, unchanged construction/finishing-code bytes, all454 proof rows, and final committed source/request bindings. Equal full-state hashes outside scope explicitly derive non-camera equality; changed frames require actual baseline replay; the declared launch frames additionally verify the unchanged road law, derived wheel spin, and exact preserved-state hashes.

Both original and revised artifact selections and raw receipts remain in the ZIP. Final frame hashes must link to the replacement receipt inside scope and original receipt outside it; all superseded original rows remain explicit. Every producer retains its own source, run, attempt, job, artifact and receipt identity. The candidate source is the revised source; the full454 parent request stays separate from the scoped request. The revised archive worker must supply the new packed scene and full454 timeline. The review identity additionally pins the proof, producer provenance, both requests and the baseline source. Arbitrary mixed sources, unproven changes and stale archives are rejected.

This remains one actual whole-film visual review followed by packaging. A technical comparison `PASS` has visual status `PENDING_ACTUAL_FILM_REVIEW`; it cannot satisfy the review gate. Audio audition is not required. No worker PNG is downloaded or re-rendered by freeze; frame hashes are linked to the immutable collection evidence.

## Scope and refusals

The utility checks actual MP4 decoded frame count, frame rate and resolution; exact frame/job/timeline/shot coverage; same-frame timeline times and shot membership; source file checksums; scene/timeline pairing; actor-free/reference-exclusion declarations; and exact review pins. It refuses pending/failed reviews, blocking defects, altered inputs, duplicate/unsafe ZIP paths, symlinks, unknown package members and incomplete source/rights files.

An explicit current-environment member allowlist excludes `production/pending_uphill_actor`, actor candidate modules, source video/audio/images and other unrelated folders. It also deliberately drops unused `fonts/AstraSubHeavy.ttf` and records that exclusion. Textual reference contracts and subtitle observations are legitimate evidence and are retained. If a future environment source module is needed, deliberately update the allowlist before reviewing/freezing that version; do not weaken it to a suffix-only rule.

The paired source and producer declarations plus the actual review establish the recorded actor-free provenance. The utility does **not** inspect Blender's internal packed objects or images, run a new semantic scene audit, or independently establish actor contact. Window/grip/foot entries remain potential targets, with their original inference notes.

The native scene is the independent environment handoff; **final movie and preview packaging remain separate**. The review movie, raw/finished frame images, WAV, source footage and actor preparation code are not copied into this ZIP.

### Known candidate-bundle dependency limit

The current candidate ZIP bundles Lilita and Montserrat but omits the system `NotoSansCJK-Bold.ttc` installed by `fonts-noto-cjk`. Japanese subtitle finishing therefore retains that external workflow dependency; the master does not claim an entirely offline finishing environment. This does not alter the packed native scene or add a new audio/visual approval gate. Rebuilding from Python source also needs the recorded packages and hash-pinned licensed assets; the `.blend` is the packed native handoff.

To check an already created archive's outer identity, run `sha256sum -c ENVIRONMENT_MASTER.zip.sha256` in its directory. After extracting to a new folder, `sha256sum -c CHECKSUMS.sha256` verifies the inventoried native payload. Keep the immutable master separate from later Dream Master and Uphill actor work.
