# R12Y actual paint evidence and bounded coat-factor proposal

Status: diagnostic only. No production source edits, Blender execution, new renders, visual PASS or QA-round increment.

## Verified current evidence

The targeted F181 receipt archive from run49197079754/attempt1 (artifact16711181595) was downloaded once. ZIP SHA256 is 2a49a9a49bd134a745003197c8bdc029261935a2e5dac89e0989da6bac11e29f; size126206551bytes; CRC is good. The inherited offline processor checked all26 EXR and4sidecar hashes/sizes, FLOAT32 headers, full decoded data and native production restoration fingerprint. Its independent HDR decoder fixture preserved every float bit.

The processor originally refused the new helper hash, as intended. Reviewing the full Q→Y helper diff found **only _hood_readback changed**: it resolves the unique source-tagged native owner instead of its display name and records that owner. No EXR/header/pass/mask/normal-tolerance change occurred. An analysis-local exact accepted dependency hash6d7660d... was used after that review; source and runtime guards were not edited. Details are in PROBE_DEPENDENCY_REVIEW.json.

| Same declared native measurement | Q F181 | Y F181 |
|---|---:|---:|
| Accepted central hood pixels | 5339 | 5339 |
| Hood outside SUN10° pixels | 4711 | 4711 |
| Median pre-glare linearY, hood outside10° | 0.366833 | 0.236732 |
| Native display-pale pixels outside10° | 2200 | 1423 |
| WORLD fraction of Y in that pale region |93.20%|87.62%|
| Glossy fraction in that pale region |97.86%|97.52%|
| Diffuse fraction in that pale region |2.14%|2.48%|
| Glare extraY / pre-glareY in that region |28.17%|20.53%|

The pale selection uses Q's stated native-only thresholds: encoded-sRGB weightedY≥.65, minRGB/maxRGB≥.65, strict native hood-membership mask, reflected-ray angle to SUN>10°. No reference pixel enters any mask. **Pixel counts are not similarity or quality scores**, and a changed display-selected set is not a fixed-area causal measurement. Q→Y contains other source revisions, so this is not a claim of a bit-identical controlled A/B experiment. Actual Y still shows the broad pale hood. Nonetheless, the world candidate produces a real measured improvement and should be preserved while testing the material factor.

## Minimal next factor, as requested by root

Change only **Coat Weight0.48→0.12** on the clean red paint profile. Preserve Base Color(.62,.006,.008), Metallic.36, Roughness.18, Coat Roughness.12, IOR1.5, existing tints, SUN/world/camera/geometry/normals, exposure and finishing.

This is a bounded authored hypothesis to reduce the neutral coat reflection over the pigment. It is **not** an identified material parameter of the original and is not proof that the finish is specifically cured/unpolished. Because coat also attenuates lower layers, reducing its weight by75% does not imply75% less white radiance. Current AOVs combine coat/base glossy; they do not isolate coat as the sole culprit.

Tradeoff to inspect: reduced sheen may reveal source-like red and environmental structure, but may also suppress valid small glints or make doors/edges too dark/matte. Keep the world change. Do not introduce camera-ray/glossy-ray exceptions, alter normals or neutralize all specular reflection to pass one hood ROI.

Use F52/F181/F290 canaries with native PNG review against exact original frames and the latest baseline; F52 is a different view, F181 has motion blur, and F290 provides the stable same-render component witness. Inspect entire hood, roof, doors, headlamp/cabin context and non-car background, not a scalar whiteness score. **No pass before actual PNGs; no motion pass from these three stills.**

## Contract integration finding

The native component producer currently hard-codes the baseline values in _paint_materials() within car_references/qa/clean_paint_r12/native_component_probe.py, including Coat Weight.48 and tolerance2e-6. Simply changing paint to.12 will fail at component preparation on F181/F290.

Retain strict checks and add a named, explicitly tagged clean-paint profile with expected Coat Weight.12 only when its own helper/owner evidence is present. Keep baseline.48 distinct. All other inputs, exact node/linked-input checks and tolerance remain. Record profile and helper/source hash in receipt/source-files fingerprint. If using a Scene property for frame-owned state, reset it at the normal frame-entry lifecycle; material tagging can avoid stale shared Scene state.

Changing the component helper changes its SHA. The offline analyzer's pinned PROBE_SHA must recognize only the independently reviewed exact new producer version; never ignore hashes or accept arbitrary profile values. F52 cannot request this26pass probe because its eligible frame set is(181,290).

Primary shading semantics were checked against Blender4.3.2 source:
https://github.com/blender/blender/blob/v4.3.2/intern/cycles/kernel/svm/closure.h

That source constructs dielectric coat before the lower layers and attenuates their weight. It separately constructs metallic and dielectric components, so metallic0 is not equivalent to removing neutral reflections. This note makes no further material experiment request.

## Reusable outputs

Outside the public repository, evidence/r12y/components181/ contains:

- analysis/NATIVE_COMPONENT_ANALYSIS.json — all actual validation and linear statistics.
- Y181_SPATIAL_ANALYSIS.json — native-only masks/threshold sensitivity and current marginal measurements.
- Q_VS_Y181_SPATIAL_SUMMARY.json — compact comparison above.
- PROBE_DEPENDENCY_REVIEW.json — exact producer revision review.
- Raw artifact remains durably available through its GitHub Actions artifact ID; no need to commit126MB of repeated EXRs.
