# Bounded Dream native-library readiness

This folder binds the three existing S01/S14/S23 actor-only libraries and the planned F303 export. It is not a Master selection, visual review, resource approval or release record.

## Recovered exact members

| Context | Run / attempt | Artifact | Blend bytes | Blend SHA-256 |
|---|---:|---:|---:|---|
| S01 | 49191761461 / 1 | 16710020462 | 570,977 | `2cf06b2a117f2e1b23f533d4c3679d44975be1b06fe2bacc64758d79cec75629` |
| S14 | 49193473055 / 1 | 16709593062 | 4,304,847 | `b1d517069fa8f58559b5475704c628f5e690a2151ec77580e65641825ce12d8b` |
| S23 | 49186620729 / 1 | 16708791806 | 1,142,842 | `0ee9aeca234790f4805f2e06d6ffda86a3d22b840b26489cf258e80c4628f9d3` |

Each file is at `<artifact_id>/<scene>_EDITABLE_CHARACTER_CANDIDATE.blend`. `library_bindings.json` contains the complete artifact source/run/job identity, archive digest/size, request SHA/bytes, MANIFEST hash, cached metadata SHA/bytes, complete required runtime hash map, and every producer-request frame pin. The immutable request bytes match the previously recorded request hashes. All three exact producer attempts are successful `.github/workflows/pip-master.yml` runs on `pip-dream-house-master-20261214`.

Only 6,023,643 bytes were read from the three archives, recovering 6,018,666 bytes of blends. Each member was completely decompressed/read, ZIP CRC checked, SHA-256 computed, and its Blender-container signature checked. **The full ZIP digests were not verified locally**; the recorded archive digests are the cached GitHub artifact values. Existing bundle construction must still do its normal full-ZIP/digest and PNG checks. No PNG sets or source media were downloaded.

## Observed resource facts from the actual files

The three files loaded successfully in `/usr/bin/blender` 4.3.2 with factory startup and automatic script execution disabled. The installed build reports its build hash as `Unknown`; the loaded file-format tuple is `[4, 3, 32]`. Nothing was rendered or saved. SHA-256 before and after inspection is identical for every original blend.

| Context | Scene range | Native drawing meshes | Other objects | Drawing polygons | Visible renderable objects at stored frame |
|---|---|---:|---|---:|---:|
| S01 | F1–11 | 11 Hero | 1 camera | 25,048 | 1 at F1 |
| S14 | F367–413 | 47 Host + 47 Guest | 94 hidden anchor empties + 1 camera | 211,334 | 2 at F367 |
| S23 | F582–599 | 18 Host slap + 18 Guest slap + 11 Handshake | 36 hidden anchor empties + 1 camera | 67,717 | 2 at F582 |

Every mesh in these recovered files has the native `drawing` property. There are no other renderable object types or non-drawing mesh objects in the inventory. All anchor empties have `hide_render=true`. Each file has one scene; its inherited `ASTRA_ENVIRONMENT_ONLY_Sxx` name remains, although the observed object contents above contain no environment geometry.

The only image datablock in each loaded file is empty `Render Result` (`VIEWER`, size 0×0, empty filepath). There are no packed images and no image references in material, world, compositor or node-group nodes. The inspected linked-library, external-font, movieclip, sound and cache-file lists are empty. There are 13 / 25 / 14 materials respectively. Each file contains `Astra.Supports.json` and `Master.LibraryManifest.json` text datablocks.

`resource_facts.json` and each artifact folder's `object_inventory.json` record the actual observations. The embedded manifests separately declare candidate status and native 2D drawing method; those producer declarations are not substituted for inspection or approval. These facts do not certify anatomy, contacts, animation, identity, arbitrary retargeting, actual visual equivalence, or rights. No PASS record was created.

## Exact evidence-frame sets

The bundler requires the entire original producer-request set, not one representative PNG:

- S01: 1, 2, 3, 4, 5, 7, 8, 9, 10, 11 (10 cached receipt rows; the blend also authors F6).
- S14: 367, 395, 413 (3 rows; full 47-frame authored interval).
- S23: 582, 588, 589, 596, 599 (5 rows; full 18-frame authored interval).

All 18 expected PNG/dependency/byte pins are included in `library_bindings.json`; no visual conclusions were inferred from those receipts.

## Planned F303 and remaining fields

Current `production/pending_s12/s12_four_canary_request.json` has job `s12-final29-canary-303`, frame 303, integrated mode, `save_scene=true`, `export_actor_library=true`. Its exact SHA-256 is `9f7c3464a0e0c7bd323e1db20dd981b0b2077ef165d216151008ad8c18d2a673` (783 bytes). Preserve it when copying to the real `production/request.json`.

The expected library member is `S12_EDITABLE_CHARACTER_CANDIDATE.blend`, with full-shot actor cels F263–335. The separately saved `S12_CHARACTER_MASTER_CANDIDATE.blend` is the integrated scene and is not the actor-only package member. Future run/attempt/head/job/artifact IDs, ZIP/member hashes/sizes, actual receipts and F303 frame/dependency/camera/pose pins remain pending the authorized run. Exporting the full shot while rendering only F303 does not supply matching F300/F308 rendered receipts or approve `standing.handwork.v02`.

Historical `dream-audit/finish-draft/s12_execution_contract.json` still has both export options false. It was left unchanged; the current production canary request supersedes those two scratch options.

No existing Character Master selection/request was located. The remaining actual decisions are the final bundled source/files and license/support bindings, measured archived-to-final source relationship, and genuine resource/entry/native-sequence and final result reviews. The recovered historical examples should use `ARCHIVED_SAMPLE` only when the bundler measures real differences from the chosen final source.

Apply the prepared `production/pending_policy/single-review-release/single_review.patch` later at the authorized phase. It retains one genuine whole-result review (`rounds.A1`) and exact evidence subjects. Do not duplicate one report into A1/A2/A3 or approve the entire catalog because the 599-frame film assembles.
