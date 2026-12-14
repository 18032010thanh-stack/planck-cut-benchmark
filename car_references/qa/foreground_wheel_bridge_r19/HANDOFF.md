# Foreground wheel R19: frozen diagnostic candidate

## Scope and evidence

The candidate changes only the existing foreground wheel root and its semantic
anchor, after the static S24 camera, atmosphere/other debris and optional front
bridge, before the method actor. Ordinary, motion and final rendering reject
the diagnostic flag. The shared S23/S24 ground, camera, original licensed
tire/rim mesh, radius, UVs, authored child transforms and tread shader stay fixed.

The one bounded silhouette fit is retained in PREDECLARED_FIT/FIT_RESULT. Its
fitted velocities are rejected because they require an unexplained speed gain.
R19 retains only its F592 position. A cubic decay of that initial positional
offset into the established late line gives a C2 path and monotonically reduces
speed from 5.7147 to 4.8998 m/s, with maximum XY deceleration 2.7960 m/s².
There is no second pixel fit. Initial support at F592 remains an inference;
the hazy source does not establish a distinct airborne phase or prior landing.

The vertical replay uses gravity on an actual native profile verified against
its ground BVH. Axle angular velocity stays constant while unsupported. The
pure original-tire proxy leaves contact briefly near 598.17–598.92 with a peak
gap of 2.95 mm, then settles before F606. This is a gutter release, not an
invented 0.14 m curb drop. From F606 the XY path, rotation and angular speed are
literal values from the unchanged R17 late function, with its original
25 µm clearance and unmodified true-road contact guard.

The full native helper requires all 12,670 evaluated original tire/rim vertices.
Its local geometry comes from the authored child parent-inverse/basis matrices;
it never inverts a previously posed wheel matrix to recover source geometry.
It independently rays every resulting world vertex against the existing native
surfaces. F606 onward also calls the unchanged R17 contact guard. Every frame
must save and actually reopen its own packed scene before beauty rendering.

The original geometry/material/authored-transform guard remains exact. Only a
derived matrix_local rounding delta can vary, within the existing 2e-6 bound
and with both transform equations proved. Every delta is retained. World,
camera, physics, ground and contact witnesses remain exact across reopening.

## Remaining image uncertainty

At F598 the new pure tire silhouette is 93.46 × 197.62 px on the 1080 reference
canvas, compared with the manual source box 105 × 195 px. Its center is
(-2.89, -3.13) px from that box, and the largest edge residual is -8.66 px on
the right edge. The recorded edge uncertainty is (6, 8, 6, 8) px; this is a
1.44-sigma heldout failure. The earlier fitted trajectory's 10.84 px failure
and the old linear extrapolation's approximately20 px failure are preserved.
No silhouette, source-motion, shadow/contact-appearance or full-force pass is
claimed. The full rim, lighting and haze still require the GitHub beauty.

## Pure checks completed

- C2 XY and C1 heading at606; exact late606/614/622 XY/rotation/spin.
- Nonreversing, monotonically dissipative horizontal motion; no force impulse
  introduced to obtain a smaller pixel residual.
- Deterministic replay in different frame orders, with contact against every
  original tire point in the pure proxy.
- 64/128-substep maximum tested center-Z difference4.30 µm and spin
  difference0.000356 rad.
- 41 negative request/time/assembly cases reject; actual emitted native driver
  orders camera → other debris → front → wheel → actor and saves/reopens each.
- 14 independent witness tampering cases reject, including mesh/material,
  authored transforms, camera, ground, physics, contact and excessive rounding.

These are preflights, not native Blender or motion acceptance. No Blender has
been run locally.

## Native canary integration

Use `s24_foreground_wheel_bridge_diagnostic_frames` for the subset
592/598/599/602/606/614/622, all paired with
`s24_single_camera_diagnostic_frames`. The compatible front bridge can share
those frames; method622 is permitted after the wheel. Root owns the active AT
request/workflow and publication. Suggested budget remains two/three frames
per job with the existing conservative S24 reservations.

Entry points:

- `infra/foreground_wheel_bridge_diagnostic_r19.py`: validate_request_scope,
  apply_diagnostic, verify_scene(actual_save_reopen=...).
- `video01/foreground_wheel_bridge_r19.py`: pinned pure path/gravity replay.
- `video01/foreground_wheel_contact_r16.py`: only the existing verified
  `_surface_context` utility is reused; its old trajectory is never activated.

Read native frame records for `s24_foreground_wheel_bridge_native_diagnostic`
and `s24_foreground_wheel_bridge_native_persistence`. Keep all original
context/holdout FAIL records and `force_simulation_pass=false`.
