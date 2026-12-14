# R13Q: rear lamp surfaces and four joint static canaries

This request creates six independent GitHub native jobs directly from the reviewed matrix:32,329,500,512,515,525 at720×1280/32samples/4threads. It reuses the normal production planner, asset preparation/cache, pinned Noble/Blender runtime, renderer, saved-scene reopening and artifact binding. No separate planning runner is queued. No local Blender execution occurs.

## Rear optical material hypothesis

The clean E46 now invokes the previously frozen `rear_lamp_surface_r13.py` after the existing optical/cabin helpers. It changes only the already separated rear clear/red cover materials. The lower cover uses neutral0.45 transmission to subdue the original red internal reflectors; the upper cover mixes0.65 diffuse transmission with the original clear transmission and increases reflection roughness to0.16. These coefficients are inferred from source32/329/500 appearance, not recovered author values. Original geometry, UVs, face ownership, internal reflector materials, front lamps and emission remain unchanged. Actual32/329 views isolate this optical change from the new departure pose/track experiment. All clean appearances still require native review before acceptance.

## Four static joint views

`car_references/direct_render_request.json` explicitly declares `s23_joint_diagnostic_frames=[500,512,515,525]`. It is accepted only for `env_canary`. Combining it with old independent-pose diagnostics, component probes, a construction audit or a shot override is rejected before creating the matrix. The native driver independently checks its scope. The builder excludes old moving smoke and tire-deposit histories **before construction**. The ordinary production history/contact guards and callbacks are not replaced or relaxed.

The native adapter applies the frozen R15 camera/ego/traffic candidate and the source-mounted fixed rear-track derivative only to these four snapshots. It keeps original metric source assets/scales. The retained city/road world is explicitly **unregistered** to this joint calibration; native support misses are reported, not disguised as a production support pass. No source pixels, source crops, learned model or camera-specific vehicle deformation are part of the render.

R15 uses a visible curved-window contour and contact-region method. It improved whole-car static evidence relative to two rejected fits, but remains unaccepted: front painted holdout offsets reach25–30px and native body/lamp appearance is not yet seen. Its current screen-time curve reaches62.2m/s² acceleration, so it does **not** establish plausible production motion. Pre500/S22 continuity is not implemented. Old world/traffic/body hypotheses are not silently called achieved.

Every joint output is marked `pose_diagnostic_only`; the motion and whole-video assemblers reject these snapshots. They cannot be used as final frames or presented as a smoke/motion/whole-environment pass. Render success proves only that the explicitly scoped native construction and persistence checks executed.

## Verification before submission

The existing N request validates unchanged. Four negative scope cases reject motion-stage substitution, an unsupported501 snapshot, an overlapping component probe and simultaneous legacy-pose substitution. Python source and the embedded Blender driver parse successfully without running Blender. The generated YAML has exactly one matrix job family, six reviewed job IDs, maxparallel6 and the dedicated direct-request push trigger. Its normal native rendering and dependency steps are reused, not replaced by a probe job. Saved-scene/native/API checks and actual same-frame review remain GitHub-pending.

The original full S23 diagnostic492–536 remains preserved in `qa/departure_r13/ACTUAL_F492_F536_COMPLETE_S23_MOTION_REVIEW.json`; it is rejected as a motion/appearance baseline. This Q test is not a whole-video QA round. V01environment remains OPEN, V02/actors have not started production, and no90% similarity claim is made.

## Separate N515 driver correction

Review found that the immutable N producer and planner allowed515 while the native driver still rejected frames outside181/290. The Q driver now agrees with the producer at181/290/515. This does not modify any shader or component-probe math. N401/410/422 are unaffected; the queued N515 source remains incorrectly gated and is not relabelled. Q515 is an explicitly static diagnostic with no component probe and cannot replace the still-needed full-production smoke/component515 result. No extra duplicate rendering or cancellation is claimed here.

The Q driver also invokes the adapter's read-only native object/parent/mesh/UV/material-slot witness check after actual packed save/reopen. Both new frame-owned diagnostic Scene properties are cleared by the existing frame-reset mechanism.
