# S24 preimpact: R12G depth, morphology and color audit

**Read-only audit and bounded method proposal. Production source is unchanged. No image, motion, environment or final PASS.**

## Decision

Do not make another global-density adjustment from the two empty-environment images. The exact source534–559 contains a very soft, broad haze; the source does **not** justify converting this beat into distinct dense puffs. Its more specific behavior is a low/left veil that rises across the torso and face, then leaves the left roadway clearer while the right/head-height haze persists. G moves in this direction, but its remaining appearance cannot be separated from the mismatched paving, background shadows, vignette and absent actor using beauty RGB alone.

The next useful gate is a separate native depth/photometry diagnostic at546/558. It must establish foreground attenuation at the future actor depth and the contribution of scattering before changing the field. If the depth test confirms the remaining spatial defect, replace the broad depth-averaged envelope with a coherently transported, shallow haze structure. Do not merely add more fine noise or change one global opacity value.

## Evidence identity and scope

The source is the locked623-frame1080×1920,24FPS Video01 reference, SHA256 `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`. All26 source frames534–559 were inspected through VideoTool at the native24FPS sampling grid, covering22.25–23.333333seconds with an exclusive end. This is dense frame inspection; it does not claim real-time playback acceptance of the candidate.

Actual GitHub R12G run49173772206, commit `33c333e0321d4af6748cdf200135451bd624a9bc`, produced720×1280 Cycles CPU,32-sample,24FPS canaries. PNG hashes, dimensions, producer, camera, FX state and reference identity were independently checked against `car-receipts-49173772206-1-v01-004-000546-000558/frame_records.json` and `job_receipt.json`.

| Native frame | Timestamp | PNG SHA256 |
|---|---:|---|
|546|22.75s|`0d45d7168479ed14acbcd0d9b323098d5ea7f0d73449746ad422e19a0a5b615f`|
|558|23.25s|`9c924741948eceee7502b46e404e066db348a72950318c942d3f0eb617a45cdf`|

Reviewed pairs are `evidence/r12g/preview/PAIR_000546.jpg` and `PAIR_000558.jpg`. The native files are in the matching `car-frames-49173772206-1-v01-004-000546-000558` folder. The receipt explicitly says `characters_included=false`, keeps the actor depth/anatomy status provisional, and does **not** contain the later `reaction_world_details` hook. The later I world candidate must not be credited to these G images.

The frozen FX producer remains `video01/crash_preimpact_smoke.py`, SHA256 `368ceca129c1dfe4ec87f29a48731f17ab4ebbe81a4aa7d8b1f0c1cc99a5be69`. Both actual receipt states exactly match that module. The preimpact flash and postimpact dust are zero at both canaries. The display-fade operation is inactive. No post560 source was touched.

## Observations and measurements

### Source behavior is more specific than “white smoke”

- **534–538:** face/hair are relatively clear; haze is strongest low and to the left, crossing the lower red garment and hands.
- **539–546:** the broad veil rises across the chest, chin and face. The contour is feathered, with broad unequal density, not crisp individual smoke balls.
- **547–550:** head-height and right-background haze become substantially stronger. The left road starts reopening.
- **551–559:** left road texture and warm color become more legible; the right background and head remain veiled. The face stays readable through the haze; “readable” must not be interpreted as “untouched by foreground smoke.”

The same closed-eye area offers a useful depth witness. The numeric probe uses fixed source-native rectangles: left eye447,850–518,897; right eye568,850–639,897. Within each rectangle, it measures the display-luma difference between the lightest15% and darkest12% of pixels. The source actor enlarges independently of the background camera, so small patch-membership changes remain. These figures are **display contrast**, not source alpha, optical depth, a recovered shader, or a similarity score.

|Frame|Left-eye contrast,0–255|Relative to534|Right-eye relative contrast|
|---|---:|---:|---:|
|534|177.58|1.000|1.000|
|542|165.69|0.933|0.876|
|546|100.50|0.566|0.544|
|550|68.68|0.387|0.339|
|558|65.65|0.370|0.333|
|559|65.45|0.369|0.330|

