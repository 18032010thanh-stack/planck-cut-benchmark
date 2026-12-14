# F419–454 pickup reaction — bounded camera candidate

The source F421 and F454 were inspected through `video_view` at17.500 and18.875 seconds. The background is held while the character acts. Actual E06 F421/F441 show the pickup roof/window too low, a large mirror in the foreground, and the theater underside dominating the middle of the frame. This candidate changes **one camera call** in the `pickup_window_reaction` branch. No geometry, materials, vehicle motion, controls, actors, clipping settings or object visibility change.

Apply `reaction_camera.patch`. It replaces the held local camera for all F419–454 with:

```python
_camera_local(c, cars['pickup'],
    (1.094682, -0.421506, 1.229766),
    (0.420000, -0.097327, 1.296611),
    17.450377, math.radians(-9.696770))
```

Relative to E06, the eye moves0.885 m toward the pickup's rear,0.242 m toward the side window and0.126 m upward in pickup-local coordinates. The lens widens38.580→17.450 mm; roll changes−12.000→−9.697°. The camera remains outside the body. The mirror/front sill are behind the revised camera rather than hidden or clipped by an object setting. The held camera is appropriate to the two source frames inspected; no shake or character motion is invented.

## Projection evidence

Coordinates are1080×1920 pixels. Source values are manual approximate observations, with upper rear-window details partly covered by the source character. They are not an exact correspondence claim for the different native body/building shapes.

| Landmark | E06 | Candidate | Source observation / residual |
|---|---:|---:|---|
| Upper front aperture | (438,762) | (−78,599) | Outside the left crop; avoids the large foreground A-pillar |
| Roof crossing the left image edge | y≈922 | y≈555 | Source roof begins near y477; candidate remains about78 px lower |
| Header crossing the left edge | No real top-segment crossing | y≈615 | Source visible header is near y641–650; candidate about26–35 px higher |
| Rear lower aperture | (998,1291) | (937,1302) | Source roughly(1000,1250); residual≈−63,+52 px |
| Driver headrest center | (650,1050) | (592,965) | Source headrest is mostly covered; recorded for later actor placement, not optimized as a precise source point |
| Theater front nose, top | (635,256) | (804,412) | Source visible marquee band begins around y580–600; fixed native nose remains higher |
| Theater front fascia projected height | 327 px | 222 px | Source band is materially narrower than E06; native theater shape still differs |
| Theater sign upper front corner | (889,108) | (1041,265) | Residual: sign is farther right/lower than the source's roughly(940,120) |

The fit gives priority to the window/roof crop and reduces the central theater projection. It does not claim an exact simultaneous match to the source's curved theater and different pickup shell. Root will judge the actual scoped render before freezing.

`blender_projection.json` records the independent Blender `world_to_camera_view` cross-check against the actual current `_pickup_side_window` coordinates. Maximum analytic/Blender difference is0.022 px. `recommended_projection.json` contains the full candidate landmark table; `projection_fit.json` and other candidate files are intermediate numerical studies, not rendered outputs. `check_projection.py` creates only an empty transform and camera for projection; it neither builds a render scene nor renders.

The checked source hashes were scene`8caa4d2059e02ee5cc86981a5de9ffd97c0dd602830de84957804b5892110e02`, vehicles`17b4b7598a2acb89f4c00deee7938e6df5e046d53b20eab35f92f02cedb8400f`, city`a26b6ff7b572dbd92fa67beccf740ecfbf5f4cfccd8b987ba92a763733fc3ad7`. No shared file was edited and no visual approval is supplied.
