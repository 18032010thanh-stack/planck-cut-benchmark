# V01 R12: clean-car white-highlight root-cause audit

Status: **read-only appearance diagnosis; the separately authorized diagnostic helper is implemented and awaits native validation**. No paint, material normal, geometry, S15 light, camera or compositor production parameter was changed by this audit. The separately authorized S08 physical-sky direction helper has its own note and remains a bounded candidate. No local Blender execution was used.

## Finding and scope

The native clean car loses too much red over broad hood regions in R12G F166/F181 and R12F F279/F285/F290. There are at least three distinct effects:

1. A broad, smooth, pale hood reflection or sheen whose physical/light/material contributions are not recoverable from the display PNG alone.
2. Small bright glints, including the far-left hood in G181 and the near-right hood/fender in F290. Pure reflection-direction analysis supports the actual explicit SUN as a cause of the G181 glint.
3. Sharp folded/triangular highlights around the bumper, washer and under-lamp panels. Those already have specific original geometry/normal evidence and the independently frozen E/K corrections. They are not evidence that the whole paint should be darkened.

The comparison image `clean_paint_r12/HOOD_BUMPER_MULTIANGLE_ROI_GRID.jpg` shows exact-frame source/native crops at a common 720×1280 display coordinate scale for 166, 181 and 290. The source was inspected through the video tool; these crops are QA evidence only. The source and native surfaces do not occupy identical pixels because the car model and camera differ. This audit therefore does not turn a rectangular RGB difference into a material score or a percentage of visual similarity.

Actual evidence is 720×1280, 32-sample Cycles CPU preview output. It is not a 1080×1920 final. `clean_paint_r12/NATIVE_EVIDENCE_INDEX.json` records the inspected native PNG/receipt hashes, source-frame evidence, camera transforms and selected diagnostics. V01 source-video SHA-256 is `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`.

## What the source and actual receipts establish

| Candidate cause | Evidence | Conclusion before a native probe |
| --- | --- | --- |
| Ineffective paint defaults because a texture overrides them | `vehicle._set` unlinks each target socket by default. Clean `_paint` sets base color `(0.62, 0.006, 0.008)`, metallic .36, roughness .18, coat weight .48 and coat roughness .12. The pinned GLB paint has no color or normal image texture. | These clean scalar settings are operative; changing an unconnected default is not the missing fix. Native full socket/link capture is still required for final verification. |
| Three overlapping direct solar discs | G166/G181 receipts show the emissive solar mesh hidden; physical Nishita `sun_disc=False`. S15 uses a capped HDR illumination branch and disabled physical Nishita disc. Campus visible halo/core is in the camera branch. | Rejected as a general diagnosis for these actual frames. A bright camera sky can still affect the compositor's glare, which is a separate path. |
| S08 physical sky points away from its explicit SUN | Actual SUN and the pinned Nishita convention differ by 157.078 degrees. Camera cloud graph and SUN direction are otherwise stable. | Definite physical inconsistency. Correct the angular alignment in a separate helper before tuning shared paint. It is not proven to explain all broad whitening. |
| S15 has the same angular inconsistency | Actual daylight receipt shows a Nishita direction aligned with the campus SUN. | Rejected for S15. It still has strong white highlights, so a shared paint change cannot be justified solely by the S08 finding. |
| Hood still uses wholly uncorrected imported normals | Base `vehicle._repair_visible_panel_normals` already repairs the hood and two front fenders. Actual receipts agree on the same normal hashes. E fascia and K front retopology have different scopes. | No evidence of a global missing hood-normal fix. Inspect native shading normals and their reflected directions before changing them again. |
| Small native G181 glint is arbitrary noise or a fake disc | From actual camera/root and reproduced hood normals, a hood point projects to `(165.7, 684.3)` in the 720 preview and reflects toward the real SUN within .233 degrees. The visible glint occurs in that local region. | Actual SUN reflection is a supported explanation for this local glint. A direction match does not measure energy or explain the broad sheen. |
| Coat weight alone is known to be too high | The PNG combines base-specular/metallic and coat reflections, diffuse transport, display transform, denoising and glare. | Not established. Do not reduce coat or increase roughness based solely on a white display patch. |
| Glare alone washes the whole hood | Existing `raw_beauty` captures are before title overlay, not before glare. There is no paired pre/post-glare native output for these frames. | Unknown. Measure the same render on both sides of the glare node. |
| Denoising broadens highlights | Existing previews are 32 samples with denoising enabled. The available PNG is already denoised. | Possible secondary effect. Save the noisy image from the same render; do not spend another whole-frame render merely to toggle denoising. |

### Native illumination paths

**S08:** physical Nishita strength .40, explicit SUN energy 1.75, color `(1, .68, .32)`, angle one degree. The old physical Nishita still used elevation 9 degrees/RNA rotation 130 degrees while actual SUN elevation is about 5.61 degrees/world azimuth 122.28 degrees. The camera Cloud Layers graph is intentionally separate. The newly authorized helper changes only the physical Nishita angles. Hidden solar mesh and disabled physical solar disc remain hidden/disabled.

