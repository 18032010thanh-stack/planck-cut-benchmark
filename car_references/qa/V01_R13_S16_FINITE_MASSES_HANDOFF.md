# S16 finite cloud masses: frozen candidate for native review

**Status: candidate only. Native visual and motion acceptance are open.**
This is a change of the lower-cloud representation, with source-supported
weather evolution. It is not another HDR rotation, exposure increase, or opacity
increase applied to the former photographic coverage mask.

## Evidence and scope

The actual R13C native PNG and the existing pure forward calculation agreed to
about 0.2–1.3 RGB8 at the root's sparse witnesses. The native packing, optical
coordinates, and display transfer therefore did not explain the missing cloud
mass. At original F316 pixel (700,60), the former lower-cloud opacity was about
0.0045 even though the reference contains a dense amber cloud. The actual RGB
was approximately (196,158,127), compared with reference (150,68,8). Source
F300/F309 also contains connected sunlit and shaded cloud bodies absent from
that saturation-derived support.

The source video identity is
`f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`,
1080×1920 at 24 fps; frame numbers are zero based. Exact F300, F309, F310,
F316 and F329 were inspected through the video tool. The production module
stores sparse semantic centres, support diameters and optical parameters only.
No source video image, mask, crop, raster contour, or generated replacement
image is an input to production.

The source upper-sky contrast supports a change over the compressed weather
clock. Log-luma coarse contrast RMS, measured in a fixed region excluding the
caption and low solar disc, rises from 0.04424 at F309 to 0.07065 at F316,
remains 0.06641 at F320, then falls to 0.03316 at F324 and 0.02064 at F329.
Persistent cirrus contributes a nonzero late floor. These observations support
erosion of low cloud, but do not recover humidity or elapsed real weather time.
The scalar observations and exact method are retained in
`data/V01_R13_S16_SOURCE_COARSE_CLOUD_CONTRAST.json`.

## New representation

Fourteen semantic cloud body/cap pairs become a single finite world field.
Each pair has compact C2 Wendland support; the shaded cap attenuates its body's
sunlit optical moment. Geometry is inferred once in the existing lower-plane
world coordinates. It does not follow the camera or change shape separately
for each output frame.

The exact licensed CloudLayers4K HDR remains the only third-party texture.
Its saturation and local log-luminance residual modulate internal optical
density and the sunlit fraction. Density modulation is strictly positive,
between 0.65 and 1.35, so an empty photographic coverage pixel cannot erase an
authored mass. Fully shaded and fully sunlit endpoints are preserved. The
retained asset is the CC0 Greg Zaal/Poly Haven `cloud_layers` HDR, SHA256
`1c2433a73ea245e376f0f57471938c3f2a713c3a6101ef962fa6022389ee7e6f`.

The existing low-plane world velocity, finite bank and 0.9 opacity ceiling
remain. A positive optical-depth erosion law begins at output F318:

`remaining_depth = exp(-(max(0, frame-318)/4.6)^2)`.

This is the solution of a continuously increasing drying rate applied to
material optical depth. It is C1 at onset, never produces negative density,
and adds no cloud births or frame-image crossfades. It is an explicit weather
inference. Existing fast macro advection and slow internal feature tracks are
not proven to share one material identity; the full motion clip is mandatory.

The native low image stores `R = depth/(1+depth)` and bounded sunlit fraction
in G. The shader decodes R, applies the weather coefficient, computes
`coverage = 1-exp(-depth)`, then applies the unchanged bank and 0.9 ceiling.
Rational encoding avoids the irreversible saturation that would occur if a
fully opaque R8 value of 255 were used before late erosion.

The existing low image is replaced under its existing native name. No
additional generated-image slot is introduced. Image generation and packing
remain in background Blender on GitHub. The high cirrus field, sun, world
illumination of the car/palms, camera, geometry, color endpoints, gain and glare
threshold are outside this change.

## Integration

The new production module is `video01/coastal_cloud_masses_r13.py`.
The prepared integration patch is
`/workspace/scratch/402d7626200e/research/coastal/FINITE_MASS_INTEGRATION.patch`.
It changes only `layered_cloud_refinement.py` and
`coastal_radiance_refinement.py`; it passed `git apply --check` before handoff.
The patch was prepared without editing those shared source files.

