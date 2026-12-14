# Bounded actor-render preparation after both Masters

Status: read-only feasibility decision, not implemented or visually approved. First finish and freeze the actual actor-free environment, then finish Dream House and its bounded Character/Motion Master. Neither gate is satisfied by this note.

## Candidate hybrid route

Use the saved frozen blend and paired interaction timeline. Replay `scene.frame_set(f)` and bind existing controls with `frozen_context.py`. Keep all drawing projection, contact marks and `Cel.done()` inside `calibrated_meshink()`. Poses follow evaluated vehicle/control anchors; the numeric source guides are targets, not a second independent transform driver.

For cabin and genuinely open-window views, try native actor RGBA with actual opaque environment geometry retained as holdouts. Local Blender exposes `Object.is_holdout` and `LayerCollection.holdout`. The existing Dream foreground block in `production/render.py` deletes the environment and therefore cannot be copied unchanged: the wheel, seat, dashboard, pillars and body must still occlude actors geometrically.

The actor pass can use Standard / Medium High Contrast, matching the earlier native identity sheet. Use original actor emission materials in this pass. Do not apply the AgX compensation candidate to Standard output. The existing native compositor's Standard / None setting, exposure 0 and gamma 1 can combine explicitly sRGB background and foreground PNGs with AlphaOver. Alpha interpretation must be explicit and checked on the actual result; no exact byte preservation or edge-parity claim is made.

The raw frozen background already includes its AgX appearance. It must not receive AgX a second time. This route avoids shading all environment materials again, but its actual performance and visual quality have not been measured. An initial real F246 comparison is a useful bounded check because it contains two wheel grasps, cabin occlusion and the separate girl palette.

## Integrated fallback

Use integrated native rendering initially for visible occupants behind closed reflective panes, especially U18/F336–360, and whenever a real actor reflection or cast shadow is required. The glass shader mixes tinted transmission with reflection; one ordinary RGBA layer over an RGB background that already contains that reflection is not mathematically equivalent. Do not label all glass as opaque holdout or render its reflected background twice. Other exterior views require their actual visibility decision after actor placement.

The small `actor-color/uphill_driver_agx_palette_candidate.py` is retained only as an unrendered fallback for a combined AgX pass. It numerically corrects known driver/U02 skin fills; saturated red remains approximate and near-whites are not fully corrected. The paused expanded lookup is excluded. Neither palette candidate nor this note grants shot-level approval.

## Smoke and finishing

Smoke meshes have volume materials and must not be assigned ordinary opaque holdouts. Current source arithmetic puts the reaction-shot F419–454 plume outside/behind that camera, so it should not be rendered again in the large pickup reaction foreground. F394–418 still needs a real actor/volume visibility decision if the tiny occupants overlap the visible plume. No completed actor/smoke intersection test is claimed before actors exist.

Combine raw `native_F####.png` background and actor RGBA before calling `uphill.finish.process_frame()` once. Preserve its order: vignette124–143, full-picture radial blur288–335, threshold/inversion394–397, then sharp title/subtitles. Do not merge actors over already-finished `F####.png` images.

## Exact reuse and receipts

Each full E08 receipt maps an output frame to `native_representative_frame` and `native_sha256`. Reuse only that exact raw background from its actual same-run artifact. Actor pose/exposure equivalence needs its own signature; a held environment alone does not establish a held actor.

Combined output needs explicit background, actor and compositing provenance. Existing `uphill.finish.collect_finished()` enforces `actor_free=True`; do not reuse that declaration for the character film. No new request, workflow, scene, integration or approval is created here.

Primary local implementation basis: `production/render.py` foreground block; `production/finish.py` native AlphaOver and Standard/None compositor; `stage/meshink.py`; `uphill/vehicles.py::_glass`; `uphill/scene.py`; `uphill/render.py`; `uphill/finish.py`; scoped frozen-context and projection helpers. All existing source bytes are available in this repository. The frozen environment itself remains the separate immutable handoff.
