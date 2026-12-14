# R12 clean reflection environment — bounded candidate

**Status: source/measurement sanity passed; native construction, appearance and motion remain open.** This is a weather-field candidate for S08 and S15. It changes no paint, explicit SUN, camera, car geometry, exposure or compositor. It does not establish a visual pass or a new whole-video QA round.

## Evidence and the cause being isolated

The frozen [actual Q component audit](../V01_R12Q_CLEAN_PAINT_ACTUAL_COMPONENT_AUDIT.md) separates the large pale hood region from the small valid SUN glint. For the broad native display mask, WORLD contributes 93.20% of linear light-group energy at F181 and 87.27% at F290; the glossy family contributes 97.86% and 91.65%. Most selected pixels are already pale before glare. The existing physical Nishita nodes have their solar discs disabled and are aligned with the real SUN. Therefore another SUN rotation, exposure change, guessed coat reduction, or glossy-only light-path exception would not isolate the demonstrated cause.

The Position and Normal passes locate the reflected environment directions. These are world directions, not screen coordinates:

| Actual frame | Selected native broad-region pixels | Direction-centroid azimuth | Direction-centroid elevation | Azimuth p05–p95 | Elevation p05–p95 |
|---|---:|---:|---:|---:|---:|
| 181 | 2,200 | 114.00° | 22.72° | 99.92–129.34° | 15.44–30.79° |
| 290 | 2,110 | 105.93° | 27.55° | 98.69–114.20° | 14.63–41.34° |

The world-axis convention is azimuth `atan2(y,x)`, elevation `asin(z)`. The finite roughness lobe also gathers nearby directions; these ideal reflected rays diagnose orientation, not an exact integral of the BRDF. The frozen actual AOV audit still owns the measured light-group and pass conclusions.

## Selected field

The candidate uses **one field for every non-camera ray**, including diffuse, glossy, transmission, volume and indirect paths. The existing camera-visible shader graph stays byte-equivalent under its runtime node/input/link fingerprint. Its licensed cloud coverage is reused as a shared scalar; the camera colour grade is not treated as calibrated HDR radiance.

1. Clone the aligned, disc-disabled physical Nishita node. Change only dust density to **1.0**, from 2.4 in S08 and 1.3 in S15. Keep air, ozone, altitude and all solar direction/size/intensity values. A reduced, bounded aerosol density reduces the excessive circumsolar scattering lobe while retaining a physically oriented sky model. Density 1.0 is an authored candidate, not a recovered reference setting.
2. Reuse the existing CC0 Cloud Layers coverage at its fixed world rotation and scale: S08 rotation +0.56 rad; S15 −0.55 rad; vertical scale 1.2. Both retain the original saturation mask and horizon suppression. S15 retains its coverage maximum 0.76. No UV, pixel mask, car direction or camera transform enters this field.
3. Above the horizon, multiply the altered physical RGB field by `0.5 + coverage`. This is a conservative authored full-cloud/clear contrast of 3:1 in S08 and 2.52:1 at S15's retained 0.76 coverage maximum. It preserves the atmospheric colour direction and adds structured variation instead of globally painting the world darker.
4. Multiply by one neutral gain per shot, calculated from upper-hemisphere irradiance: **1.1335137233835768** for S08 and **1.296915172681241** for S15. This preserves the estimated upward photometric irradiance of the old sky. It does not preserve every directional irradiance or claim unchanged rendered ground brightness.
5. Preserve the existing lower-hemisphere field. A smoothstep from world `z=0` to `z=0.1` blends into the altered upper sky, so the horizontal seam is continuous and unrelated HDR landscape cannot become the new world below the horizon. This is an explicit low-altitude haze approximation, not a recovered physical atmosphere.

For direction `d`, baseline physical colour `L0`, altered-dust physical colour `L1`, coverage `c`, gain `g`, and `h = smoothstep(0,0.1,d.z)`, the physical colour before the unchanged Background strength is:

`L = (1-h) L0 + h g (0.5+c) L1`.

In S15, `L1` retains the original 78% clamped/tinted Kloofendal HDR plus 22% Nishita blend and the existing warm balance. Only its Nishita copy and the subsequent world-direction modulation differ. Both old graphs remain present; exactly one old link into the physical Background Color is replaced. There is no new Light Path node and no condition on glossy/diffuse/transmission ray type.

