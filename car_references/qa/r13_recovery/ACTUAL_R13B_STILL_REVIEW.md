# R13B actual canary review

## Decision and scope

Run [49222482007](https://github.com/18032010thanh-stack/planck-cut-benchmark/actions/runs/49222482007), attempt 1, source `f24bc76649843667c93203403d6eed8040614b2c`, produced seven verified native stills and three construction failures.

The dirty-paint hierarchy visibly improves F195/F210/F226 over the retained W baseline: red substrate survives and the excessive pale fragments diminish. Preserve this direction. Those shots remain visually open because the damage, optics, glass, framing and environments still differ.

The clean-coat reduction is measurable but insufficient. F52/F181/F290 retain broad pale hood regions. The next isolated hypothesis tests base dielectric reflection; it does not continue tuning coat and does not certify paint or weather.

F300/F316/F329 have no new native PNG. All fail the same radiance-bound guard before rendering. Their source comparison remains on the prior evidence.

**No scene is accepted by this review. No motion or full-video QA round is added.**

## Exact provenance

- Reference video SHA-256: `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`.
- Exact reference indices were decoded at n/24 seconds. Private comparison boards pair that source index with the same native index, with only a uniform reference resize to 720 × 1280. Actors absent from the ENV stage are excluded from the visual discrepancy assessment.
- Actual native PNGs: 720 × 1280, Cycles, 32 samples, 24 fps.
- Every retrieved artifact ZIP was checked against GitHub byte count, SHA-256 and ZIP CRC. Each PNG was checked against both frame and job receipts, including PNG CRC/scanline structure.
- Seven native generated-image before/reopen manifests were rechecked using the unchanged strict comparison function. All reproduce `EXACT_GENERATED_IMAGE_REOPEN_PASS`.
- No Blender execution or render occurred locally. This audit validates retained evidence; it does not claim an independent local .blend reopening.
- The W dirty baseline was retrieved as only three PNG ZIPs. Their hashes match the already retained compressed W frame receipts, run49195323633/source04d4b51599271cf09eeb7bd2e16c6c85f419ca27.
- Clean F52/F181 use the actual Y native baseline; F290 uses the actual preceding R13 native baseline. Original/reference pixels remain private.

## Visual observations

| Frame / exact time | Current actual result | Retain / remaining work |
|---|---|---|
| F32 / 1.333333 s | Rear lens detail and the small trunk retainers render. Lamp color/shape, rear body/glass appearance and silhouette still differ from the source. The strong source trunk glint and wheel-side dust are not reproduced at the same level. Ground, mountain shape, buildings, cloud distribution and parking context remain different. | Native rear-cover and retainer construction evidence passes its preservation guards. Static appearance remains open; one rear view cannot establish improvement at the beach or in motion. |
| F52 / 2.166667 s | The coat candidate is slightly redder/lower in reflected brightness than Y, but a large pale band remains over the hood. Front cover/fog optics, bumper, tyre/rim presentation, tree types, pole/crossarm and ground details still differ. | Preserve the measured coat change as a candidate baseline. It does not solve the neutral hood or the separate geometry/world defects. |
| F181 / 7.541667 s | The coat candidate reduces hood radiance, while broad pale sky reflection remains. The source has a warmer/richer red body, substantially different cloud placement and skyline, and different road/vehicle framing. | Quantified same-pixel result below. Do not conflate a paint change with world or camera acceptance. |
| F195 / 8.125000 s | Dirty red substrate reads more clearly; pale abrasion is less dense and less uniformly fragmented than W. The hood still has a conspicuous gray region; damage/deformation, glass cracks, mirror color, lamps/wheels and parking surroundings remain unlike the source. | Material hierarchy direction is a visible improvement. Keep the geometry/normal and original-material preservation evidence; continue visual correction. |
| F210 / 8.750000 s | Reduced pale speckling exposes red around the hood and front bumper. The broad gray hood area persists. Source abrasion scale/distribution, headlamp cover/detail, hood/seam shape and the mall/pavement presentation still differ. | Improvement is local to wear hierarchy, not a close-up shot pass. |
| F226 / 9.416667 s | Red becomes dominant on the damaged body instead of near-uniform pale wear. Source headlamp/mirror appearance, hood/fascia damage and wheel presentation remain different. Garage ceiling/lighting/ground and composition also remain open. | Preserve the material direction; no actor or garage acceptance is inferred. |
| F290 / 12.083333 s | The new paint is modestly redder but retains the broad pale hood. The car's absolute view, front details, campus facade/trees/clouds and warm source appearance remain different. | Existing absolute-camera rejected-fit research must be respected. Do not repeat a free-lens fit on uncertain ring/patch centers or world points inferred from the old camera. |

## The coat experiment, measured on the same native pixels

The original 26-pass native F181 component bundle was fully decoded with the reviewed analyzer, then compared with Y. Both native hood masks contain 5,339 valid pixels. The common area outside a 10-degree SUN-reflection cone contains 4,711 pixels. A fixed subset of 1,423 pixels was selected once from the Y PNG using the prior numeric criteria: encoded Y at least0.65 and minRGB/maxRGB at least0.65, within the native hood mask and outside the SUN cone. The B values below use those same pixels, not a reselected area.

These are diagnostic thresholds and radiometric quantities, not perceptual similarity scores or a definition of correct paint.

| Fixed Y pale ROI metric | Y coat0.48 | R13B coat0.12 |
|---|---:|---:|
| Pixel count | 1,423 | 1,423 |
| Median pre-glare linear Y | 0.608885 | 0.501980 |
| Median encoded final-PNG Y | 0.736198 | 0.697189 |
| WORLD fraction of light-origin Y | 87.6174% | 87.0217% |
| Glossy fraction of BSDF Y | 97.5196% | 96.6209% |
| Diffuse fraction of BSDF Y | 2.4804% | 3.3791% |

Pre-glare median Y falls17.56%; final encoded median Y falls5.30%. Reapplying the unchanged threshold to each respective output gives1,423 versus1,139 pale candidates, but that changes the selected population and is not a fixed-area quality comparison. The hood is still strongly dominated by reflected energy.

Actual B shader readback is Base Color(.62,.006,.008), Metallic0.36, Roughness0.18, IOR1.5, Specular IOR Level0.5, white Specular Tint, Coat Weight0.12, Coat Roughness0.12, Coat IOR1.5 and white Coat Tint. The component graph contains the candidate material; the native slot receipt includes the original body, painted intake and attached lower apron. This confirms that moving the helper after intake construction repaired the earlier mixed-profile risk.

The full-frame Position/Normal arrays are not claimed bit-identical across builds. In the selected native hood, maximum Position difference is about21 micrometres and maximum Normal component difference0.01164. The comparison uses both native hood memberships and both SUN exclusions. Rear additions are also present in R13B. This limits strict causal interpretation even though the material-factor change is explicit and the source-preservation checks hold.

The Glossy pass combines base dielectric, metallic and coat components. It cannot yield separate energy shares for these lobes. The next test is motivated by the remaining glossy signal plus the actual shader inputs, not by a nonexistent dielectric-only pass.

## Next isolated paint hypothesis

A new candidate was prepared in the existing clean material helper. It holds coat0.12 and all metallic/pigment/roughness/world/camera/geometry settings, and changes only **Specular IOR Level0.5→0.25 relative to R13B**.

The Blender4.3.2 [Principled implementation](https://github.com/blender/blender/blob/v4.3.2/intern/cycles/kernel/svm/closure.h) scales the base dielectric normal-incidence reflectance by2×level and derives its effective IOR. Here F0 changes0.04→0.02, equivalent effective base IOR about1.3294. The nonzero Fresnel reflection, separate metallic lobe and coat remain. This is a diagnostic coefficient and a testable physical-shader hypothesis; it is not a recovered original paint chemistry or a measured dielectric energy fraction.

The internal profile is `V01_R13C_CLEAN_PAINT_BASE_IOR_LEVEL_025`. Root has assigned its forthcoming actual batch the R13D label because a separate R13C batch was already dispatched. Internal profile names are not artifact provenance: actual commit/run/attempt will identify the tested result.

The helper and component producer use the full paint profile plus an exact helper SHA; baseline IOR/tints are guarded. The reviewed new producer is pinned exactly in the analyzer. Pure syntax, single-new-factor constants and contract-load checks pass. Actual native F52/F181/F290 are still required. No native-build, visual or motion pass is asserted.

## Three coastal construction failures

F300, F316 and F329 all fail at:

`build_scene → refine_coastal_camera_radiance → radiance_bound`

The guard reports: `New S16 RGB/halo bound does not preserve the existing glare threshold10`.

A read-only pure-function check reproduces the failure without changing the guard. Maximum candidate bound is10.5305063514, above the allowed9.99. Its witness covers F295.25–295.5 and world-Z0.2672374051–0.27, with RGB upper bounds(10.53050635,8.51576893,5.77862123) and low-cloud alpha upper0.8618419013. The legacy upper9.77711364 remains below the threshold. This is a candidate energy/support violation, not evidence that the native glare API or a ground-ramp baseline is wrong.

Root owns that correction. The existing threshold must be preserved; only affected coastal jobs need another native run.

## Evidence files and acceptance

- `ACTUAL_R13B_TECHNICAL_REVIEW.json`: seven PNG/source/reopen checks, source-preservation receipt results, baseline hashes and component-analysis identity.
- `Y_VS_R13B_FIXED_PIXEL_HOOD_COMPONENTS.json`: complete same-pixel numeric comparison.
- `components181_analysis/NATIVE_COMPONENT_ANALYSIS.json`: strict26-EXR/four-sidecar analysis with the exact producer/analyzer identity used at analysis time.
- `FAILED_COASTAL_ARTIFACT_VERIFICATION.json` and `COASTAL_BOUND_FAILURE_WITNESS.json`: exact failure traces and numeric witness.
- `R13C_CLEAN_PAINT_CANDIDATE_PROOF.json`: next candidate's scoped constants, hashes and non-render checks.

The original three dirty producer/consumer revision failures are repaired in these actual B builds: material revision isR13 hierarchy while optics revision remains the explicitly preservedR12 binding revision. This does not accept their appearance.

`visual_pass=false`; `motion_pass=false`; full-video QA-round increment0. Native scene snapshots remain per-frame evidence, not proof of a complete animation or either final video.
