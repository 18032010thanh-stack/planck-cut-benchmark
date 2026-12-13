# V01 R12 — S16 two-layer cloud structure candidate

**Status: SOURCE CANDIDATE READY FOR GITHUB CONSTRUCTION/CANARY; NO VISUAL OR MOTION PASS.**

This is an independent replacement cloud module. `coastal_atmosphere.py`, `common.py`, the palette, the actual sun, physical sky illumination, camera, vehicle and ground remain outside this change. No local Blender was invoked. No AI image or source-video pixel becomes a material or mask. The 4K analytic atlas and licensed lower-cloud derivative are generated only by native Blender on GitHub Actions.

## 1. Findings that determine the replacement

The source F293–332 shows a broken lower cloud bank passing toward the upper right while long, thin high wisps remain visible throughout the shot. The old implementation rotates unrelated CloudLayers and Belfast fields, then crossfades them during F314.45–326.15. More resolution or another rotation of that late puff field does not produce a persistent cirrus layer.

Six cached licensed HDRs were screened in 72 fixed yaw sectors each, using the corrected S16 camera. The upper F329 reference descriptor is approximately coherence **0.798**, tangent **−16.7°**, normalized frequency energy **0.0542**. No screened sector has all three properties. The actual licensed crops were also inspected: the best available Evening Road/Belfast/CloudLayers regions remain broad stratus, vague illumination or rounded lower clouds. No additional uninspected asset was selected for high clouds.

The reference's measured upper cirrus widths are **8.82 / 13.02 / 19.61 source pixels** (10th/50th/90th percentiles), or **0.260 / 0.381 / 0.581 degrees**, using half-prominence profiles normal to the observed direction. These scalar measurements constrain the field. They are not texture pixels.

A first analytic version had coherence near 0.99 and was rejected as excessively straight. Longitudinal density variation reduced that defect. A second, signed cross-section profile created a bright razor edge: coherence 0.899, angle −19.46°, median scalar peak width 5.16 pixels. That version was also rejected before rendering. The current version uses soft whole cores plus connected bright/dark fall-streak fibres, all sharing their parent's transport. Its signed scalar descriptor is **0.827 / −16.99° / 0.0643**. Optical-opacity coherence is 0.809. These are useful construction checks, not a perceptual similarity score or native render proof.

## 2. Two world fields, continuous advection

`layered_cloud_refinement.cloud_state(frame)` accepts every finite subframe in F293–332. It returns the fixed world axes, inferred heights, world-plane offsets and camera origin. A ray intersects each horizontal cloud plane using:

`q_xy = camera_xy/H + (1-camera_z/H) * ray_xy/ray_z - velocity_over_H * (frame-reference_frame)`.

The high layer consists of 58 authored, deterministic curved/tapered filament families. The image stores optical depth and a sunlit optical-depth moment in a fixed physical plane. The lower layer reuses the hash-locked CC0 CloudLayers photograph as scalar coverage and local lighting structure inside one finite weather-bank envelope. The envelope and texture use exactly the same transported coordinates. It does not spawn or fade by frame. Neither layer is a camera-facing image card.

The basis, lens and roll of the actual camera are constant during S16. Its small translation contributes at most **0.001031 source pixel/frame** at an inferred 2 km layer and **0.000246 pixel/frame** at an inferred 8 km layer. These contributions were removed before freezing the two advection constants.

| Source track group | Matches / pairs | Observed median image displacement per output frame | Camera-corrected XY/H displacement |
| --- | --- | --- | --- |
| Early fast right/up mode, used for lower bank | 10 / 7 | +37.26 / −6.82 px | −0.050492406 / +0.012372943 |
| Early slower alternative, retained as uncertainty | 33 / 7 | +21.31 / +5.59 px | −0.026488966 / −0.018692882 |
| Late wisps, used with an aperture-ambiguity flag | 25 / 4 | +8.65 / −2.05 px | −0.009798235 / +0.003547686 |

The early fast mode agrees with the visible bank moving right/up out of view; the second mode remains real contradictory/ambiguous evidence and is not hidden. Long thin streaks constrain displacement normal to their orientation more strongly than displacement along them. Therefore a 24 FPS native motion comparison remains mandatory.

**Time scale:** these displacements are per output frame of the observed compressed sky time lapse. The real elapsed meteorological time, real cloud heights and true wind speed in metres/second are not measured. Interpreting one output frame as 1/24 second of real weather would be physically unreasonable. The heights are projection scales, not a weather reconstruction claim.

