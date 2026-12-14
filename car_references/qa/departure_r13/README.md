# V01 S23 R13: joint camera and continuous path candidate

## Launch and wheel update (candidate 02)

`departure_trajectory_r13.py` now includes `launch_state(frame)` for F475–500 and `launch_camera_pose(frame)`. `departure_wheel_motion_r13.py` supplies `apply_wheel_motion(vehicle, frame)` for F475–533 after the native vehicle is built. See `LAUNCH_AND_WHEEL_BOUNDARY_PROOF.json` and `verify_launch_wheels.py` for source-onset evidence and numerical guards.

All source frames F490–500 were viewed at their exact 24 fps timestamps. The car/background stay still through F494; first visible translation occurs at F495, followed by strong F496–499 movement. F500 is a hard camera cut. Therefore the new launch stays stationary through F494 and uses a C2 bridge F494–500. S22 keeps its already calibrated closeup camera fixed through F499; it does not interpolate toward the unrelated S23 shot camera. This corrects the old F490 motion onset and moving S22 camera assumptions.

Position, velocity, acceleration, yaw, yaw rate and yaw acceleration match S23 at F500 within 7.11e−15. Translation has an analytic no-reverse proof: every XY derivative Bézier control is nonpositive. Nose-forward velocity is also nonnegative on the dense check. Steering eases in over F494–496 to avoid a rest-to-steered jump. Launch peak speed is 7.6118 m/s; peak acceleration is **53.01996 m/s² at F498.635**. Ordinary-road physical acceptance remains false. This bridge removes the discontinuity but does not solve the existing stylized acceleration issue.

Per-wheel spin now integrates each actual hub velocity onto its own steered rolling axis. It includes the root's yaw-rate contribution, uses the native wheel radius at application time and excludes lateral drift from rotation. Longitudinal rate consistency is within 1.57e−8 m/s, and an independent integral check is within 6.70e−8 m. Drift remains, so **no-slip remains false**. Every wheel keeps an immutable absolute-frame integration prefix, spanning both shots without resetting at F500. Native source hash, wheel set, pivot, radius and root-scale guards run before application.

The root arc at F500 is now 0.7963064981 m, replacing the old inherited 0.72 m offset. Native per-wheel longitudinal distances at F500 are 0.8943801 / 0.8034108 / 0.7819609 / 0.6729654 m (front-left, front-right, rear-left, rear-right). The frozen `CANDIDATE_SOURCE_FIT.json` preserves the original camera/path fitting evidence, which used the old common 0.72 m phase. New wheel phases change spoke/tire polygon orientation; that appearance must be rechecked on native canaries. Camera and root path projection are unchanged.

Integration addition:

```python
# S22 branch, before build_vehicle:
launch = departure.launch_state(frame)
position, yaw = launch['location'], launch['yaw']
spin, steer = launch['wheel_spin'], launch['steer']
optics = launch['camera']
camera_location, target = optics['location'], optics['target']
lens, roll, shift_y = optics['lens'], optics['roll'], optics['shift_y']

# After build_vehicle, for S22 and S23:
from .departure_wheel_motion_r13 import apply_wheel_motion
receipt['departure_native_hub_wheel_motion'] = apply_wheel_motion(vehicle, frame)
receipt['vehicle_diagnostics'] = vehicle.get('diagnostics', {})
```

S22/S23 native cut-window inspection remains required. No source observation or numeric proof in this package marks image/motion quality accepted.

## Original camera/path fitting status and purpose

This package is ready for a small native GitHub canary. It is **not an accepted motion solution or a 90% similarity claim**. No local Blender render was performed. The source was inspected with the Video Understanding tool at exact timestamps; the existing numeric landmark dataset and original licensed E46 geometry were used for fitting. Source frame numbers are zero based at 24 fps.

The candidate replaces the active path's large acceleration and polyline wheel-phase steps with one globally smooth path, one jointly fitted camera and an integral of that same path. It also removes the old F503–506 road-edge excursion in the numerical contact footprint. The remaining 45.005 m/s² acceleration and F522 landmark mismatch are material open issues. A render is needed to determine whether the visual change is useful before another method change.

## Owned files

- `car_references/video01/departure_trajectory_r13.py`: standard-library runtime module; no Blender import and no reference pixels.
- `CANDIDATE_SOURCE_FIT.json`: frozen parameters, observations, all landmark residuals, dense motion bounds, physical limitations and integration gates.
- `fit_joint_source.py`: exact reproducible NumPy/SciPy fitting model using repository-relative paths and the frozen starting point.
- `verify_candidate.py` and `NUMERIC_API_VERIFICATION.json`: independent consistency checks for the runtime API, projection and arc integral. They do not accept native appearance or motion.

