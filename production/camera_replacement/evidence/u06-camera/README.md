# U06 F84–99 — bounded camera correction

This candidate addresses the actual E06 F88 composition failure against source F88 at3.625 seconds. It changes only the held `exterior_left_side_slope_hold` camera call. Vehicle geometry, materials, contact, queue motion, controls and every other camera remain unchanged.

```python
_camera_world(c,
    (4.804334, -0.041814, 0.550000),
    (-1.700000, -0.004321, 0.667679),
    31.152856, math.radians(4.431979))
```

The lens widens40→31.153 mm, and roll changes−6→+4.432°. The previous negative roll visually cancelled most of the existing road grade. The camera also moves0.704 m farther across the near sidewalk and lowers0.500 m, bringing the near curb into the lower frame.

## Projection evidence

| Landmark | E06 | Candidate | Approximate source target |
|---|---:|---:|---:|
| Whole hero bounds | [75,828,1161,1161] | [198,855,954,1120] | [230,865,940,1125] |
| Whole hero width | 1085 px, right edge cropped | 756 px, fully inside frame | About710 px |
| Front driver-side wheel center | (268,1050) | (332,964) | (326,962) |
| Rear driver-side wheel center | (904,1084) | (758,1067) | (762,1067) |
| Wheel-center diagonal | 3.04° | 13.52° | Approximately13–15° |
| Near curb at street center | y2806, outside frame | y1275 | Visible near-side curb/sidewalk |

The wheel landmarks were prioritized along with complete-car framing, so the native car remains about6% wider than the approximate source target. Its overhang/body proportions differ from the source. This is a substantial reduction from the actual cropped1085 px view.

**Remaining background difference:** this candidate does not recover the source sky. The fixed opposite block's central roof projects at y−559, improved from y−1437 but still outside the image. That building is approximately18 m high and close behind the hero in the native layout. No building height, setback, visibility or clipping change was made to force a roofline into view. The actual scoped render remains the basis for judging this residual.

`projection.json` records the complete numerical fit. `blender_projection.json` records the one independent Blender check: maximum discrepancy0.0026 px. The check uses the cached native scene from commit`48d25e63298728f274200f312f2d190d0bac1700`; its vehicle-source bytes were verified identical to current E06 (`17b4b7598a2acb89f4c00deee7938e6df5e046d53b20eab35f92f02cedb8400f`). The hero is held at the same native transform in F88 and the cached F129 scene. No render or visual approval occurred.

Apply `u06_camera.patch`. No shared source file was edited by this preparation.
