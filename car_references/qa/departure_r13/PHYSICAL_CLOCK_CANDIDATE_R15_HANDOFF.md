# R15 shared physical clock — inactive computed candidate

## Decision

This candidate implements one inferred physical clock across the **unchanged R15 spatial paths**, camera, van, Yaris, individual wheels, tire-contact history and a real numeric smoke-density field:

\[
\tau = 2.5\,(f-500)/24.
\]

The 1.375 seconds of output between F500 and F533 depict 3.4375 physical seconds. This is an explicit 20% physical inference, **not recovered source-editor timing**. Output remains 24 fps with the original frame/audio timing. The candidate has no ordinary environment caller, no native VDB attachment and no motion-render hook. All 18 frozen R15 files remain unchanged.

The original R15 shape residuals, unregistered city world and motion/visual rejection remain open. The factor reduces the fitted peak acceleration from 62.2253 to **9.95605 m/s²**, which is still aggressive drift. It does not by itself establish ordinary-road physics, tire no-slip or source similarity.

## What is implemented

`video01/departure_physical_clock_r15.py` provides:

```python
physical_time(output_frame)           # actual output scope500..533 only
vehicle_state(output_frame)           # physical v/a/yaw derivatives
camera_state(output_frame)            # physical translation/rotation/target derivatives
traffic_state('van'|'yaris', frame)    # same clock, fixed metric scales
wheel_motion_state(frame)             # individual widened hub tangent integrals
deposit_history(frame)                # actual physical births/ages/contact velocities

vehicle_at_time(tau)                  # includes declared latent S23 history
camera_at_time(tau)
traffic_at_time(kind, tau)
wheel_at_time(tau, wheel)
wheel_distance(tau, wheel, origin_time=0.0)
rear_contact_at_time(tau, rear_wheel)
```

The negative-time APIs are explicitly latent S23 history. `vehicle_state(499)` rejects the call: an actual S22 output frame is not silently relabelled as a frame from the S23 camera/world.

`video01/departure_physical_smoke_r15.py` provides:

```python
history = history_state(frame, include_inferred_preroll=True)
state = field_state_from_history(history)
density_xyz, proof = bake_density(state)
samples = density_at_points(world_points, state)
validate_history(history)
```

This computes the density, not just a rescaled audit. The CPU numeric bake contains no Blender, image-generation or image-render call. It is ready to supply a separately guarded native VDB integration after the replacement R15 static shape check.

The physical clock, contact geometry and recipe have separate SHA contracts. Every history binds current physical time, birth physical times, exact world origins, causal physical-speed samples, fixed widened tire contact geometry and the frozen pose payload. Mutating an age, origin, clock, eddy or grid domain fails validation even if a caller recomputes a superficial outer hash.

## Latent pre-roll is an inference with a physical boundary

A **0.55 physical second** launch history connects from rest into exactly the R15 F500 position, yaw, physical velocity, acceleration, yaw rate and yaw acceleration. The construction uses cubic Hermite velocity and its analytic quartic position integral. Its stationary start has zero velocity and zero acceleration, and its F500 boundary is C2. No optimizer or new trajectory fit was run.

The history starts at car-root position approximately **(−0.599189, −0.097903, 0) m**, yaw −0.022802 rad. The internal sampler coordinate is 494.72; this label is **not a claim about observed source F494.72 or the legacy S22 world**.

| Latent history property | Computed result |
|---|---:|
| Physical duration | 0.55 s |
| Start speed/acceleration | 0 / 0 |
| F500 speed | 2.63574 m/s |
| Sampled peak acceleration | 6.72857 m/s² |
| Minimum body-forward velocity | 0; no reverse |
| Yaw-rate range | −0.180711 to +0.025267 rad/s |
| Peak absolute yaw acceleration | 1.66700 rad/s² |
| Maximum front steering angle | 0.588339 rad, below existing0.6 clamp |
| Maximum sampled steering rate | 1.41692 rad/s |

At the stationary start the front steering takes the analytic incipient-motion limit, avoiding an undefined zero-velocity `atan2` jump. All wheel distances integrate the same continuous hub paths. Van, Yaris and the S23 camera extend backward on the **same physical clock**, without a van-only shift. This is a coherent latent S23 world, not a proof that S22 depicts the immediately preceding instant.

The first finite rear cloud is an authored seed at this inferred history start. Its initial contact speed is zero, and its tangent fallback retains the existing recipe. The opacity/thermal generation of that seed has **not** been established from slip power or temperature. It is a visible-effects hypothesis requiring native motion review, not a claim of recovered fluid simulation.

## Visible motion and spatial invariants

| Quantity | Physical-clock candidate |
|---|---:|
| Physical F500–533 interval | 3.4375 s |
| Ego speed | 2.63574–13.63000 m/s, or9.49–49.07 km/h |
| Exact peak acceleration | 9.95605 m/s² atF526.4 |
| Exact peak absolute yaw acceleration | 5.54064 rad/s² |
| Van speed | 6.53525 m/s, or23.53 km/h |
| Yaris speed | 9.04486 m/s, or32.56 km/h |
| Camera translation speed | 0.321464 m/s |

Ego positions/yaw and camera positions/targets at all133 quarter-frame samples are identical to frozen R15. Traffic position differences are below7.2e−15m; individual wheel-distance differences are below1.5e−14m. Wheel spin angle at an output frame remains spatially consistent; physical angular speed changes. The initial phase at F500 still needs the same explicit native phase anchor.

