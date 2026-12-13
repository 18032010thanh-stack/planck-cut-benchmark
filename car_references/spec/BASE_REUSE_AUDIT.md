# Dream House V2 reuse audit — 2026-12-13

Read-only source audit. No source edits, Blender builds or renders were performed by this audit. Reference Video 2 was not inspected.

## Verified source identities

- `dream-house-dual-20261212`: `36c87bd727e44c91f6d178616a97a6524497be0b`, tree `deaffd796d9aece98a7d56513aeab68efa74d0fb`.
- Latest checkpoint on that branch: `audit/R03_FINAL_REPAIR_F553_CHECKPOINT.md`. Native identity `f5537064fdccd890982f7cc90f0d0ee5661b68764290b3e49e98bdb58aa885dd`, 599-frame/24 FPS/1080×1920 production candidate. The checkpoint declares 129 repaired frames plus 470 explicitly preserved originals, and actual complete-film QA still required. Do not describe it as an accepted final.
- `V2/RELEASE_CHECKPOINT.json` and `V2/foundation/FOUNDATION_CHECKPOINT.json` describe older R07/foundation stages. They must not override the later R03 checkpoint.
- `astra-f553-env-verify-20261213`: `3d59c8bc656662e94616040197357e49d3446b89`. Relative to the base it adds only two workflows and `V2/foundation/astra_environment_{verify,pack}.py`; scene, character and material source is unchanged.

## Components with practical reuse value

| Capability | Source | Actual evidence and limitation |
|---|---|---|
| Version-pinned CPU renderer | `infra/setup_blender.sh`, `shared/tools/render_profile.py` | Blender 4.3.2 archive SHA256 `4da1c956673c0485e63054e563ee69198cc8f80d8157dd7592dffc8a6a5592e6`; current workflows use pinned action commits. Preserve a separate trigger for the new production branch. |
| Download, decode and hash validation | `infra/prepare_foundation_v3.py`, `infra/foundation_v3_model_locks.json`, `infra/foundation_v3_assets.json`, `shared/tools/decode_glb.cjs` | Existing 23-model closure and map/sky locks. GLB binaries are not in the Git tree and must be recovered or fetched. Narrow the new closure to assets actually used by Video 1. |
| Imported house/tree geometry | `V2/foundation/asset_import.py`, `street_v3.py:source_house`, `street_v3.py:tune_foliage` | Existing modern house, cottage, plane tree and birch with source rights/locks. Foliage repair avoids multiplying baked vertex AO by new canopy shadows and preserves source alpha. These are candidates until inspected in the new cameras. |
| Controlled architecture/roads/materials | `architecture_v3.py`, `exteriors_v3.py`, `materials/materials.py`, `scene_lighting.py` | Reusable native geometry and material routines. Existing Dream House dimensions, ground offsets, light positions and grading are scene-specific. |
| Vehicle import and authored corrections | `V2/candidatecar_v3/hero_cars.py` | Proper source metadata, front −Y, floor-normalized metre units, GTR/NSX corrections. R05 normal repair is selected for reduced triangular highlights at F489; overall car/reference match remains unapproved and must not be treated as universally ready. |
| Native 2D Bézier artwork | `V2/foundation/art_v3/drawing.py`, `character_bible.json`, `views.py`, `hands.py`, `poses.py`, `poses_ab.py` | Authored fill/ink paths, view-coherent face systems, hand silhouettes, action drawings. Reuse compatible drawings/conventions only; new views/actions need new drawing. Character creation remains deferred until both environments pass. |
| Hidden A+B support/contact | `art_v3/pose_support.py`, `pose_support.json` | Depth-bound native 2D arm groups with uniform perspective compensation and contact guides. Do not retarget the old pushing arms to a new car by arbitrary stretching. Native contact numbers do not establish visual contact. |
| Whole-shot native animation | `art_v3/film_actors.py`, `motion.py`, `highfive_final_step.py` | Shot-wide baked states persist after save/reopen. Preserve full shot state before frame chunking. Dream House frame schedule is not transferable to the new films. |
| Provenance/partial recovery | `infra/{plan,render_job,fetch_prior,reuse_policy,assemble,finish_delivery}.py` | Explicit source, quality and frame receipts enable scoped recovery. Existing contracts are tightly tied to Dream House 599 frames and should be adapted in isolated production files. |
| Portable actor-free scene packing | newer branch `astra_environment_pack.py` | Packs textures/fonts, excludes old actors and audio, verifies no linked libraries or unpacked external resources, saves/reopens native scene, then renders diagnostic proof on GitHub. Reusable packing method, not a visual pass. |

