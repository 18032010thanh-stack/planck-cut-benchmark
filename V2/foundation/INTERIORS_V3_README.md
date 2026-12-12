# Reusable V2 furniture modules

## Stable R03, provisional quality

`interiors_v3.py` creates three groups without any camera, room, lighting or world. `build_bed()`, `build_desk()` and `build_gym()` return a dictionary with `root`, `objects`, `anchors` and `source_models`. Coordinates are metres, Z-up and front -Y. Move/rotate the root to place a group. The chair, monitor, phone, cage, bench, dumbbell rack and optional wall-mounted pull-up bracket have independent anchors. The pull-up bracket must be placed on an actual room wall by the scene builder.

Append collections `INTERIOR_V3_BED`, `INTERIOR_V3_DESK` and `INTERIOR_V3_GYM` from `INTERIORS_V3_ASSETS.blend` for offline reuse. All 47 used images are packed. `INTERIORS_V3_REUSE_RECEIPT.json` records the exact source/binary hashes, source licenses, group bounds and anchor names. The grouped diagnostic comparison is `INTERIORS_REFERENCE_COMPARE_R03.jpg`; it does not claim the film camera or environment has passed.

The eleven imported source models are CC0 assets already downloaded and verified in the project: rumpled-single-bed, office-desk, desktop-monitor, office-chair, bookshelf-speaker, smartphone, lying-book-stack, potted-houseplant, power-rack, weight-bench and dumbbell-rack. Original binary files remain unchanged. Every imported object retains source_asset, source URL, license and original binary SHA. Every new modeled correction is labelled INTERIOR_V3_CUSTOM.

Source placement, instance count and parent transforms are not counted as authored models. Actual geometry/UV/material edits are recorded separately. The derivative uses the original bed mattress; the source pointed pillows and torn-looking blanket were rejected after the R01 actual Blender probe. New padded bedding, platform, input objects, T legs, crescent monitor stand, round dumbbells, weight plates, mat tiles and bracket are authored under the user's current hybrid scope.

## V4 candidate, awaiting actual validation

The prominent remaining R03 issues are the bed cover's artificial regular drape and the thin office chair silhouette. `interiors_v4_candidate.py` keeps the same API and replaces those components with a physically simulated and baked quilt plus thick contoured upholstery on the retained source caster/base assembly. A new owned mathematical folded-surface screen replaces periodic color stripes.

`derived_assets/bed_duvet_simulation_v4.npz` is required by V4. This 67 KB file stores only authored vertices/faces, never video pixels. `bake_bed_cloth_v4.py` reproducibly sets up a rounded mattress/platform, cloth mass/stiffness/collisions and 52 simulated frames. The original simulation cache, editable Blender mesh, script hash and elapsed time are preserved beside it. The V4 loader fits that baked quilt to the source mattress/pillows and projects its low edge onto the platform. Do not run the simulation again per frame or per render chunk. Include the verified cache in the source inventory if V4 is selected.

No R03 or V4 object-only diagnostic is a final video, full-video preview, or overall quality pass. Root's measured warehouse, shot cameras, lighting and actor blocking still govern final scene validation.