A fixed high material point transported with the layer retains its optical state across seven integer/fractional times with maximum numeric error **3.43e−15**. No per-frame seed, birth/death, sky rotation or opacity crossfade is used.

## 3. Lower-bank region selection and genuine clear gaps

Keeping the old 2.10 rad sector under the new transport covered 96.5% of the upper F300 sample with lower opacity greater than 0.2. That would recreate a sheet, so it was rejected before a native render. A systematic scan of all 72 yaw sectors, with three bounded bank supports, selected **fixed yaw 0°**. Its photographed source crop contains separate cumulus masses and large blue gaps. The bank support remains fixed at R/F=(0.35,1.75), with half widths (0.90,0.65), in units of layer height. There is no changing yaw.

The coverage targets used to rank sectors are visual estimates of broken-bank extent, not an asserted exact segmentation of the source. The whole scan and original licensed crop board are retained under `qa/data` and `qa/evidence`. This candidate does not reuse reference silhouettes.

| Frame | High opacity >0.01 in upper ROI | Lower opacity >0.2 | Mean lower opacity | Final multiplier at upper bound |
| --- | --- | --- | --- | --- |
| 293 | 34.303% | 24.558% | 0.131262 | 12.534% |
| 300 | 33.373% | 41.559% | 0.206711 | 13.103% |
| 309 | 31.964% | 53.073% | 0.218223 | 11.274% |
| 316 | 30.525% | 29.085% | 0.112004 | 4.648% |
| 324 | 29.205% | 0.420% | 0.003851 | 0.060% |
| 329 | 27.976% | 0.000% | 0.000006 | 0.060% |
| 332 | 27.376% | 0.000% | 0.000001 | 0.060% |

The upper ROI is source [80,24,1000,250]. The high field persists through the shot; the lower bank moves out continuously. These are point statistics and still do not prove natural motion. Sampled CloudLayers elevations remain above 17.59°; a separate 12°–20° hemisphere gate removes photographed horizon/land. The selected original crop has no solar disc. The live scene retains its one existing emissive sun.

## 4. Optical semantics and the unresolved colour limitation

The scalar transfer preserves clear sky exactly at multiplier 1. It retains both bright and dark cloud contributions:

`M_high = exp(-tau_high) + (1-exp(-tau_high))*S_high`

`M = clamp((1-alpha_low)*M_high + alpha_low*S_low, 0.65, 1.35)`.

High source-function range is conservatively [0.10,3.40]. Its actual core/branch fractions are bounded inside that interval. Low source-function range is [0.15,2.20]. Low opacity is [0,0.90], hence low optical depth is [0,ln(10)]. The coefficients are inferred artistic radiative-transfer parameters, not a measured microphysical cloud model. The neutral clear value follows the meaning of zero cloud optical depth; it is not a claim that every upper clear-sky pixel already matches the fixed palette.

The source has large spectral differences between clear sky, white cloud and brown/orange cloud shadows. The following visually inspected 9×9 source patches use the same y within each frame. Y′ is a display-RGB weighted statistic, not scene-linear radiance. The final column is the maximum-channel error after fitting the best allowed scalar to the unchanged palette through the exact pinned OCIO view; it quantifies the limitation of this candidate's scalar method.

| Frame | Observed class | Centre px | Median RGB8 | Y′ | Hue degrees | HSV saturation | Best bounded scalar max RGB error |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 300 | clear | [200, 60] | 213/192/168 | 194.73 | 32.00 | 0.2113 | 2.29 |
| 300 | bright_cloud | [425, 60] | 230/223/218 | 224.13 | 25.00 | 0.0522 | 27.29 |
| 300 | dark_cloud | [562, 60] | 191/130/51 | 137.26 | 33.86 | 0.7330 | 100.89 |
| 309 | clear | [80, 120] | 184/151/110 | 155.06 | 33.24 | 0.4022 | 14.11 |
| 309 | bright_cloud | [566, 120] | 212/196/180 | 198.25 | 30.00 | 0.1509 | 18.08 |
| 309 | dark_cloud | [638, 120] | 178/103/4 | 111.80 | 34.14 | 0.9775 | 109.63 |
| 329 | clear | [350, 135] | 110/108/143 | 110.95 | 243.43 | 0.2448 | 2.36 |
| 329 | bright_cloud | [700, 135] | 133/130/154 | 132.37 | 247.50 | 0.1558 | 4.59 |
| 329 | dark_cloud | [825, 135] | 107/105/130 | 107.23 | 244.80 | 0.1923 | 3.63 |

