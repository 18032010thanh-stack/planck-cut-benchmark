# Companion and buyer source library R03 — inactive handoff

The library covers **154 source frames**: 13 companion frames and 141 buyer frames. It contains **39 distinct drawing states**, reused through explicit body, hand and face exposure. These counts followed the source; they were not a drawing budget. No native actor render or quality pass is claimed.

## Owned files to publish together

- `characters/companion_pose_library_r03.py`: passenger head/hair/face in S14.
- `characters/buyer_pose_library_r03.py`: semantic palette, canonical components, source-state routing and pose specs.
- `characters/buyer_pose_variants_r03.py`: fresh source head/arm views and expression components; pure uniform-transform helpers.
- `characters/buyer_source_placement_r03.py`: numeric source tracks and evidence references.
- `characters/buyer_rear_departure_r03.py`: rear cap/head/neck/shirt/arm fragments for S23.
- `qa/companion_buyer_r03/`: numeric source evidence, exposure report, pure audit and production preflight. No source image or rendered artwork is stored here.

`FROZEN_FILES.json` identifies the code and principal reports. Root owns commit/push. These files do not edit or activate the environment, production request, renderer or workflow. The generic builder, production bridge and timeline belong to `character_method` and must be published in the same coordinated candidate when used.

## Source coverage and reuse

| Shot | Frames | Source-driven behavior |
|---|---:|---|
| S14 companion | 264–276 | Head, hair, lids and lips hold. Crown/hair registration supplies tiny translations. Only the visible head and short neck continuation are authored. |
| S19 buyer | 393–422 | Upright view 393–404; arm re-pose 405–409; new right three-quarter head 410–420; stronger profile and wheel-hand re-pose 421–422. Mouth states remain separate. |
| S20 buyer | 423–455 | Separate resting views 423/425, initial point 435, held point 437–451, diagonal point 452–453, final sideways point 454–455. Speech states change within those body holds. |
| S21 buyer | 456–474 | Body/head/gesture hold with uniform camera registration. Small open mouth 456–459, broad teeth 460–464, closed smile 465–474. Mouths from 456/460 are normalized into the F466 body canvas before frame placement. |
| S22 buyer | 475–499 | Low index 475–476; raised index and closed-lid blink 477–478; peace 479–489; profile turn/lowering 490–495; new driving projections 496–499. No eye, hand or grip is invented beyond the crop. |
| S23 buyer | 500–533 | Fresh rear views 500/503/506, smaller roof-occluded fragments 513/520, rear-side fragment 526. Every-frame crown/width registration follows the source car. Real native roof/window/traffic occlusion remains mandatory. |

Exact exposure intervals and component states are in `SOURCE_EXPOSURE_REVIEW.json`. Source SHA256: `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`, 24fps, 1080×1920; artwork canvas 540×960. Source footage and private inspection boards remain outside the repository.

## Routing and native contract

Both public modules export `get_pose_spec(shot_id, frame)` and `AVAILABLE_CANONICAL_FRAMES`. The spec accepts `Sxx` or `V01_Sxx`; production planning calls `inspect_frame_coverage(frame, 'V01_Sxx')`. Unsupported, nonintegral and outside-scope frames return `None`.

Every spec provides factory, drawing identity, source/reference interval, semantic palette, uniform measured placement, placement evidence, head/body/eye/anatomy landmarks and explicit native dependencies. Paths are native M/L/C/Z contours. Fills have one closed contour; separate M stroke subpaths require the generic builder's pen-lift handling. Source line widths vary by feature.

Every cabin actor has `native_parent_anchor='V01_E46_ROOT'`. The generic builder preserves the frame-center world pose while parenting to the native car so shutter samples inherit car motion. Source placement remains independent and explicit. Depth aliases are driver_seat and passenger_seat as supported by the production bridge.

Visible wheel contacts use `EXPLICIT_NATIVE_PLANE_CONTACTS` with `surface={owner_root:'V01_E46_ROOT', source_part_contains:'/steering-wheel-rim_'}` and 0.002 m clearance. Early S23 visible forearm support instead selects the original door body with `source_part_contains:'/door_4/'`, `topology_counts:[5889,8117,24351]`, and `triangles_only:true`. The topology selector prevents selecting copied roof geometry that retains the sourcePart tag.

Descriptors mean **ready to attempt native binding**, not contact passed. The production bridge must raycast the evaluated mesh and fail on misses or ambiguous owners. All native contact, visual and motion pass fields remain false. Source-hidden hands are not constrained to a fabricated rim point. S20 elbow crossing is not declared a resting contact. S23 rear views do not invent visible eyes.

## Verification and limits

The pure audit checks all 154 frame specs and 39 drawing states, with 463 unique filled paths. It reports 0 strict sampled self-crossings, finite uniform placements, canonical identity placements, correct semantic roles, valid contact descriptors, unsupported-frame rejection and unchanged native quality flags. Cubics use 24 subdivisions for the crossing check; this is not a proof of exact curve nonintersection or an anatomy judgment.

`PRODUCTION_PREFLIGHT.json` reports no missing buyer/companion role in these 154 frames. Full-frame preflight still reports owner gaps in S19/S20/S21 at handoff; those belong to the parallel owner library. No local Blender, AI image or source texture was used.

S19 F393/394 overlays invalidate direct gradient fitting. Only those two placements extrapolate the clean F396–401 camera trend, with 3 canvas px uncertainty. S23 has a manual every-frame crown/width track with 2–3 canvas px uncertainty. Native registration, roof/window occlusion, forearm support and rear-view family transitions require actual motion review. The rejected S20 cross-view head fit and S22 early-head hold remain diagnostic evidence and are not admitted tracks. The older translation-only S21 report is diagnostic; the accepted track uses uniform similarity.

## Next actual gates

Inspect anatomy, gaze, fingers and interactions before cap-fabric or further line-weight polish. Useful representative states include 273, 418, 439, 466, 483, 496, 498, 500, 513 and 526; select additional canaries only for a concrete unresolved risk. Check S19 early currency occlusion when the parent currency gate permits it. A successful descriptor build is not visual acceptance.

After the environment gate, native canaries must establish cabin depth, real roof/window occlusion, evaluated wheel/sill contact and face readability. Then inspect continuous expression/gesture boundaries and moving-car shutter samples. Full-video QA rounds remain **0**.
