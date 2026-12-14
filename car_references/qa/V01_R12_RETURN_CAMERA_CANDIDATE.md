# R12 S17/S18 fixed-world optical camera and rigid phone retarget

**Status: frozen numeric candidate; native construction, images and continuous motion remain unverified.** No local Blender process or render was run. No source image is included in the production helper. Root owns the integration and GitHub canaries.

## 1. Root cause and evidence

The inherited `photo_return_refinement.camera_pose()` uses a constant 41 mm lens, a small dolly/tilt until F357, then a stationary camera. H receipts confirm those actual camera fields. The source instead has a common scale change across clouds, a palm, city roofs, car lamps and ground. A moving camera would generally give those disparate depths different displacement. One common focal scale reconstructs the measured motion while keeping their geometry and the cloud field fixed.

The source cannot establish whether its author used optical zoom or an editorial scale operation. A real focal change is the chosen native reconstruction; this is not a claim to recover the author's rig. There is no rendered-image warp, moved backdrop, animated cloud compensation or added sensor shift.

`V01_R12_RETURN_CAMERA_STATIC_INPUT.json` contains 78 accepted source-coordinate observations, 154 rejected observations with reasons, source identity, original 1080 × 1920 / 24 FPS coordinates, and actual H receipt camera samples. There are 27 training and 51 held-out observations. Entire landmark groups and frames 335, 355 and 376 are held out. The overlapping `later_cloud_core` patch is excluded to avoid double counting. Original pixels remain private evidence, never scene assets.

The tracker uses luminance normalized cross correlation at full resolution, scale-grid spacing 0.004 and subpixel peak interpolation. NCC below 0.90, title overlap, cropped landmarks, phone-covered geometry and opaque transition frames are rejected. The approximate zoom initializes a bounded search; **matched patch centres**, not the search prediction or discretized patch scales, supply the camera fit. The search bounds and all accepted measurements are recorded so that its limitations are inspectable. Compression, interpolation and source animation prevent treating these coordinates as exact physical ground truth.

| Model | Training component RMS | Held-out component RMS | Held-out maximum point distance |
|---|---:|---:|---:|
| Fixed principal (540, 960) | 0.506 px | **0.430 px** | **1.218 px** |
| Free principal (540.644, 963.407) | 0.425 px | 0.477 px | 1.424 px |

The simpler fixed-principal model generalizes better. Free-principal improvement on training data does not justify a sensor shift. The selected function is:

`s(frame) = 1 - 0.007804427586226347 × (min(frame, 384) - 343)`

`lens(frame) = 41 mm × s(frame)`

All location, target and roll fields equal the inherited **F343** values throughout F335–392. At F343 the old and new Python camera fields are exactly equal. The optional native hook deliberately performs no F343 camera mutation; a GitHub readback must still prove its actual matrix is unchanged.

The R02 native hook explicitly right-multiplies the tracking quaternion by the local optical Z roll, matching `environment._camera` and the pure camera basis. This replaces the Euler-axis convenience call only; the coordinate fit, all camera/phone numeric solutions and contact projections are unchanged.

| Frame | Lens | Source support |
|---|---:|---|
| 335 | 43.559852 mm | Three accepted tracks through opening fade |
| 343 | 41.000000 mm | Exact inherited camera anchor |
| 355 | 37.160222 mm | Nine accepted tracks; frame held out |
| 357 | 36.520259 mm | Ten accepted tracks; phone entering lower image |
| 360 | 35.560314 mm | Two unobstructed static tracks |
| 370 | 32.360499 mm | Six accepted tracks |
| 382 | 28.520720 mm | Three accepted tracks |
| 384 | 27.880757 mm | Palm and ground reach the hold |
| 386 | 27.880757 mm | Both tracks still hold |
| 387–392 | 27.880757 mm | Continuity inference under notes/flash/opaque white |

A free stop fit gives F384.009 over all accepted data; the integer hold is F384. The palm's late tracked centre changes by only about 0.17 px between F384 and F385; the ground is also essentially stationary through F386. F387 has no accepted static track. F388–392's opaque white field supplies no camera evidence. This limitation is separate from the well-supported earlier zoom.

## 2. Whole-device retarget, preserving the existing 20 cm phone

The existing `photo_phone_refinement.phone_pose()` resolves its pose using the inherited camera basis internally. Merely passing it a different main camera would shrink the phone and its UI. `retarget_phone_pose(frame, inherited_pose)` therefore solves a rigid root transform before native construction. It changes no case vertex, rear optical component, UV, material, UI layout, metric or child hierarchy.

The immutable fit points are 47 exact vertices on the XZ silhouette of the hash-locked native Tevy case and 14 points on the existing UI plane. All geometry stays at the established 20 cm height. The solve uses a proper SO(3) rotation and translation only, with finite-difference reprojection, bounded line search, near-plane guards and deterministic results. It preserves the inherited drawn pose sampling while compensating the independently continuous camera zoom.

| Frame | Fit component RMS against inherited projection | UI component RMS against inherited projection | Source case contour RMS | Source case maximum point distance |
|---|---:|---:|---:|---:|
| 356 | 0.630 px | 0.503 px | 4.663 px | 11.203 px |
| 358 | 0.128 px | 0.132 px | 1.294 px | 3.831 px |
| 360 | 0.262 px | 0.214 px | 1.982 px | 7.324 px |
| 382 | 0.624 px | 0.578 px | 1.136 px | 4.893 px |
| 386 | 0.671 px | 0.628 px | No independent case measurement | — |

