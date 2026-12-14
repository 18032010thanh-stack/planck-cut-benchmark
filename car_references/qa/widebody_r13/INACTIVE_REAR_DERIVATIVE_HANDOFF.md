# Inactive clean E46 rear-track / overfender candidate

This candidate has **no production callsite**. It adds a fixed rear-track hypothesis and a finite, source-mounted bolt-on rear overfender. It must be evaluated together with the joint camera/ego fit. Applying it alone to the old pose makes the opposite-side F500 tire displacement worse. Native construction, shaded appearance and continuous motion remain unverified.

## Scope and evidence

The source reference shows bolted overfenders and a wider rear stance. The independent source-only F508 review downgraded its nearly edge-on dark rim centre; it is not a tight cap constraint. Conditional F512/F515 measurements support a rear offset in approximately +0.086 to +0.152 m per side under the current camera/pose assumptions. The joint candidate chooses **+0.120 m per side**, not a uniquely established real-world dimension. Front track is not independently measured.

The helper rejects dirty and repair states. Their arch/track applicability is still OPEN; this proposal must not invalidate the retained dirty motion M188–246. Source/native comparison boards and source frame crops remain private and are not stored in this public handoff.

## Attributed source and derivative notice

Original model: **BMW M3 E46**, by **Márcio Meireles / MMC Works**, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Original model page](https://sketchfab.com/3d-models/bmw-m3-e46-f1b00ff37d504629b10031da32bc7497). Locked GLB SHA256: `8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e`.

Changes made by this candidate: fixed outward translation of both rear hub carriers; new finite overfender sheets and small hex bolt heads derived from source paint triangles; a straight rear damper map retaining each upper mount centre and relocating the lower mount with the widened carrier. Original body, roof, hood, window, rim, tire, rotor and hub meshes are not reshaped. Existing UVs and materials are retained. The repository's code licensing remains separate from the attributed third-party model/derivative asset.

## Exact bindings and metric contract

| Physical assembly | Original native hierarchy | Candidate pivot, metres in car-local XYZ |
|---|---|---|
| Rear left, +X | `rear-right-steer` node42 → `rear-right-spin`41 and caliper `Object_219`29 | `(0.8578740311, 1.2492440939, 0.3203319907)` |
| Rear right, −X | `rear-left-steer` node44 → `rear-left-spin`43 and caliper `Object_236`30 | `(-0.8608816218, 1.2492439747, 0.3203319907)` |

Moving the steer parent translates the entire rolling mesh, including tire/rim/disc/hub, and its nonspinning caliper sibling together. It does not rotate the caliper with the rim. Native wheel spin/steer axes, rear Y/Z, all radii, wheelbase and front pivots remain unchanged.

Rear pivot spacing changes from 1.4787556529 m to **1.7187556529 m**. The authored cap face is 0.1025 m outward of each pivot; the 0.132 m lip is not the cap. The frozen pivot contract SHA256 is `1015207f7574604ce77a53c8d2c13b570017bbe7882163a36d4a97a528144a5e`.

## Finite shell and suspension construction

Each overfender attaches to exact triangles of the locked source paint owner `Object_12/door_4/...`. A 45-sample finite arc, −15° to195°, spans a 0.470 m mounting radius to a 0.355 m opening radius around the unchanged rear axle Y/Z. The lip clears the widened source tire's outward extent by 12 mm. The shell is 3.5 mm thick and closes its opening, mounting and end boundaries. Eleven small hex bolt heads per side are a standard hardware inference; their exact count/profile has not been measured from the source. Neither reference pixels nor a camera-dependent silhouette generate these meshes.

Each sheet has 720 vertices and718 faces; total additions are two sheets and22 bolt-head meshes. Independent numeric checks establish closed oriented manifold surfaces, nonzero face areas, and at least **32.5 mm radial clearance** from the source tire cylinder over every sheet triangle. The attachment sheet straddles the actual source supporting plane: the outer sheet is just outside and the inner sheet lies about1.2–2.4 mm inside. This is an actual surface-bound seam, not a floating rail.

The source rear dampers are two1186-vertex subsets of `Object_93/shock-absorber_46/...`; the two front subsets are separate in Y. The rear map keeps the upper bracket centre fixed, moves the lower centre ±0.12 m, rotates the straight damper approximately17.796°, and changes its axial length by a factor1.058186. Perpendicular cross-section dimensions remain unchanged. This is an inferred compatible wider-suspension arrangement, **not** reconstruction or engineering validation of unseen control-arm hardpoints. No no-slip or ordinary-road mechanical acceptance is claimed.

## API and integration gate

Pure functions in `car_references.video01.widebody_rear_derivative_r13`:

- `candidate_pivots()` and `candidate_cap_centres()` return the frozen metric hypothesis.
- `pivot_contract_sha256()` identifies that hypothesis.
- `derive_flare_geometry()` derives the finite shell from source triangles.
- `damper_maps()` returns the two bounded rear maps.
- `rear_rolling_correction(yaw, yaw_origin)` returns the exact additional signed longitudinal hub travel for the **same continuous root path**: `−deltaX * (yaw−yaw_origin)`.

The native opt-in entry point is `apply_joint_candidate(vehicle, joint_contract)`. There is no caller in environment/infra. The contract must have schema `V01_R13_REAR_TRACK_JOINT_CANDIDATE`, the frozen pivot SHA above, rear delta0.12, `fixed_across_frames=True`, `camera_and_ego_refit=True`, and the64-character SHA256 of the actual joint-fit source in `joint_fit_source_sha256`. It verifies the original incoming hubs, source hierarchy, actual native mount triangle geometry, unit root scale and clean state before mutation. Existing body/wheel positions, UVs, material slots, topology and corner normals are checked after application; only the two rear damper subsets may change their positions/normals.

The old `departure_wheel_motion_r13` guard deliberately rejects the widened pivots and is unchanged. Do not loosen it. A joint candidate must integrate all four hubs from its actual continuous root path and the candidate pivots, then apply their wheel rotations before contact/smoke diagnostics. The correction identity above applies only when comparing two pivot sets on the same path; it cannot compensate for reusing an old path after a root-motion refit. Do not reset wheel phase at the F499/F500 cut. Lateral drift remains separately reported.

## Verification and remaining gates

The adjacent numeric audit reads only the locked GLB, not reference images. It independently checks source hierarchy, source-triangle barycentric mounting, shell orientation/manifold closure, triangle-to-tire-cylinder clearance, damper endpoints/singular values, and the turning-rigid-body hub-speed correction. Python compilation passes. **No Blender was executed locally.** Native import, helper application, save/reopen, paint/UV appearance, bolt visibility and motion still need GitHub evidence.

Initial native review should cover the two rear-quarter views F500 and512/515 under the same joint camera/root candidate, including source-aligned cap/arch/body and tire-ground contact comparisons. F508 remains a low-confidence cap holdout. If this geometry is accepted as the clean car asset, crosscut consistency must also be checked in clean rear/front-quarter/coastal scenes; a shot-only shape switch is not an acceptable final integration. Dirty/repair state remains a separate unapproved applicability question. S16 late cirrus structure and dark-road mismatch are unrelated OPEN issues.
