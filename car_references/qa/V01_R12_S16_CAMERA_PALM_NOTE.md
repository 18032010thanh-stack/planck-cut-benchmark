# V01 S16 — rigid camera and coastal palm candidate

**Status: frozen for GitHub canaries F300, F309 and F329; no visual quality pass.** Scope is the 40 frames F293–332, followed by comparison at 24 FPS. Camera/car/palm reconstruction belongs to the Video 1 environment stage. Character art and final anatomical contact remain downstream.

## Evidence and causes

The supplied reference was viewed across F293–332, including full-size F309, F329 and F332. The car and palms remain almost fixed while the camera advances slightly and the sun/cloud field changes rapidly. Structural patch measurements confirm a small camera dolly. The reference car rear and roof become slightly larger; the distant palms remain nearly stationary.

The recovered R07 F309/F329 images are actual render previews at **432 × 768**, not native 1080 acceptance images. They expose two separate structural issues:

1. The inherited 43 mm camera frames the whole car reasonably but shows too much flank and front-wheel/mirror separation. Its mirror lies roughly 90–113 px left of the reference after scaling to native coordinates. The rear lamps lie 25–57 px away from their corresponding source bounds. Fitting only a whole-car bounding box hid this depth/perspective error.
2. `common.beach` placed tree tops using image points near the visible crowns. The inherited PWA crown and skirt span about 54% of native tree height, while the reference upright palms show longer exposed trunks. Whole-tree scaling cannot fix crown size, stem length and grounding together. The nearby leaning crown also begins about 120 px too far right and extends almost 200 px too low.

Reference identity and measurement provenance are stored in [V01_R12_S16_CAMERA_FIT_INPUT.json](V01_R12_S16_CAMERA_FIT_INPUT.json). All structural patch coordinates and correlation scores, including ambiguous measurements, are retained in [V01_R12_S16_SOURCE_PATCH_TRACKS.json](V01_R12_S16_SOURCE_PATCH_TRACKS.json).

## Camera solution

The car remains a rigid parked E46 at **(-0.9, 0, 0)**, yaw zero and original scale. The fixed camera lens is **28.02846995 mm**, with a vertical 36 mm sensor for the native 1080 × 1920 portrait frame. At F309:

| Parameter | Value |
| --- | --- |
| Camera location, metres | (-0.29798856, 4.11294745, 0.88673148) |
| Camera azimuth, radians | -1.45884487 |
| Camera pitch, radians | -0.01573434 |
| Forward unit vector | (0.11170393, -0.99361697, -0.01573369) |
| Dolly distance per 20 frames | 0.06790458 m |
| F293–332 total dolly | 0.13241392 m |
| Constant camera speed | 0.08148549 m/s |

The camera moves along its fixed forward vector, with fixed lens and bearing. This produces the observed near-car growth while preserving distant palm bearings. A robust fit retained 28 structural correspondences, with **0.588 px coordinate RMS**. Two tail-lamp patch matches at F316/F324 were rejected because repeated texture and changing illumination produced motions inconsistent with all other structural features; the rejected observations remain in the input ledger. The initial all-match residual was 4.13 px. No video frame is used as a rendered background or texture.

Geometric fit at F309 uses exact source-mesh components and authored plate corners:

| Landmark | Source annotation | Inherited camera | Candidate camera |
| --- | --- | --- | --- |
| Rear lamp bounds (x0, y0, x1, y1) | (625, 944, 889, 1082) | (670, 919, 946, 1051) | (614, 935, 906, 1085) |
| Visible mirror bounds | (606, 898, 653, 938) | (493, 896, 564, 939) | (595, 894, 656, 931) |
| Rear window upper-left landmark | (745, 739) | (737, 736) | (753, 745) |
| Left plate upper corner | (993, 997) | (1007, 969) | (978, 994) |
| Distant horizon Y | about 936 | 978.74 | 936.48 |

The combined lamp, mirror, window, roof and plate coordinate RMS decreases from **44.65 px to 9.57 px**. These numbers describe geometry, not overall similarity.

### Remaining tire difference

The source rear tire appears much wider/outward than the retained native tire. Its lower left bound is annotated near X490. The original projection is X561.77; the candidate is X565.51. Camera variants prioritizing this tire bound worsened lamp/mirror perspective without resolving the difference. The candidate therefore retains the original tire profile, radius, axle and contact rather than distorting the vehicle. This approximately 75 px residual remains an explicit model/silhouette issue for the native review and any subsequent justified vehicle-asset refinement.

## Palms and physical support

All four palms remain fixed world objects. The method reuses the locked CC0 Nature Palm Kit and the existing `PWA_ARTICULATED_FAN_SKIRT_V2` geometry. Each crown retains its native vertices relative to one another, its existing curved fans/skirt, atlas, UVs, materials and topology. A single uniform scale and rigid placement sets its observed size/orientation. A cloned native bark shaft is extended below the existing 8.3 m attachment height to support that crown. This follows the same established shaft/crown method already used by the S23 palm helper.