F356 already had the largest partial entry/silhouette uncertainty. Its three source UI landmarks have 4.541 px component RMS after retarget versus 4.234 px inherited. The whole-case contour improves slightly, but this is a **tradeoff requiring native visual review**, not a new source match pass. There is no unsupported hand/arm extrapolation.

Changing perspective cannot make every vertex of a thick rigid body keep exactly the same pixel while preserving its metric. At entry, unseen/offscreen vertices differ by as much as 42 px; later rear/thickness points reach about 13 px. These values are not the visible silhouette or UI error and are reported rather than hidden. Native edge shading, occlusion and motion must decide whether the residual is acceptable.

Across 39 phone frames, rotation remains proper and orthonormal. The nearest visible case point is 0.197968 m at the late hold, safely beyond the inherited 0.025 m near plane. F354–355 stay outside the image. No phone scaling or UI-only motion is applied.

The native body contact stays on triangle 2560, barycentric `(0.691337869, 0.097798737, 0.210863394)`. The shutter contact stays on native screen triangle 46, barycentric `(0.306164776, 0.194031769, 0.499803455)`. The audit resolves their points, normals and tangents through the new rigid root at F356/358/360/370/382/386/387. Native evaluated contact readback is still required. No actor anatomical contact pass is claimed.

## 3. API and root integration order

New production module: `video01/photo_return_camera_motion.py`.

1. Build the inherited return context. It defines fixed geometry and lighting from F343 and must not be rebuilt in an animated camera coordinate frame.
2. Use `camera_pose(frame)` to construct the corrected main camera **or** call `apply_camera_motion(camera, frame)` once on the inherited camera. The hook rejects an already-built handheld phone and preserves sensor, clip and DOF settings. Do not apply both methods.
3. Obtain `inherited_pose = photo_phone_refinement.phone_pose(frame)`, then `pose = photo_return_camera_motion.retarget_phone_pose(frame, inherited_pose)` for F354–392. Root supplies this as an explicit override to the existing builder **before** native geometry/UI/contact construction. Do not mutate the completed root after writing its contact receipt.
4. The retained listing/photo capture stays the existing fixed world camera at **61.5 mm**. It is not parented to the handheld phone and does not inherit the new main lens.
5. Build and fingerprint the physical phone, contact bindings, occlusion mesh and all UI under the single corrected root. The builder's receipt must describe the actual override; a stale inherited `phone_pose(frame)` receipt is insufficient.
6. Preserve currency and SOLD with their inherited optics in the separate native scene-linear FX layer described below. This camera helper does not modify that system.

Other public pure APIs: `camera_basis(frame)`, `project_native(points, frame)`, `pixel_ray(pixel, frame, normalize=False)` and `camera_contract(frame)`. Camera scope is F335–392; phone retarget scope is F354–392. F334/F393, booleans and nonfinite frames fail. There is no reset at F387.

## 4. FX coupling must be resolved before U beauty

`currency_motion.project_paper()` derives paper geometry and projection from its camera gate. Feeding it the corrected main lens changes folds and note overlap, not only size: preliminary visible-vertex displacement reaches about 40–79 px at F384–387 and 144 px at F390. A global camera-depth similarity factor preserves projection only when the optical gate is unchanged. Under the new gate, multiplying the old factor by the zoom would additionally reverse SOLD/notes order at F387 and cross the conservative near-depth guard later.

Root approved a separate **native scene-linear RGBA FX pass** for notes and SOLD. It must use inherited 41 mm optics and basis for F383–392, then the inherited cabin camera corresponding to F393–402, preserving geometry, UVs, folds and the existing `currency_studio` emission response. The FX pass and native note coverage are inserted through Blender's compositor at the correct linear stage before the display transform. Two already AgX-transformed PNGs must not be alpha-overed and described as equivalent.

The current note/title mask uses accurate Cryptomatte because raw ObjectIndex had stochastic coverage holes with transparent notes and the white transition. Preserve that native fractional note mask; ObjectIndex 1901 remains an identity/debug tag. SOLD must not be mistaken for note coverage. The independent helper will document its state restoration, packing, per-frame provenance, compositor order and remaining differences. No currency or common render file is changed by this candidate.

## 5. Verification and required canaries

The public pure probe `qa/probes/audit_photo_return_camera_motion.py` reproduces the coordinate fit, free-principal comparison, 58 camera poses, 39 rigid phone poses, native mesh correspondence, source contour/UI residuals and transformed contact frames. It verifies exact F343 Python fields, deterministic solves, protected source hashes and scope guards. It projects physical points from 0.3 to 625 m and verifies the common optical scale algebraically. It does not execute Blender.

`qa/probes/track_return_camera_source.py --frames-dir PRIVATE_EXACT_FRAME_DIRECTORY --output PRIVATE_COORDINATE_JSON` reproduces the original tracking from exact zero-based source PNGs. It emits coordinate evidence only. Do not commit those private PNGs or use them as textures.

First integrated canaries: **343, 354, 356, 358, 360, 370, 382, 386, 387, 392**, plus F393/F402 for FX transition optics. F343 proves camera/scene anchor preservation; F354 proves hidden entry; F356/358 prove phone perspective/UI; F370/382 prove continuing background zoom; F386/387/392 prove no camera reset and correct layers. Native construction must read back camera matrices, 20 cm case dimensions, unit root scale, all child membership, contact triangles, phone image capture identity, FX optics and note/title mask integrity.

After image risk frames, review the entire F335–392 interval at 24 FPS against the exact source, including held drawing poses, phone entry and notes/white transition. Current output is a numeric candidate. Neither whole-scene quality, actor contact, audio nor continuous motion has passed.
