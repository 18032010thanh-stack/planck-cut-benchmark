# S08: one observed joint trajectory, ready for bounded native review

**Candidate only. No native render, visual acceptance, or full motion pass.**

The original camera failed independent static-scene geometry at F181: manually
checked source correspondences lay about 42 px from its epipolar lines. Moving
palms or facade depths could not repair that relative camera error. Two small
endpoint trials exposed successive limitations: pairwise epipolar consistency
did not guarantee a shared 3D scene, and endpoint interpolation missed source
motion at F160/F171/F176. Both trials and their failures are retained here.

The final changed-model solve ran **once, 12 evaluations, no active bounds**.
Camera controls now use F152/F156/F160/F166/F171/F176/F181. A small set of 18
architectural points has one fixed 3D position throughout the shot. Thirty-five
other features remain outside the solve. Foliage points were excluded by direct
source-region review before solving. The local traditional SIFT diagnostic used
OpenCV 4.11.0, without learned weights; it does not alter native dependencies.

Car position is integrated from a continuous rear-axle no-slip trajectory.
Yaw has source-time controls; speed has one linear acceleration. There are no
independent per-frame car positions or world-following buildings. Lens remains
21.500909575982764 mm on the 36 mm vertical gate. Source metric geometry,
front overfenders, body scale, ground plane and measurement uncertainties remain
unchanged. Metre-scale speed, scene depths and camera poses are inferred.

## What improved, and what remains open

All image errors below use the original 1080 × 1920 coordinate system.

| Frame | Final optical-centre RMS | Final road RMS | Whole paint/front-flare bounds error: left, top, right, bottom |
| --- | ---: | ---: | --- |
| 156 | 2.91 px | 7.50 px | −5.35, −8.61, +0.47, −1.15 px |
| 166 | 3.28 px | 4.64 px | −8.23, −8.59, −7.73, +1.33 px |
| 176 | 3.44 px | 5.95 px | −14.56, +16.97, −27.88, −1.42 px |
| 181 | 4.09 px | 6.87 px | −16.68, +18.11, −38.35, −4.09 px |

The silhouette audit includes the **current closed front overfenders**, derived
from the locked source triangles, and all original paint vertices. It excludes
the black splitter from the red-body observation. Late roof/rear proportions
and the far front outline remain outside the prior uncertainty; they are not
accepted by reducing the residual weight or widening the intervals.

The fog centres at F160/F171/F176 were withheld from the new fit. Their RMS is
4.41/5.69/5.14 px. The road sample at image Y = 1850 was also withheld. Existing
tire image points remain low-confidence proxies and still disagree with the
metric asset. Physical contact is a trajectory constraint, not a rendered tire
contact acceptance.

The 35 independent static features give roughly 0.52–1.10 px coordinate RMS
at the observed control times, reconstructing each feature without its tested
target frame. Five entirely unfit times, F158/F163/F169/F174/F179, give about
0.6–3.2 px RMS. F163/F169/F174 retain a small timing error and remain motion
holdouts. Duplicate SIFT orientations at the same source location count once.
No further fit followed these holdout results.

Over the sampled native shutter scope, car Z is exactly zero; independent
finite-difference rear lateral velocity is below 7 × 10⁻¹⁰ m/s. Speed is
8.81–9.30 m/s, lateral acceleration 0.58–1.06 m/s², and mean front steer
1.08–2.03°. These establish a coherent candidate mechanism, not recovered
physical camera metadata or a final motion pass.

## Preserved authoring and dependent sky support

F166 camera position/orientation, car root pose and wheel-spin phase remain
exact. Front steer is recomputed from the new path: 0.0315044 → 0.0302230 rad
at F166. The independent native evaluator agrees with 347 frozen numerical
witnesses over F142.825–F185.175 within 2.2 × 10⁻¹⁴ in its largest position
comparison. The earlier boundary extends adjacent motion for the existing
incoming S08 component at F143; that transition still needs real video QA.

The existing facade authoring and eight-palm bank geometry remain byte
identical. `pixel_at_height`, the F166 calibration and the road transform are
unchanged. Keep the world builder on `sunset_camera_r13`; do not rebuild the
bank or move its foundations to follow the new camera. The old bank module and
data pins remain valid and are explicitly pinned by the new camera profile.

The old sky support was tied to the old camera. A new isolated wrapper changes
only its fixed world-direction support. It retains the ten RGB values, their
F166 reanchor, the cloud field, physical prior, lower-world horizon, SUN,
material and exposure. It evaluates one common field for all ray families.

Ten frusta cover the new path; F148 is an interpolation witness between the
early observed controls, not an extra source radiance observation. The same
1.20° plateau padding and 3° outward smoothstep apron are retained. The analytic
continuous rotation bound is 0.95175°. All **1,370,736 image-border checks**
over 342 shutter-inclusive times have angular weight exactly one in both
float64 and float32. All ten measured colour anchors also retain weight one.
The physical prior is exact outside the declared apron. The new support adds
85 inexpensive world nodes; the inactive old support is retained for audit.

Using the same verified physical radiance evaluator, the fine-grid unoccluded
irradiance change versus S is −0.58% upward, −0.68% rearward, −0.06% on the
driver side, −0.27% on the passenger side, and zero frontward. These are world
integrals, not predicted pixel brightness. Some individual historical K hood
reflection directions change support weight substantially (maximum 0.904);
therefore actual hood/road/material review is still essential. Historical K
rays are not presented as the new camera's visibility mask.

## Root integration

Four new production files form the candidate:

- `video01/sunset_joint_camera_r14.py`
- `video01/data/sunset_joint_camera_r14.json`
- `video01/sunset_joint_field_r14.py`
- `video01/data/sunset_joint_field_r14.json`

In `environment._sunset_road_state`, import `sunset_road_state` from
`sunset_joint_camera_r14`. In the shot 8 camera branch, obtain `LENS_MM` and
`calibration_receipt` from the same new module. Existing native motion blur
must use this same function for the car, wheels and camera shutter samples.

Keep `build_sunset_context(calibration=sunset_camera_r13)` unchanged. Replace
the S08 `refine_sunset_outward_field(frame)` call with:

```python
from .sunset_joint_field_r14 import refine_sunset_joint_field
receipt['sunset_joint_field_r14'] = refine_sunset_joint_field(frame)
```

The new wrapper invokes the retained observed-field constructor once. Do not
also call the old outward wrapper. Road albedo and left-bank hooks then run
unchanged. No new assets or dependency install is required. Root owns shared
environment/driver edits; none are included in this handoff.

Minimum native canaries: **156 / 166 / 176 / 181**. Compare exact source times
and the immutable prior native frames. Inspect background parallax, car roof
and rear outline, overfender/tire appearance, ground lines, sky edges, hood
reflections and road luminance. Then evaluate the complete F143–F185 motion
and both editorial boundaries. A successful render is not an acceptance gate.

## Evidence and reproduction

`audit_runtime_trajectory.py` replays the frozen independent numerical
witnesses through the production API. `audit_joint_field.py` verifies full
image borders, anchor colour support, prior preservation and world energy
using the already verified licensed HDR/native diagnostic inputs.

`GLOBAL_TRAJECTORY_ONE_SOLVE.json`, `GLOBAL_TEMPORAL_TRACK_SPLIT.json` and
`GLOBAL_TRAJECTORY_HOLDOUT_AUDIT.json` preserve parameters, observations and
out-of-fit results. `historical_numeric_trials/` preserves the exact earlier
research scripts/results, including original scratch paths; those files are
historical records, are not imported by production, and are not portable
native entry points. Original video/image crops and private projection boards
are excluded from this repository.
