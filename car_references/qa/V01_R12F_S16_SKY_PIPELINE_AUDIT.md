# V01 R12F S16 sky audit and isolated glare candidate

## Decision and status

R12F's early low sky is being brightened a second time by the inherited Fog Glow compositor. The sky palette was fitted to final display RGB through AgX, then sent through an additive glare operation whose threshold is below much of that palette. Pure scalar calculations explain the actual low-sky RGB to within about one code value. This is a supported pipeline cause, not a speculative global exposure problem.

The late cloud mismatch has a separate cause. Source F329 contains thin, strongly aligned streaks. R12F has broad, weakly aligned clumps. Correct image packing does not make those shapes suitable. Raising the glare threshold will not repair F329's cloud morphology.

Root authorized an isolated S16 threshold change after receiving the scalar results. The candidate changes **only `coastal_atmosphere.py`**, and only the threshold on the rebuilt S16 scene's inherited Fog Glow node. `common.py`, palette, camera, sun emission, world/shader construction, cloud textures, materials, geometry and ground remain unchanged. No local Blender execution or rendering occurred.

**Status: candidate frozen for GitHub canaries F300/F309 and protected F329. No visual or motion PASS.** Existing cloud, ground, actor and other S16 defects remain open.

## Exact evidence

| Item | Identity |
|---|---|
| Actual run | `49172426522`, attempt 1 |
| Source commit | `eacd003392f800e54ec8855c2fa7242089518d54` |
| Actual frames | F300, F309, F329; 720×1280, Cycles CPU, 32 samples, 24 FPS |
| Reference | `VIDEO_01_REFERENCE.mp4`, 1080×1920, 24 FPS |
| Reference SHA256 | `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92` |
| F300 PNG SHA256 | `c1123ea316ac2fc7a1baee675f945c01cd79e7a5e364cb01d3cb7a502e7ce895` |
| F309 PNG SHA256 | `5008ad683336b4a25a1d1692051adac0bf3309c233eb4b7a7d8c947ac793a27b` |
| F329 PNG SHA256 | `a1f791c0b36f0147b2a36ded8a4cd1fea842ffbb87bed78cb898f49fa564c830` |

Source windows were inspected with VideoTool at 12.500000000, 12.875000000 and 13.708333333 seconds. The probe independently decodes zero-based frame numbers 300/309/329 from the private MP4 and requires exact decoded RGB equality with the existing source PNG witnesses. All three match. Native PNG SHA, dimensions, FPS and run identities match the supplied frame records.

The existing comparison board is `evidence/r12f/preview/R12F_COASTAL_NATIVE_COMPARE.jpg`; exact pairs are `PAIR_000300.jpg`, `PAIR_000309.jpg`, `PAIR_000329.jpg`. The JSON report records each native/source path and digest, provenance, ROI statistics and generated-image receipts.

`raw_beauty_sha256` in the job receipt means the pre-title beauty. It is **not** a pre-compositor or scene-linear AOV. There is no measured native pre-glare image in this evidence set; scalar predictions below must not be described as such.

## 1. Why the early sky washes out

`common.clear_scene()` selects AgX with Medium High Contrast, exposure 0, gamma 1, then routes Render Layers → Exposure → Fog Glow → Composite. Fog Glow is HIGH quality, size 7, threshold 1.7; Mix remains the Blender default 0. S16's display fade is 1.0 at all three inspected frames. The title is composited separately.

The exact Blender v4.3.2 implementation matters here:

- [GlareThresholdOperation](https://github.com/blender/blender/blob/v4.3.2/source/blender/compositor/operations/COM_GlareThresholdOperation.cc) subtracts the threshold from HSV Value, the largest RGB component. It does not threshold luminance.
- [MixGlareOperation](https://github.com/blender/blender/blob/v4.3.2/source/blender/compositor/operations/COM_MixOperation.cc) uses original input plus glare at Mix 0. This is the executable behavior behind the manual's less precise “50/50” wording.
- [GlareFogGlowOperation](https://github.com/blender/blender/blob/v4.3.2/source/blender/compositor/operations/COM_GlareFogGlowOperation.cc) convolves the thresholded field with a normalized kernel. Size 7 gives a 129×129 kernel on the HIGH-quality image.
- [Node initialization](https://github.com/blender/blender/blob/v4.3.2/source/blender/nodes/composite/nodes/node_composite_glare.cc) initializes Mix to 0.

For a locally constant positive RGB field `L`, the glare seed is `L × max(0, 1 − 1.7/max(L))`. A normalized convolution preserves that constant field. Mix 0 therefore produces:

`L_after = L × [1 + max(0, 1 − 1.7/max(L))]`.

At scene-linear peak values 5–7, this approaches 1.66–1.76 times the authored sky radiance before AgX. AgX then moves the warm sky toward white. The source palette already describes the observed broad brightness and glow, so this second broad addition is not part of the fitted target.

### Direct low-sky RGB comparison

All rectangles use the 1080×1920 reference coordinate system, `x=[500,580)`. Native medians use the corresponding 2/3 scale rectangles. These patches are outside actor, tree, title and car silhouettes. At the lower two rows the cloud horizon gate forces a neutral mask, hence early cloud multiplier `(0.67+1.27)/2 = 0.97`.

| Frame / Y rectangle | Exact source median | Actual R12F median | Palette ×0.97 + uniform Fog Glow → AgX | Same scalar field without sky-generated glare |
|---|---:|---:|---:|---:|
| F300 / 842–859 | 254 / 240 / 214 | 255 / 250 / 229 | 255.0 / 249.4 / 228.7 | 253.5 / 239.3 / 213.0 |
| F300 / 892–909 | 253 / 239 / 213 | 255 / 249 / 228 | 255.0 / 248.4 / 227.6 | 252.5 / 238.3 / 212.0 |
| F309 / 842–859 | 255 / 238 / 215 | 255 / 249 / 230 | 255.0 / 248.3 / 230.3 | 255.0 / 237.3 / 214.0 |
| F309 / 892–909 | 252 / 235 / 210 | 255 / 246 / 226 | 255.0 / 245.0 / 224.9 | 251.6 / 234.3 / 208.9 |

Across the forced-neutral low-sky rows, channel RMS against the actual image is 10.45 RGB8 for the unmodified palette versus 0.42 with the neutral cloud multiplier and the uniform-glow model at F300. At F309 it is 11.05 versus 0.69. This agreement is strong evidence for the mechanism. Remaining differences include finite-kernel convolution, varying palette between neighboring rows, antialiasing and bright geometry/sun spill.

The prediction is deliberately limited to these clear, nearly uniform regions. At upper cloudy ROIs, a neutral mask is not the true mask and the same scalar prediction should not be used to judge success. The JSON tags the rows and marks samples within 120 source pixels of the sun, so they can be excluded from clear-sky judgments.

## 2. Remapping and OCIO are not the principal low-sky error

The cache's OCIO config SHA256 is `6a072a5e34fb520a35ee858b3b46271504ddd325fc112d2a78a8be75ea333f56`. Its text equals the official [Blender v4.3.2 config](https://github.com/blender/blender/blob/v4.3.2/release/datafiles/colormanagement/config.ocio), disregarding only a final newline. The numerical transform explicitly applies the Medium High Contrast look once and the sRGB AgX display view once. The config's AgX display view does not independently name that contrast look.

The camera receipts and source files agree on the corrected fixed bearing/pitch and 28.02846995 mm lens. Centerline palette knots remapped from the old 43 mm camera return the intended source RGB through this OCIO transform: for example F309 y900 is 252/235/210 before the extra glare, and F329 y780 is 214/96/4. This rules out an altitude or look mismatch as the main explanation at those centerline knots. It does not prove every off-axis color, between-knot interpolation or entire world atmosphere correct.

The palette is a sparse display calibration. Some sampled bands contain real source cloud/sun variation; it is not a measured clear-atmosphere radiance field. That distinction must remain explicit when cloud structure is reworked.

## 3. Packing, color space and angular resolution

For both native F300 and F309, the generated Belfast scalar image has:

| Property | Before save and after reopen |
|---|---|
| Name | `S16 Belfast licensed cloud-detail scalar R12` |
| Dimensions / channels | 1024×512 / RGBA |
| Color space / alpha mode | Non-Color / STRAIGHT |
| Float buffer | false; authored byte scalar |
| Packed payload SHA256 | `31b3e490b66ce461da810f6e8bc7ef5f29d0fea84bf1cb56fa64d18bd0ed4ef1` |
| Decoded float32 SHA256 | `90da683c4f0634a0c9f43e0011a17e616fb88022fdfd9b0ae61b08144f5b9322` |
| Reopen comparison | Exact packed bytes and decoded pixels |

F329 has the same cloud provenance but no separate snapshot/reopen receipt. We do not extend the exact reopen proof to a nonexistent F329 snapshot.

The evidence contradicts an accidental pack/reopen gamma conversion or data loss for the tested snapshots. **There is an intentional sampling limit:** `local_cloud_detail()` averages the licensed 2048×1024 HDR down to 1024×512, then quantizes it to a byte mask. The native equirectangular footprint is approximately 6.1–8.4 image pixels per mask texel over the inspected sky. At final 1080 width it becomes 9.2–12.6 pixels per texel. The early un-downsampled 2K image is about 3.1–4.2 native pixels per texel. Linear filtering adds softness; packing preserved the already limited signal.

This does not mean that increasing resolution alone will solve F329. It will sharpen the current wrong clumps. It does mean that a later thin-cirrus asset must not be downsampled to the same 1K-wide scalar map. A retained 4K map is a reasonable starting candidate; 8K should be considered only if measured source streak widths and native canaries require it.

## 4. Cloud morphology: why the prior two approaches did not converge

Source F300/F309 has substantial broken upper cloud edges and thinner diagonal streaks lower down. Native early clouds are very soft and lack that upper-edge structure even where the palette falls below the glare threshold. Source F329 has long thin diagonal wisps; native F329 shows large rounded mottling.

The present late helper subtracts a broad, anisotropic Gaussian from log luminance, then maps residuals through a clamped `0.5 + residual/0.30` scalar. This removes some broad illumination from the photograph, but it does not create cirrus geometry. It also changes the remaining contrast and preserves whatever rounded structures exist in the selected Belfast sector. The current time transition crossfades two independent masks between about F314.45 and F326.15. It has no separate persistent high-cloud layer or measured cloud-height motion.

As a supporting descriptor, the probe measures unobstructed upper sky `[80,24,1000,250]` after resizing the source to the same 720×1280 sampling. It removes broad illumination and compares gradient orientation at three high-pass scales. At sigma16 pixels:

| Frame | Source / native gradient energy | Source / native orientation coherence | Source / native dominant tangent |
|---|---:|---:|---:|
| F300 | 3.493 / 0.157 | 0.332 / 0.371 | −32.2° / −10.3° |
| F309 | 7.464 / 0.204 | 0.268 / 0.255 | −34.1° / −13.9° |
| F329 | 0.671 / 0.560 | 0.798 / 0.147 | −16.7° / −77.7° |

The late source's strong alignment and native's weak alignment persist at sigma8 and sigma32. The native angle at low coherence is not a meaningful desired direction; it indicates a nearly isotropic field. The early gradient energy is much lower than the source. These descriptors support the visible diagnosis; they are not a perceptual score, 90% similarity estimate, or a cloud-type classifier.

### Proposed next method, not implemented in this candidate

1. Keep the glare isolation separate and first verify F300/F309. Do not compensate for its removal with a brighter sky or another global grade.
2. Treat the already visible thin streaks as a persistent higher layer. Use a suitably licensed cirrus source or an authored thin world-space layer with deterministic advection. Keep a separately advected broken lower layer for the early shot. Their motion, coverage and light response may change with the time lapse; avoid merely morphing unrelated photographs through a screen-wide blend.
3. Screen the already cached CC0 assets by actual streak width, empty-sky coverage and orientation coherence at the known camera angles before further asset requests. Existing Belfast/Cloud Layers/Evening Road/Industrial/Qwantani preview boards are research inputs; none is newly approved by this audit. If no existing sector contains suitable long thin wisps, select a different licensed cirrus asset instead of repeatedly sharpening or rotating the Belfast clumps.
4. Preserve scalar detail at adequate angular resolution and separate low-frequency atmospheric color from cloud optical contrast. Use a sparse, physically consistent wind direction/height model and absolute frame time. Do not derive a texture from source video pixels or paint an arbitrary screen-space correction map.
5. Inspect source/native at F300, F309, F316, F324 and F329, then all F293–332 at 24 FPS. Require persistent features to move coherently, both cloud layers to occupy plausible world directions, no crossfade popping, no new horizon band and no sun jump. Numeric descriptors only guide the candidate; actual motion decides acceptance.

This method change is a proposal awaiting root integration/authorization. No cloud source or palette was changed here.

## 5. Frozen threshold candidate and safeguards

Candidate file: `car_references/video01/coastal_atmosphere.py`.

SHA256: `962b0bf6b906d4c384e434522f8735be28720d5c5ef2fa1086640a25d0481bdd`.

`sky_glare_radiance_bound()` computes a global bound from every RGB component of every palette key. Palette time interpolation and altitude ColorRamp interpolation are convex. Cloud inputs are clamped to 0–1, and their maximum multiplier over the whole shot is 1.35. Camera sky strength remains 1.

`7.2423064 × 1.35 = 9.77711364 < 10`.

The selected threshold is rounded upward in steps of 0.5 with at least 0.1 headroom; for the current palette it is exactly 10. All 40 integer frames were also checked; their tighter maximum is 9.197729128 at F309. The global convex bound covers fractional time as well.

`_isolate_s16_sky_glare()` rejects frames outside 293–332, a changed/unclamped radiance maximum, or anything other than one inherited Fog Glow node. It changes only `node.threshold` and verifies that glare type, quality, size and Mix remain identical. `coastal_atmosphere.glare_isolation` records the prior/new threshold, bound, frame scope, protected settings and pending status. Subsequent shots rebuild the compositor through unchanged `common.clear_scene()`.

The solar emission remains 60 and the solar trajectory is unchanged. Increasing the threshold does reduce the sun's own thresholded glare seed from 58.3 to 50, about 14.2%; the disk emission is still 60. This is a known coupled compositor effect to inspect at F300/F309. F329's background is below both thresholds, but other bright pixels and halo spill could differ. **Do not claim full-frame F329 byte identity without an actual image.**

## Verification completed and remaining gates

- Both new Python sources compile without importing Blender.
- A pure extracted bound function verifies all palette values are finite/nonnegative and all integer-frame maxima are below 10.
- Pure contract checks verify the frame scope and changed radiance maximum are rejected.
- The old scene-builder AST is identical to the R12F builder after removing exactly the new glare call and diagnostic dictionary field. Existing solar state and ramp helpers are unchanged.
- Source frame decoded RGB identity, native SHA/dimensions/FPS/run, actual ROI medians, OCIO forward transforms and generated-image receipts are recorded in the JSON.

Remaining: execute the candidate on GitHub, verify receipt threshold 10 plus the bound and protected settings, inspect the exact 300/309 source/native low-sky patches and solar halo, and inspect 329 for preservation. Upper cloud structure, sunset cloud layer motion, final actors and all 40-frame real-time QA remain open. The candidate has not yet been rendered or visually passed.

## Reproducible numeric probe

`car_references/qa/probes/audit_r12f_s16_sky_pipeline.py` takes the actual R12F evidence folder, private reference MP4, pinned OCIO config and optional installed PyOpenColorIO runtime path. It only decodes existing media and computes scalar statistics. It never imports or executes Blender, and never produces a simulated beauty image.

The complete output is `car_references/qa/V01_R12F_S16_SKY_PIPELINE_AUDIT.json`. Inputs remain in their existing evidence/cache locations; the repo stores their hashes and measurements, not copied private video frames or HDR sources without their asset process.
