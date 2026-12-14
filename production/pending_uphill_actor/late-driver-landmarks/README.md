# Late driver: visible source landmarks

Coordinates below are normalized to the full1080×1920 image, with top-left origin. The JSON records all requested visible regions, cuff edges, finger tips and footwear fragments. Values are manual observations; use their confidence/occlusion notes rather than treating decimals as tracked precision.

| Frame | Visible head bbox `(left, top, right, bottom)` | Visible neck skin bbox | Main crop/occlusion |
|---:|---|---|---|
| 288 | [0.2722, 0.2672, 0.725, 0.6391] | None | High collar hides neck; both arms leave frame. |
| 336 | [0.35, 0.3898, 0.5917, 0.5516] | [0.4458, 0.5336, 0.5417, 0.5625] | Mirror covers upper-left hair; dashboard hides hands and lower body. |
| 360 | [0.3361, 0.3734, 0.5764, 0.5508] | [0.4222, 0.5297, 0.5042, 0.5563] | Mirror covers upper-left hair; dashboard hides hands and lower body. |
| 361 | [0.2528, 0.2867, 0.6431, 0.5844] | [0.3542, 0.557, 0.5111, 0.5945] | Near hand and gray thigh cropped below/right; wheel-side hand hidden. |
| 370 | [0.2542, 0.2367, 0.6694, 0.5656] | [0.3722, 0.5312, 0.5097, 0.568] | Near hand and gray thigh cropped below/right; wheel-side hand hidden. |
| 371 | Outside view | Outside view | Head absent; steering hand cropped left, gear hand cropped right/bottom; shoes partly occluded. |
| 375 | Outside view | Outside view | Head absent; steering hand cropped left, gear hand cropped right/bottom; shoes partly occluded. |
| 379 | Outside view | Outside view | Head absent; steering hand cropped left, gear hand cropped right/bottom; shoes partly occluded. |

## Staging-relevant observations

- **F288:** frontal X-eye face; use its visible chin/head contour when registering the head. The neck base is hidden by the hood.
- **F336/F360:** small exterior windshield views. The visible hair/head shifts slightly up/left by360; the mirror hides part of the crown. No hand coordinate is supported by these images.
- **F361/F370:** low inward view. The crown rises from normalizedy≈.287 to.237; the near hand remains cut by the bottom. The forearm/cuff contour is visible, but the wheel-side wrist and hand are hidden or outside the crop.
- **F371/F375/F379:** head/neck/shoulders are absent. The near gear hand enters from the lower-right; the small steering-side skin fragment is cropped atleft. The screen-right white shoe tip drops from roughly(683,831)px at371 to(704,915)px at375, then remains near(707,918)px at379. This is a visible image displacement, not a pedal/contact measurement.
- Anatomical left/right is intentionally unassigned where the view alone does not establish it. Shoulder cloth regions, inner-sleeve bends and cuff boundaries are surface registration observations; hidden joint centers remainnull.

No pose, interpolation, fit, scene object, render or production file was created. This is reference input for the later permitted actor stage.