The existing `build_low_image(asset_root, source_contract)` API delegates to
the new module. The exact reviewed 4K contract is required. `cloud_state`
includes the continuous weather state; the low native node chain decodes
rational R8 depth. Both the layered builder and the radiance helper call
`validate_native_low_chain`, which fails closed on changed image provenance,
source texture/channel binding, rational decoder, weather coefficient,
exponential transmission, finite-bank product or opacity ceiling.

The radiance helper's existing
`field_coordinates_support_advection_opacity_unchanged` key remains true with
an explicit scope: this helper preserves its incoming finite-mass field.
The source pin set adds the new mass module and pins the changed layer module.
No existing native audit key or threshold is relaxed. The older global bound
description is clarified to state that it uses the same optical channel
ranges and bank.

Frozen SHA256 values before parent integration:

| File | SHA256 |
| --- | --- |
| New mass module | `16e3d883e1290b3f69e61caccb9ede399cf3823434392455127eb5a709bdb07f` |
| Layer module after prepared patch | `6b782881814f575287ccedfd5738369fc6a88698b7325ca9c2b8f4f2f87320fb` |
| Radiance module after prepared patch | `22da8bd063e468ef5b6888975ad356407be741533b376a85844d7d1d7cd86af4` |

Run the pure guard after applying the patch:

```bash
python car_references/qa/probes/audit_s16_finite_masses_r13.py
```

The report is `V01_R13_S16_FINITE_MASSES_NUMERIC.json`. Its layer-module SHA
records the source actually imported when the report was produced; parent
integration should regenerate it for the final commit.

## Numeric results and limits

The global analytical raw-depth bound uses the convex maximum of
`body*exp(-3.5*cap)+cap` for body/cap in [0,1]. With all strengths summed,
including maximum licensed density modulation, its quantized R8 bound is 252,
below the singular value 255. The native image builder independently checks
that condition on actual generated pixels.

The existing conservative radiance interval remains **9.785089917607213 < 10**.
It already permits any legal low alpha/source fraction in the unchanged
finite bank. Positive weather erosion only decreases optical depth. This is
an interval proof, not a sampled render maximum. The high-cirrus constants,
functions and representative high states retain semantic contract SHA256
`0f43f5e963db0a4ecb7e9fa1f1c728bdaa80156b1ef9394f71fd49e0fb4b4204`.

Neutral-detail point witnesses establish that the new representation can
occupy previously missing support; they do not prove image conformity:

| Frame / original pixel | New low alpha | Sunlit fraction |
| --- | ---: | ---: |
| F300 (425,60) | 0.8900 | 1.0000 |
| F300 (562,60) | 0.8906 | 0.0000 |
| F309 (566,120) | 0.8874 | 1.0000 |
| F309 (638,120) | 0.8958 | 0.0000 |
| F316 (700,60) | 0.7829 | 0.0150 |
| F316 (500,120) | 0.7215 | 1.0000 |
| F329 (1000,100) | 0.0034 | 1.0000 |

The F329 sampled upper-sky maximum alpha is about 0.011. The sampled protected
horizon has zero new macro opacity across F293–332. The new native graph
guard has been compiled but can execute only on GitHub, so native binding and
saved-scene reopen remain pending.

F316 color representability is a separate open issue. With current color
endpoints, the best permitted alpha/source mixture at (700,60) still has
approximately 10.7 RGB8 RMS error. Some clear-sky samples are too bright even
without clouds. This candidate does not claim to solve those errors by
adding opacity. The F316 (500,120) lit witness may also become too strong;
actual native images must determine whether the sparse body/cap support is
acceptable before another parameter change.

## Native review gates

Render **F300, F316 and F329** as the first canaries, at the exact source
timestamps. Inspect connected cloud mass and its lit/shaded transitions,
avoid circular blob/bright-ring appearance, compare support at the witnesses,
and check the whole sky as well as car/palms and horizon. Require the actual
new native provenance, R8 decode/weather binding guard and saved-scene image
reopen evidence. A successful render is not visual acceptance.

After those stills, render the contiguous **F293–F332 at 24 fps**. Review macro
advection, internal density movement and erosion against the source. Any
perceptible disappearance, repeated shapes, wrong diagonal motion, or loss of
the F329 cirrus is an open defect. Do not perform more numeric shape fitting
before the native evidence. No local Blender render, dispatch or public push
was performed by this agent.
