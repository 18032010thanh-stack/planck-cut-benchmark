# V01 S02: physical parking turn candidate

Status: **FROZEN FOR GITHUB CANARIES, NOT A QUALITY PASS**. Scope is F15–35 inclusive, 21 frames at 24 FPS. This change does not affect S01, S08, later shots or character artwork.

## Evidence and root cause

The supplied reference was examined across the whole 15–35 interval and at native F15, F24, F28 and F35. The reference visibly exposes a steered front wheel, while the inherited R11 front wheel is narrow and edge-on. The old body position and yaw were independently interpolated, and steering was an unrelated negative ramp. Native rear-axle velocity therefore does not align with the car body. The independent 161-subframe audit finds rear-wheel slip from −41.88° to +40.55°; front-wheel disagreement can reach 91.08°. Those motion errors are present even where isolated bounding boxes appear close.

The first geometric fits also treated the visible rim-face center as the wheel axle. The native rim is roughly 0.10 m outward from its pivot. Strong steering shifts that face in both car-local axes. The final fit used the measured native outer hub plane, and verification uses the actual authored cap face at 0.1025 m from `vehicle.py` (less than 3.2 mm difference). Actual rim spoke geometry still requires the native canaries.

Reference identity, source/world annotations, and their uncertainty are recorded in [V01_R12_S02_PHYSICAL_FIT_INPUT.json](V01_R12_S02_PHYSICAL_FIT_INPUT.json). The old source-only audit remains [V01_R12_S02_KINEMATIC_AUDIT.json](V01_R12_S02_KINEMATIC_AUDIT.json). Native E46 SHA-256 is `8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e`.

## Physical solution and tradeoff

A single rigid rear-axle arc has curvature 0.23 m⁻¹ (radius 4.35 m). Smooth braking reduces rear-axle speed from 1.8746 to 0.1004 m/s over the 20 frame intervals; distance is 0.8229 m. The smoothstep speed curve has zero acceleration at both sampled endpoints and peak deceleration 3.194 m/s². Body yaw is the arc tangent. The original native wheel pivots and their asymmetric front axle positions are retained. Left and right front steering are 36.865° and 28.315°, respectively; each of the four wheels rolls its own path distance at its own original radius.

The camera has a single fixed 14.711208 mm lens and rigid location/angle keys at F15, F24, F28 and F35. Its PCHIP interpolation was independently compared with SciPy over 161 samples; maximum component difference is 8.9e-16. F28 camera location, target and lens are exactly the inherited values. All background geometry continues to be constructed from this same unchanged F28 anchor. Camera changes at the other keys do affect projected background parallax; the static world does not move to compensate.

A physically consistent turn cannot reproduce all independently authored old image keys perfectly. The following values are pixel-coordinate RMS, using the licensed source mesh, cap-face centers, contact landmarks and fixed world landmarks. They describe geometric fit, not perceptual similarity:

| Frame | Body bbox R11 → physical | Car landmarks R11 → physical | World landmarks R11 → physical |
| --- | ---: | ---: | ---: |
| 15 | 12.69 → 16.24 | 11.01 → 18.55 | 4.80 → 11.38 |
| 24 | 20.19 → 12.42 | 18.50 → 8.55 | 4.39 → 3.48 |
| 28 | 14.36 → 14.06 | 13.35 → 16.28 | 0.00 → 0.00 |
| 35 | 15.47 → 11.36 | 17.44 → 16.52 | 3.84 → 3.85 |

F24 and F35 body framing improves. F15 framing and world fit become less close: the front-wheel center is about 27 px left of the annotated source center, the plate about 31 px right, and the right-edge parking line about 32 px above its source annotation. Those residuals are disclosed rather than hidden with vehicle scaling or sliding. F28 body yaw necessarily changes while its camera/world anchor remains exact. Source rim centers/contact points have approximately 8–20 px ambiguity, and the source car rear differs from the retained licensed mesh. Native images and the 24 FPS clip decide whether further physically constrained adjustment is justified.

## Independent checks

[audit_v01_s02_physical_numeric.py](audit_v01_s02_physical_numeric.py) parses the pinned GLB hierarchy and strided position buffers, applies rigid native wheel rotations, and uses finite differences of the actual wheel-center trajectories. It does not render Blender.

- Maximum absolute wheel slip: 8.42e-7° across 161 interior subframes.
- Maximum longitudinal velocity versus rolling-distance derivative error: 4.62e-11 m/s.
- All four wheel distances increase; rear speed decreases smoothly; root Z stays exactly zero.
- Original discrete tire mesh minimum Z at canaries: 0–1.879 mm. This is the original polygonal tire support envelope, not a translated contact correction.
- F28 location/target/lens equality: exact. Four representative background placement probes: zero difference. Background layout SHA remains `1affd4b4ea177df6d4df7f631894568366210582d3dec4961c8fb1d713854cf4`.
- `py_compile` passed for the source module and numerical audit. No local Blender render was run.

Complete values and per-landmark old/new residuals: [V01_R12_S02_PHYSICAL_NUMERIC.json](V01_R12_S02_PHYSICAL_NUMERIC.json).

## Required integration and receipt

Use `camera_pose(frame)` and `vehicle_pose(frame)` from `location_rear_lookout.py` as before. **After `build_vehicle`**, S02 alone must call:

```python
from .location_rear_lookout import apply_s02_wheel_motion
s02_motion_receipt = apply_s02_wheel_motion(vehicle, frame)
```

The scalar average steer/spin returned by `vehicle_pose` is only initialization for the existing builder; the hook is mandatory for native Ackermann steering and differential wheel distances. The hook checks the locked clean asset, root position/yaw, physical wheel names, original pivots and radius ranges before changing wheel rotations. It refreshes actual imported diagnostics and emits a JSON-safe receipt in the returned value, vehicle diagnostics, root custom property and scene custom property `s02_physical_parking_motion_json`.

The receipt computes minimum wheel Z from **actual mesh vertices**, since a rotated mesh bounding box is not a tire-contact measurement. It explicitly retains `quality_pass: false`. The hook does not modify camera, root, mesh, material, UV, wheel radius/pivot or background.

## Native acceptance scope

Render GitHub canaries F15, F24 and F35 first. F28 is optional as a fourth image to verify body perspective against its frozen world anchor. Then render and compare all F15–35 frames as a 24 FPS, 21-frame clip, including the cut boundaries. Review wheel-face visibility, fender clearance, contact shadow, spoke rotation direction/speed, body yaw against translation, braking weight, car silhouette, pole/shop/mountain parallax and parking paint. A successful job, low numeric slip or a single good still does not pass this scene.

Preserved contracts: static S02 world recipes and all original placement parameters; exact F28 construction camera; native licensed car geometry, scale, tire profiles, pivots/radii and materials; fixed lens; shot duration; environment-first production; A/A+B character method. No reference image is used as rendered geometry or texture.