The source root of the left upright is visible. The middle root and the far leaning root are partly occluded by the actor, and the near leaning root is outside the frame. Their hidden depths are inferred. The selected world geometry gives tall upright palms about 30.6 m and 25.8 m above ground; the leaning palms rise about 8.7 m and 14.3 m. These values result from one rigid camera, a shared ground plane and the observed root/crown perspective; they are not recovered author measurements or botanical certification. The nearby leaning shaft is about 22.8 m long and tilted about 58.9°. Its hidden root lies beyond the right side of the frame.

A leaning tree cannot be grounded by lifting its lowest tilted base corner to Z0: that would leave the other half of the basal cut hovering above the ground. Both leaning basal rings are instead planted beneath the plane, with the highest basal vertex at Z0 and a continuous above-ground trunk. The upright rings sit on Z0. Their hidden below-ground stem portions have no visible end cap.

The following are alpha-supported geometric bounds from the licensed atlas, not raster acceptance:

| Palm | Inherited crown bounds at F309 | Candidate crown bounds at F309 | Source bounds / limit |
| --- | --- | --- | --- |
| Left upright | (-32, 555, 113, 803) | (0, 477, 110, 660) | left edge cropped; top477, right110, bottom660 |
| Middle upright | (216, 679, 320, 853) | (223, 639, 303, 768) | (219, 643, 311, 764) |
| Far leaning | (83, 792, 182, 912) | (37, 731, 157, 860) | (35, 733, 160, 857) |
| Near leaning | (870, 427, 1224, 781) | (747, 345, 1082, 585) | left747, top345, right beyond1080, bottom585 |

The near palm's right boundary is a lower limit at the image edge, not an assertion that the hidden silhouette ends at the provisional X1150 measurement field. No per-frame object placement or camera parenting is used. Camera dolly alone determines the small projected palm drift.

## Existing contacts and atmosphere integration

The parked car root and original rear-quarter triangle **5479**, barycentric weights and surface normal remain unchanged. At F309 the exact selected surface point projects to **(567.98, 1048.56)**, inside the annotated hand footprint. At F329 it projects to **(568.70, 1050.84)**. This preserves a genuine native body-surface target; it does not approve palm/finger anatomy or contact animation.

The inherited seated ground-root candidate stays at its exact world position. It projects to (238.75, 1459.29) at F309 and (230.47, 1473.03) at F329. This is 21–30 px left of the previous approximate body-base calibration and must be considered during later A/A+B character pose construction. No actor part has been translated, stretched or redrawn in this stage.

Changing the lens and pitch also changes each pixel's world direction. The coastal sun must therefore be reconstructed through the new ray API. Root integration owns `coastal_atmosphere.py`, Nishita RNA direction, the licensed cloud structure and the existing sparse palette remapping. This camera module does not alter those files or their fitted RGB values. A native S16 pass requires the atmosphere and camera to be integrated together.

## API and receipt

New source: [beach_camera_refinement.py](../video01/beach_camera_refinement.py).

```python
pose = camera_pose(frame)
basis = camera_basis(frame)  # origin, forward, right, up, focal_pixels
ray = pixel_ray((x_px, y_px), frame)  # camera-forward depth1, world vector
unit_ray = pixel_ray((x_px, y_px), frame, normalize=True)
x_px, y_px, forward_depth_m = project_native(world_point, frame)
receipt = refine_beach_context(frame, actual_scene_camera)
```

Pixels use the native **1080 × 1920**, top-left-origin convention. With the default ray, `origin + depth * ray` places a point at the specified camera-forward depth in metres. This matches the old solar helper's use of a non-normalized ray. The visible sun-disc radius should also be reviewed after the focal-length change; preserving its old world radius alone does not preserve its apparent angular size.

Use the camera pose in S16 only. Call `refine_beach_context` after the existing `common.beach` world and the actual camera have been constructed. The helper verifies the locked palm asset, selects precisely four existing PWA roots at the inherited world positions, clones only their instance meshes, checks source/UV preservation and rigid crown translation, and checks planting. It records each operation and native camera contact projection in its returned receipt and scene custom property `beach_camera_refinement_json`. All other objects' data pointers, transforms and render visibility are guarded.

## Validation and next gate

[audit_v01_s16_camera_numeric.py](audit_v01_s16_camera_numeric.py) reads the locked E46, verifies selected native components, evaluates the existing source PWA geometry/UV arithmetic and independently projects old/new world points. The PWA helper is [native_s16_pwa_projection.py](native_s16_pwa_projection.py). Results are in [V01_R12_S16_CAMERA_PALM_NUMERIC.json](V01_R12_S16_CAMERA_PALM_NUMERIC.json).

Syntax checks passed. Native-pixel ray/project round-trip error is 2.27e-13 px. The car root, yaw, scale, native contact triangle and original tire dimensions remain fixed. All numeric planted-base checks passed. **No local Blender execution or render was performed**, and the runtime Blender guards have not yet been exercised by a successful native artifact.

Render F300, F309 and F329 on GitHub with the integrated atmosphere. Review rear lamps, mirror/flank occlusion, roof/window perspective, retained tire residual, hand-surface projection, near leaning crown silhouette, visible trunk support, upright crown/skirt proportions, horizon, sun disc and cloud/color continuity. Then inspect every F293–332 frame, the fade/cut boundaries and the 24 FPS clip. Preserve any unrelated successful shots. A successful render or these numeric checks cannot mark S16 visually approved.
