# R12S S23 static-optics build recovery

**Status: scoped diagnostic recovery; production trajectory remains unresolved.**

Actual run `49186658948`, commit `3b80dc760484dd9f44ae23bbf8b2c34fb05eabcf`, failed F508, F515 and F530 during ordinary scene construction. Each retained log reaches `build_departure_tire_deposits` and raises `Historical tire contact does not meet native road polygon`. No beauty frame or packed/reopened scene was produced. `apply_s23_pose_diagnostic` had not run. The generic missing packed-scene message in the receipt is a consequence of that earlier exception, not evidence of a second packing defect.

The full receipt/log hashes and traceback excerpts are in `ACTUAL_FAILURE_EVIDENCE_LOCKS.json`. The local public numeric audit reads the existing pure callback and road construction, without importing or running Blender.

## Concrete cause

The original continuous road is a box centred at `(-8, 0, -0.10)` with dimensions `(18.3, 180, 0.20)`. Its top is Z0 and its X limits are −17.15 to +1.15 m. That geometry is not moved by the S23 facade helper. The unchanged legacy departure path carries the **left rear contact centre outside this road rectangle for 25 absolute 1/8-frame samples, F503.000 through F506.000 inclusive**. The maximum is at F504.500: `(1.28258833435, -0.56700812037, 0)`, **0.13258833435 m beyond the road edge**. The right rear history stays inside.

All later output frames reconstruct that same prefix from F500. Current F508/F515/F530 rear contacts can be on the road while their earlier material-deposition history is not. Thus skipping a failing current frame, increasing the ray distance, relaxing the 20 μm gap tolerance, or masking the exception cannot repair this physical contradiction. The curb and walk are raised; adding a Z0 extension would conceal the wheel/curb conflict.

The failed native logs did not print the first rejected sample coordinate or hit normal. The numeric audit therefore labels F503 as the **predicted first outside-rectangle sample**, not a recovered native BVH coordinate. The actual exception and this deterministic out-of-bounds prefix establish a concrete build blocker without claiming an unrecorded native witness.

The production contact guard, car trajectory, road, curb, native mesh and scale remain unchanged. The correction below isolates static optics from history that was already explicitly excluded from its assessment. It does **not** repair production motion, approve a replacement trajectory, or authorize assembling these images into a final video.

## History-dependent construction inventory

| Construction | Dependency | Static diagnostic action |
| --- | --- | --- |
| First S23 legacy smoke stream | `_departure_rear_emitter` sampled over the old path | Do not append this stream |
| Second S23 fixed-origin smoke stream | Time-dependent legacy haze used by VDB retirement | Do not append this stream |
| Common smoke build loop / S23 radius2.2 adjustment | Those two appended streams | Receives no S23 emissions; other shots keep the existing path |
| `refine_departure_smoke` | Old tire history, VDB bake, packed sidecar, material, removal of legacy streams | Do not call in this diagnostic build |
| `build_departure_tire_deposits` | Every historical native rear contact from F500 | Do not call in this diagnostic build; mandatory in ordinary production |
| Original main car snapshot, spin, steering | Existing pose at this frame | Build unchanged; diagnostic helper then replaces only the explicit static snapshot |
| Road, curb, lighting, facade, trees, passing van and approaching compact | Fixed world or independent contextual traffic | Build unchanged; existing diagnostic metadata refreshes projections and keeps context registration pending |

The VDB helper changes `volume_bounces` only to support the excluded medium; the diagnostic build need not perform that medium-specific adjustment. It does not create a separate smoke light or mutate the world shader. No other history-dependent S23 geometry was found in the inspected call chain. The new helper guard rejects any remaining identified S23 puff, VDB object or tire strip; it does not silently hide a leftover.

## Exact shared integration proposal — root applies these changes

This package changes only `video01/departure_pose_diagnostic.py` plus its own QA files. It does **not** edit `environment.py`, `infra/render_job.py`, the contact helper, or any motion callback.

### 1. Driver: opt in before `module.build_scene`

In `build_native_scene`, immediately after `arguments` is created and before the builder call:

```python
if frame in request.get('s23_pose_diagnostic_frames', []):
    if (request['stage'] != 'env_canary'
            or config['builder_module'] != 'car_references.video01.environment'
            or type(frame) is not int
            or frame not in (500, 508, 515, 522, 530)
            or shot_override is not None):
        raise RuntimeError('S23 diagnostic prebuild exclusion requires explicit supported V01 canaries')
    arguments['s23_static_diagnostic'] = True
```

Keep the existing later `render_native_scene` gate, pose mutation, metadata refresh, explicit `pose_diagnostic_only` flag, and both assembly rejection guards. Plan validation already requires a unique, sorted, explicit supported subset of request frames in `env_canary`; retain it. No request field enables this for production frames by default.

### 2. Builder signature and early scope validation

Add the trailing optional argument `s23_static_diagnostic=False` to `build_scene`. Immediately after `shot,start,end,environment,state=row`, before `common.clear_scene` or any geometry build:

```python
if type(s23_static_diagnostic) is not bool:
    raise ValueError('s23_static_diagnostic must be boolean')
if s23_static_diagnostic and (
        shot != 23 or shot_override is not None
        or frame not in (500, 508, 515, 522, 530)):
    raise ValueError('Static S23 builder mode is limited to explicit optics canaries')
```

The driver supplies the `env_canary`/request check, because the scene's stage metadata is assigned after the builder returns. Do not invent a persistent scene property to authorize the prebuild skip.

Immediately after the ordinary `receipt` dictionary is created:

```python
if s23_static_diagnostic:
    receipt['s23_static_diagnostic_build'] = {
        'schema': 'V01_S23_STATIC_DIAGNOSTIC_PREBUILD_EXCLUSION_01',
        'enabled': True,
        'frame_zero_based': frame,
        'excluded_builders': [
            'legacy_s23_puff_streams',
            'refine_departure_smoke',
            'build_departure_tire_deposits',
        ],
        'production_history_guard_unchanged': True,
        'production_motion_callback_supplied': False,
    }
```

These exact property values are validated by the diagnostic helper. The boolean `production_history_guard_unchanged` describes the scoped integration and is backed by a byte hash in the offline audit; it is not a claim that the production trajectory is valid.

### 3. Skip only the two S23 emission appends

Keep existing `position`, `yaw`, `travel`, `spin`, `steer`, camera, and `departure_motion_fit` assignments. Wrap only the two S23 smoke appends:

```python
if not s23_static_diagnostic:
    smoke.append((_departure_rear_emitter(u),u,.72*6.,_departure_rear_emitter))
    smoke.append(((.5,-1.2,.07),u,.30*4.*(1-.40*u)))
```

Do not wrap or change the generic smoke loop, which serves other shots.

### 4. Skip VDB/history builders while retaining independent context

In the existing post-build `if shot==23:` block, preserve this ordering:

```python
from .approach_yaris_refinement import refine_approaching_car
from .city_facade_refinement import refine_city_facade
if not s23_static_diagnostic:
    from .departure_smoke_vdb import refine_departure_smoke
    receipt['departure_smoke_refinement'] = refine_departure_smoke(
        cam, frame, _departure_pose,
        legacy_diagnostics=receipt.get('departure_smoke_native_streams'))
receipt['approaching_compact_car'] = refine_approaching_car(cam, frame)
receipt['city_facade_refinement'] = refine_city_facade(cam, frame)
if not s23_static_diagnostic:
    from .departure_contact_history import build_departure_tire_deposits
    deposits = build_departure_tire_deposits(
        frame, vehicle,
        lambda absolute_frame: _departure_pose((absolute_frame-500)/33.))
    receipt['departure_contact_history'] = deposits['diagnostics']
```

This keeps the default call order and effects. Do not insert synthetic success receipts for skipped builders. Their absence is explained by the explicit prebuild-exclusion contract and the static diagnostic receipt. No failure is caught or ignored.

## Helper change and validation

`apply_s23_pose_diagnostic(scene,result,frame)` remains the only public callable. Its revision is now `V01_R12_S23_STATIC_POSE_OPTICS_DIAGNOSTIC_02`. Before car/camera mutation, it validates the exact frame-scoped prebuild contract and refuses a scene containing identified S23 history objects. It records that contract under `s23_pose_diagnostic.prebuild_history_exclusion`. Existing four-wheel native road/support, canonical geometry/UV/material, camera gate/projection, fixed-world, and metadata-refresh checks remain active.

The public offline audit passes five valid frame contracts and rejects ten malformed/missing/mismatched contract cases. It verifies that the check precedes root pose mutation, repeats the pure optics inversion/syntax check, measures the unchanged history, and verifies the unchanged contact-helper hash. No native construction or image was run locally. The old frozen optics JSON is not overwritten; this recovery receives its own manifest.

Reproduce:

```bash
python -m car_references.qa.s23_diagnostic_recovery_r12.audit_recovery
```

## Recovery and preservation

Recover **F500, F508, F515, F522, F530** under the new explicit diagnostic build contract. F508/F515/F530 are observed failed jobs. F522 is predicted to encounter the same prefix; F500 has no out-of-road historical sample but should be rebuilt under the same exclusion contract for a consistent static-optics set. Do not declare F500/F522 failed before their own receipts exist.

Preserve the successful R12S **F36, F135, F141, F390** PNGs/receipts and every other successful independent job. The lock records the actual hashes of these four verified outputs. They need no recovery because of this S23 issue. Their technical success does not imply visual acceptance.

Required native recovery review: confirm the explicit builder flag and exclusions, no VDB/legacy tire-history objects, each original tire supported on the original road at the new static pose, refreshed matrices/projections, fixed canonical dimensions and UVs, and no admission to production motion/final assembly. Then inspect the five actual images for rigid optics and residual geometry/context differences. Production S23 path, wheel slip, support, acceleration, tire history and smoke remain open and must later share one physically defensible callback.
