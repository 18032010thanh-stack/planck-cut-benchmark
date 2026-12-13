# V01 S08 R12: rigid camera, car and road candidate

Status: **numerical candidate; GitHub image and continuous motion review pending**.
Scope: frame 144–185, with native subframe evaluation for the existing shutter and transition system. Canary frames: **156, 166, 181**. Do not count this note as one of the required visual QA rounds.

## Evidence and root cause

The source was reviewed at exact F/24 in the video-understanding viewer over 144–184, including a full-resolution F166. Native R07 F156/F166/F181 were inspected. The original camera offset remains nearly constant relative to the car, whereas the source approaches the vehicle and shows more of its side. Native front features were displaced to the right. At F166 the near/far outer-lamp separation was already similar to the source, so a global scale or bounding-box correction would not address the root cause.

The fit uses the locked E46's six lamp centres, its painted-body bounds, and both road-line positions at four screen heights. Source measurements are approximate, especially under motion blur; they are constraints with uncertainty, not recovered author camera settings or a visual-similarity score. The licensed car remains rigid, and the lens remains 38 mm on the existing vertical gate.

## Physical constraint and the 80/20 decision

An initial independent fit across seven measured frames produced small image residuals, but the inferred rear axle travelled 3.11–7.09 degrees sideways relative to its heading. There was no sufficient reference evidence to call this an intentional drift. The inherited sinusoidal steering also disagreed with that path. That solve is retained in the audit as `r12_unconstrained_pose_fit`, and is **not the production state**.

The production solve therefore integrates a rear-axle path from one smooth cubic yaw curve at the preserved baseline speed of 19 m / 41 frames (11.121951 m/s). The root is recovered from the real native rear axle offset. Front steering is calculated from rear speed, yaw rate and the model's two front axle pivots, then averaged through the existing single-front-angle API. This yields zero rear lateral motion and grounded rigid geometry. Wheel spin follows rear-centre path distance.

This is the 80/20 principle in a concrete implementation choice: use the source composition and motion evidence, and impose a physically sensible axle constraint where image measurements and mesh differences do not uniquely determine the motion. The constrained solution accepts additional late-shot silhouette and road residual instead of inventing unexplained sliding, changing the lens per frame or distorting the vehicle.

An alternate no-slip solve at 6.6 m/s still missed the late silhouette/road while changing the inferred parallax speed; it was rejected. A fixed mildly curved road was explored numerically, but the backprojected observations did not agree closely enough to justify changing the world geometry. No such geometry change was installed.

## Numerical evidence

| Quantity across seven measured frames | Previous R11 recipe | Independent pose fit, audit only | Physical production candidate |
| --- | ---: | ---: | ---: |
| Mean lamp-coordinate RMS | 87.09 px | 3.98 px | 4.91 px |
| Mean painted-body bbox-coordinate RMS | 60.60 px | 5.91 px | 12.96 px |
| Rear axle slip | Not constrained | 3.11–7.09 degrees | At most 0.0000000026 degrees by independent finite difference |

The physical candidate retains 11.121951 m/s rear speed across shutter samples. Mean front steering ranges from 1.13 to 3.36 degrees. Camera bases are orthonormal to floating-point precision, all sampled states are finite, root ground Z is exactly zero, and wheel travel increases monotonically.

The last measured frame still has approximately 43 px of right-body silhouette residual and 22 px road-coordinate RMS. These are explicit pending items for source-landmark and native-image review, not hidden by a numerical pass. Full per-frame observations, the three solve variants, asset/source hashes and validation details are in `V01_R12_S08_JOINT_CAMERA_ROAD_CANDIDATE.json`.

## Preserved contracts and next checks

- Vehicle geometry, proportions, materials, lights and fixed 38 mm lens are unchanged.
- The world remains static. Facade calibration uses the shared F166 camera and retains its observed roof anchors; no backdrop is attached to the camera.
- Native tuple/API, frame count, timing, transition alphas and shutter system are unchanged.
- The existing steering API uses one front angle and one spin angle. Left/right Ackermann differences are recorded by `physical_wheel_state`; inspect tire rolling in native footage before deciding whether the existing API needs per-wheel motion.
- First review the three native canaries against the exact source frames, including lamp placement, side silhouette, road pair, skyline, rail, tire contact and background depth. If that candidate is visibly better, review the complete 144–185 motion interval and the 143–152/181–185 transitions at 24 FPS.
- Do not accept S08 from static images alone. No local Blender render was performed.

Reproduce the numerical receipt from the repository root:

```bash
python car_references/qa/audit_v01_s08_joint_numeric.py --output car_references/qa/V01_R12_S08_JOINT_CAMERA_ROAD_CANDIDATE.json
```