**S15:** explicit SUN energy 2.7, color `(1, .88, .67)`, angle one degree, source direction `(-.0378674, .8458763, .5320333)`. The daylight helper uses physical HDR cap 1.2, HDR weight .78, tint `(1, .93, .82)` and background strength .42; campus appearance then applies gain 1.9 and tint `(1.3, 1, .64)`. The physical Nishita disc is disabled and its direction matches the SUN. The independently authored camera solar halo/core does not enter a glossy ray's world branch. These values describe the actual candidate, not calibrated recovered author lighting. They must not be adjusted to hide geometry or camera errors.

**Display path:** `Render Layers -> Reference fade Exposure -> FOG_GLOW -> Composite`, using AgX / Medium High Contrast, exposure 0 and gamma 1. The standard glare threshold is 1.7 with size 7. The S16-only M glare correction is outside this audit and remains frozen. A post-AgX RGB value is not a radiometric measurement.

### Hood normal and reflected-ray audit

`clean_paint_r12/audit_hood_reflection_geometry.py` parses only the pinned GLB and actual receipts. The source asset SHA-256 is `8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e`; the paint body has 5889 vertices, 8117 triangles and 24351 corners. The connected hood has 531 vertices and 693 triangles. The script reproduces the existing angle-weighted, coincident-position grouping with a 35-degree crease limit. It does not write normals or run Blender.

On upward-facing hood triangles, raw source corner-normal versus geometric-normal median/p90 errors are approximately **5.23/36.50 degrees**; the reproduced repaired values are **3.60/11.93 degrees**. All hood corners, including steep/lower seams, have a different distribution; those numbers must not be compared to an old differently filtered 46-degree statistic. Native encoded normals are not identical to an unquantized Python reconstruction. Evaluated native readback and the Normal pass remain the authority.

The actual receipts for G and F show the same existing hood/fender repair and preserve source position/topology/UV. Their normal hash after this stage is `dd518638d68d53134cdec0f54550143126453403518a93628237d3533059597e`. The script transforms the repaired hood into actual world coordinates, calculates the view direction and reflected ray, and compares it with the actual SUN. It samples triangle centroids, so it does not solve the continuous GGX lobe, shadowing, occlusion, denoising or native normal storage. F181 provides a strong local directional witness; F290's nearest sampled hood ray is about 1.73 degrees from the SUN, while the brighter nearby fender is outside this hood-only sample.

## Minimal native investigation

The first useful diagnostic is **one full-frame F290 render at the existing 720×1280 / 32 samples**, on a frozen scene revision, with additional passes and sidecar outputs. It can be attached to the next otherwise-required F290 canary; no separate beauty rerender is needed solely to collect the passes. Use the full frame because a small cropped border changes glare convolution and can exclude its bright sky source. Do not change paint, world, SUN, geometry, camera, motion blur, exposure, sampling seed or denoiser settings.

After root integrates the separate S08 alignment helper, attach the same diagnostic capture to its required **F181** canary. That makes two necessary frames informative; do not first rerender the old misaligned S08 merely to obtain an A/B pass set. The existing G181 image is sufficient as an old beauty witness, while the new pass set identifies contributions in the corrected physical scene.

### Proposed API and integration boundary

The initial API proposal below was subsequently authorized for an independent diagnostic implementation. It is now in `clean_paint_r12/native_component_probe.py`, with exact integration and native prerequisites in `clean_paint_r12/NATIVE_COMPONENT_PROBE_INTEGRATION.md`. Static/API/schema checks passed; native build and capture remain pending. This note does not authorize a paint or light change.

```python
probe = prepare_clean_paint_component_probe(frame, output_dir)
# Existing GitHub render call executes exactly once.
receipt['clean_paint_component_probe'] = finish_clean_paint_component_probe(probe)
```

Preparation runs after the complete native scene and ordinary compositor have been built, before the existing render. It enables data passes, assigns diagnostic light-group labels, appends sidecar File Output nodes and captures scene/material/normal receipts. It never reconnects the existing Composite output or changes a shader's physical inputs. A graph fingerprint excludes only these diagnostic additions. `finish` checks that every expected file/pass exists, records hashes and restores temporary render-output settings if any were used. Root owns the eventual integration and workflow change.

