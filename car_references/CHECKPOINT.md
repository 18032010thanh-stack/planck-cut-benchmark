# CAR REFERENCES — active R12T checkpoint

Updated 14 December 2026, 08:10 Asia/Bangkok. **Source and construction audit only; no visual pass or final.** Previous checkpoint/history remains in Git commit `3b80dc760484dd9f44ae23bbf8b2c34fb05eabcf`.

## Binding stage

V01 environment remains OPEN; completed whole-video QA rounds on current source: **0**. V02 environment production, environment lock and final actor integration have not started. Partial scene reviews, numeric fits, construction and render success do not count as whole-video rounds. Final targets remain V01 **623 frames**, V02 **1086 frames**, both **1080 × 1920 / 24 FPS**, complete A/A+B drawn 2D actors, motion, effects and audio, comparisons and Production Master. All Blender execution stays on GitHub Actions. No AI images or reference-video pixels enter rendering. Originals, reference crops, audio and raster comparisons stay private.

## R12T scope and dispatch

Only three additions enter `video01/environment.py`: sky frame-state reset, dirty material then coherent winding refinements, and camera-ray lookout sky after camera overrides. Removing those additions reproduces the parent AST exactly. Existing cameras/rigs/vehicle geometry/launch motion/world illumination are protected except the explicitly reviewed dirty shell winding.

- **Dirty material R02:** copied paint and eight optic meshes' selected materials. Pale abrasion follows grime; metric wear coverage has no view-angle multiplier. Unlit gray main lamps, silver kidney bars and an empty fog recess require actual native comparison. Raw GLB has 16,128 merged-grille triangles; Blender validates 16,124. Complete unique triangle identity/orientation mapping replaces raw indices. Four duplicate pairs lie outside selected roles. Shader parameters and scalar fields are unchanged from the reviewed candidate.
- **Dirty winding R01:** reverse the complete 2,418 triangles of ten closed negative-X slat shells, preserving 13,706 other triangles, positions, UV/corner-normal correspondence, material assignment and transforms. Remaining native normal anomalies must be reported; do not flip isolated faces merely to force zero. Canaries 195/210/226.
- **Lookout sky:** licensed CC0 cloud components, world-fixed and camera-ray-only. Physical world, SUN, non-camera rays, camera and exposure are fingerprinted unchanged. S04/S06 exact no-op; no wrapper on garage/unrelated shots. Generated maps join existing decoded float32 packed-image/save-reopen verification. Numerical fit is not native visual acceptance.

Only the native request is changed. Build-only frames: **0,32,52,82,114,137,147,195,210,226,233,343,387,392**. F147 explicitly builds outgoing S07. One sequential GitHub native audit has a bounded 30-minute workflow; planner partitions are 2 × 7. No beauty or auxiliary render. **T beauty waits for actual construction success.** S beauty request remains unchanged.

Planned T beauty after native success: **0,14,32,52,101,137,195,210,226,343**. Protected 82/114 need structural regression checks, not duplicate beauty. U return zoom/phone/FX and cabin work are excluded from T.

## Actual retained evidence

| Scope | Provenance and evidence | Interpretation |
|---|---|---|
| H main | Run 49174104829; source 32db8c57e7504fdb5ba210d3fb77ad794262f3d9 ; 528 unique decoded PNGs tied to one plan | Partial technical evidence. Main missing 64–79,528–559,576–622. |
| H64–79 recovery | Run 49182728123; source 119f2ab7067bbd1b232f15dc3ce7e9b6e4f92082; 16/16 verified | Separate source/plan, required unit-quaternion correction. Combined available 544/623 must not be relabeled one-source evidence. |
| H motion | Root reviewed 0–63,80–403; agent 404–463; new 64–79 and464–511 reviews in progress | Partial QA only; no complete current-video round. |
| S07 native | Run 49186659065; source S; 125/129/135/141/147 all native construction guards passed | Rigid case/UI, actual native contact surfaces, independent same-frame capture registration. No beauty or actor anatomy pass. Raw gzip receipts under qa/native_r12s. |
| R smoke depth | Run 49184658624; source c9ec556bcdb9094cf91738dd6452dce680336788; 534/546/558, 12 linear EXRs + 12 PNGs | Strict off-chart isolation fails at 7 sparse pixels. Default analyzer still fails. Explicit exploratory mode alone reports transmission; no full-actor alpha pass. Raw identities/own-render board under qa/native_r12r. |
| Q | Source 6682b411b5e07eb15c18cf05691506623e4081b4; beauty 49183610489 queued at last check | Actual native construction passed previously. Await real 181/290 component EXRs before changing clean paint/light. |
| S beauty | Run 49186658948 queued at last check | 15 canaries; 500/508/515/522/530 are static optics diagnostics, blocked from motion/final assembly. |

## Open defects and independent candidates

Dirty hood/bumper damage seams and missing lower-corner trim remain open. Clean-paint highlights, sunset display and front details await Q actual pixels. Preserve already native-verified clean-front/caliper/garage/S07 fixes; do not repeatedly patch H's superseded appearance.

U return camera and rigid phone have separate frozen files. Source evidence supports fixed-principal zoom 41 mm at F343 to 27.880757 mm at F384 then hold. Native 20 cm phone and independent 61.5 mm listing capture remain rigid. Entry contour has residual error. Currency needs the previous optics by shot and a scene-linear native FX pass before changing this camera; keep Cryptomatte 16 note-only fractional coverage rather than ObjectIndex or the combined SOLD alpha. These U helpers are unintegrated in T.

Cabin housing has native recess self-occlusion at S21. One fixed physical assembly is being investigated. Camera/recess position remains open because two source dark spots may not be the same feature. Small source camera motion is also open; no duplicate holes or roof distortion to conceal exterior-wall differences.

S23 metric optics remain diagnostic. The reviewed fixed 42 mm family cannot fit all source uncertainty boxes within the tested acceleration budgets; the conclusion is conditional on that model. Await native 500/508/515/522/530 before more optimizer runs. S24 depth results stay exploratory owing to the isolation anomaly.

Character support surfaces must later be checked against drawn pelvis/thigh/sole/grip poses and native occlusion. Complete locator IDs are not physical contact acceptance. Both environment platforms must pass before final actor integration in V01 then V02.

## Next gates

1. Fetch T native artifact; verify source/plan, 14 scene outcomes, exact no-op scopes and generated-image identities. Recover only failed independent scopes.
2. On native success, dispatch scoped T beauty in parallel while finishing H motion/late-frame review and independent U/cabin work.
3. Compare actual same-frame and affected 24 FPS motion: geometry, materials, contact, occlusion, camera and timing. After two unproductive fixes, change the underlying hypothesis.
4. Complete V01 environment and at least three comprehensive QA rounds, then V02 environment with the same gates; lock both foundations, integrate drawn actors in order, finish audio/post, and deliver both finals and Production Master.

No similarity percentage is certified. No final has been declared.
