# Front R19: constrained contact after the accepted flight review

Status: **frozen inactive candidate, GitHub native canary required**. The full AN587–598 front diagnostic has a scoped visual phase/continuity pass. That review does not approve a force simulation or any599+ footage. Full-film QA remains0.

## Bounded change

The exact R04 source-keyed XY and rotation curves are retained through their stable606 end, then held to622. The original3331 vertices/6105 triangles, pivot, UVs, normals, shaders and metric scale remain unchanged. The whole587–598 pose uses the shared constant rigid camera map with scale1.

Only COM Z after598 changes. It starts with the inherited598 position and velocity, follows gravity until the actual lowest original vertex reaches the unchanged sidewalk, and thereafter places that actual lowest vertex/facet on the existing `.14m` support. The first geometric contact is **F598.9088352321254**. The rejected R04 quintic pull before contact is never evaluated. The old ground plane is never translated to follow the new camera.

This is **source-keyed constrained animation**. The finite4.230748m/s vertical velocity change occurs at the true geometric contact. It is not a solved force/friction impulse. Inherited authored angular/XY acceleration is not reopened, and `force_simulation_pass=False` remains explicit. No pose optimizer was run.

## Pure evidence

`PURE_AUDIT.json` checks2804 time samples against all3331 actual licensed vertices. Mapped flight COM, all retained XY/rotation and convex-hull/full-mesh minima agree within1e-12. It checks C1 continuity at598, C0 position and continuous XY/rotation derivatives at impact, and a static continuous end from606 through622. The stable support uses original combined-geometry vertices408/354/396, with positive barycentric support weights. All measured contacts lie within the original slab footprint.32 negative cases reject stage escape, missing camera composition, old diagnostic collision, changed payload bytes and invalid frame input.

These are mathematical checks, not native images or force acceptance. The next gate is actual GitHub Blender geometry/camera/surface persistence and visual review.

## Runtime contract and order

1. Build the ordinary S24 environment.
2. Apply `video01.s24_single_camera_r18.apply_canary(scene,result,frame)` and any root-owned atmosphere/other-debris bridge. Those other bridges must exclude the front assembly and its semantic anchor when this front flag is selected.
3. Call `infra.front_bridge_diagnostic_r19.apply_diagnostic(scene,result,frame)`.
4. Build the explicitly requested research actor, if any.
5. Save/reopen and call `verify_scene(scene,frame,actual_save_reopen=True)`; all selected single-camera frames currently require their own saved/reopened scene in the shared driver.

The shared driver/plan/assemblers already contain the hook. This handoff edits none of those shared files.

Request key: `s24_front_bridge_diagnostic_frames`, a sorted unique integer subset of587–622. Every selected frame must also be in `frames` and `s24_single_camera_diagnostic_frames`. Stage is exactly `env_canary`, `save_blend=True`, no audit/shot override/component substitution. Same-frame `character_method_diagnostic_frames` is intentionally allowed because the front runs before the actor. All other same-frame `_diagnostic_frames` are rejected, including old R17, old front-shell and R18 flight flags. Ordinary/motion/final assemblers must retain their existing diagnostic exclusions.

The native wrapper validates the single-camera declaration and fixed source pins, then changes only `V01_CRASH_front_assembly` and `V01_CRASH_ANCHOR_front_assembly`. It applies the world pose through the actual unchanged parent/inverse, explicitly retains unit scale, and preserves exact authored child transforms, geometry, materials, unowned world matrices and roster. It locates the actual native source vertices and raycasts the evaluated existing `Sale sidewalk slab`. Existing strict2e-6 vertex/matrix agreement and2e-5 surface-gap tolerances are retained. Reopen repeats the complete pose/mesh/material/camera/surface witness. Plate occlusion is remeasured only after all bridges, not copied from stale ordinary metadata.

## Canary frames

`INACTIVE_REQUEST.json` proposes598,599,601,606,622 at720×1280/32samples.598 is the changed-basis holdout of already reviewed flight;599 is the first integer true contact;601 checks the visible settling phase;606 checks the three-vertex stable support;622 can share the separately authorized actor/camera final holdout. These are diagnostic stills, not an accepted continuous sequence. After their images pass, inspect the contiguous598–606 bridge once. No repetition of587–598 flight is required.

## Remaining risks to judge natively

- Real original vertices must hit the unchanged actual slab under the new camera. Pure plane contact is insufficient by itself.
- Source601+ settles quickly; the retained606 stable end may show a modest extra drift. Judge visible motion before any timing change.
- The new true-ground rest lies0.076323m below the rigidly mapped old support. Its small projected displacement is required by the unchanged ground and is not hidden by a shifted collider.
- Moderate hood/vent/nose contour differences remain P2 from the accepted flight review. No evidence justifies stretching or rebuilding licensed geometry.
- Camera/context, other debris, haze, actor/cash contact and final composition are separate open gates. This helper cannot approve them.

## Ownership / files

The three runtime files are `video01/front_contact_bridge_r19.py`, `video01/data/front_bridge_r19.json`, and `infra/front_bridge_diagnostic_r19.py`. Numerical QA/build files live only in `qa/debris_front_bridge_r19/`. `FROZEN_FILES.json` contains exact SHA256/bytes for the release plus the two AN scoped review reports. No original source pixels or local rendered images are included. Root owns stage/commit/push/dispatch.
