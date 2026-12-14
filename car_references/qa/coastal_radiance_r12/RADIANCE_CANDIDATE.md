# S16 isolated radiance candidate

**Ready for root integration and native canaries; no rendered candidate pixels
exist yet.** This revision changes only the camera-visible radiance transfer.
It preserves the current cloud fields and their motion so actual images can
test the proven colour/glow limitations before another morphology change.

## Actual evidence and choice of method

The starting evidence is Q run `49183610489`, commit
`6682b411b5e07eb15c18cf05691506623e4081b4`, frames300/309/329, as verified in
`qa/coastal_actual_r12/ACTUAL_Q_AUDIT.json` and
`ACTUAL_Q_REVIEW_AND_METHOD.md`. Those reports verify native PNG/receipt hashes,
archive CRCs, exact private source-frame witnesses and native image persistence.
They find no image-pack, Non-Color, resolution or reopen failure to explain the
sky appearance.

Actual Q has a small hard solar disc over a broad pale altitude band. Its
same-row blue tail is approximately220 atF300 and233 atF309, against source
205 and202. The old palette sampled the centreline through the observed halo,
then assigned that colour to every azimuth at the same altitude. Its angular
cloud transfer also multiplies all three colour channels by a single scalar,
which cannot reproduce the source's golden shadow and white cloud rim together.