No shared `environment.py`, `common.py`, camera builder, vehicle asset, road geometry, existing contact guard or GitHub workflow was changed by this package.

## Integration contract

Use one module for the vehicle, camera, smoke history and deposited tire tracks. Mixing its pose with the old 32 mm camera invalidates the reconstruction.

```python
from . import departure_trajectory_r13 as departure

# Existing callback contract, used by smoke/deposits as well as the vehicle.
def _departure_pose(progress):
    return departure.pose_at_phase(progress)

# In the S23 branch:
state = departure.vehicle_state(frame)
position = state['location']
yaw = state['yaw']
spin = state['wheel_spin']
steer = state['steer']
optics = departure.camera_pose(frame)
camera_location = optics['location']
target = optics['target']
lens = optics['lens']
roll = optics['roll']
shift_y = optics['shift_y']
```

The camera contract is a 36 mm **vertical** sensor gate at 1080×1920, matching the current camera builder. It has no image-space geometry or camera clipping workarounds. `_departure_steering` should delegate to `vehicle_state` if any other consumer still uses that helper. Preserve all native rear contact, road support and persistent-history guards. The legacy `DEPARTURE_POSE_KEYS` must not remain an active motion source or misleading receipt description.

`pose_at_phase` now resolves negative phases through the same C2 S22 launch; phase −0.16 is F494.72. It only clamps beyond the supported F475–533 interval. The earlier F500 clamp incorrectly placed old smoke at a future rear-contact pose. `pose_at_frame`, `vehicle_state` and `camera_pose` still reject times outside F500–533. Contact/deposit history remains on the absolute frame clock. Arc integration uses immutable 1/256-shot segments with eight-point Gaussian quadrature, plus one partial segment at the requested time; requesting later frames cannot resample earlier deposits. See `PREROLL_HISTORY_PROOF.json` and `C_NATIVE_REVIEW_AND_MOTION_REQUEST.md` for the bounded correction and remaining motion gate.

Do **not** enable `s23_pose_diagnostic_frames`: those old fixed-42-mm diagnostic overrides bypass the intended candidate and can disable its effects. Give the render receipt the module version and fit-record hash. All existing candidate/pass flags stay false until native review.

## What the source-based fit changes

A free initial X coordinate was needed. The inherited X=0, yaw=0 start was a continuity assumption, not a source measurement. Leaving it locked kept the source mirror roughly 75–111 px away while fitting the rear tire. The final candidate starts at X=−0.339118 m and yaw=−0.073708 rad and fits the mirror, curb and roof together with the original asset.

All values below are native 1080×1920 source pixels; error means candidate projection minus source observation.

| Witness | Candidate error | Qualification |
|---|---:|---|
| F500 mirror centre | (−7.31, −0.82) px | Manual observation, ±12 px bound |
| F500 curb X at Y1470/1700/1910 | +1.68 / −3.56 / +1.88 px | Three points on one world curb line; ±12 px manual bound |
| F500 roof envelope | +2.00 px | Training witness |
| F500 rear tire contour | 1.03–13.15 px | Two samples exceed the stated 7 px target; not a contour pass |
| F508 / 512 / 515 / 518 roof | −0.56 / −5.17 / −9.02 / −6.78 px | Held out from roof fitting |
| F515 rear / front wheel landmark | (+22.67,+9.36) / (+17.39,−6.48) px | Material native canary risk |
| F522 rear / front wheel landmark | (−42.32,+18.79) / (−20.84,+4.88) px | Largest keyframe miss; not accepted |
| F526 rear / front wheel landmark | (+18.11,+17.65) / (+11.09,+9.22) px | Direction reversal must be checked in motion |
| F533 front wheel landmark | (+5.66,+3.10) px | Does not certify the F533→534 cut |
| Four static tracks across all 34 frames | 0.1158 px component RMS | Inferred fixed world witnesses; does not register existing scene geometry |

The small aggregate normalized fit RMS is deliberately not used as a similarity score: the many static-track components would dilute car errors. Static depths are inferred and two hit their 8 m/150 m priors. That is a remaining camera/depth ambiguity, not proof that the actual existing buildings occupy those inferred depths. Reprojection with the production scene, its traffic and the curb is an essential canary check.

## Motion and contact evidence

The car follows a single degree-seven Bézier in XY with analytic derivatives and Z=0. Body yaw is a second smooth polynomial permitting the reference's intentional drift. The camera translates linearly by 0.238269 m over 1.375 s, pans 2.9297°, tilts 1.8496° and changes lens from 45.2959 to 45.2287 mm. Its translational acceleration is zero. Camera poses are inferred, not recovered author values.

Dense measurements use a 0.001-frame grid:

