# Final preservation on GitHub

Status: prepared implementation only. `infra/archive_request.json` does not exist, no preservation run has been dispatched, and the current native render requests are unchanged.

The additive workflow `.github/workflows/dream-house-preserve.yml` listens only for a later push changing `infra/archive_request.json` on the existing project branch. The example in `qa/r03/archive_request.template.json` is unauthorized and deliberately contains unresolved final-video and QA fields. It cannot pass the publication gate.

## Inputs required after the actual final review

The final request binds the native render commit and source ID, the immutable plan artifact ID/archive hash/plan hash, the delivery artifact ID/archive hash, and the exact final movie file hash and size. The same movie bytes are copied to `DREAM_HOUSE_V2_FINAL.mp4`; there is no extra encoding or Blender render.

The request separately binds the postproduction commit and all seven finishing/font/specification hashes. It names a QA checkpoint commit containing three actual full-film verdicts, the technical delivery report, the asset rights manifest and any explicit asset-reuse proof. It also pins the preservation helper, character archive helper and preservation workflow hashes.

Each final verdict has this contract:

```json
{
  "schema": 1,
  "round": 1,
  "verdict": "PASS",
  "source_id": "the reviewed final native source SHA256",
  "video_sha256": "the actual final MP4 SHA256",
  "frame_count": 599,
  "shot_count": 23,
  "material_failures": [],
  "reviewers": ["actual reviewer identifier"],
  "evidence": ["actual review records or source-bound evidence"]
}
```

This is a schema illustration, not a project verdict. The three records must have round numbers 1, 2, 3 and must refer to the same actual final movie. Detailed findings and nonmaterial limitations may be retained in extra fields. A pending or failed verdict cannot authorize publication.

The technical report comes from `qa/r03/verify_full_candidate_delivery.py`. It verifies the final 599-frame movie, 24 FPS, 1080 × 1920, full decode, original AAC packet payload and all 1077 packet PTS/DTS/duration/priming records. It does not assign a listening PASS. The original 25.007891-second AAC tail remains intact.

## Historical asset audit and a later character correction

`audit/R03_ASSET_PRESERVATION_MANIFEST.json` retains its original c00 audit identity. It currently inventories 71 binary/font files,184,347,492 bytes, and 44 support files,347,516 bytes. The 24 generated conversion/preparation receipts are preserved as exact historical text under `audit/preservation_evidence/`; their machine paths and elapsed times are not represented as new CI measurements.

If the final native source differs from the audited source, the request must name a committed `rights_reuse_proof` with a hash. That root-approved proof contains:

- The original rights-manifest hash and audited native source ID/commit.
- The final native source ID/commit.
- `unchanged_preparation_hashes`: the complete union of both commits' actual preparation paths, asset lock and model lock. Every hash must be identical in both commits and in the packaging checkout.
- `dependency_manifest_change`: separately bound `audited_manifest_sha256` and `final_manifest_sha256`, plus exact sorted `added_scene_paths` and `added_audited_python_paths`. Only additions under `V2/foundation/art_v3/` are allowed; they must appear in the final immutable native closure. Existing entries retain their order, with no removals. Preparation paths, import roots, allowed external modules, archive support paths and every other manifest key must remain identical. Unknown changes require a separate audit.
- `unchanged_archive_members`: every allowlisted binary and support member mapped to its exact `sha256` and `bytes`.
- A concrete explanation of the final changes and why the asset closure remains identical.

The workflow packages the original audit unchanged and records this separate final-source binding. It does not claim that an older asset audit reviewed new character drawings. The terminal drawing helper can therefore extend the authored native closure from51 to52 dependencies without being mistaken for an asset-preparation change. Every binary must still match the audited hash after CI asset preparation. A different decoded output fails the gate; the workflow never updates the allowlist automatically.

## Files preserved as separate release assets