Both eyes support a strong foreground change over the second half of the beat. The result does not support pasting a clean final face over an already rendered smoky background.

### G observations and the color confound

G546 has a broad, nearly smooth foreground wash. G558 visibly opens the left side and retains more haze to the right. That is useful transport progress. The source right side can nevertheless look *more* veiled than G558, while the G left foreground still appears too pale. A global increase or decrease cannot address both relationships.

The background/material mismatch is large even where smoke is initially negligible. The upper-sky rectangle345,130–420,220 has source534 display RGB52.7/65.1/76.2 versus native53491.6/109.9/127.0. Its unit-noise envelope integral is only0.00107. This supports treating the broad sky tone as a separate world/finishing issue; the audit does not infer exact lighting from display RGB.

The left-road rectangle70,1150–220,1280 changes from source546 RGB172.8/159.9/155.7 to558152.7/129.7/123.3. Native changes177.1/173.3/169.2 to169.6/165.0/160.1. Source red/pink paving, source shadow pattern and edge darkening differ from G, so these are context diagnostics, not matched-material albedo measurements. The right-background rectangle also contains different foliage/architecture. No native actor ROI is compared to the source actor: in G that pixel region is empty paving/background.

## Root causes: established facts versus hypotheses

|Issue|Concrete implementation/evidence|Conclusion and remaining proof|
|---|---|---|
|Broad spatial envelope|`smoke_state`, lines56–64, builds four overlapping Gaussian lobes; `_make_medium`, lines154–164, takes their MAX. Primary depth FWHM is2.04m at546 and2.11m at558.|The field has a broad continuous support. MAX avoids additive pile-up but does not create clear channels between overlapping positive Gaussians. This is a structural fact, not proof that all softness is wrong.|
|Noise cannot create true interior gaps|Lines66–70 and173–195 use0.85/m coarse and3.1/m fine noise, weighted80/20, remapped to0.10–1.55.|Within the nonzero envelope the modulation never reaches zero. Its minimum is only10% of envelope, so the floor alone is not enough evidence to blame the complete wash.|
|Depth integration reduces visible local variation|At the proposed actor plane, the envelope effective integrating length is about2.08–2.47m at546 and2.17–2.38m at558. The primary FWHM spans about1.7–1.8 coarse base units and6.3–6.6 fine base units, plus higher octaves.|Several depth regions can contribute along a ray, smoothing projected detail. These base units are not measured independent noise samples. Native shader/radiance isolation is needed to rank the cause.|
|Envelope and detail do not share exactly one material motion|Base center keys move separately from `noise_drift_world_m`; the added rightward branch is shared. From542 to559 the primary center still changes by(0.468,0.235,0.147)m in advected-noise coordinates, and W also changes.|The detail is not simply a rigidly transported cohort texture. This can be plausible internal evolution, but the current two stills cannot certify temporal coherence or show whether it causes perceptible boiling.|
|White appearance combines scattering and background|Linear volume color(.94,.95,.96), anisotropy0.08, emission0; fixed4×4m120W warm scatter-only light. G also uses the city physical ambient gain2.5 and warm physical key.|White haze is not an emissive image overlay. Reducing density would change both attenuation and in-scattering. Isolate light/radiance before tinting the medium or changing its density.|
|Actor-depth claim lacks a native actor witness|Receipt says the medium lies before/across the future actor, but the only native actor locator is `seller_reaction_stand`; no actor/card was rendered. `interaction_registry.py` line132 explicitly discusses560–569 and later dust, not the observed534–559 face veil.|The field's placement is supported, final foreground occlusion is not. Add the preimpact requirement to the eventual contract when that interface is edited; do not mark it passed now.|
|World/shadow/finishing residuals|G lacks `reaction_world_details`. `environment._crash_atmosphere` uses a separate camera vignette; `common.clear_scene` uses AgX Medium High Contrast and Fog Glow threshold1.7.|Review the new world on its own. The existence of glare does not prove a second bloom fault in S24. Inspect scene-linear values/passes before any glare change.|
|No cloud-image packing cause|This S24 medium is analytic world-coordinate nodes, with no density image, generated atlas or VDB file.|The smoothness is not explained by a missing or blurred density texture. Packed-image receipts for vegetation do not establish volume appearance.|

