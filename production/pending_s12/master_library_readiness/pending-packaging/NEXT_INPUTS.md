# Pending bounded Master packaging inputs

Prepared only. No existing Character Master selection/request was found; the environment recovery and camera-replacement selections are different products. These scratch templates contain null placeholders and are intentionally not valid production inputs yet. Nothing was applied, built, approved or dispatched.

## Files and current state

- `selection.PENDING.json`: exact existing S01/S14/S23 artifact/member/request/metadata/runtime pins and all 18 producer-frame rows; one explicit future F303 library placeholder; 33 explicit source paths, including existing project rights/credits. Source hashes/sizes remain unfilled until the final immutable Dream source is chosen. Status is CANDIDATE, approved IDs are empty, and all four shortlist IDs remain restricted.
- `master_bundle_request.PENDING.json`: fixed real request schema/path and four implementation-pin placeholders. It does not authorize a workflow while kept here.
- `resource_review.PENDING.json`, `entry_review.PENDING.json`, `freeze_review.PENDING.json`: incomplete field templates with NOT_REVIEWED status, no reviewer/timestamp/report hash, and false review flags. False means not yet attested by a reviewer, not a discovered resource failure. No actual reviewed positions are prefilled.

The first three templates' `reuse_scope` is deliberately `shot_specific`: the two named authored contexts are bounded domains, not approval of arbitrary retargeting. Existing IDs/pointers/APIs are reused; no catalog entry was added. `standing.handwork.v02` stays restricted with no claimed native-library proof. The F303 sample is retained as a candidate native library and is not presented as proof of the F300/F308 standing method.

## Exact remaining inputs

| Input group | Fields still needed | Source of truth |
|---|---|---|
| Final source | selection `source_commit`; all `source_files[*].sha256/bytes`; final source-dependency comparison | Immutable final Dream source after the scoped repairs and intended policy/source changes. The current Uphill head is not this choice. |
| F303 producer | artifact/run/attempt/job IDs, name, head SHA, ZIP SHA/bytes | Successful future `s12-final29-canary-303` job and its exact artifact metadata. |
| F303 native member | actor-only blend SHA/bytes; MANIFEST SHA; receipts/job metadata SHA/bytes; frame303 PNG SHA/bytes and dependency SHA; complete source dependencies; measured source relation | Future `S12_EDITABLE_CHARACTER_CANDIDATE.blend`, same-job metadata and actual immutable source. The full `S12_CHARACTER_MASTER_CANDIDATE.blend` is not the actor-only library member. |
| Resource review | real reviewer/time/report hash; exact four-library hash map; the seven resource flags; review-file SHA/bytes | Actual resource review. Existing recovered-blend facts support this but do not themselves create the attestation. F303 still needs its own resource inspection. |
| Entry review | source aggregate SHA, actual reviewed frame bindings, domains, native sequence/anatomy/contact/reference decisions, archived-to-final relationship | Genuine review of the chosen bounded entries and their two existing contexts. `native_frames` accepts only rows present in that library's verified producer receipt set. |
| Freeze review | actual approved-ID subset, final599-video SHA, final source and content-scope hashes, real reviewer/time/report hash, one `rounds.A1` | The genuine whole-result review plus documented checks of concrete fixes. No A2/A3 duplication. |
| Final request | completed selection SHA and four implementation SHA values | Exact committed files after the pending single-review patch is applied later. |

The F303 draft request bytes are already pinned (SHA `9f7c3464a0e0c7bd323e1db20dd981b0b2077ef165d216151008ad8c18d2a673`, 783 bytes), with `save_scene=true` and `export_actor_library=true`. Re-pin only if the actual submitted bytes change. The stale scratch execution contract remains untouched.

The three archived `source_relation` values are provisionally ARCHIVED_SAMPLE; retain that only when final hash comparison establishes real differences. The existing bundler enforces this. F303's source relation is null until that comparison can be made.

`audio/jaw.json` and `stage/mix5/jaw5.json` are required numeric timing metadata and are absent from this sparse working tree. Their historical hashes are recorded in the bindings. Pin their exact final-source bytes through the immutable Git source when completing the 33-file list; do not silently omit them or substitute audio files. Add any additional paths named by the actual future F303 receipt before finalizing the allowlist.

## Completion order and exact next commands

Use the authorized Dream checkout on `pip-dream-house-master-20261214` after the current environment/film gates. These are later commands, not actions performed by this preparation.

1. Apply the already prepared one-review policy patch before taking implementation pins:

   ```sh
   git apply --check production/pending_policy/single-review-release/single_review.patch
   git apply production/pending_policy/single-review-release/single_review.patch
   ```

2. Complete the source/F303 fields above and genuine resource/entry review records. Put the completed selection at `production/master_bundles/dream-bounded-v1.json`; resource/entry review paths are already named in its evidence list. Every selected native member requires a real resource review, even for CANDIDATE construction.

3. Only after actual decisions, move the approved subset out of `restricted_template_ids`, set `requested_status` to FROZEN, and set `freeze_review` to `bounded-freeze-review`. Add one evidence entry with that ID, `kind: freeze`, `source: repository`, path `production/master_bundles/dream-bounded-v1.freeze.json`, and its eventual SHA/bytes. Keep standing restricted. If an entry is instead claimed `reusable`, actual held-out retarget evidence is additionally mandatory; do not change that field to bypass the requirement.

4. Compute the exact review scopes using the existing implementation. The freeze review's own entry is excluded by `content_scope`, so it creates no hash cycle:

   ```sh
   python - <<'PY'
   import json
   from pathlib import Path
   from production.build_master_bundle import source_scope, content_scope
   s = json.loads(Path('production/master_bundles/dream-bounded-v1.json').read_text())
   print('source_files_sha256', source_scope(s))
   print('content_scope_sha256', content_scope(s))
   PY
   ```

   The entry record first binds `source_files_sha256`; pin its completed bytes in the selection before computing final `content_scope_sha256`. Finish the single-A1 freeze record, then pin that record's bytes. Any change to selected source, native libraries, domains, entry evidence or approval scope requires recomputing the affected scopes.

5. Write the completed request at `production/master_bundle_request.json`. Pin SHA-256 of exactly these four current implementation files: `production/build_master_bundle.py`, `production/package_release.py`, `stage/provenance.py`, `.github/workflows/pip-master-bundle.yml`; also pin the final selection bytes. Then run the existing structural command:

   ```sh
   python production/build_master_bundle.py validate --request production/master_bundle_request.json
   ```

   This is structure-only, not a review or release approval. Commit the exact completed inputs and request on the authorized Dream branch. A push changing this request triggers `.github/workflows/pip-master-bundle.yml`; it has no workflow_dispatch entry. The workflow runs:

   ```sh
   python production/build_master_bundle.py build --request production/master_bundle_request.json --output master-bundle
   ```

   Do not run that build locally. The existing workflow downloads only the four selected archives, checks their full digests and every requested producer PNG, copies only the actor-only members, and emits the exact ZIP/inventory/manifest.

## Publication remains a separate later input

`package_release.py` is not needed to create the Master ZIP. A later scope-A release needs the actual finished Dream MP4 and generated Master ZIP producer/artifact/member hashes/sizes, the ZIP's complete generated inventory, support-document bindings, target commit/tag, and a genuine release record bound to those exact subjects. The one-review patch expects one `rounds.A1` with both `dream_house_video` and `character_master` hashes. Publication authorization and technical/rights attestations must be real. No release request or public-release approval is prepared here.

The current source still has its old three-round gates until the already prepared patch is applied. These templates target the patched single-review behavior and intentionally do not implement legacy compatibility duplication.
