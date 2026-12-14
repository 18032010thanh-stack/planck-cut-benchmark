# S07 — rigid 20 cm listing phone candidate

**Status: frozen for scoped GitHub canaries; native image, motion and anatomical contact acceptance remain pending.** This is a numeric/construction candidate, not a quality pass or a completed environment review round.

## Evidence and root cause

H source `32db8c57e7504fdb5ba210d3fb77ad794262f3d9` used a camera-parented phone with a fixed screen rectangle throughout S07. The supplied film shows the body approaching the observer, moving down, and rotating slightly over F125–141. The existing camera moves independently; those two changes must be separated. H actual receipt matrices at F125/129/135/141 agree with this candidate's unchanged 52 mm, vertical 36 mm camera model to at most `2.43e-7` in matrix components.

The original reference is 1080×1920, 24 FPS, zero-based frames, SHA256 `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`. All source pixels remain private. The public fit-input JSON contains measured coordinates, thresholds, rejected samples and source-decoded-PNG file hashes only. Its source measurements are separate from the actual H render receipts.

Visible straight edges fit the licensed Tevy body's actual projected mesh better than a uniformly normalized version of the old rectangle. For the four calibration frames, the virtual-corner rectangle fit has component RMS approximately 5.39–5.95 px for the old aspect and 0.58–1.72 px for the Tevy aspect. The selected solution subsequently fits the **actual native mesh silhouette**, using rigid six-degree-of-freedom poses. No individual corner deformation is permitted.

### Correction to the earlier metric estimate

The earlier reported legacy height, 26.652 cm, was an arithmetic error. The actual legacy builder/gate expression is `0.55 × 36 / 52 × 1346 / 1920 = 0.266935096 m`, or **26.6935 cm**. Uniform option A would therefore use the constant factor `0.7492458013`. The selected option B uses the existing Tevy source metric directly and none of its fits depends on that erroneous number. Its source case becomes 0.200000008 m high and 0.096786405 m wide after the existing single `4/3` root scale. Twenty centimetres is a consistent inferred production metric, not a measurement of the author's real handset.

## Implemented candidate

`video01/listing_phone_motion_refinement.py` adds one isolated S07 builder. It reuses `physical_phone.build_physical_phone_case`, the real native body/screen geometry, and the unchanged S17/S18 vector-app factory. The handset is resolved into a proper world rotation and position each absolute frame. The root has no camera parent; no part scale or mesh pose is animated.

Four measured poses at F125/129/135/141 control a shape-preserving C1 interpolation. Relative camera-forward distance reduces from 0.42273 m at F125 to 0.39091 m at F141. F142–151 continues the last measured motion under the existing dissolve, with the derivative blended over two frames. This continuation is explicitly inferred. F141's wavy upper/left edge and F144–149's strong optical transition are not copied into case geometry.

`physical_phone.py` receives only an explicit scope7 interval `(125,151)`, a guard forbidding alternative S07 intervals, and matching descriptive text. Existing Q source `6682b411b5e07eb15c18cf05691506623e4081b4` logic is protected. After removing exactly this new scope and guard, the whole-module normalized AST remains `975a2e3d71d8c085393a1c9e91dbaa1462c90352687d3384093ea414fc05b301`. The S03/S05 builder including Q unit normalization is unchanged. The S17/S18 UI factory and frozen `phone.py` are unchanged.

## Secondary UI measurements

Keeping the old native app factory unchanged would misplace the shutter by about 6 px horizontally and 18 px vertically at full resolution, despite the correctly fitted body. Ray-plane inversion across F125/129/135 shows these are static layout offsets. The candidate authors one fixed S07 layout:

| Group | Fixed source-supported change | What remains fixed |
|---|---|---|
| Top notch | Centre `(563.3,434.25)`, width210, height58.6, radius29 in the existing vector design coordinates | One flat vector pill on the same glass; no animated correction |
| Shutter | Centre `(569,1425.75)` instead of `(574,1444)` | All three physical circles and their radii/depth order |
| Selector group | Translate `(-3.2,-11.15)` design px | Border, track, blue button, Photo and Video move together; fonts and shapes retained |
| Capture lower boundary | Design Y1574.6 instead of1587 | Real native screen vertices unchanged; fixed authored UV rectangle |
| Photo glyph depth | 100 µm physical separation ahead of its blue plane | Same bounded physical clearance as the Q fix; no layout shift from the depth change |

These are static S07 UI edits. They do not alter the shared factory, the case, any character component, or other shots. F141 is held out from UI calibration because its source image begins to distort optically.

| Frame | Notch bbox RMS before→after | Shutter visible-arc distance RMS before→after | Blue bbox RMS before→after | Capture boundary RMS before→after |
|---:|---:|---:|---:|---:|
|125|5.03→0.38 px|12.30→0.70 px|7.75→0.82 px|11.58→0.29 px|
|129|5.04→0.17 px|12.80→0.74 px|7.91→1.00 px|12.00→0.21 px|
|135|5.52→0.42 px|13.40→0.83 px|8.00→1.24 px|12.20→0.11 px|
|141, holdout|7.54→3.55 px|13.02→2.59 px|6.77→1.75 px|7.93→4.50 px|

