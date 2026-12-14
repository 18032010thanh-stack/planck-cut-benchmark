# R12 lookout sky — bounded candidate, native review pending

**Status:** source and numerical candidate only. No local Blender execution,
beauty rendering, quality PASS, or motion PASS. Root owns integration and the
GitHub canaries. This work changes only the last camera-visible sky branch.

## Evidence and root cause

The supplied reference is the exact 623-frame, 1080×1920, 24 FPS input with
SHA256 `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`.
Actual H evidence is run `49174104829`, commit
`32db8c57e7504fdb5ba210d3fb77ad794262f3d9`, 540×960 Cycles CPU, 24 samples.
The probe checks receipt/source identity, PNG SHA, dimensions and FPS. The
reference frames used for statistics are decoded directly from the MP4.
Source pixels are not written into the repository or used as an asset.

The important graph is not just `golden_camera_sky.py`:

| Context | Existing final visible branch | Consequence |
|---|---|---|
| S01 | `opening_atmosphere.refine_opening_atmosphere` | Its measured moving-camera clear/halo field is preserved. Existing ±3.5% HDR modulation cannot reproduce the observed small warm clouds. |
| S02/S03/S05/S07 | `golden_camera_sky.refine_golden_camera_sky` | Absolute capped HDR luminance is being treated as cloud opacity. The selected Kloofendal field contains large masses and a broad positive floor. The visible blue is too pale. |
| S04/S06 | `portrait_lookout_refinement._refine_sky`, then `lookout_phone_bundle.preserve_camera_sky` | Existing clear RGB already agrees closely with the source. These contexts are exact no-ops. |
| S17/S18 | Golden branch, modified by `photo_return_refinement` | The retained physical SUN and visible solar direction differ from earlier shots. The old halo is too broad. A separate optical camera defect also remains. |

A numerical reconstruction of the *old* Kloofendal/rotation1.25/luma-threshold/
AgX path matches 14 actual H RGB samples from F32/F52 with **MAE 0.351 RGB8**.
For example, F52 (90,90) predicts approximately 134/152/165 and the actual H
median is 134/153/166. F32 (100,420) predicts 157/165/169 and actual H is
157/165/169. This verifies the world ray convention, environment UV sign,
source texture, and color interpretation to useful accuracy. It supports a
morphology/palette diagnosis; it does not suggest a missing image-pack fix.

The reference has disconnected small warm cloud groups, clear blue intervals,
and thin finite ribbons. H instead shows large smooth grey/white clouds and
too much pale sky. S01 loses most cloud detail; S07 and return also have an
overwide warm halo. Ambiguous vertical streaks can be film finishing, so they
are deliberately not baked into a static world cloud field.

## Candidate method

`video01/lookout_sky_refinement.py` installs one final `Is Camera Ray` surface
wrapper. Its non-camera input is the exact previous Surface source. Existing
world Volume, all old world-node values/links except the replaced Surface
connection, SUN/lights, camera optics/DOF, objects, color management and
materials are preserved. Runtime before/after fingerprints fail if protected
state changes. These guards still require their first native execution.

The new scalar atlas derives cloud shapes from the already verified, licensed
CloudLayers4K HDR. Fifteen connected components are isolated by fixed seeds,
with padded zero borders. Horizon/photograph color and neighboring unrelated
clouds cannot enter a component. Longitude is corrected by cos(latitude),
then each component's actual angular principal axes are measured. Placement
uses a uniform angular scale and a fixed world orientation; large puffs are
not stretched into thin ribbons.

The early field contains 57 sparse cloud groups and eight authored finite
ribbons. S01/F0 and S01/F14 use different visible sectors of this same world
field. The return field contains 16 cloud groups and remains fixed through
S17/S18. The separate epochs bracket the intervening sequence/time-lapse;
neither real elapsed weather time nor wind speed is inferred. There is no
per-frame mask, spawning, fading, camera parenting, random rotation search,
or use of reference silhouettes as texture data.

Ribbons have finite smoothly tapered support, curved strands and varying
density. S03's larger ribbon body uses a naturally elongated licensed cloud
with a separate thin tail. Every epoch is one reusable 4096×2048 scalar image,
constructed only in background Blender on GitHub Actions. The pure numerical
encoding takes roughly eight seconds for the early field and two for return on
the analysis host; this is not a runner performance guarantee.

The image has these explicit semantics:

| Channel | Meaning | Range |
|---|---|---|
| R | Covering fraction, alpha | 0–1 |
| G | Alpha-weighted cloud source-function fraction | 0.65×alpha to alpha before byte encoding |
| B | Reserved zero | 0 |
| A | Storage alpha | 1 |

It is `Non-Color`, byte RGBA, `STRAIGHT`, packed, with linear environment
interpolation. The radiance transfer is
`(1-alpha)*clear_base + moment*cloud_RGB(altitude) + foreground_solar_halo`.
The halo remains in front of the distant cloud layer, as in the earlier golden
branch's add-after-cloud mixing. The separate native atmospheric volume is
unchanged. Cloud source RGB is warm and bounded; it is not sampled from the
reference or copied from the original photograph.

## Photometric evidence and limits

The clear field has a low-parameter exponential altitude profile and one
directional halo with altitude attenuation. It uses the **actual retained
physical SUN direction**, never a camera-following sun. Twenty-six sparse
clear observations at F32/52/101/137 yield a scalar OCIO fit MAE of **3.03 RGB8**;
the corresponding H samples have MAE **26.68 RGB8**. Current candidate cloud
alpha is below 0.02 at all these clear sample points. These are sparse color
predictions, not rendered improvement or perceptual similarity scores.