Thus scalar modulation cannot recreate the extreme early shadow colours or all desaturated white-cloud edges. Upper F309 clear sky also remains too bright/weakly saturated in the unchanged palette. At late F329 the same scalar model has substantially smaller colour residuals. The lower cloud scalar is at its upper clamp in approximately 11–13% of the early upper ROI; inspect for flattened highlights in native images. These are **open visual risks**, not hidden successes. Do not change the palette or raise glare merely to hide them. If native structure is acceptable, colour-dependent cloud scattering/attenuation and any independently confirmed clear-sky palette error require a separate, evidenced candidate.

The global conservative camera-sky bound remains:

`max(palette RGB) * max(M) = 7.2423064 * 1.35 = 9.77711364 < 10`.

A 30,613-combination numeric transfer grid verifies the final [0.65,1.35] bound and exact neutral value. Convex palette interpolation preserves the bound at all frames, subframes and altitudes. The frozen S16 glare threshold stays 10; the sun's emission stays 60. No compositor setting is changed by this module.

## 5. Native image identity, resolution and portability

The high native image name is exactly **`S16 analytic cirrus optical depth 4K R12`**, 4096×4096, RGBA8, Non-Color, straight alpha, view-as-render false. R stores tau/0.8; G stores sunlit optical-depth moment/0.8; B=0; A=1. Its padded physical domain is U=[−6.85,1.65], V=[0.35,10.7]. All strand supports fit strictly inside it. Sparse construction agrees with the dense analytic field at 1,740 focused test points to **6.61e−11**. The native builder checks the entire actual atlas maximum before encoding; 26,622 focused analysis samples observe maximum tau 0.2801 against the 0.8 encoding ceiling.

The byte encoding half-step in tau is 0.0015686. Isolated sample quantization changes the scalar multiplier by at most 0.00649 in the probe. Native bilinear filtering/reopening still need actual proof. Near the upper source sky the new atlas footprint is approximately **1.0–2.0 final pixels/texel**, versus roughly 9–13 final pixels/texel for the old 1K late panorama. The field has not simply upsampled the former puff mask.

The lower native image name is exactly **`S16 licensed lower cloud field R12`**, using the native source dimensions (currently 2048×1024), the same byte/Non-Color/straight-alpha contract, and packed scalar data. Both masks are built only inside background Blender with `GITHUB_ACTIONS=true`. The high image is reused across frames after its complete recipe and module identity match; lower reuse also checks its exact source contract. Packed images survive the existing `common.clear_scene` path. A stale/different contract fails rather than silently reusing old pixels.

The builder records actual encoded RGBA8 SHA256, actual packed-image SHA256, recipe SHA256, module SHA256, source SHA256/rights and exact image names. No native image SHA is claimed before a runner constructs it. Add **both** expected names to the existing `coastal_atmosphere.expected_native_generated_images` metadata so `render_job.py` requires byte-backed decoded-float32 identity before and after saving/reopening the actual .blend. Do not bypass that guard. A packed-resource PASS only verifies portability.

A high RGBA8 buffer uses 64 MiB; the temporary float32 RGBA upload uses 256 MiB. Construction uses bounded strand rectangles instead of evaluating every strand across the full atlas. The default locked CloudLayers 2K remains usable. GitHub run49179572027 has now verified the official 4K asset; the helper exposes its locked `CLOUD_LAYERS_4K` contract for explicit use after the root integrates the asset manifest. Optional 4K requires an explicit verified contract including path, exact dimensions, bytes and SHA256; the helper never silently chooses an unverified file.

## 6. Integration contract — replace, do not layer over the old chain

Within `setup_coastal_atmosphere`, preserve palette creation/remapped altitude input. Import only `remap_palette_altitudes` from the older cloud helper. Remove the old `build_late_cloud_image` call and the **entire** `cloud_masks` / rotating two-env loop / `cloud_mix` / `cloud_value` / old `radiance` block.

Use:

```python
from .layered_cloud_refinement import build_layer_nodes
layers = build_layer_nodes(n, l, coords.outputs['Generated'],
                           state['frame'], common.ASSETS)
radiance = layers['radiance_node']
l.new(layers['radiance_multiplier'], shaped.inputs[2])
```

Keep the unchanged altitude ramp connected to `shaped.inputs[1]`, the unchanged MULTIPLY factor=1 and the camera background strength=1. The existing `_isolate_s16_sky_glare(..., radiance)` guard accepts the returned final clamped MapRange (`To Max=1.35`). Leave physical Nishita/ambient, directional light, solar sphere and all scene geometry intact.

