# R15 contour / common-clock scene diagnostic — frozen handoff

## Decision

This is an **inactive static native diagnostic**, permitted only at frames **500,512,515,525**. Motion is **rejected**: peak acceleration is62.203m/s², with body-longitudinal59.818 and body-lateral58.205m/s² extrema. The optimizer reached its fixed85-evaluation limit without convergence. There is no next optimization variant in this handoff.

The new method uses106 visible rear-window **outer trim/paint curve samples** across504/508/512/515/518/522. Unresolved arcs are excluded. It replaces named mesh-corner correspondences with source-to-native polyline distances, normalized to8effective constraints/frame. Front tire contacts are rectangles, including a deliberately broad smoke-obscured region at508. Fixed rear track is+.12m per side; front track, wheelbase, wheel diameter, roof/window anatomy and both traffic scales are unchanged.

One method was executed twice: the original numerical execution finished, then reporting failed on a NumPy int64 before q could be saved. Root explicitly authorized one identical technical recovery, retaining objective, initialization, bounds and85evaluation limit. The original lock, exact recovery-only patch, prefix hash and recovery reason are preserved. Recovery saved q0 and q_result before report calculations. Git receives the JSON checkpoints; optional binary NumPy arrays remain private scratch.

## Loadable files and integration

- `car_references/video01/departure_contour_candidate_r15.py`: plain-Python evaluator; no SciPy or Blender dependency at import.
- `car_references/qa/departure_r13/CONTOUR_SCENE_CANDIDATE_R15.json`: pinned compact payload with exact500/512/515/525evaluations, all curve controls and fixed scales.
- `car_references/video01/departure_joint_native_r15.py`: native-only adapter, no production caller added by this agent.

Evaluator APIs:

```python
vehicle_state(frame)               # position/yaw plus analytic derivatives
vehicle_build_state(frame)         # construction fallback and steer
camera_pose(frame)                 # location/target/lens/roll/sensor convention
traffic_state('van'|'yaris', frame) # fixed-scale constant world velocity
wheel_motion_state(frame)          # widened hubs, tangent integral relative500
widebody_contract = derivative_joint_contract()
```

All evaluator calls fail outside500..533. No pre500 clamp, hidden time gap, S22 bridge or old-camera road fallback is supplied.

Native integration after the existing scene is built:

```python
apply_s23_joint_candidate(scene, result, frame)
# After the ordinary packed save and actual reopen:
verify_s23_joint_candidate(scene, frame)
```

The adapter requires `result['s23_joint_diagnostic_build']` with exact schema `V01_S23_R15_JOINT_DIAGNOSTIC_PREBUILD_EXCLUSION_01`, enabledtrue, currentframe, the three ordered exclusions, unchangedproductionhistoryguardtrue, productioncallbackfalse and staticcandidateonlytrue. It refuses already-built smoke/deposit objects. It marks result/scene `pose_diagnostic_only=True`; the parent-owned planners/assemblers must reject these as production frames.

The adapter reconstructs the complete vehicle dictionary from actual native root, wheel diagnostics, source-pivot guards and anchor objects. It applies the existing guarded widebody derivative, updates each actual wheel by its own widened hub-tangent distance, and preserves the original native F500 angular phase as a phase origin only. That origin does not assert a valid pre500 launch.

The van's original node quaternion is recovered from the exact decoded licensed GLB, with Blender axis conversion; incoming rotation must be the source orientation or the exact old builder spin. Its root and wheel orientation follow the new constant path. Yaris retains every existing guarded native wheel partition and scale. No vehicle is laterally displaced by a collision-avoidance patch.

Original current-frame metadata is retained in `pre_R15_joint_diagnostic`. Current camera, vehicle/wheel/traffic records and interaction world matrices are rebuilt from actual objects. A scene-owned native witness binds parentage, matrices and mesh position/topology/UV/material-slot hashes. Save/reopen verification is read-only.

## Required actual native objects

| Scope | Required native identity |
|---|---|
| Ego | One clean root tagged asset_source_sha2568f35afdd…; normally `V01_E46_ROOT` |
| Wheels | `front-right-spin/steer`, `front-left-spin/steer`, `rear-right-spin/steer`, `rear-left-spin/steer`, resolved by actual wheel diagnostic names |
| Anchors | Actual front_wheel_left/right and rear_wheel_left/right empties under ego root |
| Rear derivative | Exact source body/damper owners and nonspinning rear calipers required by `widebody_rear_derivative_r13` |
| Camera | Actual `scene.camera` / `Reference camera` |
| Van | One native root with asset_id`kei-van`; wheel_FL, wheel_FR, wheel_RL, wheel_RR |
| Yaris | Existing `approaching_compact_car` receipt root and all4exact wheel partitions; asset_id`approaching-yaris-2020` |
| Current road | Existing mesh `Sale road continuous surface`; it is measured and preserved |