| Output from the same render | Purpose and restriction |
| --- | --- |
| Scene-linear Combined before compositor, 32-bit float EXR | Establish native shading before fade, glare and display encoding. This is the true pre-compositor beauty. |
| Actual input to the existing glare node, 32-bit float EXR | Preserve the actual upstream fade/exposure. Compare to the actual glare output from the same render. Do not assume `Render Layers.Image` equals this input in a transition. |
| Actual glare output, before title overlay, 32-bit float EXR | The post-minus-pre difference locates glare's contribution. Also save both with the same AgX view for review. No second render is needed. |
| Noisy Image, Denoising Normal and Denoising Albedo | Compare the original path-traced image with denoised Combined. Pass names must be discovered/validated against the native 4.3.2 node outputs. Do not silently substitute a denoised image for the noisy pass. |
| Glossy Direct, Indirect and Color | Identify broad specular transport. Direct/Indirect omit BSDF color; combine with Glossy Color according to Blender's pass convention. These passes aggregate applicable glossy lobes, including base and coat; they are not a coat-only measurement. |
| Diffuse Direct, Indirect and Color; Emit, Environment; optional Transmission/Volume if needed for closure | Separate red base contribution from reflected light. Environment is directly visible world background, not all world illumination on the hood. Use light groups for the latter. |
| Light groups `PROBE_WORLD`, `PROBE_SUN`, `PROBE_OTHER` | Group the world, actual SUN, and all other light/emissive objects. All objects may receive OTHER metadata so no emitting surface is accidentally omitted. Labels change routing to passes, not light power. A group contains combined transport initiated by that group, not a per-BSDF lobe. |
| Normal, Position and material Cryptomatte | Isolate actual paint pixels and inspect world-space shading/view/reflection geometry. Exclude mixed silhouette pixels and windows from hood statistics. Cryptomatte does not require changing the paint material's graph. |
| Native paint node/socket/link dump and hood corner-normal/geometry readback | Include all Principled inputs, especially normal, coat normal, IOR, specular IOR level, coat IOR/tint, coat roughness and emission. Existing vehicle receipts omit several of these. Read evaluated native normals where an original-face mapping is available; preserve the source body/face-5479 and K guard contracts. |

Blender 4.3 exposes `ViewLayer.lightgroups.add(name=...)`; light and emissive-object membership is `Object.lightgroup`, and background membership is `World.lightgroup`. The data pass flags are on `ViewLayer`. Enable Cycles denoising-data storage only after checking the installed 4.3.2 property and output socket availability. Validate the native output names rather than assuming an untested socket string. A native build-only validation can check these API/graph contracts before spending render time.

### How to interpret the capture

1. Compare the exact pre/post-glare values over broad hood, local glint and bumper ROIs separately. If the broad loss of red is already present before glare, changing glare cannot solve that broad cause. If only the bright glint blooms, retain it as a separate optical treatment question.
2. Compare noisy versus denoised Combined. A broad pattern stable in both is not created by denoising; a loss of fine reflection detail only after denoising suggests a sampling/denoising issue. At 32 samples, do not treat noisy per-pixel differences as stable energy estimates; use masked regions and retain uncertainty.
3. Reconstruct glossy/diffuse radiance from their color and direct/indirect passes in scene-linear space. Separately examine WORLD/SUN/OTHER group fractions. Do not multiply a light-group image by a Glossy fraction and call it an exact cross-decomposition: the two pass families are separate marginal decompositions.
4. Use native Normal and Position to calculate view angle and reflection direction. Inspect correspondence to geometry and the actual environment. Camera/model contour mismatches can move a perfectly legitimate reflection; paint must not be used to disguise them. The front K evaluated-normal guard remains mandatory.
5. Only if glossy transport remains the clear excess and normals/environment are coherent, consider one controlled material diagnostic. Setting coat to zero is an intervention, not a direct coat pass: Principled's layered model also changes the base response. Label it diagnostic and retain the original production material. No shared coat/roughness change is approved by this audit.

A successful component capture is a cause-isolation result, not a visual acceptance result. Any eventual shared paint change must be tested across multiple clean angles and lights, including source F52/F69, S08, S13 and S15. It must preserve dirty/repair states and avoid compensating for one camera or one fixed world. The broad sheen remains **unresolved** until the native evidence is available.

## Primary references

- [Blender 4.3 render passes](https://docs.blender.org/manual/id/4.3/render/layers/passes.html): Normal is the shading normal; Position is world space; glossy/diffuse passes separate lighting and color; denoising data preserves the noisy image.
- [Blender 4.3 light groups and pass behavior](https://docs.blender.org/manual/vi/4.3/render/layers/passes.html): groups capture contributions by light membership. They do not supply a separate coat lobe.
- [Blender 4.3 `ViewLayer`](https://docs.blender.org/api/4.3/bpy.types.ViewLayer.html), [`Lightgroups`](https://docs.blender.org/api/4.3/bpy.types.Lightgroups.html), [`Object.lightgroup`](https://docs.blender.org/api/4.3/bpy.types.Object.html) and [`World.lightgroup`](https://docs.blender.org/api/4.3/bpy.types.World.html): native collection, assignment and pass APIs.
- [Blender 4.3 Principled coat](https://docs.blender.org/manual/en/4.3/render/shader_nodes/shader/principled.html): coat is a separate glossy layer with its own roughness, IOR, tint and normal controls; changing weight affects reflection and tinting. This supports keeping a coat-zero diagnostic distinct from an additive coat-energy pass.
- [Blender 4.3 denoising](https://docs.blender.org/manual/id/4.3/render/cycles/render_settings/sampling.html): denoising uses color and optional feature passes, which can change apparent fine detail at low sample counts.

No source reference images, crops or masks are used as production textures. The grid and all pure-data files are QA-only. This report does not claim completion, 90-percent similarity, or any of the three required native visual QA passes.
