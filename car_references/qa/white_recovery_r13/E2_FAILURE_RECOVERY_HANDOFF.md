# E2 native white finishing failure and bounded recovery

## Actual failure

Run `49225883349` used immutable source `b435b267a3150941cf0eca0a5efe0acf3185e633` and plan `5b210d88cedde8b456729a35d9af11405f66ffe410ce1d21b701ea2ceef7c2e9`.

| Job | Actual result | Preserve | Missing |
|---|---|---|---|
| 151445544727 / 386–388 | Failed while building F387 | F386 PNG, native FX EXR/mask, producer reopen evidence | 387, 388 |
| 151445544742 / 393–395 | Failed while building F393 | Failure receipt and driver; no valid frame | 393, 394, 395 |
| 151445544737 / 396,401 | Technical pass | F396 and F401 PNG; F396 native FX EXR/mask and producer reopen evidence | None |

Both failures stop in `currency_display_wipe.declare -> _view` with `Native white edit does not use the exact audited Blender OCIO config`. They occur before the white branch/exporter runs. Success at F386/F396/F401 does not validate white finishing: all three records have no white finishing operation.

## Root cause and patch

The old `_view` passes `colormanagement/config.ocio` to `bpy.utils.system_resource(..., path=...)`. Blender's API resolves resource subdirectories. The Blender v4.3.2 implementation calls `BKE_appdir_folder_id`; its path test uses `BLI_is_dir`. An individual file therefore cannot satisfy that lookup. The API returns an empty string and `Path('')` becomes the current directory, failing the file guard.

The small patch obtains the `colormanagement` directory, rejects an empty lookup, and then joins `config.ocio`. It preserves the exact existing SHA256 pin, all view/look/exposure/gamma guards and all exporter/compositor logic. Root has reviewed and applied this patch. Expected corrected module SHA256 is `f01b23014ea99a51345ebaec75803e6512115753303fc6545cf17cd46f708c2a`.

Primary source evidence:

- [Blender v4.3.2 Python implementation](https://github.com/blender/blender/blob/v4.3.2/source/blender/python/intern/bpy.cc), Git blob `685874dfc43c76f1e85f91e3fbc3e8d59c3d86b0`.
- [Blender v4.3.2 resource directory implementation](https://github.com/blender/blender/blob/v4.3.2/source/blender/blenkernel/intern/appdir.cc), Git blob `7422110a393cccd85d7b6b5af793baf282c79803`.
- [Blender v4.3.2 OCIO configuration](https://github.com/blender/blender/blob/v4.3.2/release/datafiles/colormanagement/config.ocio), exact Git blob `1c7f806dedaf9993db44f0d7ebbfdd8f7d538abd` and SHA256 `6a072a5e34fb520a35ee858b3b46271504ddd325fc112d2a78a8be75ea333f56`, matching the existing pin.

The failed guard did not print the runner's actual file hash. The corrected native run must still pass the existing exact hash guard; the patch does not substitute a guessed hash or accept alternative files.

## Verification and preservation

`E2_FAILURE_AND_PATCH_PROOF.json` records 15 passing checks. The pure-Python API-semantics fixture reproduces the old lookup failure, accepts the proposed directory/file lookup with the pinned configuration, and rejects changed bytes, missing file/directory and wrong display/view/look/exposure/gamma. AST comparison proves that only `_view` changes. This is an API regression test, not local Blender execution or a native exporter pass.

Five downloaded artifacts contain only frames and receipts. Every ZIP matches GitHub's size and SHA256, every member passes CRC, and the present PNG/FX files match the immutable producer receipts. No saved scene artifact was downloaded. Producer reopen evidence is preserved without claiming independent local reopen.

Preserved PNG hashes:

| Frame | SHA256 |
|---|---|
| 386 | `209152654d665c7622d3ddacbc2d9d44ea0b9ef18ac35fe4c1ad7f70cd9f67b7` |
| 396 | `9eec3230670b0aec1810bcbaf8b7ab0fe3016f9099bc9ef822ebece292dbc220` |
| 401 | `b367339ddb5ee4405b50c99e5b00a166735608bcc7f85141206a5823241b3f24` |

These remain E2 historical outputs. F386 must be rendered again in the current recovery because the current two-note trajectory candidate changes its content. Old files must not be silently labeled as current or substituted into a current-source acceptance sequence.

## Eight-frame native recovery proposal

Use the current immutable source containing both the two-note candidate and the directory fix. Do not rerun failed E2 source. Proposal file: `CURRENCY_WHITE_RECOVERY_8_REQUEST.json`.

| Chunk | Frames | Purpose |
|---|---|---|
| 1 | 386, 387 | New two-note lead-in and measured phone white edit; 386 also remains useful if 387 reveals another native guard failure |
| 2 | 388, 390 | White-edit boundary and semantic currency identity/trajectory holdout |
| 3 | 393, 394 | Strong and fading display-white edits, title occlusion, SOLD/native FX preservation |
| 4 | 395, 398 | Exact measured clear frame and late semantic/trajectory holdout |

Keep 720×1280, 32 samples, Cycles CPU, four threads, saved native frame scenes and current strict producer/mask/reopen gates. Four parallel jobs with two frames each avoid a single failing white frame blocking all semantic holdouts. Each chunk has a 30-minute deadline and explicit reservations within the existing planning guard; no quality fallback is introduced.

Acceptance first requires exact pinned OCIO and the complete existing native FX proof, same-render base branch, exported FX alpha/state checks, finished PNG pixel equation and unchanged original title-mask chain. Compare the actual eight frames against source at n/24. Only after this bounded gate should the current source receive the contiguous 20-frame motion clip. Technical success alone is insufficient for visual or motion acceptance.
