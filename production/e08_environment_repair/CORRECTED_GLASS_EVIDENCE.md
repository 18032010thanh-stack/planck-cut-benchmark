# Corrected glass: node and math verification

**PASS — no render or visual approval.**

Source commit: `7420fbae2d0694bbd25fe384694b56e1364cdb51`

`uphill/vehicles.py` SHA256: `364ea6ea7983124e1f1cb020c2f6eee37faf164f265c0aca87b6e486742cdc5f`

One Blender4.3.2 invocation constructed the vehicles from the current source and
pinned local assets. It created20 vehicle roots and asserted all three actual glass
materials: `Vehicle.Clear slightly green glass`, `Pickup.Glass`, `Skyline.Window glass`.
No city, camera sequence, equivalence audit or render was run.

## Assertions

All three graphs connect Geometry.Backfacing → Math.MULTIPLY_ADD → Fresnel.IOR.
Math uses coefficient(1/1.46−1.46) and addend1.46. Shader ordering, straight tinted
Transparent branch, metallic reflection branch, transmission0 and roughness0.035
remain unchanged. The Fresnel Normal input remains unconnected.

Actual float32 Fresnel inputs are1.4600000381469727 for front faces and
0.6849315166473389 for back faces. After Cycles' backface reciprocal, both yield
**exactly1.4600000381469727**. Front/back reflection calculations match at all
10 measured ray angles for each of the3 materials.

| Ray | Pixel | Incidence | Previous reflection | Corrected reflection |
|---|---|---:|---:|---:|
| F60 | 300,760 | 49.86° | 100.00% | 5.16% |
| F60 | 700,825 | 53.37° | 100.00% | 5.90% |
| F60 | 540,900 | 58.37° | 100.00% | 7.53% |
| F375 | 300,150 | 43.60° | 100.00% | 4.33% |
| F66 before22mm shift | 540,20 | 81.62° | 100.00% | 44.14% |

These are shader weights before transparent tint and subsequent scene transport.
They do not claim a rendered brightness or perceptual match. Genuine grazing
reflection remains; the unintended backface total-reflection branch is removed.

## Camera implications

The F66 22mm pane-avoidance move was primarily a workaround for this defect. Its
earlier wheel/seat composition and steering clearance work still matter; judge the
final viewpoint with corrected-glass canaries.

The original F246 headrest ray was front-facing, so it was not in the TIR branch
(approximate geometric-angle reflection13.33%). Its latest camera change also
clears a near pane and improves the cabin aperture while preserving wheel/seat
framing; it is not simply the same glass workaround.

F60's physical roof/seatback framing and F375's wheel/gear composition remain
separate issues. This report does not prescribe further camera changes.

## Evidence

- `CORRECTED_GLASS_NODE_ASSERTION.json`: actual graph assertions and30 ray-angle evaluations.
- `GLASS_RAY_DIAGNOSIS.json`: original first hits, backface/angle evidence and reflected destinations.
- `TWO_SIDED_GRAPH_MATH.json`: formula, original source hashes and front-face counterexample.
- Primary Cycles source: https://github.com/blender/blender/blob/v4.3.0/intern/cycles/kernel/svm/fresnel.h
- Fresnel function: https://github.com/blender/blender/blob/v4.3.0/intern/cycles/kernel/closure/bsdf_util.h

Actual corrected-glass canaries and a coherent single-source full film remain pending.
