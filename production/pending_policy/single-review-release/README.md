# Single actual review per delivered scope

Prepared only. `single_review.patch` has not been applied to shared source. No product was reviewed, approved, frozen, dispatched or published by this work.

## Policy and record shape

The patch replaces the three-round requirement with exactly one actual whole-result review for each selected delivery scope. It retains the existing v1 schemas and `rounds` container so no new reader or record migration layer is needed.

| Selected scope | Required single entry | Exact subjects |
|---|---|---|
| A | `rounds.A1` | Final Dream House video + Character Master ZIP |
| E | `rounds.E1` | Independent actor-free environment Master ZIP |
| B | `rounds.B1` | Final Uphill video |

Each release entry still requires the actual `reviewer`, `evidence_sha256`, `status: PASS` and exact subject SHA map. The enclosing record still pins the selection hash, tag and real review timestamp. Pending or failed reviews cannot release. The Character Master freeze record now requires only `rounds.A1`; its exact source, content-scope, final-video, approved-entry and native-evidence bindings remain required.

One actual review covers the delivered result. Image/composition, motion/contact and audio/dialogue/sync findings for A/B belong in that report. Fix observed defects and verify the affected result as needed; no fixed number of additional complete viewings is imposed. If a fix changes bytes, the evidence must identify the whole-reviewed version, final version and actual checks connecting them. Do not claim a whole viewing of revised bytes that did not occur. The same genuine report can support freeze and release without inventing a second review.

E retains its existing whole-film visual review and actor-free checks. Optional environment timing audio remains declared unauditioned when applicable; this patch adds no auditory approval requirement for environment freeze.

## What changes

- `production/package_release.py`: exactly A1/E1/B1 for the selected scopes, clearer review labels and schema guidance. The generated manifest also preserves the supplied reviewer's identity and status rather than omitting the reviewer.
- `production/build_master_bundle.py`: its two A1/A2/A3 gates become single-A1 gates. Resource, native sequence, source, approved-domain and actual reuse evidence remain unchanged.
- `motion_master/V02_USAGE.md` and two checklist strings in `motion_master/library_v02.json`: use the same one-review rule. All `OPEN`/candidate/approval statuses remain unchanged.
- `production/pending_s12/BOUNDED_RELEASE_PLAN.md`: remove the workaround that duplicated one report into three mandatory serialized aspects.

The environment freeze template already requires one actual whole-film review and needs no change. Historical review files remain unchanged. Old multi-round records are not silently collapsed or accepted as new one-review records; the coordinator must select the genuine current report. This is deliberately a small policy update, not an automatic evidence conversion.

## Apply and use later

From the shared repository, after the current gate:

```sh
git apply --check /workspace/scratch/96cf9fbbbff1/pipeline-audit/single-review-release/single_review.patch
git apply /workspace/scratch/96cf9fbbbff1/pipeline-audit/single-review-release/single_review.patch
```

Then prepare the actual freeze/release records only after the real review. Select only delivered scopes and supply one corresponding entry per scope. Preserve the exact final subjects, real reviewer, timestamp and underlying report hash; never fill PASS fields from this maintenance check.

Future master/release requests must pin the updated implementation hashes. The two catalog wording changes also change that source file's SHA; a new selection must pin the actual chosen source snapshot. Do not rewrite or relabel historical source or evidence hashes. No request or workflow trigger is supplied here.

## Bounded verification

`git apply --check` succeeded against the current shared working tree. Candidate Python and JSON syntax were checked. One in-memory synthetic A/E/B release fixture accepted one entry per selected scope; the same fixture rejected a pending E review, a changed Character Master subject hash, an unchecked license flag and an extra legacy A2 entry. No synthetic review/selection/request record was written. `VALIDATION_CHECK.json` describes only this validator behavior, not product quality or approval. `PATCH_INPUTS.json` pins the unchanged basis and scratch candidate files.