## Numerical sanity and tradeoffs

The primary-equation estimate uses pinned Blender 4.3.2 scattering constants, 32 primary integration segments and the source's 8-point secondary quadrature. It uses the inherited verified HDR reader and the existing OCIO colour matrix. This is **pure numerical analysis, not a Blender render**. The 96×384 hemisphere grid has 36,864 directions; 48×192 provides a coarse convergence check. The gain changes by 0.367% and 0.300% between those grids. Native LUT sampling, float32 storage, image filtering, occlusion, roughness and transport remain outside this calculation.

| Frame/profile | Upward sky Y | East face Y | West face Y | North face Y | South face Y | Up RGB ratio, new/old |
|---|---:|---:|---:|---:|---:|---|
| 181 / S08 | unchanged by normalization | +11.76% | −9.86% | **−22.98%** | +5.17% | 0.9045 / 1.0173 / 1.0945 |
| 290 / S15 | unchanged by normalization | −2.51% | −0.94% | **−13.79%** | +5.38% | 0.9750 / 1.0053 / 1.0342 |

These are unoccluded sky-only Lambertian irradiances on five world-axis planes, not measured panel brightness. The north-facing loss is a real holdout risk. S08 also has a modest shift toward a cooler diffuse sky; the retained warm direct SUN is unchanged.

Within a fixed 20° cone around each measured broad-reflection direction, the median incoming radiance ratio is **0.526** at F181 and **0.585** at F290. The means are 0.647 and 0.727; p95 remains above unity at 1.162 and 1.378 where licensed cloud structure is bright. Thus this is a redistribution with bright cloud regions, not a blanket reduction. These cone statistics are an intentionally wider angular holdout, not the exact selected pixel set and not a prediction of final displayed whiteness.

`CANDIDATE_ENERGY_AUDIT.json` contains all five RGB/Y integrals, pointwise ratios, grid convergence, the aerosol-only factor case and the full candidate. `ANGULAR_ENVIRONMENT_NUMERIC.json` contains the actual broad-region angular measurements and the separately rejected whole-camera-palette experiment.

## Methods rejected before native work

**Whole camera palette used as lighting:** rejected. One upward-Y normalization produces S08 east-face +217.7%, south-face +194.6%, and S15 north-face −47.5%. The camera palette only constrains its viewed altitude/grade and cannot be extrapolated across the hemisphere as physical radiance. It is retained in `ANGULAR_ENVIRONMENT_NUMERIC.json` as an unimplemented experiment, not a candidate to dispatch.

**Unrestricted aerosol/contrast sweeps:** stopped after the finite hypotheses in `AEROSOL_STRUCTURE_EXPLORATION.json`. Dust 0.3 and 0.6 can shrink the lobe further but change side irradiance more strongly. The chosen 1.0 is bounded and leaves appearance judgment to native evidence. The early `.6 + 1.4 coverage` trial was not selected. Its JSON is a research record, not a production parameter file.

**Raw HDR lighting without a solar separation:** rejected. The already licensed Cloud Layers panorama contains an unrelated intense solar region (maximum decoded luminance about 6,936 in the inherited RGBE estimate). Feeding it directly into the physical sky would introduce a second directional solar source inconsistent with the retained SUN. Only its existing bounded coverage mask is reused.

**Glossy-only routing, paint/coat edits, screen-space recolouring:** not implemented. All transport families share this physical environment. The AOV glossy family does not separate the coat lobe from the underlying paint reflection, so the current evidence cannot justify a numerical coat value change.

## Other clean scenes

| Shots | Existing physical branch | Current decision |
|---|---|---|
| S01–S07, S17–S18 | Golden Nishita physical sky plus independently graded camera cloud field | Audit risk documented; untouched until a relevant actual component witness supports rollout |
| S08 | Aligned disc-disabled Nishita, strength 0.4 | This candidate only |
| S13 | Night HDR/lighting refinement and moon/reflection controls | Untouched; different illumination problem |
| S14 | Violet neon directional field with licensed cloud luminance; explicit SUN energy 0 | Untouched |
| S15 | Bounded 78/22 HDR/Nishita physical field, warm balance, strength 0.42 | This candidate only |
| S16 | Time-varying coastal atmosphere and a separately owned radiance/glare task | Untouched; do not overlap the S16 agent's work |
| S19–S23 | Fixed city SUN with bounded day environment and city warm balance | Untouched; needs its own clean-surface witness |
| S24 | No clean vehicle in the environment stage | Outside this task |

