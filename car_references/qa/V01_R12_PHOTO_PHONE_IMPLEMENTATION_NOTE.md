# R12 S17/S18 physical phone candidate

Status: **implemented and numerically checked; GitHub build, native images, motion and final hand contact remain unapproved.** No local Blender construction or rendering was performed.

## Actual R12C evidence and root cause

The independent C audit is `V01_R12C_OPENING_PHONE_NATIVE_REVIEW.json`. Its six inspected PNGs match the downloaded GitHub frame-record SHA256 values. They are actual720×1280/Cycles32 canaries, not1080 finals. The comparison uses exact private-source frames, also reviewed through VideoTool. Reference pixels are confined to comparison evidence and are never production textures.

Source354/355 has no visible phone. Source356/357 shows a much smaller phone entering at the bottom; source358/359 has the raised phone; source360 is slightly closer again. The source uses held poses at entry. C356 instead places its phone top at approximately1289px on the normalized1080×1920 canvas, versus source approximately1603–1610px. Its fixed width is691.38px, whereas the visible source entry varies approximately330–390px with height.

`phone.py` still constructs the S17/S18 phone from a pixel layout at a fixed.55m, parents its pieces to the main camera, and `environment._phone` only translates those pieces upward. The existing real20cm phone is used by S03–S06 but was never used here. The issue is therefore trajectory, perspective and metric ownership as well as interface appearance.

## Candidate and retained contracts

`photo_phone_refinement.py` reuses `physical_phone.build_physical_phone_case` and the locked Tevy CC0 native asset. Case geometry, original topology/UVs, original optical components and the previously reviewed whole-component rear-lens adaptation remain in that shared builder. Height remains.200000008m and width.096786405m. The4/3 uniform metric is applied exactly once by the existing metric owner. No pose changes body dimensions.

The only edit to `physical_phone.py` is the added17/18 interval allowance and corresponding scope text. A normalized AST check confirms the existing S03–S06 logic is unchanged. Its old interval entries are unchanged.

The app is a fixed set of native flat vector meshes and font geometry on the actual front surface. Every pose uses the same interface coordinates and physical geometry. Screen UVs map a newly rendered reconstructed image onto the unchanged original screen mesh. Bottom black app chrome is a material mask within that native screen. UI strokes are flat meshes, rather than thick bevelled tubes. There are no reference screenshots, AI images or per-frame screen-space phone deformations.

Main camera, car, world, light, title, source currency curves, IDs, UVs and material recipes are preserved. The fitted main camera is checked at native construction time to prevent a silent mismatch after a future camera change.

## Pose evidence and rejected alternative

Coordinates in the following table are metres in the main camera's right/up/forward basis. The builder resolves them to an unparented rigid world matrix; the case never inherits camera scale.

| Frame | Right | Up | Forward depth | Local X rotation | Case contour RMS,1080px components |
|---|---:|---:|---:|---:|---:|
|356|−.00252|−.26678|.55798|−34.14°|5.09|
|358|.00349|−.02252|.33277|−.205°|1.26|
|360|.00420|−.01365|.32588|4.64°|1.94|
|382|.00422|−.01163|.30487|2.71°|.95|

An initial fit to only the partial356 case outline minimized its contour residual near79° tilt. That fit was rejected after checking the persistent notch and two app controls: its interface would compress upward by tens of pixels. A joint case/UI fit gives approximately34° tilt, case component RMS5.09px and UI component RMS4.23px. The full profile and the rejected alternative are retained in `V01_R12_PHOTO_PHONE_FIT_INPUT.json`.

The precise angle is not uniquely established by the source. The lower case is offscreen, the source app artwork differs from the retained authored design, and manual contour uncertainty is approximately3–4px. The joint20–40° profile is much less decisive than the case-only minimum suggested. The selected34° pose is a moderate-confidence physical candidate, not an exact reconstruction of an author's camera. No lower case or icon deformation is used to reduce that uncertainty.

354 is an unseen waist-level approach whose full projected case remains below the picture.356/357,358/359 and subsequent pairs preserve the observed drawn holds.386 is a short continuation of the late approach under substantial paper occlusion; it is explicitly marked as an inference. Continuous hand/forearm biomechanics and weight will need the later A/A+B stage, using the fixed case and real contact surfaces.

## Photograph semantics

