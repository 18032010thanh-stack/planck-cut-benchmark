> Current repair includes cameras plus the source-observed hero translation/spin correction within F380–396. The immutable measurement records exact changed motion frames and preserved-state hashes; no non-camera equality is claimed for those declared frames. All other owners, control local transforms, geometry, assets, finishing and audio remain unchanged. Final scope is read from the actual measurement/request.

# Explicit same-source environment recovery — preparation only

This adapter is pinned to render source **737e1aab3d330730a2f4befe2941b16c7b578d56**, full request **uphill-e06-environment-production-454**, request SHA-256 **612b190d28de68ece8689a46b3c141fdc99dfbe3e05f27ec764ddc6e998bc04b**. The original run is **49259545758**. No recovery dispatch, cancellation, source edit, render or assembly has been performed by this preparation.

The existing collector constructs all artifact names with its current `GITHUB_RUN_ATTEMPT`. Consequently, a failed-job-only rerun cannot find successful artifacts from earlier attempts. This adapter replaces that selection assumption with an explicit exact-artifact list. It does not treat an older canary, different request or different render source as interchangeable.

## Files and intended placement

Persist the Python files, source contract and a completed selection under `production/environment_recovery/`, outside `uphill/`. Place the prepared YAML at `.github/workflows/uphill-recovery.yml` only when root chooses to activate recovery. The workflow checks out its tools separately from the immutable original render source.

| File | Role |
|---|---|
| `recover_environment.py` | Download explicitly selected successful worker artifacts, verify and assemble; never render geometry |
| `backfill_worker.py` | Later optional wrapper around the **unchanged** original worker; adds truthful checkout/workflow identity evidence |
| `render_source_contract.json` | Exact original request, 28 render-source hashes, 35 source/font bundle hashes, authorized A01 pins |
| `recovery_selection.template.json` | All 20 jobs listed with **null** artifact/run/attempt/job/hash fields; not executable until filled from actual evidence |
| `uphill-recovery.yml` | Manual assembly/backfill workflow on Ubuntu 24; no push trigger or cancellation |
| `CAMERA_REPLACEMENT_CONTRACT.md` | Implemented, separate camera-only adapter for the explicit measured camera revision |

## Exact selection, not latest artifact discovery

For every original logical job, supply one successful artifact with actual:

- `artifact_id`, `zip_sha256`;
- producing `run_id`, `run_attempt`, `workflow_commit`;
- successful numeric `workflow_job_id` from that exact attempt;
- original logical `job_id`.

Use GitHub's exact artifact endpoint and exact-attempt job list when filling these fields. Preserve all 20 entries, with one artifact per original job. Change selection status to `READY` only when every selected artifact is concrete. No artifact IDs or producer runs are invented in the template. The original run ID is context, not a default substituted for missing producer fields.

The collector checks artifact name `uphill-RUN-LOGICAL_JOB-ATTEMPT`, real API run/head identity, ZIP digest, and that the selected numeric job completed successfully in the selected attempt. A whole workflow can have failed while its selected individual job succeeded. Exact frame assignments, full request and source hashes must match the original contract.

The intact receipt and all finished PNGs are checked for SHA, frame name, 1080×1920 dimensions, finishing schema, frame metadata, native hash and cue hash. Retained native representative PNGs are rehashed; aliases must follow the original mapping and share their actual worker state/raw-image hashes. This does not invent a new cross-version state-signature requirement beyond the original worker's runtime checks.

The union must be exactly F1–F454, with no duplicate assignment. No old frame is silently replaced or chosen by download order. Source/request/hash mismatches fail even if an image looks similar.

## Separate render source from workflow source

Original `render.py` stores `GITHUB_SHA` in its `source_commit` field. A backfill workflow added later has a different workflow commit even though it checks out the original render source. Overwriting `GITHUB_SHA` or rewriting that old receipt would conceal this distinction.

Instead, `backfill_worker.py` verifies original checkout HEAD and every pinned source/font byte before and after execution, runs the original worker unchanged, and adds **RENDER_SOURCE_ATTESTATION.json**. It records:

- actual checked-out `render_source_commit` and source/request hashes;
- actual workflow SHA/ref, run and attempt;
- logical job, original receipt SHA, original receipt source-commit value;
- original timeline SHA when this is the archive worker;
- wrapper hash and its fixed Ubuntu 24 runner declaration.

The original receipt/timeline bytes remain untouched. The collector also records real runner labels from the job API. A receipt's requested `job.runner` can remain Ubuntu 22/26 while the actual backfill runner is Ubuntu 24; those distinct fields are not relabelled.

Original producers whose workflow commit is the pinned render source require the ordinary matching receipt. A different workflow commit requires the explicit attestation plus identical original source hashes. This is **same render source** recovery, not permission to mix geometry/camera revisions.

## Assembly and output provenance

The collector encodes already-finished verified PNGs using the same FFmpeg parameters as `finish.assemble`; it does not reapply titles, subtitles, blur or impact effects. The small separate encoder is necessary because the original `finish.collect_finished` insists on one producer run. That original module is not patched, monkeypatched or made to skip checks. The adapter performs the original PNG checks plus exact per-producer selection, request/source, attempt, native representative and cue checks before encoding.

Audio is the already selected **A01** artifact `16727563315`, ZIP SHA `134777f0379a3f87436340469090cc579a4f1e508a9f29d5a85d244663222263`, `mix.wav` SHA `f175601761d181c6555d79a7ae739d6163926a0c0adadad7b1faa678baf4883c`. These are copied from the original assembler's known selection. No new audio is synthesized. Audio remains unauditioned.

The archive worker supplies the **same packed scene and interaction timeline bytes**; there is no scene rebuild or geometry render during collection. Original source/fonts/rights are read only from the verified original checkout. The candidate source ZIP additionally retains all original worker receipts, any attestations, the exact selection, source contract and `RECOVERY_PROVENANCE.json`.

The candidate's top-level `run_id` identifies the **collector**, not a fictional common render run. Each `render_artifacts` row preserves the real worker artifact/run/attempt/workflow/job identity. The assembled frame inventory records its producer logical job. `RECOVERY_PROVENANCE.json` makes that distinction explicit and is hash-pinned by both candidate and assembly JSON.

The result remains `PENDING_ACTUAL_FILM_REVIEW`. No `ENVIRONMENT_MASTER` promotion occurs here. The scratch freeze utility was extended to accept this declared same-source provenance, verify the intact receipts/attestations, and bind the review to the full producer-provenance hash. A raw archive timeline may retain the legacy workflow-SHA field; its attestation and source hashes explain the actual checkout without modifying the timeline.

## Later invocation, after exact selection exists

The prepared workflow's **assemble** mode reads the committed `READY` selection and runs only the collector. It installs Pillow and FFmpeg; no Blender package is installed for assembly. Successful output is uploaded as `uphill-environment-recovery-COLLECTOR_RUN-COLLECTOR_ATTEMPT`.

The optional **backfill** mode takes an explicit JSON array of original IDs, for example the syntax `["environment-01"]`; this is an example, **not a selection or authorization to rerun that job now**. Root must first inspect actual statuses and choose only queued/failed jobs that need recovery. Keep IDs unique and at most 20. The wrapper refuses IDs outside the original full request. No automatic cancellation, retry loop, runner escalation or replacement of successful outputs is included. A job that finishes before backfill selection should be reused instead of duplicated.

Backfill uses standard `ubuntu-24.04`, Python 3.11, the original pinned requirements and subtitle package. The full original request remains byte-identical; only the explicitly selected logical IDs execute. The collector later chooses the concrete successful outputs and can retain successful original-run jobs alongside backfills.

## Camera revision uses its separate proven replacement collector

`recover_environment.py` continues to reject another render source. The separate `assemble_camera_replacement.py` accepts only the explicit measured camera repair when its measured equivalence proof, final source/request bindings, and both actual artifact selections validate. The same-source receipt verifier now takes its expected source from the passed contract; its original default behavior and pins are unchanged. See `CAMERA_REPLACEMENT_CONTRACT.md` for final binding, invocation and provenance. No dispatch or quality approval is supplied by either tool.