The notch/blue figures compare bounding-box components; shutter and capture figures measure distance to the projected physical circle/line. They are different metrics and must not be added into a single similarity score. Source thresholds carry approximately 1–2 px uncertainty early in the shot. The candidate does not erase the larger late-frame optical residual by changing glyphs or phone shape per frame.

## Geometry and contact proof

| Frame | Role | Native silhouette component RMS | Maximum observed-point distance |
|---:|---|---:|---:|
|125|Fit key|0.377 px|1.789 px|
|127|Unfit holdout|0.705 px|1.980 px|
|129|Fit key|0.445 px|2.400 px|
|131|Unfit holdout|0.532 px|1.652 px|
|135|Fit key|0.356 px|1.052 px|
|138|Unfit holdout|0.670 px|3.246 px|
|141|Fit key on clear straight edges|0.510 px|1.976 px|

These values cover the documented visible straight-edge samples, not every contour pixel, hidden source edge or optical wave. No additional key was inserted to fit the intermediate holdouts. All 27 frame rotations remain orthonormal with determinant1. The closest real case point is approximately0.350 m from the observer across the candidate interval. Finite-difference continuity checks at129/135/141/143 show position-derivative mismatch below`7.8e-10 m/frame` and rotation-vector mismatch below`1.5e-8 rad/frame` at a`1e-5` frame half-step. This is a mathematical continuity proof, not rendered motion acceptance.

The following new contacts use ray intersections on the actual native source triangles, then transform with the same root:

| Anchor | Actual supporting surface | Numeric source triangle |
|---|---|---:|
|`phone_hold`|+X body side|2560|
|`phone_shutter`|Native screen beneath the fixed shutter centre|46|
|`phone_bottom_support`|Lower case surface|15398|

The numeric report stores barycentric coordinates, local points/normals/tangents and world/projected values at all five canaries. The Blender builder repeats ray binding against its **evaluated imported mesh** and records the actual polygon indices; those indices need not equal the pure glTF triangle indices. The body and screen also expose explicit actor-occlusion roles. These are prop support witnesses, **not anatomy or grasp approval**. The final drawn hand, thumb direction, palm support, and occlusion order still require A/A+B review.

## Capture and root integration API

Replace the S07 legacy `_phone(cam,u)` call and both old camera-parented grip empties with:

```python
from .listing_phone_motion_refinement import build_listing_phone
phone_info = build_listing_phone(frame, cam)
extras.update(phone_info['anchors'])
receipt['handheld_phone'] = phone_info['diagnostics']
```

The existing downstream `phone_info['camera']` auxiliary registration remains valid. The helper checks shot/frame metadata, the active camera's matrix, PERSP type, lens, sensor gate and shifts before constructing the phone. It refuses duplicate old phone/capture producers. Apply it to both ordinary S07 F125–143 and the same-frame outgoing S07 component F144–151. Do not alter the global dissolve to compensate for the phone pose.

All UI objects stay under the physical phone root. The independent auxiliary camera copies the unchanged main world camera at the same absolute frame; it has no handset parent. This retains H's reconstructed scene photograph optics and is not labelled footage from the tilted phone lens. The existing GitHub pass must render and pack the 360×640 scene-linear EXR into the native screen. Body, rear identity objects, app geometry and titles are excluded from that capture. Native receipts must verify the actual source frame, image hash, packing and color management.

The helper does not edit environment hooks, infrastructure, main camera, lighting, world, car, transition weights, fonts, actor drawings or the shared S17/S18 module. Root owns integration. Old QA normalizers that only recognize the previous scope string must be updated narrowly to recognize this explicit scope7 extension; they must retain all Q protected-function checks. The new probe compares against the full Q protected AST.

## Remaining native gates

1. Render native canaries **125/129/135/141/147** through GitHub. Compare same-frame full-resolution case silhouette, native bezel, top notch, shutter, readable Photo, selector spacing and capture edge. Confirm no old static phone or duplicate UI remains.
2. Verify actual contact ray hit/polygon diagnostics, one root scale, independently positioned capture camera, scene-linear EXR hash and screen image persistence after blend reopen. Native source-triangle/raster differences cannot be cleared by this pure proof.
3. The Tevy glass is narrower than the source capture area by roughly8–15 px at the side borders. Its real mesh is deliberately retained. Treat the exact native bezel/capture mismatch as open; no pass is claimed from the fitted outer contour.
4. Review all27 frames F125–151 at24FPS after the still canaries. The inherited dissolve begins later than the weak source incoming veil, and source F141 onward contains optical deformation. Those transition residuals remain separate. No continuous-motion pass is declared here.
5. Final actor grip, shutter press, view direction and occlusion remain deferred under the agreed production order. No audio review was performed.

## Reproduction

```bash
python -m py_compile car_references/video01/physical_phone.py car_references/video01/listing_phone_motion_refinement.py car_references/qa/probes/audit_s07_listing_phone_numeric.py
python car_references/qa/probes/audit_s07_listing_phone_numeric.py
```

The probe reads frozen coordinate measurements and the locked decoded asset, verifies protected functions, executes the actual production guard prefix without Blender, projects every candidate frame, checks held-out edges, compares actual H cameras, and binds source-mesh contacts. Its JSON records module hashes. **Blender was not invoked locally.** The CC0 Tevy source and its already-locked decoded derivative are reused; no new asset, AI image or reference-frame texture was introduced.