The display is explicitly a **retained listing photograph** from one fixed world camera. It is regenerated from the reconstructed native scene by the current GitHub auxiliary EXR pipeline. Its61.5mm lens and fixed world vantage preserve the already inspected C preview framing. This camera does not follow the held case, is not described as a live rear-lens feed, and never switches to a different camera as the phone becomes upright.

The real `handheld_phone_lens_center` continues to identify the case's optical hardware. The auxiliary camera's object ID is `retained_listing_preview_camera`; the existing `phone_camera` dictionary key is only the screen-render interface alias. Registry prose must preserve this distinction. The capture excludes the current phone, UI, title and transition graphics, as a stored photograph should.

The current auxiliary contract is360×640 scene-linear EXR. That is inherited for these canaries. A final1080 render must separately establish sufficient preview sharpness; this numerical audit does not approve the final auxiliary resolution.

The retained-camera claim was checked against the actual source dependencies and native C354/C356/C360 receipts in `V01_R12_PHOTO_PHONE_RETAINED_SCENE_AUDIT.json`. Both shots build the same lookout, golden lighting at progress0, and stationary clean car with steer.25. The photo-return geometry and solar direction use a fixed F343 world basis; the main-camera argument is not read by that builder. Its frame argument only validates scope and reports main-camera metadata. Ground textures use a world-identity anchor. The visible sky uses world ray directions and a fixed HDR rotation; its camera-ray branch is not an object attached to the main camera. Clean door/front normal and front-geometry refinements have no frame or camera input.

The C receipt groups for vehicle transform, palm geometry, ground material, sky and fixed photo-return context agree after sorting unordered object/node-name inventories. This is supporting evidence for the existing shared scene, not proof of the new preview pixels: C used the old moving auxiliary camera and predates the latest front derivative. The candidate records the actual native Cycles seed and rejects animated seeds or motion blur. The auxiliary driver disables the compositor and hides the phone, UI, title and money before its scene-linear render. Main display fades/glare therefore do not animate the stored picture. The new native captures still need a cross-frame decoded-EXR comparison; file-byte identity is not assumed.

## Actual prop support surfaces

The future hold and shutter targets are ray hits on the actual native meshes:

| Anchor | Physical local point in metres after4/3 scale | Surface |
|---|---|---|
|phone_hold|(.04766076,.00066667,−.02933333)|Native case side, outward +X normal; numerical source triangle2560|
|phone_shutter|(.00115912,−.00513333,−.05839525)|Native screen plane, outward −Y normal; numerical source triangle46|

The Blender builder repeats those ray tests on the imported native meshes and records its actual polygon IDs, world points and normals. These are prop-surface bindings, not approved anatomy. The near thumb must reach the actual shutter and the far fingers must wrap behind the case. No anatomical handedness is guessed from a legacy `left`/`right` label.

Each contact empty carries `native_surface_object`, `native_surface_polygon_index`, `contact_binding_kind`, `native_surface_local_m`, `native_surface_normal_local`, `native_surface_tangent_local`, `surface_normal_world`, `surface_tangent_world` and `surface_normal_basis`. The world normal uses the native surface object's inverse transpose; the tangent uses its linear transform and is checked orthogonal. The receipt aliases are `surface_object_id`, `surface_polygon_index`, `normal_world`, `tangent_world` and `surface_normal_basis`, under `handheld_phone.S17_S18_rigid_photo_phone.native_contacts`. Root may consume these directly in `_record`; the empty's basis is not the surface normal. All case/contact anchors receive the actual visible interval356–357 or358–387. The auxiliary camera is labelled356–387 and retains object ID `retained_listing_preview_camera`.

Use the returned anchors. Do not recreate the old `(0,−.10,−.55)` or `(0,−.14,−.54)` camera-space guides. Do not overwrite the real shutter binding with the old `Phone shutter inner` centroid routine.

## Compatibility with the existing graphic transition

A real20cm upright phone is approximately.30m from the camera. The existing graphic notes use nominal depths.29–.41m, and the white transition field lies at.51m. Without a scoped compatibility change, the new case would wrongly obscure some notes and the white field.

`photo_phone_transition_layers.py` applies a single positive similarity factor.5 around the optical centre to **all currently generated note objects only at383–387**. It scales both each object's camera-relative location and its object scale. It does not modify any native mesh, UV, paper bend, ID, rotation, material or opacity. The whole note layer retains every projected vertex and all relative depth ranks. The current studio emission depends on normal and incoming-ray direction; both are invariant under this positive similarity.

