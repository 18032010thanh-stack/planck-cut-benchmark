# V01 S01 R12 atmosphere: fixed sun under a moving camera

**Candidate only.** GitHub canaries **F0, F7, F14** and the full **F0–14** motion interval are required. No environment pass or visual QA round is claimed by this numerical work.

## Observed failure and cause

The source video was reviewed directly at F0/F3/F6/F9/F12/F14, including F14 at 1080×1920. In the reference, the strong solar glow begins off the left side, crosses below the title, and reaches the right half by F14. The R11 opening comparison shows an almost plain gray sky at F0 and an excessively white sky at F14.

The camera motion had already been repaired as a rigid world trajectory, but `opening_atmosphere.py` still used an older solar direction. Under the current camera, that old direction projects to x = −2559.6 at F0, −1847.2 at F7, and −891.7 at F14. It never enters the picture. The previous sky colour field was calibrated only at F0 and increased monotonically in one fixed horizontal direction; its extrapolation through the moving camera could not reproduce the glow crossing and the newly revealed blue sky.

A second contributor was the uniform haze box: it was 330 m tall and extended 625 m behind the terrace. Upper-sky rays passed through most of that aerosol volume, washing out their colour as well as the distant buildings. Neither problem is a camera-facing backdrop problem, and neither requires changing the accepted rigid car/camera construction.

## Recovered research and bounded change

Existing task research was recovered from `research/video1/r12_opening_atmosphere` in the earlier scratch workspace. Its reference SHA-256 matches the current private video exactly. Its actual F0/F7/F14 camera receipts match the current camera to under 1.8×10⁻⁷ per direction component and under 1×10⁻⁷ m in position. The numerical fit was therefore reused and independently re-evaluated rather than recomputed without need. File hashes, measured solar centres, captured camera matrices and all 36 sparse sky observations are preserved in `V01_R12_S01_INHERITED_SKY_FIT.json`.

The production helper now uses one fixed solar direction `(-0.957691144, -0.252098574, 0.138830769)` for the real SUN, visible solar disk, directional glow and Nishita atmosphere. The bounded clear-sky altitude field plus angular solar lobe is calibrated over all three views. Camera, vehicle, ground, city geometry, native lens, energy of the SUN, existing disk mesh and cut timing are preserved.

Pinned Blender 4.3.2 source was also checked: world Generated is the forward ray direction, while world Normal is its negative. The Generated basis was retained. Nishita's RNA rotation must be `(π/2 − atan2(source_y, source_x)) mod 2π`; the former direct mathematical azimuth did not point the sky model toward the same source as the SUN. This is corrected only inside S01.

The haze keeps its original footprint, floor density, scattering colour and anisotropy. Density now decreases smoothly with world height above the inferred lower city floor of −25 m, using a 50 m scale height. This keeps low city haze while reducing the unobserved upper-sky veil. The scale height is an atmospheric inference requiring native review, not a measured source quantity.

## Numerical evidence and its limits

| Frame | Old sun x/y | New directional sun x/y | Actual finite disk x/y |
| --- | --- | --- | --- |
| 0 | −2559.6 / 267.7 | −47.1 / 404.8 | −43.3 / 410.9 |
| 7 | −1847.2 / 315.4 | 270.7 / 393.9 | 275.8 / 400.0 |
| 14 | −891.7 / 362.2 | 859.7 / 366.0 | 865.4 / 372.1 |

The source glow centre is partly hidden by the title; centre uncertainty is approximately 20 pixels. Disk depth of 750 m is inferred. The visible disk and parallel physical sunlight differ in projection by a few pixels because the camera is not at the world origin; both stay within that observation uncertainty.

Using the pinned AgX Medium High Contrast display transform, sparse sky-colour RMS over 36 observations changes from 18.12 to 3.64 on an 8-bit channel scale. This compares the analytical sky field only. The rendered image also includes the native cloud mask, aerosol scattering, visible disk, glare and intervening geometry. The number is not a rendered similarity score. The field is finite and positive through all 15 camera frames, and the Nishita recovered direction agrees with the physical source to floating-point precision.

The independently licensed Kloofendal HDR cloud mapping and contrast are retained for this bounded correction. The source's peach cloud shapes remain an explicit unresolved item. Do not infer that they are matched from the sky-colour fit.

## Native review

First compare F0/F7/F14 to the exact source frames: solar glow position, upper-sky colour, low city haze, facade contrast, roof/windshield glare and red paint. Then review all 15 frames at 24 FPS. Any change in sunlight can alter highlights even though the car materials are unchanged; inspect the car as part of the same review. Only after this structural correction is evidenced should cloud silhouette/contrast or further city details be adjusted.

Reproduce geometry/field checks without colour dependencies:

```bash
python car_references/qa/audit_v01_s01_atmosphere_numeric.py --output /tmp/s01_atmosphere_numeric.json
```

To reproduce the display-colour part, add `--color-config` pointing to the pinned Blender 4.3.2 OCIO configuration and, if necessary, `--color-runtime` pointing to a PyOpenColorIO installation. The recorded audit used the already cached, verified project colour runtime. No Blender render was performed locally.