Dirty, repair and bare-metal states are outside scope. The helper's exact frame ranges are 144–185 and 279–290; all other 569 of V01's 623 frames return before importing `bpy`.

## Native gates and holdouts

Root chooses dispatch; this package starts no render.

The minimal beauty set is **F181 and F290**, with same-render component sidecars already supported. Compare each against its verified Q frame while documenting any other changed source modules. A strict factor probe can add **F181 with `mode='aerosol_only'`** on the same base source: Q baseline → aerosol-only → coherent distinguishes aerosol redistribution from cloud structure. This optional third render requires separate receipt/output identity; it must not overwrite the coherent F181 or silently become a production frame.

An alternative third canary is F166 for a different S08 camera view after both primary canaries pass; it checks whether a coherent world field behaves through the shot. It is a holdout, not an isolated factor measurement against a source with unrelated older changes.

Each primary frame needs these checks:

- Hood/front: broad pale WORLD-fed area, localized valid SUN glint, red material readability, no new dark cloud stamps or razor bands. Keep front fascia/camera/model residuals separate from shading.
- Door/side paint: north-facing energy risk, reflection continuity across panels and acceptable colour. Do not accept a hood improvement that makes the door too dark or blue.
- Windshield/glass: unchanged transmission material and sky topology; no reflected horizon seam or incoherent second solar region.
- Road, wall and buildings: neutral-gain sanity, retained SUN shadow, plausible diffuse warmth, no source-dependent screen correction.
- Camera sky: exact graph fingerprint and same source nodes; inspect actual beauty to detect any unexpected route/API issue. Pixel byte identity is not promised across independent stochastic renders.
- Components: same linear reconstruction residual checks, WORLD/SUN/OTHER split, glossy/diffuse families, pre/post-glare and noisy/denoised differences. Do not call reduced PNG white-pixel count a similarity score.
- Persistence: normal pack/reopen proof must keep the existing HDR bytes and graph. No new image/resource file is introduced by this helper.

Native construction and runtime guard success are required before visual assessment. Full S08/S15 motion at 24 FPS remains open after the first canaries. Nothing here certifies actors, sound, a final scene, or either complete video.

## Reproduction and provenance

The production entry point is `refine_clean_reflection_environment(frame, mode='coherent')`; exact hooks are in `ROOT_INTEGRATION.md`. Its only metadata write at runtime is a World diagnostic property; it writes no external file and creates no scene object/material/image.

Run the pure scope and recorded-native graph check from repository root:

```sh
python car_references/qa/clean_reflection_r12/audit_candidate_contract.py \
  --workspace /workspace/scratch/59542b6d7087 \
  --output car_references/qa/clean_reflection_r12/CANDIDATE_CONTRACT_AUDIT.json
```

`candidate_energy_audit.py` reuses `angular_environment_audit.py`; pass the vendored `upstream/sky_nishita.cpp`, the manifest-locked Kloofendal HDR and the workspace with verified Q component receipts. It never executes Blender. The initial angular audit additionally requires the existing pinned OCIO runtime/config and verified decoded AOV cache; its command line is self-describing.

Primary formula/API sources are pinned to Blender 4.3.2: [Nishita integration](https://github.com/blender/blender/blob/v4.3.2/intern/sky/source/sky_nishita.cpp), [sky kernel](https://github.com/blender/blender/blob/v4.3.2/intern/cycles/kernel/svm/sky.h), [environment image sampling](https://github.com/blender/blender/blob/v4.3.2/intern/cycles/kernel/svm/image.h), [mapping](https://github.com/blender/blender/blob/v4.3.2/intern/cycles/kernel/svm/mapping_util.h), and [equirectangular projection](https://github.com/blender/blender/blob/v4.3.2/intern/cycles/kernel/camera/projection.h). Exact hashes and retained licenses are in `PRIMARY_SOURCE_INDEX.json`, `NOTICE.txt` and `upstream/Apache-2.0.txt`.

The entire public package contains source code, primary licensed code, numeric native-derived evidence and notes. It contains no source-video crops, reference audio, original frame pixels or reference-derived image textures. The previously reviewed mixed source/native component boards remain under private `evidence/r12q/paint_components_private/` and are explicitly excluded.