The numerical check covers every vertex of every visible current note, the bounds, four frame-corner rays, normal directions, face-forward illumination and all vertex depth ordering. Projected pixel error and studio-response difference are exactly0 in the numerical calculation. The runtime repeats the projected-vertex, normal, ray, near-clip and front-of-phone checks against the actual built meshes, so a later2/16 geometry correction is not assumed to match stale stored geometry.

For the currently audited notes, the moved layer spans approximately.1246–.2232m at its widest. The nearest physical case is approximately.2915m, leaving at least.0683m separation. Its nearest paper remains beyond twice the.025m camera clip. The existing independent SOLD at.06m stays ahead of the notes and is untouched. The main transition camera must retain its existing disabled depth of field.

At387, a phone-only camera-ray material mixture applies the same.60 white/emission1 contribution as the old white field gave the former.55m phone. This is an opaque `.4*phone + .6*white` linear-radiance mixture. Making the phone transparent would incorrectly leak the already mixed background through it. At388 onward the phone and its interface are not built; the existing white field covers the scene. Notes388–400 receive factor1 and are untouched, including the existing held pose across387/388. The layer change is explicitly a graphic-compositing device, not a claim that paper physically changes size during that cut.

## Root integration API

Replace only the existing S17/S18 `_phone` branch:

```python
from .photo_phone_refinement import build_photo_phone
phone_info = build_photo_phone(frame, cam)  # None before356 and from388
if phone_info:
    extras.update(phone_info['anchors'])
    extras['phone_camera'] = phone_info['camera']
    receipt['handheld_phone'] = phone_info['diagnostics']
    receipt['phone_screen_render'] = 'REQUIRES_SAME_FRAME_BLENDER_AUXILIARY_PASS'
```

The retained photograph is rendered from the current reconstructed scene by the existing auxiliary infrastructure; the `same-frame` pass label describes native render provenance, not live optical content.

After the existing `_money_burst` call, for this new phone only:

```python
from .photo_phone_transition_layers import preserve_photo_currency_layering
receipt['photo_phone_currency_layering'] = preserve_photo_currency_layering(frame, cam)
```

Registry integration belongs to the root agent:

- S17 phone required only356–357. S18 phone required358–387. Required phone surfaces/anchors and visible hand expectation must be inactive at335–355 and388–392.
- Resolve `V01 HANDHELD PHONE` and `V01 PHOTO PHONE UI` into the S17/S18 `phone_front` occlusion group. Retain the real physical-case group as well.
- Prefer returned native surface contacts; their receipt is under `handheld_phone.S17_S18_rigid_photo_phone.native_contacts`.
- The auxiliary role is retained photo, separate from the case's true lens-centre anchor.
- Replace the obsolete generic-grip warning with the still-open anatomical wrap and native pose/motion gate. Do not mark contact approved.

No `environment.py`, `common.py`, registry, currency, workflow or render-infrastructure file was edited by this subagent for the candidate.

## Required validation

Render354/356/358/360/383/387/390 through GitHub first.354 tests intentional absence;356 tests the high-risk entry silhouette and UI;358/360 test the upright native case/capture;383 tests notes in front of it;387 tests the phone/white mixture;390 tests absence without any currency change.

Inspect body silhouette, font/UI visibility, preview crop and color, actual prop contacts, foreground note/title masks and exact source timing. Then inspect all354–392 frames at24FPS. Sparse canaries and numeric projection are not motion approval. Keep S01 cloud/glare, vehicle fascia, skyline/foliage and ground-material discrepancies from the independent C audit open; the phone candidate does not hide or solve those world problems.

## Reproducible numerical audit

```bash
python car_references/qa/audit_v01_photo_phone_numeric.py
python car_references/qa/audit_v01_retained_photo_scene.py --evidence /path/to/downloaded/r12c
```

The audit decodes only the locked native asset, reuses the exact whole-lens adaptation numerically, checks all39 phone poses, fixed dimensions, actual mesh contact rays, existing S03–S06 code semantics and the graphic-layer invariants. Its output is `V01_R12_PHOTO_PHONE_NUMERIC.json`. It does not import or run Blender and does not produce a rendered scene.
