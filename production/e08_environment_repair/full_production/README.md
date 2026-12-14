# E08 coherent full-production preparation

This is a source-bound request generator and a source inventory sidecar, not a new recovery/proof system. No final request has been generated: the corrected-source canary commit and its native audit are still pending. No render, dispatch, source edit, or visual approval is performed here.

## Files and integration

- `prepare_full_production.py` provides `prepare` and `bind` commands.
- `uphill-environment.yml.template` preserves the existing pinned checkout/setup/upload actions, twenty static workers, native alias checks, one archive owner, and the same-run assembler. Standard `ubuntu-24.04` is the default; the runner is an explicit generator argument. Assembly stays on `ubuntu-24.04`.
- Copy these helpers outside `uphill`, for example under `production/e08_environment_repair`. That keeps them outside the audited native closure and the native source ZIP allowlist.

After the actual corrected canaries are reviewed and source is settled, run the existing audit once:

```bash
/usr/bin/blender -b --factory-startup --python /workspace/scratch/96cf9fbbbff1/production-repo/uphill/audit_equivalence.py -- /workspace/scratch/96cf9fbbbff1/production-repo /tmp/uphill_asset_research /workspace/scratch/96cf9fbbbff1/pipeline-audit/e08-equivalence
```

Then prepare the request against that exact committed HEAD. Substitute the real audited commit; use a new output directory:

```bash
python /workspace/scratch/96cf9fbbbff1/pipeline-audit/e08-full-production/prepare_full_production.py prepare \
  --repo /workspace/scratch/96cf9fbbbff1/production-repo \
  --audit /workspace/scratch/96cf9fbbbff1/pipeline-audit/e08-equivalence/native_equivalence_manifest.json \
  --audited-commit ACTUAL_AUDITED_COMMIT \
  --request-id uphill-e08-environment-production-454 \
  --runner ubuntu-24.04 \
  --output /workspace/scratch/96cf9fbbbff1/pipeline-audit/e08-ready
```

The resulting `production_preparation.patch` changes exactly three existing files:

1. `uphill/request.json`: full 454 outputs, samples 32, `retain_native:true`, explicit unchanged A01 audio hashes, twenty whole-group workers, one full-scene archive owner.
2. `uphill/native_equivalence_manifest.json`: exact newly measured audit bytes.
3. `.github/workflows/uphill-environment.yml`: exact request/audit/source pins and matching worker runners.

Groups are assigned deterministically by representative order. The group stays in one worker and every representative precedes its aliases. Native count is derived from the new audit, never copied from the old 218-render result. One worker with the fewest native states, then fewest output positions, archives the complete baked scene and all 454 interaction-timeline positions. Each output still receives its own finish/overlays/timing.

The generator checks committed audit bytes, exact 454 coverage, the existing `load_equivalence` guard in a temporary checkout, and `git apply --check`. It never runs `plan.py` locally or injects a fake `GITHUB_SHA`. The workflow uses the real push commit and a SHA-specific concurrency group with `cancel-in-progress:false`. Existing runtime state equality, motion-blur/animated-seed rejection, and native receipts remain unchanged.

Apply and commit/push the prepared three-file patch only after the actual canary gate. The push changing `uphill/request.json` starts the full render. Once that actual dispatch commit and run ID exist, bind the source sidecar:

```bash
python /workspace/scratch/96cf9fbbbff1/pipeline-audit/e08-full-production/prepare_full_production.py bind \
  --repo /workspace/scratch/96cf9fbbbff1/production-repo \
  --source-commit ACTUAL_FULL_RENDER_COMMIT \
  --run-id ACTUAL_FULL_RENDER_RUN_ID \
  --output /workspace/scratch/96cf9fbbbff1/pipeline-audit/e08-source-binding
```

Binding reads immutable git blobs from the supplied full-render commit, checks the committed request/audit/workflow pairing, and writes `render_source_contract.json` plus its SHA sidecar. The audited source commit and later dispatch commit remain explicit and distinct; their audited implementation bytes must match exactly. This contract inventories all packaged source/font bytes and the exact worker/timeline source closure. Its status remains render/visual approval pending. It does not claim to have queried GitHub or verified run completion; supply the observed actual run ID.

## What must update, and what is already usable