Replace the old metadata with `cloud_layer_provenance=layers['proof']` and `expected_native_generated_images=layers['proof']['expected_native_generated_images']`. Remove the former expected Belfast image and obsolete claims about early/late mixing. Pass an explicit verified 4K `source_contract` only when the asset lock is committed; otherwise use the valid 2K default. The optional call is `build_layer_nodes(..., source_contract=CLOUD_LAYERS_4K)` after importing that constant and committing the corresponding asset entry. No render-request or workflow change is part of this helper.

Returned values:

| Key | Exact meaning |
| --- | --- |
| `radiance_multiplier` | Socket: final scalar clamped [0.65,1.35], neutral clear value 1 |
| `radiance_node` | Final `ShaderNodeMapRange`, clamp true, matching glare guard input contract |
| `high_tau` | Socket: nonnegative decoded optical depth, below the encoding ceiling 0.8 |
| `low_tau` | Socket: −ln(1−alpha_low), range [0,ln(10)] |
| `proof` | JSON-safe state, provenance, bounds and exact expected native image names |

`cloud_state`, `plane_coordinates`, `high_optical_state` and `radiance_multiplier` are pure numeric APIs for analysis. Importing the helper does not import Blender or generate any image. Native build helpers are guarded separately.

## 7. Required next evidence

Run native construction/save/reopen first, followed by same-frame canaries **F300, F309 and F329**. F316 and F324 are the lower-bank exit witnesses; include them as stills if useful, or verify them in the required full **F293–332, 40-frame, 24 FPS** motion sequence. Compare actual source and native at identical timestamps and at normal playback speed. Use final-resolution checks before accepting the thin streak width; a diagnostic lower-resolution animation is motion evidence only.

Check for: low-cloud scale and gaps, persistent high wisps, absence of straight stripe patterns, retained bright/dark structure, exact single sun, zero old Belfast/cloud-mix contribution, bank exit without popping, atlas clipping or texture shimmer, haze without overexposure, and the early colour residuals listed above. No status in this note accepts the environment, motion, characters or video.

## 8. Evidence and rights

- `V01_R12_S16_LAYERED_CLOUD_CANDIDATE.json`: complete numeric output, source ROI scalars, exact source image digests, source tracks, camera removal, all-frame point coverage, bounds and known limitations.
- `probes/audit_s16_layered_cloud_candidate.py`: reproducible numeric probe; no Blender invocation and no candidate image generation.
- `data/V01_S16_CIRRUS_FIELD_PROTOTYPES.json`: initial and rejected analytic field descriptors, including the overly straight variant.
- `data/V01_S16_EXISTING_HDR_SECTOR_SCAN.json`: all 432 initial fixed sectors from six existing licensed assets.
- `data/V01_S16_LOWER_BANK_SECTOR_SCAN.json`: 72 sectors × three bounded supports, prior to the negligible final camera-motion correction.
- `evidence/V01_S16_LICENSED_CLOUDLAYERS_SECTORS.jpg`: licensed source-asset crops for inspection; pixel aspect preserved. This is not a candidate render or source-video texture.
- Source video SHA256: `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`; exact private witnesses inherit the prior R12F decode audit. Reference pixels are not published as assets.
- CloudLayers official source: https://polyhaven.com/a/cloud_layers ; CC0 terms: https://polyhaven.com/license . 2K source SHA256: `66f8fbaf7452c332d05ce607e2c785a2f99578e2b3a095a11cfe9fde7e82c275` (6,985,914 bytes).
- Verified optional official 4K URL: https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/cloud_layers_4k.hdr . Cached official metadata says 27,763,254 bytes / MD5 `c93c30e5984e723157c411f32fc9c3e5`. GitHub run `49179572027` and an independent local byte read both establish SHA256 `1c2433a73ea245e376f0f57471938c3f2a713c3a6101ef962fa6022389ee7e6f`, the exact byte count and matching MD5. Its receipt is retained in `data/V01_S16_CLOUDLAYERS_4K_ASSET_RECEIPT.json`. Root still owns asset-manifest integration. Numeric lower-bank predictions in this note use the reviewed 2K source; a 4K build must retain its distinct actual image hashes and native proof.

The authored analytic field and source code may be distributed with the project; the photographic derivative retains its CC0 source provenance. The source video contributes observations and numeric constraints only.

To repeat the optional 4K byte check, pass `--verified-4k-hdr` with the hash-locked original HDR path to the numeric probe. The probe still uses the 2K analysis array for lower-bank statistics and explicitly records that distinction.