## Existing asset choices

Active locked scene candidates: plane-tree, silver-birch, modern-house, red-cottage, traffic-light, utility-pole and smartphone (CC0); Honda NSX 1990 by Lexyc16 and Nissan Skyline GTR r35 by Black Snow (CC BY 4.0 with attribution). NSX source has a NoAI tag; the preserved license record limits the project use to deterministic Blender rendering/editing and excludes generative model input/training.

The wider `V2/assets/manifest_downloaded.json` also contains village-house, electric-gt, supercar and wrecked-sedan. Their availability is not suitability. A reference with an ordinary intact sedan cannot be satisfied merely by selecting a sports car, burnt sedan or convertible from the old library.

`asset_import.import_asset` assigns generic Tevy/CC0 metadata. Callers must correct that metadata for non-Tevy assets, particularly cars. `street_v3.source_house` already corrects house provenance; the dedicated car importer uses correct author/license metadata.

The asset preservation report `audit/R03_ASSET_PRESERVATION.md` binds 71 asset files and 44 evidence files. It intentionally excludes supplied reference audio and reference pixels from a public reusable asset ZIP. Retain that separation for these films.

## Newest portable packing evidence

Run `49126809493` at `3d59c8bc…` succeeded. It covers seven recovered shots S09–S15, with S10 canary, S09/S11/S12 warehouse batch and S13–S15 renovation batch. The other 16 shot packs must be recovered from prior runs and verified separately; this run alone is not 23-shot evidence.

- Native scenes: 1080×1920, 24 FPS, 32 samples, packed and reopened.
- Proof stills: 540×960, 16 samples; no full-motion pass.
- Proof artifact `16680954224`: S10, 930861 bytes.
- Proof artifact `16681801780`: S09/S11/S12, 4079119 bytes.
- Proof artifact `16681736200`: S13/S14/S15, 3383730 bytes.
- Packed artifacts `16681219553`, `16681139749`, `16681268839` respectively.
- Earlier bridge run `49116913302` succeeded in build/reopen-only checks. Packing runs `49118123068` and `49126024086` failed overall; recover valid individual artifacts only with receipts.

The newer branch does not contain a new committed quality checkpoint or scene-quality improvements. Its source explicitly labels native results `ENVIRONMENT_ONLY_VISUAL_PROBE_NOT_FINAL_QA`.

## Known transferable failure lessons

1. Use actual mesh ground/contact surfaces; old floor-origin assumptions sank feet and rubble.
2. Inspect visible silhouettes and adjacent frames. A small wrist distance can coexist with a hidden arm, misread hoodie or incorrect action target.
3. Verify near/far parallax with real camera motion, not merely screen-space actor placement.
4. Do not multiply source baked foliage darkness by new lighting again.
5. Isolate background/actor passes without mutating saved film visibility actions.
6. Validate native save/reopen with auto-execution off; pack only used resources, purge orphans before comparing persistence.
7. Review the finished footage, not workflow status, metadata or a single attractive still. Existing report verdicts are explicitly scoped; material, crop, geometry and acting residuals remain.

## Branch protection for new work

The original `.github/workflows/dream-house-render.yml` fires only on pushes to `dream-house-dual-20261212` that touch `infra/render_request.json`. The new production needs an independent workflow path and branch trigger. Do not change the Dream House branch/request to launch these videos.
