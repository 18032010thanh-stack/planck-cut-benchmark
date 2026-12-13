# V01 R12 — independent S17/S18 code and ground-contact audit

Status: **candidate; native render and motion QA remain pending**. This audit is read-only for production code. The root production agent made the reported contact corrections. The reviewer has not executed Blender or rendered locally, and does not award a shot pass from arithmetic or source inspection.

## Scope and evidence

- Production module: `video01/photo_return_refinement.py`; S17/S18 hooks in `video01/environment.py`.
- Dependencies reviewed: `common.py`, `palm_geometry.py`, `phone.py`, and `infra/render_job.py` auxiliary capture.
- Reference range: V01 F335–392. Native canaries remain F343, F354, F356, and F360, followed by the complete continuous range at 24 FPS.
- Locked palm source: `assets/nature-palm-kit.glb`, SHA-256 `28175de1f330404e3c1875267f4685839d467badb1ae859f569a5a89947638df`. The inherited project copy was read; no asset was replaced or downloaded.
- The paired JSON records the inspected source hashes, the complete contact witnesses, the original defects, and the corrected candidate. It is a numerical/code audit, not a visual similarity score.

## P1 defects found and corrected

### 1. Plant locators were on an assumed ground plane rather than the constructed surface

The initial terrace ended at horizontal depth 18 m with top Z = 0. The lower street occupied depths 18–26 m with top Z = −0.25 m. The right palm locator was at depth 22.75718996 m and Z = 0, and the left plane-tree locator was at depth 18.904 m and Z = 0. Both were above the street. This was a definite physical contact error, even if a camera framing could conceal it.

The root correction constructs the street over depths 18–25 m, the sidewalk over depths 25–28.4 m with top Z = −0.14 m, puts the small left foliage at depth 17.2 m on the terrace, and obtains the far foliage height from the actual descending terrain segment. The far foliage root is at depth 29 m and Z = −0.3504807692307693 m. Both plane-tree locator gaps are numerically zero.

### 2. A grounded palm locator still left the native trunk over the street

The first fix put the palm locator at depth 25.11753658913748 m on the sidewalk. It did not ground the complete native trunk. `common.palm` centers a root on the whole crown/trunk bounding box; that root is offset from the trunk axis. The reused source meshes, root pivot, uniform height scale, and yaw must all be included in the contact test.

The source PWA bounds in Blender axes are `(35.356101989746094, −2.2846741676330566, 0)` to `(40.49797821044922, 2.970228910446167, 11.1258544921875)`. Its root pivot is `(37.927040100097656, 0.3427773714065552, 0)`. At height 12.2 m, the scale is `1.0965449897413952`. The requested yaw is 0.35 radians. With those actual transforms, the bottom 12 cm of the trunk occupied depths **24.28088918056369–25.294092514381497 m**. Its near edge extended 0.71911081943631 m over the street.

The second root correction moves the crown-centered locator along its fixed ground ray to depth **26 m**, retaining Z = −0.14 m. The complete native base-ring footprint now occupies **25.16335259142621–26.176555925244017 m**, inside the sidewalk. The near-edge margin is 0.16335259142621 m. This keeps the native trunk geometry and its scale intact.

The corrected locator is `(-0.0494467863873429, 17.78095267944913, −0.14)` and projects at F343 to `(1070.1158475139778, 866.6052465384569)`. This differs from the initial observation `(1070, 871)` by about 4.40 pixels at 1080 × 1920. The bounded position inference is justified by the complete physical footprint; a coordinate match at a floating or unsupported root would be invalid.

### 3. Parking paint continued across the terrace edge

The three original far marking segments crossed depths 18.029, 19.107, and 20.898 m while their paint stayed at Z = 0.004 m. The latter two continued well across the lower street. The root correction clips each far endpoint to depth **17.82 m**, before the curb begins at depth 17.85 m. The strip width is 0.065 m; its actual corner extent also remains before the curb. Paint remains a 0.006 m thick strip centered at Z = 0.004 m, on the terrace.

## Native API and coordinate checks

- No new P0 import or native API failure is evident from this source review. This is not a substitute for execution on the pinned GitHub Blender runtime.
- The pure camera basis agrees with the environment camera's local optical-axis roll convention. The environment wrapper explicitly sets a vertical 36 mm gate; the projection factor `1920 × lens / 36` is consistent with that gate.
- The new context is defined in the fixed F343 world basis. It is not rebuilt in the instantaneous moving camera's coordinates. Native skyline parts have no hierarchy that would cause the transform to be applied twice.
- `_box` local Y follows the horizontal camera-forward basis, so the stated terrace, road, sidewalk, and terrain depths match their geometry.
- Plane-tree clones would inherit hidden object flags from the hidden generic templates, but the new code explicitly unhides the returned root and objects. Palm instances are new objects over retained mesh data. The PWA adapter changes only new foliage/skirt mesh datablocks and retains the source trunk.
- The phone capture uses `cam.data.copy()` and a copied camera matrix. Setting the capture lens to 61.5 mm does not alter the 41 mm background camera. Auxiliary rendering excludes phone/title prefixes, and the money transition appends `Money` to those exclusions. The camera, resolution, render settings, and each object's original hidden state are restored in `finally`.
- The auxiliary texture is a new same-frame scene-linear EXR from GitHub Blender, not reference footage. Its image mapping, optical field of view, and appearance still need native comparison.
- The finite spherical solar mesh needs no billboard-normal update when moved. The physical SUN, Nishita rotation, and directional world-dot nodes are intentionally fixed in world space.

## Remaining native QA gates

1. Compare F343, F354, F356, and F360 directly to the matching reference frames. Confirm skyline architecture and roofs, full palm silhouette and base contact, curb and marking visibility, car scale, steering, and reflection response.
2. Inspect F335–392 at 24 FPS. The linear camera track stops at F357; check the stop under the phone rise and verify the background neither jumps nor changes optical scale at F357/F358.
3. Inspect the actual F356/F360 auxiliary image and screen. Check viewport crop/aspect and the different phone-camera field of view using native screen landmarks. Code separation alone does not prove the correct image.
4. Recheck F383–392 phone/money/white-field layering. Prefix exclusion is implemented, but only native render receipts and images can verify the resulting appearance.
5. Lower-priority numerical observation: the solar mesh is placed at `750 × direction` from world origin, while the directional fit uses a ray from the F343 camera. The projected finite mesh center is approximately `(49.00, 615.72)`, rather than `(42, 610)`. The direction-based sky and finite mesh have about a 9 pixel center discrepancy at 1080 × 1920. Inspect this on the native canary before assigning a visual defect; no production change was made during this audit.

The discovered P1 contact defects are corrected in source and verified by the paired arithmetic. **S17/S18 are not approved or locked by this report.**