| Component | Required action for E08 |
|---|---|
| Full request, native manifest, workflow embedded hashes | Regenerate together from the settled new audit using `prepare`. |
| `render_source_contract.json` | Generate a **new sidecar** from the actual dispatch commit/run using `bind`. Keep it under the new E08 evidence directory, outside `uphill` and outside the candidate ZIP. |
| `uphill/assemble_run.py` | **No source change needed.** It reads the new main request, real run/attempt/SHA, and exactly twenty current-run artifacts. Four-thread hydration, ZIP digest/CRC checks, receipt/frame verification, scene/timeline hash checks, and candidate packaging already exist. |
| Workflow assembly dependencies | Explicit `apt-get install ffmpeg` is retained because the assembler invokes `ffprobe`. Pillow 11.1.0 and imageio-ffmpeg 0.6.0 are retained. Render workers retain Noto CJK installation. |
| Audio A01 | Keep artifact ID `16727563315`, ZIP SHA `134777f0379a3f87436340469090cc579a4f1e508a9f29d5a85d244663222263`, WAV SHA `f175601761d181c6555d79a7ae739d6163926a0c0adadad7b1faa678baf4883c`. New request makes the assembler's existing defaults explicit. Preserve `audio_not_auditioned`. |
| `production/environment_freeze/freeze_environment.py` | **No change needed for the current source filenames.** Its ordinary mode binds the actual candidate, request, timeline, source closure, artifact identities and review; it does not pin E06's SHA. If new top-level `uphill` filenames are introduced, its `SOURCE_NAMES` allowlist must be updated before freeze. Keep E08 notes/helpers under `production` to avoid that change. |
| Old E06 recovery helpers/contracts | Leave unchanged and do not call them for E08. They are intentionally pinned to E06. Do not add old recovery/camera proof files to the new candidate ZIP or set a recovery/camera `provenance_mode`. |

The assembler expects all twenty artifacts from the **same run attempt**, named `uphill-RUN-environment-NN-ATTEMPT`. A later “rerun failed jobs” attempt that has only a subset of twenty is not silently combined with earlier-attempt outputs; that is an existing boundary, not something this preparation changes.

## Exact legacy pins found

`production/environment_recovery/recover_environment.py` contains:

- `SOURCE = 737e1aab3d330730a2f4befe2941b16c7b578d56`
- `REQUEST_SHA = 612b190d28de68ece8689a46b3c141fdc99dfbe3e05f27ec764ddc6e998bc04b`
- `CONTRACT_SHA = 88e953ea9c80caeed68f0cee3dd9b0452bfa2f01d37c7f11622e4ba138f6778f`

Its adjacent `render_source_contract.json` uses `uphill.recovery-source-contract/v1` and the same old source/request, with original run `49259545758`. Updating only that JSON would make the old helper reject it. E08's new sidecar instead uses `uphill.render-source-contract/v1`; it is an inventory for the coherent run and is not passed to the pinned legacy adapters.

The ordinary freezer explicitly rejects recovery/camera top-level evidence files when no corresponding provenance mode is declared. Therefore the new sidecar is not inserted as `RENDER_SOURCE_CONTRACT.json` inside the ordinary source ZIP. The ordinary candidate already carries actual source/run/request identity and all render-artifact ZIP digests; the interaction timeline contains the exact packaged source hash map.

## Truthful freeze after actual review

Use the same-run assembler's four outputs together: `ENVIRONMENT_CANDIDATE.json`, `UPHILL_ENVIRONMENT_CANDIDATE_SOURCE.zip`, `UPHILL_ENVIRONMENT_REVIEW.mp4`, and its matching `.json` assembled inventory. The candidate must still say `PENDING_ACTUAL_FILM_REVIEW` and have no mixed-source provenance mode.

Run the existing freezer with `--prepare-review` to create a hash-bound pending review from those actual outputs. Watch the full 454-frame film and record the actual review. Only a completed PASS with `whole_film_viewed:true`, range `[1,454]`, actor-free confirmation, no blocking defects, reviewer/time/notes, and exact source/video/scene/timeline pins allows `--review ... --output .../ENVIRONMENT_MASTER.zip` to freeze. This preparation never writes a PASS or freezes the environment.

Raw native images remain in the worker artifacts for later finishing-only corrections. They are not added to the user-facing final source ZIP. Actor integration remains after the environment freeze.

## Active run choice

The root selected `--runner mixed-standard` for the next full render. It uses the same standard Ubuntu22.04/24.04/26.04 pools already exercised successfully by E06, round-robin across20workers. All workers remain free standard Linux runners; the source/audit pins and actual alias checks are unchanged. Cross-OS byte-identical pixels or system NotoCJK glyph files are not claimed. Each alias group remains within one worker.
