# R17 currency: three bounded foreground roles, ready for native comparison

## Decision and scope

This candidate replaces the unsupported wing-like slots17,31,37 only at absolute393–400, after the accepted R16 stage. Slot17 represents the curved lower ONE sheet (A);31 the dark transverse ONE sheet (B);37 the pale oblique sheet behind B (C). These are assignments to existing slots, not recovery of source particle IDs or the true note count. No paper is added, and no overlapping papers are merged into one giant fold.

All35 other evaluated poses and their complete projected geometry/UV remain exact, including accepted3/4/11 and actual-reviewed13/32. All38 poses before393, including392, remain exact. The existing393 optical-camera cut, all held poses, the400 opacity float, SOLD, title, currency studio, scans and401 clear state remain unchanged. No shared environment, request, driver or workflow was edited.

## Geometry and source evidence

All three new papers retain the physical rectangular domain155.956×66.294mm and the complete original UV. B/C use the existing75-vertex flat sheet. A uses one fixed225-vertex/192-quad cylindrical isometry of the same domain. Its bend axis and curvature are constant across the entire interval; only rigid poses/translation change. The analytic surface metric is rectangular to4.45e-16. The chord mesh is a fixed approximation to this analytic surface, not a per-frame vertex or texture fit.

The clear393/396 B corners have two finite metric branches. The selected branch agrees with the exposed right edge at396 and the dark ONE face under the unchanged studio. C396 uses three exposed corners; the pale visible side distinguishes it from the dark branch under that same studio. No light, per-note color, opacity or world adjustment is used to choose a face.

A is less certain. Its broad lower body is represented by a constant curved sheet, with maximum396 corner/body residual9.73px on the540×960 research canvas. The small pale tip may overlap another paper; this model does not establish a unique cap/fold identity. Its395 far end is partly occluded and has not independently passed an outline test. Flat and original end-fold alternatives produced unsupported additional wings, so they were rejected before native rendering. A398 is partly clipped;399 continues its final rigid orientation and last displacement below the image. The broad Washington face at the source bottom399 is a different unresolved paper and is not used to teleport or flip A.

B/C395 are rigid interpolations through source occlusion. B398/399 expose only a short end and portions of long edges, so the depth increment from the earlier metric observations fixes the otherwise unobservable cropped-end scale. Partial-feature residual reaches5.68px. C399 uses exposed long-edge lines with an inferred left endpoint; its clipped right endpoint and coverage remain ambiguous. The next native comparison must judge this limitation; numerical residuals do not establish visual acceptance.

## Depth and collision scope

The first C393 inference intersected B. One constrained rigid solve retained the two measured C end corners exactly and placed the whole C plane5mm behind B. Only C's unobserved end moved, from roughly(322,446) to(340.4,430.5). C395 then interpolates from this constrained393 pose to396. The rejected and accepted numeric records are preserved in SOURCE_GEOMETRY_DECISION.json and the payload.

The final pure audit finds no A/B/C pair intersections and no new selected-paper intersection within the540×960 image at any of393–400. A separate known B31/legacy30 intersection remains at396/397, entirely outside the current view: x543.845–545.692,y620.04–620.10. This is a real geometric intersection, not numerical noise, and is recorded explicitly. The whole-mesh collision gate remains false. Legacy30 was not moved to conceal it. Current rendered-view clearance is narrower than a world-geometry acceptance.

## Integration contract

Root applies INTEGRATION.patch to `car_references/video01/currency_motion.py` with the two frozen runtime files present:

- `video01/currency_foreground_roles_r17.py`
- `video01/data/currency_foreground_roles_r17.json`

The patch has five local hooks: evaluate the new stage after R16; dispatch the single new intrinsic paper profile; select its metric placement; smooth that fixed curved profile; and record the scoped producer receipts. It changes no other file. Runtime code uses only the standard library; no research image, private fit script, NumPy or SciPy is needed on GitHub.

The evaluator pins the entire incoming38-note R16 record at each active frame, protects the other35 byte for byte and rejects double application. The placement guard checks the declared rigid pose, intrinsic profile, actual native24mm gate, complete metric size, held exposure and original opacity. The accepted native gate and analytic QA gate are explicit; existing native tolerances are not widened. The existing optical-layer source-mesh and save/reopen checks consume the shared new geometry normally; no fixed75-vertex assumption was found there.

Run `python -m car_references.qa.currency_foreground_roles_r17.audit_candidate` before or after integration. The audit constructs an isolated patched module and never launches Blender. It checks all18 active-effect frames,10 unchanged pre393 frames, all35 protected poses and meshes at all8 late frames, fixed geometry/UV, analytic metric, held geometry, all selected-vs-other triangle intersections, native gate rounding, A's exit,400 fade,401 clear and31 counterfactual rejections. It preserves rather than relabels the two known offscreen intersections.

## Native request and acceptance limits

INACTIVE_REQUEST.json supplies393,397,399,400 as two two-frame chunks.393 and399 therefore receive actual saved/reopened scene snapshots. The inherited392/393 cut and400/401 clear boundaries were already sampled in AP; pure checks show the earlier/boundary code remains exact. Reserve240s/frame based on the prior native currency workload; root may merge these frames into AT.

Review source/native shape, face visibility, shared-light response, B-before-C occlusion and late coverage on actual images. A's pale-tip/395 overlap and C399 right-end ambiguity remain explicit risks. No further pixel-fit loop is required before this native experiment. The payload/helper expose `native_visual_pass=False`, `native_motion_pass=False`, `whole_layout_pass=False`, `whole_mesh_collision_pass=False`. Full-video QA rounds remain0. Continuous currency motion and final-video acceptance remain closed.
