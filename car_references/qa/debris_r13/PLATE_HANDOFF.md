# S24 early plate: bounded rigid pose candidate

**Ready for a native canary, with visible residuals and motion still open.**

The existing H plate at576–580 shows a broad diagonal face where the exact source is upright and narrow. The old debris fit script uses the superseded dolly camera, while production uses the measured fixed camera with changing focal length. Camera staleness is real but cannot explain the large orientation difference. `PLATE_NUMERIC_CANDIDATE_AUDIT.json` separates the camera-only projection delta from the pose error.

The candidate preserves the original0.53×0.115m plate, font, geometry, materials and child transforms. It changes only the plate's rigid local pose over568≤frame<590. Four source orientation keys571/574/578/580 control continuous axis angles in one fixed world basis. There is no camera following, texture warp, object/image scale, source texture, new lighting or physics pass. The translation follows a frozen constant-velocity flutter prior; it is inferred staging, not a recovered aerodynamic simulation.

Independent planar fits gave unstable depth3.15→2.98→4.89→4.07m. These positions were rejected. Two joint trajectory candidates were evaluated and the simpler flutter prior retained. Quaternion shortest-path interpolation then failed the576 holdout, so the final interpolation uses the rigid long-axis direction and twist with an analytic natural cubic. No further joint fitting follows that method change. The582–590 join is an explicit inferred cubic bridge to the original590 pose and unchanged outgoing590→592 derivative. At590 and later the helper returns `None`, preserving the complete original pose/floor/contact logic.

## Integration

Import `plate_pose_override` from `car_references.video01.s24_plate_pose_r13`. Immediately after the existing `_pose_at(key, frame)`, before assigning `piece.rotation_euler`, use:

```python
plate_candidate = None
if key == 'plate':
    plate_candidate = plate_pose_override(
        frame, baseline_plate_poses=POSES['plate'], origin_world=origin, yaw=yaw)
    if plate_candidate is not None:
        position = Vector(plate_candidate['location_local_m'])
        rotation = Euler(plate_candidate['rotation_euler_xyz_radians'], 'XYZ')
```

Keep the existing `piece.rotation_euler = rotation`, floor clamp from590 onward, and `piece.location = position` order. Add the returned candidate metadata to the plate diagnostic only when it is not `None`; retain no scene-dependent state. All other pieces continue through their original paths. The helper pins only the plate `POSES` value, `_make_plate` function, camera module and frozen data; it deliberately does not pin the complete `crash_debris.py`, so the intended external hook does not invalidate the guard.

## What the numeric evidence establishes

Across1409 sampled subframes the rigid basis is orthonormal within1e−15, its native XYZ Euler representation reconstructs within1e−12, and the conservative plate prism stays at least0.0637m above the local pavement plane. C1 checks cover rotation knots and the582/590 joins. All129 quarter-frame samples590–622 return no override. Maximum sampled translation speed is5.06m/s and angular speed1554.73°/s. The revised inferred join reaches23.19m/s² acceleration (the rejected incoming-derivative join reached82.20m/s²). This remains an authored flutter path, not a verified force history or collision result. The actual left/right derivative at590 is continuous; no contact impulse is assumed.

Corner component RMS in1080×1920 coordinates is10.28px at571,7.09px at574,4.37px at578 and5.46px at580. Independent582 is10.78px, exceeding its8px manual uncertainty; it remains open. Frame573 is a rotation holdout only because it participated in the translation fit; its21.50px residual also remains open. The576 silhouette now stands narrow in the intended region, but its faint/dust-covered upper end still differs. The clipped570 endpoint also differs materially. These are not passing similarity numbers.

The source574 back appears blank while retaining a country band. Native construction may not reproduce that face behavior; this pose candidate preserves the asset so the native image can distinguish orientation from that separate construction issue. Source/H pixel comparisons stay private.

## Required next evidence

Render571/574/576/580/582 as planned, then review570 and the connected568–590 sequence before retaining the candidate. The582–589 bridge has no rendered acceptance yet. Compare exact source timestamps and inspect actual back/front lighting, text orientation, dust/actor occlusion, entry timing and return into the unchanged late path. No scene pass, physical-contact pass, motion pass or similarity percentage is claimed.

Reproduce the numeric proof with `python car_references/qa/debris_r13/audit_plate_pose_r13.py`. No Blender is invoked by this audit. The protected late path and the source `_make_plate` must remain unchanged.

## Review correction: actual590 seam

The first handoff incorrectly matched the replaced586→590 derivative and special-cased that incoming branch in its continuity audit. Parent review identified the error. The final analytic Hermite joins the unchanged590→592 derivative for both translation and rotation, and the audit now compares the actual left/right evaluated poses without a special case. No source key, plate dimension, early translation fit, or late pose was changed.
