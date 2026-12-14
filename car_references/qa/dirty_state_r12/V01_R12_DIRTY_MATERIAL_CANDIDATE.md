# V01 R12 — dirty-state material candidate and remaining geometry defects

## R02 binding supersession before dispatch

The original raw-index material binding was superseded before any dispatch.
Blender4.3.2 validation removes four duplicated opposite remote-trim triangles
from Object22: raw16128 becomes native16124. The precise source pairs are
15278/15279,15294/15295,15396/15397 and15996/15997. All four are outside the
selected optics and outside the twenty kidney bars. Body5889/8117 and the
seven other optic meshes have no such source duplicates.

R02 adds a shared binding contract for all nine meshes. It requires the
complete unique triangle membership and allowed original cyclic orientation,
then maps raw selected source triangles to actual native polygon indices.
Neither retained-duplicate choice nor native polygon ordering is assumed.
Exact native counts remain mandatory; no count tolerance was introduced.
The old manifest, parameters and cause are preserved in
`DIRTY_MATERIAL_R01_SUPERSEDED_BINDING.json`.

Material parameters and all scalar output distributions are unchanged.
Their shared scalar-row SHA-256 is
`134bc1adfdc7b5f6d01b9bb4e096be014a045072fda863aa513aabddd2134181`.
The fixture checks both first/last duplicate retention, arbitrary polygon
permutation and cyclic corner starts for all nine meshes. A same-count
duplicate/lost-face substitution and reversed source-unique face both fail.

## Status and integration

**Candidate only. No native image from this candidate has been rendered or
accepted.** The initial canaries are **F195, F210, F226**. F226 is a required
garage holdout, because the same dirty state is used in S11 F219–232. Clean
and bare-metal/repair states must remain unchanged.

Three production files are added; no pre-R12 production file was edited by
this agent:

- `video01/dirty_state_material_refinement.py`
- `video01/dirty_state_material_data.json`
- `video01/dirty_source_binding.py`

The root integration is one call **immediately after the existing
`refine_dirty_paint(vehicle)`**, using the same vehicle object:

```python
from .dirty_state_material_refinement import refine_dirty_state_materials
refine_dirty_state_materials(vehicle)
```

The helper adds `vehicle['diagnostics']['dirty_state_material_r12']` and the
same JSON on the root object. It returns before mutation for any state other
than `dirty`. Existing R03 paint is a required input; another graph revision
fails explicitly. Idempotency is guarded by the root revision property.
Root has separately authorized the proven coherent kidney winding helper
after this call, in the same195/210/226 canary. Its receipt remains separate;
the two source-supported corrections do not require an intentionally flawed
material-only render first.

## Evidence and diagnosis

Reference SHA-256 is
`f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`.
The licensed E46 SHA-256 is
`8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e`.
H actual is commit `32db8c57e7504fdb5ba210d3fb77ad794262f3d9`, run
49174104829/1. J226 is the later garage lighting/context candidate. Exact
frame, camera, PNG and receipt identities are in `DIRTY_SOURCE_OBSERVATIONS.json`.

The H F188–203 comparison was inspected on the 24 FPS frame grid. Original
F195/F202/F210/F217 and actual H195/H210 were also inspected at larger size;
the preceding full H208–319 review covers the remaining S10 movement. J226
was inspected separately. F188 is under a fade and is not used to calibrate
absolute material brightness. Missing actors are excluded from this
environment-stage assessment.

### Paint: sparse low-amplitude wear plus a later dark veil

Source195/210/217 and garage226 show broad interrupted pale abrasion, gray
scrape bands, surviving red paint, and downward door weathering. H is mostly
red/orange with small speckles; the near hood band reads gray and the core
looks like a gray stencil. J226 repeats the weak pale-wear coverage on the
doors and bumper under a different light.

