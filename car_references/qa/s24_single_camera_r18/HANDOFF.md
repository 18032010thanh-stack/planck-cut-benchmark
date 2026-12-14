# One S24 camera and bounded fixed hardware calibration

The diagnostic uses one static R17 camera pose for every requested frame in F534–622. The existing measured focal-length track remains exact. There is no camera switch at F606. The original R17 context holdout FAIL is preserved; this new calibration has its own pending native/visual gates.

## API and call order

Declare `s24_single_camera_diagnostic_frames` as an explicit sorted unique subset of F534–622 in a saved `env_canary` request. Ordinary motion, final assembly, actor production, shot overrides and conflicting old camera/flight/shell diagnostics are rejected.

1. Build the ordinary environment, static shaders, cash and original component paths.
2. Call `video01.s24_single_camera_r18.apply_canary(scene, result, frame)`.
3. Apply separately owned atmosphere and licensed-debris bridges in the common basis. The front bridge flag is `s24_front_bridge_diagnostic_frames`; its hook is after the camera and before the actor. Root-owned atmosphere/other-debris integration has a marked insertion point in `render_native_scene` immediately after the camera helper.
4. Build the source method actor at F534/546/558/573/576/622 if requested. Method F116/309 remain separately admitted.
5. Call `verify_scene(scene, required=True)` before saving and after actual reopen. Each requested frame gets a separate snapshot key ending `__single_camera_r18__fNNNNNN`; both assemblers reject these diagnostic frames.

The pure shared API is `video01.s24_camera_basis_r18`: `rigid_point`, `rigid_vector`, `rigid_rotation_xyz`, `rigid_world_matrix`, `rigid_matrix`, and `camera_pose`. The point/matrix map is constant, metric scale is exactly one and gravity is unchanged. XYZ Euler rotation adds the constant yaw without wrapping, so existing unwrapped rates remain continuous. This preserves source projection for airborne parts but maps old ground Z0 to Z0.0763231436. It does not establish clearance or landing contact. Each debris bridge must solve and verify that separately against the unchanged actual ground.

## Three hardware families only

The existing twelve closed solids in `S24 rectangular grounded supports` are partitioned into mast, opposite signal assembly and right light. Their frozen world calibration uses grounded similarities: mast +4.8001977% and signal/right-light +5.2636651% in inferred metric dimensions. These are inferred context dimensions, never licensed vehicle/debris scales. Signal lens/hood geometry and materials stay exact; their world transforms change with the signal group. Other architecture, plants, road, curb, sidewalk, lights and debris are not moved by this helper.

The mast's projected root moves across the old curb. A blind transform would put its post at X1.292709,Z0 inside the sidewalk. The helper therefore rebuilds the bottom of its closed post at the maximum actual support height, and its closed plinth from 20mm below the lowest sampled support to one original scaled plinth thickness above the highest support. The visible upper mast/arm retain their constant calibrated projection. This is an explicit physical foundation across the curb/walk boundary; no support surface is shifted and no shadow patch conceals a gap.

The runtime rebuilds support from evaluated native road/gutter/curb/walk/cross-street/opposite-walk triangles. Eight ring probes inside each actual evaluated plinth, outside its post and bevel edge, must find their real ground interface inside the closed solid with correctly oriented exit faces. Failure aborts before beauty. The actual proof is repeated after reopen. These new native hardware checks have not run locally and remain a GitHub canary gate.

Seller guide/cash retain the previously tested grounded similarity +5.2636651%, original mesh proportions, materials and source projection. The helper records the scale explicitly and verifies all cash mesh and interaction-empty world transforms after reopen. Invisible feet, skeleton support and complete hand collision remain unvalidated.

## Prior actual evidence and limits

AN F606/614/622 was independently checked after digest/PNG/producer verification. All 12,670 foreground-wheel vertices were evaluated against real road geometry, with zero reported penetrations over2mm and roughly25 micrometres minimum support gap. F614 was an unfitted holdout. All five preserved meshes kept exact authored geometry/UV/material/parent data; observed matrix-local roundoff was at most4.76837158203125e-7, below the unchanged2e-6 bound, and independently recomputed world equations matched. Each native scene was actually saved/reopened. The source/native boards were viewed for all three; late wheel position, silhouette and apparent support improved. These facts establish a useful late basis, not a full S24 motion or actor pass.

For one fixed camera with a shared lens-only zoom track, a constant world calibration can reproduce the previous near-context projections throughout534–622. The current three landmark families are behind the S23 camera throughout500–533 in the pure camera model. That does not prove shadows/reflections unaffected. The earlier mast-cap vertical residual and far architecture differences are retained; the calibration must not be reported as zero source error.

The old constant-velocity wheel extrapolation to F590/592 still has image errors up to about20px on the1080 gate, crosses the gutter support and does not prove an airborne/bounce phase. The accepted scope of the prior wheel route remains606–622. No whole-shot wheel route is automatically installed here. Root's door/other-debris and the front-contact bridge retain separate native/contact gates.

`PURE_PREFLIGHT.json` records35 passing checks, including89-frame rigid projection invariance, fractional camera continuity, unchanged optics, actual driver order/snapshot/assembly gates, native AN receipt rechecks and retained old FAIL hash. New hardware visual pass, source motion pass and ordinary activation all remain false.