| Quantity | Measured value | Assessment |
|---|---:|---|
| Speed peak | 24.6291 m/s at F533 | Lower than the active path's approximately 47.0 m/s |
| Acceleration magnitude peak | 45.004618 m/s² at F505.079 | Approximately 4.59 g; **not plausible ordinary-road coupe dynamics** |
| Tangential acceleration | −31.4132 to +43.6978 m/s² | Stylized candidate, not physical pass |
| Normal acceleration | −29.0039 to +44.5045 m/s² | Stylized candidate, not physical pass |
| Body longitudinal acceleration | −18.8620 to +44.8776 m/s² | Reported separately from path tangent |
| Body lateral acceleration | −19.8455 to +44.6714 m/s² | Rear slip is intentional and substantial |
| Yaw-rate peak | 2.78765 rad/s, about 159.72°/s | Continuous, still needs motion review |
| Yaw-acceleration peak | 18 rad/s² | At F533 |
| Contact-patch X range | −6.72425 to +0.739233 m | All four conservative steered patches fit inside the existing asphalt footprint |
| Clearance to curb inner edge X=1.05 | ≥0.310767 m | Resolves the previous positive-X excursion numerically |
| Root arc length F500–533 | 24.9371717447 m | Same continuous path controls position and scalar spin |

The 45 m/s² constraint was enforced at 133 optimization samples; the denser check reveals 0.004618 m/s² between samples. This is recorded openly, not rounded into a hard-bound certificate. The important remaining physical issue is the entire bound's size. Further numeric fitting of the same calibration should not consume repeated canaries without useful evidence. The native canary should decide whether to keep the useful F500 registration and change the camera/depth model next.

The original common-spin fit did not satisfy a no-slip rigid rolling model. The candidate-02 hub projection update above removes its longitudinal rolling mismatch, while preserving and reporting lateral drift. The following numbers describe the original common-spin comparison: Front slip angles are about −3.11° to +2.69°, rear slip about −17.23° to +29.37°. Because the current vehicle API applies a common root-arc spin, its equivalent linear rolling speed differs from individual wheel longitudinal velocity by up to 2.73 m/s. This candidate fixes the old polyline phase discontinuity; it does **not** certify tire traction or no-slip rolling. No wheel radius, asset scale or tire pivot was changed.

The planar footprint proof does not replace Blender ray/support checks. It does not certify native tire mesh penetration, smoke/tire contact, gutter geometry or frame-history rendering. Keep those guards active on the runner.

## Boundary risk: S22 and F522

F500 starts at location `(−0.339118, −0.72, 0)`, velocity `(−3.006627, −6.844616, 0)` m/s, yaw `−0.073708` rad and yaw rate `−1.079896` rad/s. Candidate 02 now matches those values and their first two derivatives from the S22 bridge. The earlier discontinuity against the old zero-velocity S22 endpoint is numerically closed. The source onset and hard camera cut are documented above; source/native F490–508 review is still required. The camera discontinuity is intentional because it is an observed edit, while the vehicle and per-wheel phases remain continuous.

F522 remains the decisive visual risk. Rear cap error is (−42.32,+18.79) px despite the whole-interval fit, with rear/front vehicle geometry and camera constrained together. Treat a visibly incorrect F522 orientation/scale/placement as a rejection, even if F500 improves. The inferred static depths reaching priors make camera/scene parallax calibration a concrete next hypothesis. Do not restore arbitrary contradictory per-frame position controls to force F522.

## Minimal native decision set

1. Render F500, F515, F522 and F530 from one source revision and the normal production profile, without the legacy diagnostic override. Add F504 if needed to verify the old contact-history failure window.
2. Compare each against the exact source timestamp, including native vehicle geometry, curb, static background and traffic. Check F522 independently of any averaged score.
3. If those frames establish improvement, render the contiguous F500–533 window at 24 fps and view actual motion. Check vehicle direction changes, wheel rotation, steering, smoke births/deposits and camera parallax.
4. Inspect F490–508 for the S22 launch boundary and F530–536 for the crash cut. Keep native guards and immutable-prefix checks active. No set of four stills accepts these boundaries or motion.

This is one candidate decision cycle. If it does not make clear visual progress, retain the proven numerical and F500 improvements separately and change the calibration/motion method; do not spend an unbounded sequence of small curve tweaks.

## Numerical verification

Run from the repository root:

```bash
OPENBLAS_NUM_THREADS=1 python car_references/qa/departure_r13/verify_candidate.py
```

All numerical API checks passed. Runtime/fitter positions, velocities, accelerations and projection agree within 2.28e−13 in their respective units. The independent adaptive integral agrees within 1.07e−14 m. The numerical derivative of arc length matches speed within 6.73e−8 m/s. Results are identical when absolute frames are queried in reverse order. These are meaningful consistency checks, not appearance or physics acceptance.