The candidate therefore separates **clear-altitude colour**, a **local angular
halo around the existing sun direction**, and a **nonnegative RGB source
function for the existing lower-cloud field**. It reuses the verified
[Cloud Layers asset](https://polyhaven.com/a/cloud_layers) by Greg Zaal under
[Poly Haven's CC0 license](https://polyhaven.com/license), already locked at4K:

`1c2433a73ea245e376f0f57471938c3f2a713c3a6101ef962fa6022389ee7e6f`

No new download, asset rotation, opacity increase, reference texture, AI image,
world geometry or physical-light change is involved.

## 1. Local halo instead of a pale altitude strip

The first fit jointly identifies a constant scene-linear baseline and one
positive angular lobe from the existing source horizontal profiles. It excludes
the central19px where the native solar geometry matters, and fits through the
exact Blender4.3.2 AgX Medium High Contrast OCIO configuration. The fit fixes
the off-sun baseline and substantially improves the broad wings, but leaves a
specific residual near20–30px: the source has a compact shoulder as well as a
wider aureole. AtF309 the one-lobe blue prediction was about10RGB8 too low there.

The selected candidate keeps that baseline and fits **two positive angular
lobes**, a wide aureole and a compact shoulder, excluding the central16px.
Both use the same original solar direction and are added as camera-background
radiance. They are not additional solar objects. The preserved sphere remains
radius5.2m, emission60, on its original trajectory.

| Frame | Wide angular sigma | Compact angular sigma | Source-profile fit RMSE, RGB8 |
| --- | --- | --- | --- |
| 300 | 1.796° | 0.843° | 1.333 |
| 309 | 1.691° | 0.579° | 2.029 |

These widths describe the fitted radiance functions, not the sun's physical
diameter. The two-lobe fit has a coupled high-cloud/halo peak budget9.5. All
amplitudes are nonnegative. `HALO_PROFILE_MODEL.png` is a labelled scientific
profile chart, **not a candidate render**. The model excludes the native sphere,
Fog Glow, sampling and current cloud crossings; native images must still test
their combined result.

The baked halo is removed only from the implicated clear-palette knots:

| Frame | Original source-screen altitude knots replaced |
| --- | --- |
| 300 | y520 and610; one shared fixed-world altitude knot through the fitted solar-row baseline |
| 309 | y610,700,780 |

The four off-sun ROI measurements and their10th–90th percentile ranges are
recorded in `RADIANCE_CANDIDATE_PROOF.json`. Thin-cloud variation is reported as
uncertainty; it is not converted into a pixel mask. The matched850/900px knots
remain unchanged. All original F316/F324/F329 palette key values remain
unchanged, and time interpolation remains convex and continuous.

AfterF309, halo amplitude follows the **existing** solar-energy timing as a
declared inference. The helper does not edit that light. F316 is deliberately
not used to fit a new halo parameter: it is a holdout for the timing and the
glow near the car silhouette. No real-weather speed or physical atmospheric
scattering coefficient is claimed from these display observations.

## 2. RGB cloud source, unchanged cloud opacity and coordinates

Let `C` be the clear-altitude RGB, `H` the angular halo RGB, `Th=exp(-tau_high)`,
and `Mh=clamp(Th+(1-Th)*Sh,.65,1.35)` the existing high-cloud scalar transfer.
The candidate camera radiance is:

```text
(1-alpha_low) * (C*Mh + H*Th)
    + alpha_low * C * mix(shadow_RGB_ratio, bright_RGB_ratio, low_detail_G)
```

`alpha_low`, `tau_high`, `Sh` and `low_detail_G` are the exact existing native
optical channels. The low coverage ceiling stays.9. No source RGB coefficient
is used as a new opacity, birth/death factor, camera mask or per-frame texture.
The underlying fixed fields and compressed-time advection remain unchanged.

The RGB endpoint coefficients are fitted at a common altitude through the
pinned OCIO transform using the previously inspected bright/shadow patches.
Dense-cloud alpha.9 is only the **endpoint calibration condition**; it does not
force any native pixel to that coverage. The licensed field still determines
actual opacity and its local brightness fraction.

| Frame/class | Best old bounded scalar max-channel error | New RGB endpoint max-channel error |
| --- | --- | --- |
| 300 bright | 28.03RGB8 | <.001RGB8 |
| 300 golden shadow | 100.86RGB8 | <.001RGB8 |
| 309 bright | 18.11RGB8 | <.001RGB8 |
| 309 golden shadow | 109.01RGB8 | .024RGB8 |

This proves the required colour is representable; it does **not** claim the
licensed cloud silhouette occupies the same source pixel or has the same
coverage. Native canaries must determine whether the current bank shape becomes
adequate when its chromatic contrast is restored. Remaining source edge falloff
and the unchanged upper clear palette are also not certified by these four fits.

The early radiance regime is held throughF316, then interpolated with the
protected original dusk regime using one convex weight reaching zero atF329.
This is colour-transfer interpolation between observed early/gold and late/dusk
regimes, not cloud-opacity fading or reseeding. The existing scalar branch
contributes **zero** at weight1. At intermediate weights it contributes once,
with weights summing to1. AtF329–332 the helper adds no nodes and leaves the
original camera link exactly intact.

High-cloud layout is intentionally deferred. Its repeated parent/branch pattern
and unnatural gap hierarchy remain an open visual issue. Its current scalar
transfer and fields are retained here because Q's late colour is much closer
than its morphology, and the next render should isolate the radiance change.

## 3. New bound preserves threshold10

The old global scalar bound is not reused for the RGB method. The helper
computes a conservative interval envelope over156 time cells and211 altitude
cells. It bounds **all** legal optical-channel values and all directions in each
cell, rather than taking a maximum of sampled renders.

- Clear RGB/time interpolation is convex inside each cell, so endpoint colours
  bound the cell. Every palette key and altitude knot is included.
- Solar elevation/energy are monotonic within a time cell. The minimum possible
  angular separation bounds each positive halo lobe from above.
- The finite lower bank's origin/transport are affine. Distance between the ray
  circle and bank centre bounds its exponent, using
  `x^8+y^8 >= (x^2+y^2)^4/8`. Coverage can still take any value up to1.
- High-cloud radiance and halo transmission are coupled. With source ratio
  at most3.4, the high multiplier reaches1.35 at transmission.8541667. The
  bound is the larger of `C+H` and `1.35*C+.8541667*H`, rather than assuming
  both maximum scattering and perfect transmission at once.
- The final early/dusk blend is convex. Below the horizon clouds are absent;
  the altitude clamp and nearest nonnegative solar elevation supply the bound.

The resulting maximum is **9.7850899176** scene-linear HSV Value, including the
legacy branch. The existing Fog Glow threshold remains **10**, with at least
**.2149100824** headroom. The clear/halo background therefore does not re-enter
the earlier whole-sky bloom problem. The separately preserved emission60 solar
sphere still generates its existing native glow.

Five thousand independent random legal transfer inputs also remain within the
envelope. They are a sanity check, not the proof of the bound. The matched low
sky's pure clear-transfer difference is at most **.08284RGB8** at the checked
850/900px observations. F329's original branch is exact by construction.

## 4. Exact integration and resource contract

New production file:

`video01/coastal_radiance_refinement.py`

Root should call the helper **immediately after the existing S16 atmosphere
setup**, before any diagnostic receipt is assembled from scene properties:

```python
world = setup_coastal_atmosphere(common, progress)
receipt['coastal_radiance_refinement'] = refine_coastal_camera_radiance(frame, world)
```

The existing atmosphere function and old world/layer/palette files stay frozen.
It continues to construct the physical Nishita/SUN/solar sphere and native optical
images, and applies its original threshold10 guard. The new helper validates
those frozen source hashes, frame, active world, display transform, verified4K
source, original scalar input and the native `Is Camera Ray` gate.

It replaces only the camera-background colour link. A complete pre-existing
world-link comparison requires every other old link to remain exact. New nodes
only read existing optical sockets. A duplicate invocation is rejected. The
camera background strength remains1. The helper checks threshold10 against its
new RGB/halo bound and does not change the compositor.

No new image is generated or loaded. The same two native images must be present:

| Image | Dimensions | Existing encoded RGBA8 SHA-256 |
| --- | --- | --- |
| `S16 analytic cirrus optical depth 4K R12` | 4096×4096 | `4c25fe4d817e16321c6c550e87594acf06506ac0f292d8c14a53778bf798f84c` |
| `S16 licensed lower cloud field R12` | 4096×2048 | `cbe3245efe29b12e8171b913941af7e3d07db56ea551760ba378b9d1c5deea21` |

Their datablocks, dimensions, Non-Color interpretation and straight alpha remain
unchanged. The receipt carries the old native image provenance and exact expected
names; root should retain the already implemented packed-payload/decoded-pixel
save/reopen checks. No new resource-packing mechanism or source-frame texture
is needed.

The new scene property is `coastal_radiance_refinement_json`. The old atmosphere
receipt remains the historical input-builder receipt; its statement that its
palette RGB was preserved must not be misread as a claim that this later camera
transfer made no changes. The new receipt explicitly records the clear overrides,
positive RGB source parameters, halo timing inference and exact late no-op.

## 5. Native gates and limitations

First canaries are **F300,309,316,329**, preferably1080×1920 for the fine-cloud
comparison. Root may use a native build guard before beauty if needed; this
agent has not executed Blender or dispatched a render.

- **300:** warm off-sun background, compact-plus-broad halo, dense broken cloud
  colour, protected low sky and unchanged car/palm/light response.
- **309:** reduce the pale altitude strip; preserve one sun, shoulder softness,
  clear gaps and distinct white/gold cloud portions. Check for overbright rims.
- **316 holdout:** inferred halo attenuation, occlusion by the car and continuity
  of the lower bank. No new fitted colour endpoint is added for this frame.
- **329 protected:** exact original camera-radiance link, unchanged resource
  hashes, no new nodes; repeated cirrus hierarchy remains open.

Only after clear still progress, compare all40 frames293–332 at24FPS, including
the earlier293–299 and later324 bank-exit intervals. Check continuous world
transport, no atlas seams/popping, no extra halo/sun, no colour-regime jump and
unchanged environment contact anchors. Actor absence remains intentional at this
environment stage. No audio, actor, visual-similarity or final-video pass is claimed.

Reproduce the numerical calibration and evidence with
`audit_coastal_radiance_candidate.py`, optionally passing the documented
`--ocio-runtime`, `--ocio-config` and `--actual-q-audit` paths. It validates the
private source witnesses against the earlier exact decode audit, reproduces
sparse colour/profile fitting, checks bounds/continuity/protection and exports
the labelled profile chart. It never imports or runs Blender.
