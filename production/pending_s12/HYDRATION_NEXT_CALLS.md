# Dream House hydration: use the existing worker

No additional hydration helper is needed. `production/finish.py:render` computes the distinct source IDs used only by its requested output chunk, then hydrates them with four threads. `artifact` checks the live artifact ID/name/run/source commit/digest against the immutable finish request. `production/collect.py:unpack_verified` checks the complete ZIP SHA-256, validates paths/duplicates/symlinks, and streams each member through ZIP CRC checking. `native_index`, `resolve_binding` and `validate_background_hold` then check the required receipt/image paths, PNG hash/size/alpha, native dependency closure and any held-background evidence.

For the existing 113 sources, the ten chunks need 128 total artifact fetches, approximately 2.421 GB across all runners, with 8–19 existing sources per chunk. The 29 new S12 images add only their selected artifacts. Whole archives are required for their pinned ZIP SHA-256; range-reading selected members cannot replace that check.

The worker reuses a complete archive inside its shard cache. It does not HTTP-resume `.part` files or persist cache across workflow attempts. Pre-downloading the old 113 artifacts locally would not accelerate this pipeline: every render creates its own runner `TemporaryDirectory`. Do not hydrate the old sources a second time on the coordinator.

## Minimal next connector operations

For each of the two new native runs only:

1. Use the run response already tracked by the coordinator for exact `id`, `head_sha` and `run_attempt`.
2. Call `github_fetch_workflow_run_artifacts(repo_full_name="18032010thanh-stack/planck-cut-benchmark", run_id=<exact_run_id>)` once. Four canary artifacts plus its lock, or thirteen remainder artifacts plus its lock, fit the first result page.
3. Select names exactly matching `native-master-<run>-<request_job_id>-<selected_attempt>` from the committed request. Ignore the production-lock artifact for image collection. Require one match per requested job and a nonexpired SHA-256 digest.
4. Batch `github_download_workflow_artifact` for those exact IDs only: four canary ZIPs, then thirteen remainder ZIPs. This yields the connector signed-URL manifest. Reuse already downloaded complete ZIPs whose SHA-256 matches; refreshed URLs need not cause a re-download of matching local archives. No calls are needed for the old 113 source metadata records.

Save the two exact committed request files and their producing `MANIFEST.json` bytes with the coordinator selections. The unchanged manifest currently hashes to `5ea588f4862c4ea9c7dd3d0e595c5846c15a0316a7787b8752a6457ada67a5a0`. Use the actual request bytes after inserting real review evidence in the remainder request; do not hash a reconstructed JSON object.

Each collector selection uses this existing shape:

```json
{
  "request": {"path": "request.json", "sha256": "<exact_committed_bytes_sha256>"},
  "manifest": {"path": "MANIFEST.json", "sha256": "<exact_committed_bytes_sha256>"},
  "run": {"id": "<actual_integer>", "head_sha": "<actual_40_hex_commit>", "run_attempt": "<actual_integer>"},
  "artifacts": [{
    "job_id": "s12-final29-canary-281",
    "run_attempt": "<actual_integer>",
    "archive_path": "archives/<artifact_id>.zip",
    "metadata": "<complete exact GitHub artifact object>"
  }]
}
```

The shown placeholders are explanatory, not executable JSON. **`artifacts[].job_id` is the request job slug, not the numeric Actions job ID.** The saved selection includes metadata, not signed download URLs.

## Existing commands

From the repository, after saving the downloaded new-run archives and selections:

```bash
python production/collect.py --selection /absolute/canary/selection.json --output /absolute/canary/collected
python production/collect.py --selection /absolute/remainder/selection.json --output /absolute/remainder/collected
python /absolute/finish-draft/bind_pending_s12.py --collection /absolute/canary/collected --collection /absolute/remainder/collected --output /absolute/reviewable/finish_request.json
```

The collector supplies ZIP/CRC/path/required-file/receipt verification for the 29 new frames. The binder fills only those positions and runs the existing finish validator. No manual re-collection of the other 570 outputs is required.

After the intended visual review, the exact resolved request goes to `production/finish_request.json` on `pip-dream-house-master-20261214`. `.github/workflows/pip-finish.yml` then performs selective hydration, native finishing, exact chunk selection, join and final checks. No source video download or public reference-pixel upload is involved.
