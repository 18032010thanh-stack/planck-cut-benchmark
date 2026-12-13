# S11 fixed floor supports — R12 candidate

**Status: metadata/Empty candidate only. Native floor hits have not been executed locally; GitHub construction and final anatomical contact remain open.** No camera, floor, vehicle, light, material, tool, legacy guide or actor artwork is changed by this helper.

## Source meaning and limits

The root's measured record covers every exact source frame219–232. Its F226 anchor observations are at1080×1920 and were independently checked against source219/226/232 and the enlarged F226 body crop. The source shows a plausible one-knee-down stance: one leg trails toward a shoe tip, while the other bent leg sits above a forward shoe. The silhouette alone does not establish anatomical left/right or hidden joints.

| Guide | Source F226 pixel | Fixed world metres | What it means |
|---|---|---|---|
|`owner_s11_knee_floor`|(443,1323)|(−1.6263442593,−1.7588828865,0)|Bottom trouser outline at the kneeling knee region; not knee-joint centre.|
|`owner_s11_rear_toe_floor`|(236,1324)|(−2.1003464637,−1.3517024688,0)|Visible trailing shoe-tip outline; not toe joint, ankle or heel.|
|`owner_s11_front_sole_floor`|(563,1297)|(−1.1470707993,−1.7726493680,0)|Visible outer corner of the forward shoe sole; not ankle, sole centre or pressure centre.|

The knee–rear-tip, knee–front-corner and rear-tip–front-corner distances are approximately.625m,.479m and1.042m. They permit a plausible kneeling stance without requiring stretched limb segments, but do not solve a skeleton, shoe-contact patches, centre of mass or load sharing. Do not pin anatomical joints directly to these floor points, and do not treat their centroid as a pelvis target.

Fixed-world reprojection through the existing `garage_camera_motion.camera_pose` gives14-frame RMS errors of.922,1.923 and1.864px respectively. Every individual residual is under the declared4px source-measurement uncertainty. This supports stationary floor witnesses under the source camera movement. It is not evidence that the exact anatomical assignment or camera depth is recovered. The public numerical receipt also propagates the4px observation disc into an XY uncertainty ellipse; camera/floor systematic uncertainty is additional.

The public source record contains only measurements, source-frame hashes, tracking scores and interpretation. No source image pixels are embedded or loaded by the production module.

## Native construction contract

`video01/garage_support_guides.py` exposes:

```python
support_guides()  # Pure, JSON-safe fixed point/semantic data.
build_s11_ground_support_guides(frame)  # Native GitHub builder only.
```

The native builder accepts only the matching S11 scene/frame219–232. It checks the existing camera against its scoped candidate before using the measured guides. It does not change that camera.

For each guide, a ray starts.25m above the hypothesis and travels down up to.50m against the actual `Garage floor` mesh transformed to world space. The hit must agree with the expected point within.00002m and have an upward normal. The receipt records the actual polygon index, vertex IDs, polygon world vertices, hit point, normal and a tangent derived from a real polygon edge. The tangent represents a floor direction, not the shoe's heading. An unexpected render modifier on the floor blocks binding until that evaluated surface is audited.

Only three hidden, unparented, world-aligned Empty objects are added. Every pre-existing object's type, data pointer, world matrix and render visibility are compared before/after; the floor's vertex/polygon/material-slot fingerprint is also checked. The legacy `repair_kneel` remains unchanged. Native ray success proves a floor-surface binding, never final character anatomy or contact quality.

## Root integration

After S11 world/camera construction and existing structural extras, before `_export_interactions` and `build_interaction_registry`:

```python
if shot == 11:
    from .garage_support_guides import build_s11_ground_support_guides
    supports = build_s11_ground_support_guides(frame)
    extras.update(supports['anchors'])
    receipt['garage_support_guides'] = supports['diagnostics']
```

The dictionary contains only the three new names. Do not replace `repair_kneel` or the existing drill/fender guides.

Each new Empty declares its role, interval219–232, world coordinate system, source F226 pixel, measurement uncertainty, surface object/polygon, explicit `surface_normal_world`/`surface_tangent_world`, and pending status. Its identity basis is not a surface-normal claim.

Registry suggestions, for root-owned integration:

- Add the three IDs to S11's required-support set, preserving legacy `repair_kneel` and all drill targets.
- In `_record`, if `receipt['garage_support_guides']['applied']` and the ID exists in its `contacts`, copy `normal_world`, `tangent_world`, `surface_object_id`, `surface_polygon_index` and `surface_normal_basis`. Preserve `role` and the fact that these are silhouette-surface witnesses.
- Do not infer these normals solely by adding IDs to a generic horizontal-ground list; consume the actual native ray receipt.
- Replace the old “distinct knee and shoe supports missing” gap only when this receipt is present. The replacement gap must retain pending native projection, full A/A+B limb/sole anatomy, weight and hand/tool contact. A successful surface hit does not clear character-contact approval.

No `environment.py`, registry, infra, camera, common source, mesh or phone module was edited for this task.

## Verification and remaining gates

```bash
python car_references/qa/audit_v01_s11_ground_support_guides.py
```

This uses the public measured track data and current camera helper. It checks all14 frame projections, conditioned pixel-to-floor uncertainty, fixed positions, source-declared floor bounds and static helper scope. It does not run or simulate Blender. To independently reproduce the private source template tracking, add `--reference-dir /path/to/exact219_232_pngs`; hashes must match the recorded source PNGs, and no pixels are written into the public output.

At least F226 must execute the native guard on GitHub. When S11 is next rendered, compare219/226/232 contact receipts and the actual camera. Existing beauty frames may be preserved because these hidden Empty additions do not intentionally alter image content. During the later A/A+B character stage, inspect every219–232 frame at24FPS: retain floor contact through the held source poses, determine actual limb side and joint offsets, construct the complete shoe support patches, and verify pelvis balance plus drill-grip reach. Do not stretch drawings or move the floor points frame by frame to force a pose.

Public evidence:

- `V01_R12_S11_GROUND_SUPPORT_SOURCE_TRACKS.json`
- `V01_R12_S11_GROUND_SUPPORT_NUMERIC.json`
- `audit_v01_s11_ground_support_guides.py`

These checks certify neither rendered similarity nor final anatomical contact.
