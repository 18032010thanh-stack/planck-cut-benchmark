# Uphill meshink camera calibration candidate

Status: **GEOMETRY_PASS / isolated scratch candidate**. No actor staging, render, environment edits, material edits or release promotion.

## Finding

`stage/meshink.py:camera()` uses `sensor_height / lens / 960`, while Uphill sets `sensor_fit='HORIZONTAL'`, sensor width36mm and a1080×1920 raster. The inspected native camera has sensor height24mm. For the actual30mm camera, the old unit is0.0008333333; the correct540×960 drawing unit is0.0022222223, a **2.6666667×** correction.

`screen()`, `cast()` and `Cel.done()` all read the same module-global `unit`. A scoped replacement of that value therefore corrects all three without a new Cel implementation. Changing only a screen helper would not be sufficient. Internal screen→cast roundtrips alone also do not detect the original error, because the old functions agree with each other while disagreeing with Blender's camera.

## Small selected helper

`meshink_camera_candidate.py:calibrated_meshink(meshink, scene)` is a context manager. It reads `Camera.view_frame(scene=scene)`, normalizes its four corners to unit optical depth, derives the540- and960-axis units, and asserts equal units and a centered frame. It then calls the existing `meshink.camera(scene)` and replaces `meshink.unit` for the scope. All six preexisting meshink camera globals are restored on exit, including exceptional exit.

It deliberately requires perspective, zero camera shifts, square pixels and a9:16 uncropped/non-stereo raster. Unsupported cameras fail clearly. It does not modify the camera, scene raster, global source API, actor geometry or materials. No universal projection layer is introduced.

## Later integration, only after the actor phase opens

Use the helper immediately after the authoritative frame/camera/controls have been evaluated. Existing world-joint/contact results remain in world coordinates; do not apply the car root twice.

```python
from meshink_camera_candidate import calibrated_meshink

# Existing stage controller has already evaluated scene and controls for frame.
with calibrated_meshink(meshink, ctx['scene']) as calibration:
    drawing_xy = meshink.screen(world_contact)
    contact_depth = meshink.depth(world_contact)
    cel = meshink.Cel(frame, 'Driver', contact_depth)
    cel.mark(world_contact)
    # Existing native ink/figure drawing calls go here.
    obj = cel.done(shadow=False)
```

Keep `screen`, `cast`, `Cel.mark`, drawing calls and `Cel.done` within the same scope. Do not call the original `meshink.camera()` again inside it; that would overwrite the corrected unit. Re-enter after each evaluated frame. Existing meshink/ink globals require sequential use, as before.

When integration is authorized, the old direct-camera examples in `production/pending_uphill_actor/UPHILL_DRIVING_CANDIDATE.md` and `UPHILL_IDENTITY_DRAWINGS_CANDIDATE.md` should use this scoped call. Those documents and the shared API have not been changed here. The independent identity sheet already uses a deliberately calibrated vertical36mm sensor and does not need this change.

## One actual-anchor check

`check_roundtrip.py` opens the existing E06 projection-only blend. It reads the two actual steering grips, gear grip, three pedal-foot anchors and driver seat anchor. It compares corrected meshink screen coordinates with Blender's independent `world_to_camera_view`, then reconstructs the original world positions using both `cast()` and the unchanged optical-plane vertex formula in `Cel.done()` at layer0. No actor mesh is created.

Result in `roundtrip_report.json`:

- Original mapping's maximum error across these anchors: **482.48045 output pixels**.
- Corrected mapping's maximum error: **0.00002975 output pixels**.
- Maximum world-coordinate reconstruction error: **0.0000002682m**.
- Camera matrix/data, scene object/material counts and color management unchanged.
- Previous meshink globals restored; no rendering or actor integration.

The check used the actual saved E06 frame380 camera, not a new fit. The correction derives the current lens each time and does not depend on that particular camera position. Existing per-drawing depth-layer bias in `Cel.done()` is retained; it can offset finished vertices slightly in depth and is not a contact/silhouette approval. Render occlusion, glass transmission, finger wrap, pose drawing and visual fidelity remain later actor-stage work.

## Palette implication

`stage/meshink.py:material()` emits its existing mapped RGB values through an Emission shader. Emission still passes through scene color management. The identity sheet uses **Standard / Medium High Contrast**, whereas `uphill/native.py:setup_scene()` uses **AgX / AgX - Medium Low Contrast**. Therefore the same native palette is not guaranteed to display identically in the final environment, even though no light-shading response was added. This candidate leaves both material mapping and scene view settings untouched. Review the actual integrated palette when that stage is authorized; the geometry check makes no color approval and introduces no new color pipeline.
