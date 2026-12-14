# E09 — two observed camera repairs

**Candidate only; actual GitHub canaries are still required.** The coordinated E08 review found major framing defects in U18 and U19. This change updates only their two camera branches in `uphill/scene.py`, for **F336–370: 35 outputs, representatives F336 and F361**. Both shots remain static. No geometry, controls, vehicle motion, materials, clipping planes, other shots or actors were changed.

## Evidence basis

- Actual E08 movie SHA-256: `8bf385fd755ecb6cafc5f38296dde28e688e97e885a64ca37b6c423390290181`.
- Actual archive: `results/production_e08/environment-20/UPHILL_ENVIRONMENT_CANDIDATE.blend`, SHA-256 `0c1dcde934eafc8bb6dc99c43d58ec919cd512d68013c353f9fed02ec89a6c6a`, paired with its saved interaction timeline.
- Original F336 and F361 were inspected with Video Tool, including their native1080px views. Measurements below are visual source guides, not calibration or pixel-identity claims.
- The archive was opened for geometry extraction, projection and selected visibility rays only. No constructors were rerun, no native image was rendered and the archive was never saved. Its file hash remained unchanged.

## U18 — F336–360

The E08 view showed the entire front of the car, including grille and plate. The source instead shows a close offset windshield, the driver-side cabin toward the right, and a broad hood continuing below the crop. The revised eye also looks toward the garage-side context rather than straight down the centered street.

World camera:

```python
position = (-2.172366, -1.595227, 1.450000)
target = (-1.506520, 0.0, 1.031668)
lens_mm = 60.030090
roll_degrees = -0.671412
```

| Landmark,1080×1920 | Source guide | Candidate projection |
|---|---:|---:|
| Windshield header at image center | y≈650 | y646 |
| Windshield base at image center | y≈1190 | y1192 |
| Windshield base at left/right image edge | y≈1290/1090 | y1280/1104 |
| Upper right windshield corner | ≈(810,640) | (811,636) |
| Interior mirror center | ≈(351,760) | (350,787) |
| Mirror width | ≈310 | 293 |

The grille and all four named front-plate pieces are outside the unchanged camera frustum, confirmed by separating planes rather than invalid screen boxes crossing the eye plane. Selected lower rays reach the native hood/body; an upper ray at(540,500) reaches `CITY | Garage rear apartment warm brown brick`. Three rays through the cabin cross the windshield and reach the driver seat/back geometry.

Residual: the fixed native mirror is taller than the source guide, and the projected unoccluded wheel top is about116px higher than the approximate source guide. Geometry was preserved; this fit does not claim identical car proportions or establish rendered glass appearance. The source windshield-corner correspondence is less certain than the mirror/base landmarks. The actual canary must decide whether the visible result is sufficient.

## U19 — F361–370

The E08 eye was behind the wheel's forward position and close to the gear assembly, placing a large knob/boot in the center with no wheel visible. The new eye is ahead of the wheel and keeps the rim cropped on the right; the gear shifts into the lower-left edge.

Hero-local camera, through the existing `_camera_local` helper:

```python
position = (-0.054102, -0.412335, 0.774972)
target = (0.400000, 0.206676, 1.135027)
lens_mm = 27.194780
roll_degrees = 3.294130
```

| Landmark,1080×1920 | Source guide | Candidate projection |
|---|---:|---:|
| Wheel left edge | x≈880 | x877 |
| Wheel top/bottom | y≈570/1440 | y552/1460 |
| Full projected wheel bbox | Right side cropped | [877,552,1294,1460] |
| Side-window front upper corner | ≈(950,700) | (889,664) |
| Side-window rear upper corner | ≈(650,850) | (578,884) |
| Gear knob | Absent from central head area | bbox[-58,1370,181,1583] |
| Gear boot upper extent | Below head area | y1604 |

All three selected right-edge rays hit `Steering leather rim`. Central rays reach the headrest/back or upper roof, with no gear or dashboard obstruction in those samples. This is not a pose/contact approval; no actor exists in the test. Residual window-corner discrepancies are approximately60–72px horizontally and34–36px vertically. The actual canary must judge the overall view and roof/cabin appearance.

## Bounded check and handoff

`CAMERA_VISIBILITY.json` records the actual-archive rays, frustum exclusions and unchanged noncamera transform/material snapshots. Analytic projection and Blender projection agree within0.0006px. Local verification used installed Blender4.3.2; this does not assert render equivalence with a different runner version. Camera clip start remains0.025m.

`CAMERA_CANDIDATE.json` records exact scope, camera values, source-file hashes and original measurements. `camera_candidate.patch` preserves the two-branch diff, already applied uncommitted by the assigned camera owner. The mathematical fitting/extraction/check scripts remain in `pipeline-audit/e09-camera-fit/`; they create no renders and do not save the source blend.

Root owns the commit and two GitHub canaries. No dispatch, actor integration, freeze, whole-film PASS or new review round is authorized by this geometry check.
