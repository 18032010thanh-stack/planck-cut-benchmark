# Dream House V2 R03 — reusable asset preservation audit

Status: allowlist ready; assets have not been uploaded by this audit. Production source and art remain unchanged.

## What is covered

`audit/R03_ASSET_PRESERVATION_MANIFEST.json` enumerates exactly71 asset files (184,347,492 bytes) and44 source/license/conversion evidence files (347,516 bytes). Every path is repository-relative and every size/SHA256 was checked against the existing files and locks. The inventory is bound to native variant`c00a000c0608cb7785fe958409a285f58659e25b10d4fcaff531a9f76dd827c9`, render commit`8e69f7c0b3e824784ed55511f44cab95e5d440e1` and run49094850530. The final QA checkpoint commit is deliberately left for the release workflow to bind.

46 files are direct runtime inputs, including the two finishing fonts. The other25 retain exact originals or preparation dependencies needed for an offline restore. This distinction prevents a download/preparation dependency from being mislabeled as visible final content.

| Group | Included files | Rights evidence |
| --- | --- | --- |
| Imported models |23 pristine originals +22 decoded GLBs |21 source models CC0; two car models CC BY4.0. Original and decoded GTR make three CC-BY files in the binary inventory. |
| Photographic maps, scan and sky |23 files, including selected extracted Ground111 maps, bark GLTF/BIN/textures, HDR and camera-sky derivative |Existing Poly Haven/ambientCG CC0 manifests and hash locks. The full original sky JPG is retained because the preparation step requires it. |
| Authored cloth |1 NPZ |Project-authored deterministic cloth simulation, existing recipe and receipt; preserved under the user's GitHub publishing instruction without inventing a new blanket license. |
| Finishing fonts |2 TTF files |Luckiest Guy: Apache2.0. Montserrat: SIL OFL1.1. Both full existing license/copyright notices included. |

22 models are selected by current scene source. The prepared mansion GLB is an optional candidate: current `exteriors_v3.mansion()` uses the authored `clean_reuse` facade. Its original and decoded file are retained because the current preparation lock requires them, and the manifest labels them accordingly. No new asset was searched for, imported or rendered.

All45 original/decoded GLBs were parsed to verify they have no unresolved external file URI. The bark GLTF's BIN and three textures all resolve to included paths. All21 CC0 source models have either embedded CC0 metadata or their existing full Grab3D license notice; both car originals embed matching author/license/source metadata.

## Attribution and changes

The car credits remain: **Honda NSX1990 by Lexyc16**, and **Nissan Skyline GTR r35 by Black Snow**, each with its original source page, author link and CC BY4.0 link in the supplied attribution/license files. Originals remain pristine. Decoded files are explicitly described as existing deterministic decompression/transcodes. Scene edits remain documented in the Git source and existing attribution notes; no vehicle-author endorsement or relicensing is asserted.

## Portable historical evidence

24 generated receipts (263,094 bytes) contain absolute scratch paths, elapsed times or preparation timestamps. Their exact historical bytes have been copied to `audit/preservation_evidence/` and each manifest support entry gives `preserved_copy_path`. The other20 support files are already stable tracked files.

A fresh CI run must verify actual binary hashes independently. It packages the preserved historical receipt bytes at each original archive path, rather than expecting new timestamps or scratch paths to equal the historical hash. The current preparation writers were inspected: they rewrite the two preparation receipts and the22 conversion receipts; sky/source/license manifests are read without mutation.

## Explicit exclusions

- `shared/audio/REFERENCE_AUDIO.m4a` is excluded from the public reusable asset ZIP. Its existing `SOURCE_AUDIO.json` only asserts the user-supplied reconstruction/comparison scope, not independent public asset redistribution. This does not edit or remove the requested movie soundtrack.
- User-supplied reference videos, source frame pixels and comparison boards are outside this asset package.
- The34,401,646-byte Ground111 ZIP is a redundant download container. All three exact required members are included, and the current preparer explicitly accepts those members without the ZIP. This is a size/redundancy exclusion, not a rights restriction.
- Legacy/rejected models, old character textures, alternative skies and preview renders outside the active preparation closure are excluded.

No included third-party asset has missing redistribution evidence in the existing project records. The audit relies on those preserved records and embedded metadata; it did not research new assets or assert ownership beyond the licenses.

## Recommended release artifact

Create one `DREAM_HOUSE_V2_R03_REUSABLE_ASSETS.zip` containing only the manifest's `files` and `support_files`, with their original relative paths, this manifest, consolidated attribution and an archive checksum receipt. Use a fixed member order, timestamps and permissions. `ZIP_STORED` gives deterministic packaging across compressor versions at about176.1MiB before small ZIP overhead; alternatively pin Python/zlib and compression settings. Do not glob a workspace tree.

The release metadata should bind the native render commit and variant ID, the final QA checkpoint commit, the final movie SHA256 and all three actual QA verdict records. Extraction into that exact source checkout should pass the current `infra/prepare_foundation_v3.py --verify-only` checks. Publication remains the release workflow owner's step after the final gates.