Path curvature, drift angles, visual contour errors and wheelbase/track/diameter are unchanged. Maximum curvature remains about0.28593m⁻¹ and the source-model body slip range remains approximately−15.93°..+20.43°. Scaling time cannot fix these geometric properties.

The existing full-height convex footprint proof is reused with the same fixed metric assets. Across233 physical-time samples including the latent history, minimum planar SAT axis separation is **+3.084964m** at outputF525. Within the new latent interval it is at least **+13.050922m**. This does not certify road/curb support or camera/world registration; those require actual native scene checks.

## Smoke changes are real physical computations

The unchanged finite-eddy recipe receives physical age and causal contact speed. Growth, curl, lifetime fade, mature-cohort volume dilution, advection and the shared 3D noise field all use physical seconds. There is no hidden lifetime extension or density compensation to preserve the old image.

The initial event policy retains the existing authored release coordinates/IDs. A1.65output-frame interval becomes **0.171875 physical seconds**. Retaining the old physical cadence instead would require0.66output-frame spacing and more releases; that alternative is not installed.

A puff born at F500 is1.5625physical seconds old atF515, rather than0.625. With the same2.2second lifetime it expires at samplerF521.12, so it is absent at outputF522. The inferred pre-roll seed is0.55seconds old atF500 and2.1125seconds old atF515. Actual birth origins and speed/tangent records remain identical when rebuilt at later frames.

The field retains the source recipe's0.04m voxel size,3.2density gain,12million dense-voxel budget, density cleanup threshold, MAX support combination, compact anisotropic eddies and coherent world noise. Numeric bakes completed:

| Frame | Physical time | GridXYZ | Retained eddies | Dense-field SHA-256 |
|---|---:|---|---:|---|
|500|0.0000s|103×47×21|3|`79508eee48b13c960d16cd2c9d0e054ed09a1551ad6229f1643fb54d7e1d39cc`|
|515|1.5625s|165×343×28|21|`fbd1c4ec1465b366814a07843e60d70ca1664a0a9b59bb07410aed1afc5de3c9`|
|530|3.1250s|318×600×29|25|`4d669a0aff67668a7e8bf46cb6840190062e4da4c89a0ffb716900110cbc811f`|

These are float-density array hashes, **not native VDB artifacts or beauty renders**. Analytic probes agree with baked samples within8.6e−8. The scalar eddy formulas match the unchanged legacy recipe exactly under identical age/speed/event inputs.

The separate `include_inferred_preroll=False` mode remains available for QA atF515. AtF500 it has only a zero-age release with zero opacity; the existing empty-field guard correctly rejects baking that control. It must not be mistaken for a usable native F500 field.

## Contact deposits and native integration

The new contact history uses the measured source tread-band centres plus the same fixed±0.12m rear offset. It records physical birth time, age, world contact-path velocity and persistent travelled distance. The current rubber material has no age-decay model, so no invented fade is added. Actual rear tire tread width, ground contact and source object binding remain mandatory native checks.

Do **not** feed the new clock state into the old stock-pivot deposit guard or relabel the old VDB as physical-clock output. The future native adapter must explicitly bind:

1. The actual hero/camera/van/Yaris state and individual wheels to this clock SHA and frozen R15 pose/pivot SHA.
2. The actual widened tread-band centres, radius and wheel/source identities to the new contact contract; retain strict native road BVH/support checks.
3. The new history/eddy/dense-field hashes to the same existing OpenVDB converter/runtime ABI, actual loaded grid, sidecar/archival bytes, material and volume-step checks.
4. A saved `.blend` reopen to the exact same clock, birth history, native wheel geometry and actual VDB resources.
5. New native image/motion evidence. Existing Q pose-only frames deliberately exclude smoke/deposits, and ordinary R frames do not exercise this candidate.

No existing guard is loosened or bypassed by these modules. No ordinary history, trajectory or scene-builder file was edited for this clock candidate.

## Source cut and unresolved S22 relation

The exact source F499→500 comparison shows a hard camera cut from side cabin to rear wide view, with the same apparent red coupe/driver. The van is outside the F499 image. The cut supplies no measured elapsed physical time or demonstrated vehicle-identity replacement. F475/F479 van tire contacts are occluded; the independent window-corner track is not a metric speed measurement without camera/depth calibration.

The previous conditional mismatch remains: preserving the old camera-dependent F475van root and the R15 constant path would leave **18.028m** disagreement, including **4.291m across** the R15 travel direction. A scalar time gap alone cannot remove that across-path component. Those old model coordinates are not independent source truth. This candidate does not insert an elapsed-time gap, switch van identity or claim S22 physical continuity.

The earlier `COMMON_EDITORIAL_CLOCK_CONTRACT_R15.json` is retained as the read-only pre-implementation analysis. Its rejection of pre500 calls concerns the frozen R15 evaluator before this explicit latent construction; it is not a reason to deny the newly labelled inference.

## Validation and next evidence

`PHYSICAL_CLOCK_CANDIDATE_R15_PROOF.json` records11 passing pure checks: spatial invariance, physical finite differences, launch rest/no-reverse, bounded launch acceleration, conditional footprints, unchanged scalar recipe, immutable births, physical deposit ages, analytic/baked density agreement, negative contract cases and all18frozen R15 files preserved. The largest physical derivative error is below6e−9in the checked units.

Reproduce with:

```sh
python car_references/qa/departure_r13/audit_physical_clock_candidate_r15.py
```

The next gate is the **replacement widened R15 static shape review**, including the R02 damper fix. After that, a separately gated native physical-clock/contact/VDB diagnostic and contiguous exact24fps source comparison can assess this candidate. Numeric plausibility and successful field construction do not establish video completion.
