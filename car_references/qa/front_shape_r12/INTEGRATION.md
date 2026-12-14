# Native optical helper integration

Status: **candidate; native execution and image QA pending**.

## Hook

Root owns the shared builder. After `build_vehicle`, after any current clean front geometry/normal refinements, call:

```python
from .clean_front_optical_refinement import refine_clean_front_optics
receipt['clean_front_optical_refinement'] = refine_clean_front_optics(vehicle)
```

The function accepts only the native vehicle dictionary. It has no frame, camera, viewport, image or source-pixel argument. Dirty/repair/other non-clean states return a no-op result before reading the GLB or importing bpy. Reapplying the identical helper to the same vehicle returns the existing receipt; a different helper hash requires a rebuild.

The returned record is also stored in `vehicle['diagnostics']['clean_front_optical_refinement']`, and in root property `clean_front_optical_refinement_json`. `refresh_vehicle_diagnostics` updates the existing vehicle diagnostic record. No interaction-registry or support-coordinate change is required because every source vertex, UV, normal, object transform and physical contact is preserved.

The builder's older `clean_front_optics` material-face counts and `fog_disk_alpha` are explicitly marked **historical/superseded**. Their source/halo geometry records remain valid. The new receipt lists actual effective material-face counts on all four scoped meshes and the current non-emitting fog-cover model. The original `thin_sheet_fresnel` inventory receives a new entry taken from the real new material's optical properties. This closes the stale-metadata issue identified in the independent static review; `refresh_vehicle_diagnostics` alone only refreshes wheels and cannot supply these optical updates.

## Scope and preservation

Only four original source mesh material assignments change: 109 fog-cover faces, 101 original low fog-bulb faces, 242 inner reflector faces and 270 outer projector faces. Three new materials are created. No mesh, image, object, light, world node or compositor node is added.

Before mutation, every source mesh coordinate and triangle index is checked against the locked licensed GLB. After assignment, fingerprints prove preservation of position, topology, UV, normals, smoothing and sharp edges. Unselected face assignments and the original material-slot prefix are checked explicitly. Existing material graphs, painted body, camera/light/world and all scene-object transforms/modifier visibility are checked separately.

Source halo geometry, main headlamp clear sheet, black housings, fog reflector chrome, body paint, current intake derivative, splitter, tyres and ground contacts are retained. Stored phone-photo invariants remain compatible: this material recipe has no time dependence, no frame-dependent emission, and no camera-dependent shading switch.

## Canary request

Native API/build gate first, followed by actual beauty frames **36, 181, 290**. **52** is the temporal/low-view holdout and needs a new native image for the new helper. Existing S36/Q181/Q290 are the baseline for source version attribution; historical H52 has no static intake derivative and cannot be used as if it were the current whole-car baseline.

Runtime `native_guard_status=PASSED_IN_THIS_NATIVE_BUILD` means only that the material scope and preservation contract passed on that real Blender build. `visual_pass` and `motion_pass` remain false. The numeric audit is not a substitute for these native receipts.

The most important optical risk is grazing-view F36/F52: the direct bulb-center ray misses the cover at F36, so the image depends on actual source reflector/occlusion behaviour. Do not repair this by returning to an emitting cover or a camera-facing card without new evidence and a physical explanation. Radiance5.0 and roughness0.18 are explicit canary priors and may need bounded revision after actual images.

No shared builder, vehicle.py, existing front helper, camera, world or render driver was edited by this package.
