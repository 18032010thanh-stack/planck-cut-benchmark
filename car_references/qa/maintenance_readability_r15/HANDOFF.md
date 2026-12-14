# M material and garage return candidate

This follows the actual 59-frame M review in
`qa/stage2_20261214/M_MOTION_REVIEW.json`. Source and native were inspected at
24 fps with the Video Understanding tool. All four shots remain visual FAIL;
camera/prop timing is a scoped continuity PASS. Full-video QA remains **0**.

## Bounded decision

The current dust, runoff, abrasion and primer layers contain warm RGB bias
before warm environment lighting is applied. The helper changes exactly six
constant colors to neutral gray at the same declared linear luminance. It
preserves the red substrate, brown lower grime, noise fields, regional masks,
all BRDF parameters and native optics. Equal linear luminance is also retained
through arbitrary existing linear mixes; the pure audit checks 10,000 cases.
This is a source-informed material hypothesis, not a recovered original shader.

The S12 inner arch, brake/strut and support were present but much too dark to
read in the actual F235 comparison. A separate light probe redistributes the
existing broad diffuse-return budget: **72 W downward + 18 W upward = 90 W**.
The upward area is fixed at world `(-2.3, -2.0, 0.012)` m, spans `2.8 × 2.2` m,
faces upward and stays inside the unchanged floor. It inherits the previous
return color. All practicals, window light, camera, exposure, material and
geometry stay unchanged. It keeps the existing diffuse-only analytic-proxy
convention; this is an explicit indirect-light approximation, not measured
photometry. No emissive paint, image layer or camera-parented light is added.

## Integration

Apply `INTEGRATION.patch` after reviewing the new helper. The patch only adds
the dirty-material call, the floor-return call after emitter reconciliation,
and cleanup of the new scene receipt. No render job or request is changed.
The module can be imported for pure checks without Blender.

The helper has native guards for unchanged geometry, topology, body normals
and UVs, existing world transforms, visibility, camera, exposure, source
material graph, expected input node identities, data counts and proxy power.
It updates the dependency graph before taking baseline snapshots, so deferred
camera/world transforms cannot create a false geometry comparison.

## Native gate

Recommended first canaries: **F195, F210, F225, F235, F241**. F195/F210 isolate
the pigment correction outside the garage. F225 tests the shared garage with
dirty paint and the fitted wheel/drill. F235 exposes the empty arch/strut and
support; F241 tests the stopped detached wheel. Inspect all against original
reference frames, excluding missing actors. If the fixed redistribution does
not improve arch readability, reject that probe rather than increasing power
repeatedly. Existing geometry discrepancies remain separately recorded.

After a visible improvement, rerun only affected continuous shots and confirm
the same held wheel timing and black dips. This candidate has **no native or
visual PASS** yet and does not advance the full-video QA count.
