# Inactive Uphill actor-film delivery adapter

This folder changes no workflow, renderer, scene, freeze or approval. It accepts the future worker's **already-finished actor PNGs**, verifies selected receipts, and encodes a candidate MP4. It does not call either PNG finisher or the environment-only `collect_finished()`.

## Existing functions reused

`uphill.assemble_run.api` and `extract_artifact` retain HTTPS/token handling, artifact ZIP SHA/CRC/path checks. `uphill.finish` supplies picture constants and SHA calculation. Encoding uses the same H.264 CRF18/medium/yuv420p and AAC192k settings as the existing assembler, with the pinned imageio-ffmpeg executable. Four artifact downloads may run concurrently. Install **Pillow11.1.0, imageio-ffmpeg0.6.0 and ffmpeg for ffprobe** in the future GitHub job; no workflow is activated here.

## TODO before concrete inputs can exist

The exact native actor worker/author implementation and frozen Dream Master are still absent. Do not infer worker equivalence from environment aliases. Supply their actual hashes only after those inputs exist. The future worker must emit the proposed `uphill.actor-final-render/v1` envelope below, or adapt this small reader to its exact real schema. This proposal is not evidence that such a worker exists.

`request.PENDING.json` is intentionally rejected. Its actual successor must have `authorized:true`, `status:READY`, a real ID, final Dream ZIP SHA, complete author source closure (including the declared actor-authoring path), exact finisher/base-finisher/cues/font hashes and the concrete selection document's byte SHA. The frozen E09 Environment Master ZIP SHA remains fixed. No reviewer decision is created by the adapter.

`selection.PENDING.json` needs real producer rows, with these exact fields:

```text
artifact_id, artifact_name, zip_sha256
source_commit, run_id, run_attempt, job_run_id
job_id, request_id, request_sha256
receipt_file, receipt_sha256, frames
```

All fields come from actual GitHub metadata, committed worker requests and produced receipts. `job_run_id` is GitHub's numeric job ID; `job_id` is the worker's request/matrix ID. Select whole jobs with no duplicated or missing output frames; the union must be exactly F1–454. The reader makes no additional actor aliases. Producer source/run/attempt stay separate from the later assembly source/run.

## Proposed worker envelope and per-frame bridge

Top-level worker receipt:

```text
schema = uphill.actor-final-render/v1
technical_status = COMPLETE
actor_free = false
source_reference_pixels_used = false
source_commit, run_id, run_attempt, request_id, request_sha256
job: {id, frames}
environment_master_sha256, dream_master_sha256
source_hashes: {actual source path: SHA256, ...}
frames: [frame rows]
```

Each frame row contains `frame`, canonical `file=F####.png`, `sha256`, `native_sha256` of the raw combined actor/background picture, `finishing` copied unchanged from `process_actor_frame()`, and `background`:

```text
background: {
  producer: {artifact_id, zip_sha256, source_commit, run_id, run_attempt, request_id, job_id},
  producer_receipt: original receipt's relative file in this actor artifact,
  producer_receipt_sha256,
  native_file: native_F####.png using the original representative,
  native_sha256, native_state_sha256, native_representative_frame
}
```

Retain original E08/E09 environment receipt bytes, for example in `background_receipts/`. Do not rewrite their identities as the actor producer. The final collector checks their actual frame row, hash/state/representative and producer identity. The native worker remains responsible for verifying raw PNG bytes and frozen-Master membership before compositing; collection does not download the same background artifacts again. Raw background PNGs need not be duplicated inside final actor artifacts solely for this collector.

The worker copies `finishing` from the existing inactive `finish-fx-prep/process_actor_frame.py`: `schema`, `count:1`, `raw_sha256`, `finished_sha256`, `fx`, `stage_order`. Finished PNG metadata must use **uphill_actor_finish_schema=uphill.native-actor-finish/v1**, `actor_free=false`, exact frame/raw/cues hashes and `finish_applied_count=1`. Old environment-finished PNGs fail. The assembler applies no PNG processing again.

F394–397 must each carry their own `finishing.fx`: frame, file, sha256, producer_receipt, producer_receipt_sha256, stage=`after_threshold_invert_before_typography`. Copy the actual native RGBA FX PNG and its receipt to the actor artifact root as the finisher expects. The receipt schema is `uphill.native-impact-fx/v1`, with matching frame, png_sha256, source_commit and run_id. The collector verifies both files and the threshold → native FX → typography order. Missing FX or copying a different exposure fails. Other frames require fx=null.

## API / later GitHub invocation

`validate_inputs(request, selection)` rejects pending/unbound documents. `collect_selected(request, selection, folders)` verifies hydrated artifacts and returns finished frame paths plus exact per-frame evidence without writing images. `encode_candidate(records, audio, output)` is GitHub-only. The CLI also verifies request/selection bytes are committed at the genuine GITHUB_SHA, validates actual GitHub artifacts/jobs, and uses a fresh work/output directory.

Only after concrete inputs are committed in a future authorized workflow:

```bash
python production/pending_uphill_actor/delivery-plumbing/assemble_actor_delivery.py \
  --request path/to/actual-delivery-request.json \
  --selection path/to/actual-producer-selection.json \
  --work uphill-actor-assembly-inputs \
  --output uphill-actor-final
```

No such request paths or workflow exist in this preparation. Do not spoof GitHub environment values locally.

A01 is fixed to artifact **16727563315**, run **49236448427**, ZIP SHA **134777f0379a3f87436340469090cc579a4f1e508a9f29d5a85d244663222263**, mix SHA **f175601761d181c6555d79a7ae739d6163926a0c0adadad7b1faa678baf4883c**. Those are existing WORK_STATE/assembler pins, not new audio or an auditory approval.

Outputs are `UPHILL_ACTOR_FILM_REVIEW.mp4`, `ACTOR_FILM_CANDIDATE.json`, and `ENCODED_STREAMS.json`. ffprobe checks454 decoded video frames,24/1 rates,1080×1920,yuv420p and one48kHz AAC stream. The manifest preserves exact actor producers, per-frame raw-BG/finishing/FX evidence and A01 provenance. Status remains PENDING_ACTUAL_FILM_REVIEW; visual_status=NOT_REVIEWED and audio_not_auditioned=true. No source ZIP, Master release, freeze or extra approval round is introduced.

Validation during preparation: syntax only. No scene load/bind, worker execution, artifact download, PNG processing, encoding, dispatch or review decision.