## World status

**Current city geometry is unregistered to the R15 camera.** The adapter does not move facades, road, curb, palms, lights or ground. It records the exact preserved world matrices and road mesh hash. It raycasts all actual tire hubs against the real existing road and records each native support hit/miss and actual lowest wheel vertex. A support miss is retained as a diagnostic failure; no hidden floor, deleted wheel or relaxed production support guard conceals it. Actual native asset/source/pivot/hash mismatches still fail closed.

This static diagnostic exception does not approve a coherent environment. The ground-footprint proof concerns the three fitted vehicles and Z0metric geometry; it is not a road-layout pass. S22camera/staging and the future bridge into500remain open.

## Main numerical evidence

| Check | R15 result |
|---|---:|
| Fixed static tracking RMS,34frames |0.33865px|
| Feet coordinates within existing5pxbounds |8/8scalar checks|
| Minimum conservative ground SAT axis separation |+3.08496m|
| Hero speed range |6.589..34.075m/s|
| Peak acceleration |62.203m/s², near526.375|
| Peak yaw rate / yaw acceleration |4.059rad/s /34.429rad/s²|
| Van constant speed |16.338m/s|
| Yaris constant speed |22.612m/s|
| Plain-Python evaluator vs SciPy |maximum1.43e−14|
| Signed wheel integral derivative vs instantaneous tangent speed |9.33e−9m/s|

The133quarter-frame footprint samples cover500..533; full source hulls include exact derivative flare/bolt vertices. The minimum SAT gap is positive. This is conservative planar convex separation, not a screen-overlap test or an exact triangle collision certificate.

### Exact reviewed canaries

Coordinates are metres; yaw is radians; all camera lenses are43.7962800818mm. Full precision is in the payload.

|Frame|EgoXY|Ego yaw|CameraXYZ|
|---|---|---:|---|
|500|(-.339118,-.720000)|-.030475|(2.143211,5.005250,2.223918)|
|512|(-1.685173,-8.087026)|-.763879|(2.131542,4.603590,2.223918)|
|515|(-3.327301,-11.072878)|-.815771|(2.128624,4.503175,2.223918)|
|525|(-7.420990,-22.026805)|.300228|(2.118900,4.168458,2.223918)|

### Known image errors

|Frame|Outer-window curve RMS / max|Roof holdout error|
|---|---:|---:|
|504|4.25 /9.00px|not a held-out roof here|
|508|5.01 /10.52px|+11.01px, outside6pxbound|
|512|3.25 /6.09px|+6.34px, inside7pxbound|
|515|8.08 /19.95px|+1.72px, inside8pxbound|
|518|1.80 /3.60px|+3.07px, inside6pxbound|
|522|5.52 /9.67px|−1.32px, inside4pxbound|

Painted-front maxX remains short by24.93px at508 and30.30px at512, versus the held-out4pxbounds. Model definition is the original painted mesh at car-localY<−1.8m, excluding tire/mirror/rod. This is a **conditional source/model discrepancy**, not proof of globally impossible fitting: the bounded solver did not converge, and the source front overfender/holdout semantic pairing is undergoing separate read-only review. Do not attribute all residual to camera or all residual to body width.

Front contact-region excessX is−4.89px at508,−.35px at512,0at515 and−1.04px at518. Rear caps are still materially wrong:512(−15.70,+11.18)px;515(+30.88,+5.83)px;522(−16.09,+7.68)px;526(+37.90,+6.15)px. Late yaw is weakly constrained where only one reliable rim remains visible. The525wireframe visibly overextends the source rear outline. These are reasons to inspect actual canaries, not acceptance claims.

Compared with the same newly traced outer curves evaluated under frozenR14, R15 improves504/508/512/518but worsens515/522. No aggregate “similarity percentage” is reported.

## Private review artifacts

Only derived numeric data/code enter Git. Source frames/crops and diagnostic overlays remain private:

`/workspace/scratch/402d7626200e/departure_r15_work/PRIVATE_R15_SOURCE_WIREFRAME_F500.jpg`
(and508/512/515/525/533).

These overlays are mathematical geometry projections on the exact source, **not renders**. The green outer loop was independently validated against actual native508/515camera/pose receipts before fitting. The handoff has not run Blender locally or dispatched GitHub jobs.