| Asset | Purpose |
| --- | --- |
| `DREAM_HOUSE_V2_FINAL.mp4` | Exact reviewed picture/effects/title/caption/AAC bytes, promoted by copying |
| `DREAM_HOUSE_V2_RGB_LOSSLESS_MASTER.mp4` | All 599 own native RGB pictures before finishing |
| `DREAM_HOUSE_V2_NATIVE_SCENE.blend` | The packed native scene saved by the actual final render plan |
| `DREAM_HOUSE_V2_R03_CHARACTER_LIBRARIES.zip` | Character collections, actions, original camera/contact contexts and embedded source from all 23 shot contexts; build-only, without rendering |
| `DREAM_HOUSE_V2_R03_REUSABLE_ASSETS.zip` | Only the rights allowlist and full support/attribution notices |
| `DREAM_HOUSE_V2_NATIVE_TRANSITION_PLATES.zip` | All 29 actual native auxiliary PNGs, retaining their original bytes and alpha |
| `DREAM_HOUSE_V2_FINAL_QA_EVIDENCE.zip` | Exact plan, leaf frame ledger, delivery/finish receipts, committed final verdicts, technical report and source bindings |
| `PRESERVATION_MANIFEST.json` | All payload hashes, sizes, native/post/QA commits and source maps |
| `RELEASE_ASSET_READBACK.json` | Actual GitHub asset IDs/URLs and successful byte readback for every payload |

The release tag points to the native render commit. Its metadata also links the QA checkpoint commit, so both source and later review records remain identifiable. A packed scene is not described as 23 complete environment `.blend` files: the complete source builders and locked asset closure reconstruct the 23 environments, while the character library preserves the actual character contexts separately.

The lossless master is checked against the per-frame RGB hashes. The ledger also retains original leaf PNG file hashes, run IDs, native source IDs, commits and approved reuse-proof hashes. Recovering exact RGB pixels from the master does not imply recreating the original PNG compression bytes. Raw 599 PNG copies are not duplicated in the release.

Reference picture/video, private side-by-side comparison clips and the standalone original AAC file are excluded from the reusable asset pack. The final requested movie retains its already-reviewed supplied soundtrack. License decisions remain those documented in the asset manifest; no third-party asset is relabeled as project-owned.

Each release asset must be nonempty and strictly smaller than 2 GiB before any upload. Oversized payloads fail explicitly; files are never silently dropped. Separate master/video/library/asset/evidence files avoid a giant combined archive or duplicate master storage. The initial implementation uses deterministic `ZIP_STORED` members with fixed timestamps and permissions; exact member hashes and actual archive hashes remain recorded.

## Publication order and retries

The single preservation job has job-scoped `contents:write` and `actions:read`. It uses the ephemeral `GITHUB_TOKEN`; there are no external credentials. All third-party workflow actions use the existing exact commit pins. It restores the same asset and Blender caches, verifies locked assets, then invokes the existing character archive helper in Blender 4.3.2 without a renderer call.

The exact assembled package is first saved as an Actions artifact. Only then does the publisher create or continue a DRAFT release. The tag must already point to the expected native commit or be created at that commit; an existing tag is never moved. An existing same-name release asset must match the expected byte size and SHA256. No `--clobber`, deletion or blind overwrite is used.

Every release payload is downloaded again and verified. The byte-readback receipt is then uploaded and itself downloaded/verified. Publication is the final mutation, after all expected payloads and that receipt exist. The release is not promoted to the repository's unrelated “Latest” release.

For a retry of the same preservation run, preparation can recover the exact package artifact from the previous attempt of the same run/commit and verify its manifest/request binding. This avoids regenerating potentially different Blender archive container bytes. A published retry succeeds only if all expected assets, including the readback receipt, already match. Missing or conflicting files on an already-published release fail; no assets are added to it.

Repository or organization denial of `contents:write`/release creation is a possible access blocker, not an observed failure. No workflow dispatch, remote tag, draft release or upload has been attempted by this preparation work.

## Official capability references

- GitHub job-level token permissions, including release creation through `contents:write`: <https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#permissions>
- Release asset API metadata, upload and binary download: <https://docs.github.com/en/rest/releases/assets>
- Release creation/update API: <https://docs.github.com/en/rest/releases/releases>
- Each release asset must be under 2 GiB: <https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases>
- Immutable releases require uploads before publication: <https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository>
