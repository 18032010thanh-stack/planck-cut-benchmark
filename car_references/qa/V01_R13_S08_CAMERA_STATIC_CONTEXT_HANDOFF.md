# S08 shared lens and static context candidate

Status: **native canary candidate; no visual or motion pass**. Freeze this
candidate and compare actual GitHub frames156/166/181 before further fitting.
The original video is private. Its SHA256 is
`f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`.
All observations refer to exact zero-based frame n at n/24 seconds and the
original1080×1920 coordinate system.

## Evidence and method change

The inherited38mm lens is a reconstruction prior, not source metadata.
Camera-only correction with that lens improves the windshield while moving
the observed road lines by89–190px. Reconsidering only common road direction
and placement at38mm fails to remove the conflict. An integrated no-slip yaw
correction at38mm also fails the late glass/body holdouts. These rejected
solutions are not part of the native candidate.

One **21.500909575982764mm** lens for the entire shot, bounded six-degree
camera poses, a common road yaw of0.1685684316537582rad and a common lateral
road shift of−0.08402579425825721m improve the late source optics, windshield,
ground markings and independent body bounds. Relative to the old world,
the road rotation changes by approximately−0.3694degrees. No variable hit
its optimization bound. Removing the uncertain tire contacts from the fit
still produces a22.77mm common lens, so the shorter lens is not solely a
contact-landmark artifact. This sensitivity result does not establish the
source camera's true focal length.

The car's original geometry, cubic yaw, rear-axle integration, speed,
position, steering and wheel spin are preserved exactly. The module's first
four state fields equal the baseline throughout the motion-blur sample
scope143.825–185.175. Camera pose is continuously sampled from fixed keys;
there are no per-frame mesh or background transforms.

## Numerical comparison

Values are coordinate RMS in original1080×1920 pixels, **not similarity
scores**. Arrows show baseline → candidate. All body boxes are holdouts.

| Exact frame | Optics | Upper windshield | Tire contact, uncertain | Road markings | Body box, holdout |
|---|---:|---:|---:|---:|---:|
|156 /6.500000s|3.63→3.86|10.85→15.97|46.20→16.32|3.68→6.47|5.14→13.74|
|166 /6.916667s|6.19→3.28|26.70→7.75|50.78→26.00|5.06→4.64|12.16→8.38|
|181 /7.541667s|5.52→3.08|32.57→9.46|52.24→28.63|21.51→7.22|23.44→17.72|

The three candidate camera keys do not use F160/171/176 measurements.
Their road RMS is6.06/8.61/6.66px and body RMS is10.37/10.75/15.13px.
F152 is a real unresolved risk: interpolating the new path gives27.07px
road RMS versus11.40px before, and body RMS15.41px versus7.88px. A separate
F152 optics/road adjustment lowered the line residual but made the body
holdout31.13px; it was rejected and is absent from production code. Do not
accept the whole144–185 interval merely because the three canaries improve.

## Why the static context must use the same calibration

The old facade world coordinates were backprojected from F166 pixels under
the38mm camera. They are inferred geometry, not independent observations.
Keeping those coordinates under the new camera moves the left gray roof
from its measured−35..122px span to351..437px. That is a known failure,
not an acceptable background tradeoff.

Use the existing F166 roof/palm observations to backproject **once** with
the new module. Preserve facade height, base, depth, style, materials,
detail construction and licensed assets. Front width and placement must
be inferred again from the same observed roof endpoints. Examples of old
→ new inferred widths are: left gray23.09→15.98m, white core27.52→15.07m,
cream B56.56→26.45m. The old widths were not independent measured building
dimensions. Their replacement was explicitly accepted for this candidate.

All resulting buildings, palms, road, rails and ground stay in one static
world for the entire shot. Depth/height/base remain metre-scale priors;
F156/F181 roof motion, visible facade sides and pole verticals are required
holdouts. A near-zero F166 backprojection roundtrip is only a consistency
check and must not be reported as visual validation.

## Files and integration API

- `video01/sunset_camera_r13.py`: frozen camera/world calibration API.
- `qa/audit_v01_s08_r13_camera.py`: licensed-GLB and exact-source-coordinate
  audit, without Blender execution.
- `qa/V01_R13_S08_CAMERA_STATIC_CONTEXT_NUMERIC.json`: complete poses,
  residuals, source semantics, fixed world anchors and unresolved risks.

The separate reviewed integration patch is prepared in the task scratch
folder as `s08_camera_r13/CONTEXT_CALIBRATION_INTEGRATION.patch`. It does
not mutate global camera/lens/road settings. It makes context helpers
accept an optional `calibration` argument; the old path remains available
with `None`. The patch has passed `git apply --check` but was not applied
by the camera agent because shared context/environment are root-owned.

Root integration points in `environment.py`:

1. `_sunset_road_state` imports `sunset_road_state` from
   `sunset_camera_r13`, retaining its7-tuple contract. Existing native
   shutter samples then use the same camera trajectory automatically.
2. In the S08 world builder import `sunset_camera_r13 as calibration` and
   call `build_sunset_context(calibration=calibration)`.
3. In the shot8 camera branch use `sunset_camera_r13.LENS_MM`, with the
   existing36mm vertical gate. Keep that lens constant at all shutter
   samples. Preserve timing, source transitions, caption and actor stage.
4. Keep `location_sunset_context.ROAD_YAW`, its lens and original pose
   functions unchanged; the new module delegates its car pose to them.
   Only the context root takes `calibration.world_root_pose()`.

Available pure functions are `sunset_road_state(frame, camera_drift=True)`,
`camera_basis(frame)`, `road_to_world(point)`, `world_to_road(point)`,
`world_root_pose()`, `project_world(point, frame)` and
`pixel_at_height(pixel, height)`. The last function intentionally has no
frame argument: all static world authoring occurs at166.

After integration, rerun the audit with the existing licensed GLB:

```sh
python car_references/qa/audit_v01_s08_r13_camera.py \
  --asset /path/to/road-bmw-m3-e46.glb \
  --output car_references/qa/V01_R13_S08_CAMERA_STATIC_CONTEXT_NUMERIC.json
```

The pure audit currently reports exact preserved car fields, finite
camera states, orthonormal basis error6.66e−16 and fixed-authoring
roundtrip error2.27e−13px. No Blender process or render ran locally.

## Native decision required

Render156/166/181 together, preserving the baseline for exact timestamp
comparison. Inspect front lamps, roofline, lower windshield, hood
perspective, front/rear tire contacts, road direction, sky perspective,
facade widths/sides, poles and fixed-world parallax. The changed view can
legitimately alter hood reflections; do not compensate with exposure.

If the candidate is retained, review contiguous144–185 at24FPS, including
the143–152 incoming transition and181–185 exit. F152 and F156 are explicit
holdouts, not exemptions. Render success alone cannot close any visual,
world-motion or source-correspondence concern.