R03 already has useful vehicle-local noise, fixed authored hood contours,
fine scratches and vertical runoff. These are retained. Its fragment signal
is multiplied by a population field with an actual zero floor, and again by
0.72. High thresholds mean most panel samples have zero wear. It then mixes
brown lower grime **after** the pale wear and runoff. The core can mix as
much as78% gray primer into its cream base. Finally, `Normal·Incoming`
artificially scales material coverage from0.22 to1 in low-angle views. An
exposed pigment region should retain its coverage as the camera moves;
the existing BSDF already supplies angle-dependent lighting/reflection.

The candidate retains finite zero-wear areas but increases fragment/scuff
population, places lower grime before exposed abrasion, separates the pale
core from its gray scratches and removes the artificial view-dependent
coverage multiplier. The cream core base itself remains(.48,.43,.35).
No exposure, light, camera, tone-map or clean-car material changes occur.

Area-weighted scalar diagnostics use24,000 samples per native panel with a
fixed seed. These are **material fields and Base Color**, not rendered pixels:

| Panel | R03 mean wear | Candidate mean wear | R03 strong wear, mask>0.5 | Candidate strong wear | R03 mean Base Color Y | Candidate mean Base Color Y |
|---|---:|---:|---:|---:|---:|---:|
| +X door |0.0560|0.2664|2.85%|25.08%|0.1228|0.2312|
| −X door |0.0695|0.3051|4.47%|29.57%|0.1271|0.2500|
| Bumper |0.0832|0.3538|4.76%|34.70%|0.1181|0.2646|
| Hood |0.0382|0.2137|1.65%|18.75%|0.1493|0.2297|
| Roof |0.0319|0.1886|1.22%|15.93%|0.1063|0.1836|

The old grime layer alone lowered the area mean pre-core Base Color Y by
4.00% on the +X door,4.56% on the −X door and6.66% on the bumper. Its local
effect on strongly worn pixels can be larger; no pixel-level equality is
claimed. The new population also increases the grime field, but the field
is now below the exposed abrasion rather than erasing it afterwards.

The full scalar result includes distributions, fraction above0.2/0.5 and
pre/post-grime values. The audit inherits the project's R02 pure NumPy
implementation of pinned Blender4.3.2 noise. Float64 arithmetic is diagnostic,
not a native float32 equality claim. Noise frequencies, dust/runoff fields,
hood contour boundaries, bump distance and BRDF formulas are retained.

### Optics: state materials and component identity

The source main lenses are intact smoky/gray surfaces. They are **not broken
lamps**, and their pale backing does **not require lamps to be switched on**.
Dirty emission was already zero. The current dirty state keeps imported
zero-roughness chrome and dark metallic backing, whereas the clean-only
optic refinement changes those surfaces. This explains strong environmental
reflections outdoors and the dark/amber reading indoors. The main outer
thin-sheet lens and its Fresnel correction remain unchanged.

The candidate copies materials on exact native source islands:

| Native source | Physical material change | Selected faces | Other faces retained |
|---|---|---:|---:|
| Object14 | Dull fog housing; weathered main reflector |412|160|
| Object16 | Fog cover absent via all-ray transparent surface |109|0|
| Object18 | Dull fog housing; gray projector frame |1927|0|
| Object22 | Silver kidney bars only |4876|11248|
| Object154 | Pale painted main backing |1132|0|
| Object158 | Weathered silver inner frame |564|0|
| Object162 | Fog bulb absent; main bulbs retained |101|233|
| Object168 | Neutral unlit annuli, no amber tint |486|0|

These object names are merged-material labels; the selector uses connected
source islands, metric bounds and exact triangle hashes. It never hides
Object14 or18 wholesale, because they contain both fog and main headlamp
parts. The original hollow fog housing remains as a dark cavity. Cover/bulb
removal is an explicit state-dependent surface visibility change: the
meshes are retained for correspondence, but the assigned shader is fully
transparent for every ray. No source pixels, projected masks or new geometry
are used.