S01's inherited clear radiance is preserved numerically to below 1e-12 over
the explicit probe directions. S04/S06 return before adding nodes or images.
Their sampled clear blue differences are generally around 1–3 RGB8 levels;
the native guard canaries F82/F114 remain required because integration can
still affect a scene outside this helper.

F343 is a held-out context for the shared early profile: its residual MAE is
18.12 RGB8. A fixed return-only halo amplitude/power adjustment reduces the
five sampled residuals to 7.40 RGB8; it is a candidate calibration, not a
validated return result. Later return frames are further limited by the
inherited camera defect described below. Neither exposure nor world lighting
is changed to hide that defect.

Coverage tables in `V01_R12_LOOKOUT_SKY_NUMERIC_AUDIT.json` compare the old
analytic luma mask and the new alpha field at the same rays. For example, the
old numeric mask exceeds 0.10 over about 81.0% of the selected F32 sky strip;
the new field is about 9.5%. At F52 the respective values are about 37.3% and
11.5%. These are **mask-support diagnostics** with different constructions,
not image similarity. The separately reported reference/native warm-detail
highpass statistics are not alpha estimates and must not be conflated with
optical depth or cloud coverage ground truth.

The scalar OCIO probe excludes finite glare convolution, scene volume,
finite-depth-of-field sampling, denoising and auxiliary-phone capture. The
native canaries must judge actual color and morphology. This candidate does
not change the inherited physical sky seen by reflections and illumination.

## Licensed resource and persistence gate

Source: Greg Zaal, **Cloud Layers**, CC0-1.0,
<https://polyhaven.com/a/cloud_layers>.
Official file:
<https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/cloud_layers_4k.hdr>.

The asset was verified on GitHub run `49179572027`: 27,763,254 bytes,
4096×2048; MD5 `c93c30e5984e723157c411f32fc9c3e5`; SHA256
`1c2433a73ea245e376f0f57471938c3f2a713c3a6101ef962fa6022389ee7e6f`.
No new download or asset-manifest mutation is part of this candidate.

Expected generated image names:

- `Lookout early world cloud coverage and source moment R12`
- `Lookout return world cloud coverage and source moment R12`

The native proof records source SHA, recipe SHA, actual encoded RGBA SHA,
actual packed-image SHA, component identity and actual native source colorspace.
Root must pass `expected_native_generated_images` to the existing generated
image resource guard so exact decoded float32 identity is checked across
save/reopen even if Blender serializes a generated image as FILE.

The numeric atlas hashes in the audit are **not native Blender hashes**.
RGBE integer/midpoint decoder convention changes the edge population by about
0.5–2.4% among the isolated components. Both conventions preserve zero crop
borders and valid seeds in the tested asset. The native build must establish
its actual deterministic hashes; no hash or tolerance is fabricated here.

## Integration and scope

Root hook, after all opening/portrait/return sky overrides:

```python
from .lookout_sky_refinement import refine_lookout_camera_sky
receipt['lookout_camera_sky'] = refine_lookout_camera_sky(frame, shot, cam, C.ASSETS)
```

Call only for permitted lookout contexts. Register scene-owned property
`lookout_sky_refinement_json` and include the returned
`expected_native_generated_images` in the driver's existing native resource
check. S04/S06 are accepted as explicit no-ops. S08/S16 are rejected by the
scope guard and require no call.

S07's outgoing shot7 component F144–151 is permitted; the actual shot8 build
remains untouched. Root explicitly extended the return context through F392
to avoid a sky reset at F387. No environment, phone, camera, common lighting,
S08, S16, or original golden/opening module was edited for this candidate.

Primary canaries: **F0/F14/F32/F52/F82/F114/F137**. Then inspect the affected
lookout shots at native 24 FPS. Protected F82/F114 must retain their exact
sky behavior. Return F343/F386/F387/F392 should be reviewed with the separate
camera correction, including independent phone capture and transition behavior.

## Return camera defect, separate scope

Three static source landmarks from F360 to F370 fit a common zoom of
**0.910672** around principal point **(538.22, 964.88)** with RMS residual
**0.289 px** at 1080×1920. The cloud patch alone has NCC0.997 and local scale
0.92; two independent palm patches have NCC0.933/0.959 and scale0.90.
F360→F382 cloud NCC0.996 gives scale0.81, also consistent with zooming around
the image center. Palm tracks obscured by the title at F382 are invalid and
excluded. This is optical zoom evidence, not sky advection or a moving sun.

The inherited `photo_return_refinement.camera_pose` holds pose/lens from F357
with a 41mm lens. The source continues zooming out. A static world sky cannot
repair that by changing color, moving clouds, or sampling a different mask.
The separate camera helper is the next task; neither the common return module
nor phone/actor geometry has been edited here.

## Reproduction

Run `qa/probes/audit_lookout_sky_numeric.py` with the verified reference MP4,
H evidence directory, existing official Blender4.3.2 OCIO config/runtime,
and the existing Kloofendal2K cache via `--old-hdr` when it is not in assets.
The output records exact input/source hashes, baseline render receipts,
scalar color checks, mask support, source-component extraction, atlas recipes,
encoding bounds, protected module hashes and unresolved native gates.
`lookout_sky_r12/NUMERIC_MASK_CANARY_BOARD.png` contains only authored/licensed
grayscale scalar masks, visibly labeled **NOT A RENDER**.