For node semantics, the primary references are Blender4.3 [Principled Volume](https://docs.blender.org/manual/en/4.3/render/shader_nodes/shader/volume_principled.html) and [Noise Texture](https://docs.blender.org/manual/en/4.3/render/shader_nodes/textures/noise.html). These establish the distinct density/scattering inputs and the octave meaning of noise detail. The appearance diagnosis above is our inference from the actual code and images, not a statement from the documentation.

## Depth calculation and fixed-world probe specification

The G camera has a **fixed world location and rotation**, at(2.1,−3.55,1.59), looking toward(2.1,−0.3,1.49). Its lens changes48.0164mm at546 to47.0131mm at558. The haze moves in world coordinates; it is not attached to that lens change. Proposed probes must stay at fixed world coordinates too. Do not make them follow source-face pixels or parent them to the transported plume.

The new numeric probe integrates the actual Gaussian/bounds/height envelope at noise factor1.0. It does not assume that1.0 is the shader's true average. Foreground rays stop at the inherited actor planeY=−0.3. Full-field rays stop at the volume boundary without scene-mesh occluders. These are depth bounds, not Cycles measurements.

|Probe center in world metres|F546 projection,1080native|F558 projection|Foreground envelope integral546 /558|Fraction before actor plane546 /558|
|---|---|---|---|---|
|(2.1,−0.3,0.75), lower torso|(540,1538.49)|(540,1526.40)|0.9512 /0.4406|82.9% /82.5%|
|(2.1,−0.3,1.15), chest|(540,1226.80)|(540,1221.22)|0.7227 /0.4536|78.9% /77.8%|
|(2.1,−0.3,1.60), eye height|(540,873.32)|(540,875.13)|0.2545 /0.3203|83.3% /77.9%|
|(2.1,−0.3,1.87), head top|(540,659.78)|(540,666.05)|0.0821 /0.1883|95.7% /86.1%|

The density bounds are0.10× and1.55× these envelope integrals before any mesh occlusion. The values verify the intended movement from low-body to head height and that much of the field is before the candidate actor depth. They do not validate the display contrast, actual head proportions, lighting or compositing. These selected heights are diagnostic reconstruction points, not approved anatomy; the eye-height sample deliberately differs from the older generic1.70m “face” point.

### Minimal native measurement, without changing beauty

Use a separate QA scene or an explicit audit-only builder mode. At each of the four Z values above, place two flat0.06m×0.05m neutral emissive quads in the fixedXZ planeY=−0.3. Their centers areX=2.065 and2.135; their linear values are0.02 and0.80. This is a radiometric chart, not a body proxy or character design.

1. Restrict the chart to camera visibility; it must neither cast shadows nor contribute to diffuse/glossy/transmission/volume-scatter lighting. Validate these flags natively rather than assuming an emission material is harmless.
2. Build smoke-on and smoke-off audit twins with the **same** camera, world, fixed geometry, seed and finishing. The off twin is diagnostic only and must not replace a beauty frame.
3. Save scene-linear pre-AgX/pre-glare EXR for contrast/offset measurement, plus display PNG for the actual perceived outcome. The on/off contrast ratio is an attenuation witness with a local-path caveat; the light-minus-dark offset tests added in-scattering. Use a low-resolution diagnostic first and sample away from patch edges.
4. If a brightness residual persists after depth is understood, compare the scatter-only light contribution as a separate ablation. Do not change density, albedo, the world and fill simultaneously. Inspect linear peaks before proposing any glare threshold change.
5. Keep the probe collection out of the production scene, beauty render, asset manifest and final character library. Validate production scene/object/resource signatures before/after the diagnostic. Do not save an audit chart into a final scene snapshot.

The probes do not alter the A/A+B method. Final 2D drawings must later be rendered as participants at the intended world depth, or composited with the correct foreground scattering/transmittance segment. A clean 2D paste after smoke cannot pass this beat. The source actor's independent scaling still requires a separate contact/staging solution; the fixed chart does not resolve it.

Use the current approved world revision consistently for all twins. A new-world diagnostic must not be subtracted from the old G beauty. The existing two G stills are not a continuous motion test.

## Bounded method proposal if the diagnostic confirms the residual

**Preserve:** corrected camera, world, lights, material-color candidate, actor stand, reference event timing, pre/postimpact separation, and the already useful right/up movement. Preserve534–542 exactly if no independently demonstrated defect requires reopening that anchor. Do not change560 or later.

**Replace only the density organization after the anchor:** represent the same transported haze as one connected shallow main structure with a few broad curled/feathered edges and a lower trailing region. Use finite-support analytic kernels in a persistent world material frame. Let explicit deformation/expansion move those kernels; transport detail with that same flow. The reconstruction must remain soft, because the source is soft. It must not add discrete puff balls, hard holes, per-frame births, random offsets or a camera-painted mask.

The purpose of a shallower depth distribution is to retain broad unequal columns rather than average unrelated fine structure over roughly2m. Compensate depth compression by the declared kernel volume/Jacobian, so merely changing thickness does not silently change optical mass. Keep the observed late transfer from lower torso/left road toward face/right background. Measure foreground integrals at the four diagnostic heights and both visible road sides. Do not require a generic mass target to override the source's observed clearance.

No numerical depth thickness, new peak density or color is frozen by this proposal. The video does not reveal those author parameters. Choose bounded physical values only after the native chart separates attenuation from scattering and the I world result separates background/material/shadow contributions.

## Acceptance and remaining risks

- A successful diagnostic is not a beauty or actor PASS. Review actual546/558 first, then the contiguous534–559 at24FPS and the559/560 event transition.
- Check that the left road opens while face/right haze remains; do not improve one by washing out the other. Keep facial lines readable through real foreground attenuation.
- Inspect time coherence, changing edge shape and density at playback speed. A higher-frequency texture can look more detailed in a still and worse in motion.
- A thinner structure can become a visible flat sheet or clip against the body; a finite-support field can create sharp boundaries. Neither is acceptable.
- Native samples/denoising, glare, background material and vignette can affect perceived smoothness. None has been isolated by the two current beauty stills.
- Root owns all integration and GitHub execution. This audit performed no Blender construction/render, source mutation, commit, push, dispatch or Library upload.

## Reproduction

`qa/probes/audit_s24_preimpact_depth_and_source.py` generates `qa/V01_R12G_S24_PREIMPACT_DEPTH_MORPHOLOGY_AUDIT.json`. It rechecks the locked source, G native receipts and PNGs, measures all26 source frames, and produces seven envelope/depth samples. Source pixels are used only transiently for measurements; the JSON contains numbers and provenance, no image/texture.

```bash
python car_references/qa/probes/audit_s24_preimpact_depth_and_source.py \
  --repo . \
  --evidence /workspace/scratch/59542b6d7087/evidence/r12g \
  --reference /workspace/scratch/59542b6d7087/handoff/05_PRIVATE_INPUT/VIDEO_01_REFERENCE.mp4 \
  --output car_references/qa/V01_R12G_S24_PREIMPACT_DEPTH_MORPHOLOGY_AUDIT.json
```

The Python audit completed successfully and passed syntax/import, reference-format/hash, native PNG/hash, producer, frame/FPS, and exact frozen-FX-state checks. The numeric JSON explicitly retains the limitations above. It does not claim three visual QA rounds or any native motion acceptance.