Silver slats, pale painted backing and weathered reflectors are plausible
material interpretations of the source; exact author BRDF values cannot be
recovered. The candidate keeps all lamps unlit. Assess the distinction between
diffuse pale backing and mirror-like highlights in both mall and garage.

## Preserved data and native guards

- Dirty body source counts5889vertices/8117triangles/24351loops are required.
- All8 optic objects and the body require complete unique source triangle
  membership, original orientation and exact native counts before assignment.
  Raw source triangle IDs map to native polygon IDs; a changed correspondence
  fails instead of silently assigning a different face.
- Before/after fingerprints include vertex positions, loop topology, face
  sizes, corner normals, every UV layer and smooth flags.
- A shared mesh gets a private data copy before material-index edits; the
  copy must retain the same fingerprints. No vertices or normals are edited.
-11,641 unselected native optic triangles keep their material indices. Existing
  material slots and original shared material graphs are checked unchanged.
- Root/object matrices and existing hide flags are checked unchanged.
- Clean, repair and bare-metal early-return paths were executed with minimal
  dummy state dictionaries; no Blender runtime is involved in that proof.

The static audit checks that the required R03 graph nodes exist in source,
that their names fit the native node-name limit, that selections are disjoint
and within bounds, and that scalar audit parameters are imported from the
same production module. It does not substitute for native RNA/material-copy
validation or a visual pass.

## Geometry remains a separate blocker

The old dirty hood lift is multiplied by`clamp(.25−x,0,1)`; it raises mainly
the −X side. Source195 shows a clear raised seam on the visible +X side,
where H stays almost flush. In the opposite close view, the old −X hood and
bumper gap are too wide. A global lift/drop gain cannot solve both sides.

The existing bumper field drops up to95mm, pushes forward75mm, moves sideways
35mm and adds two high-frequency waves. Source210's bumper upper lip appears
roughly45–56pixels higher than H at540×960, while the fixed main headlamp
vertical bounds are much closer. These are bounded manual observations, not
a solved camera-independent displacement. Source/native headlamp model and
camera residuals must be removed before fitting a physical seam field.

The source has a clear dark lower-corner trim/blanking piece visible in both
wide and close views and in garage226. The licensed dirty state lacks that
piece. The material candidate does **not** pretend that darkening an unrelated
fog cap creates this geometry. A surface-bound trim/bumper proposal requires
separate multi-angle measurements. All chassis/wheel/actor contact points,
the current hood/bumper motion, and original rear source face5479 remain
unchanged in this candidate.

### Separate kidney winding audit

Pure source parsing finds2400 opposed faces among4876 selected kidney-bar
triangles. Many are on the mirrored −X bars. The full Object22 pure source
count is2440, while the **actual H195 native receipt reports2438 before and
after the legacy attachment deformation**. Those are different numeric
measurements and must not be conflated. The current material candidate does
not flip any faces. Closed-shell topology, paired opposite surfaces, custom
normal orientation and signed volume must be checked separately before any
winding correction is justified.

## Acceptance and bounded follow-up

First inspect native F195(+X wide),F210(−X close) andF226(garage holdout) at the
same timestamps as source. Compare pale/red area hierarchy, directional
scratches, primer-core color, readability of both kidney halves, intact
main-lens transmission, pale backing versus dark projector shape, and the
empty fog recess. A brighter body alone is not a pass. Reject uniform cream
coating, repeated noise grain, emissive-looking unlit lamps or washed gray
roof regions.

Then inspect moving frames188–217 and219–232, including202/217 as close-view
holdouts and219/232 for transition/garage continuity. S12 bare-metal233–246
must remain unchanged. H and J are diagnostic baselines; later L camera/light
changes may affect appearance, so evaluate this candidate on the current
coherent source checkpoint and preserve the exact receipts.

The candidate does not close the dirty-state quality gate: geometry gaps,
lower trim, model-specific front contour and native validation of the separate
winding correction remain open. Numerical, topology and construction success are never reported
as90% similarity or visual acceptance.
