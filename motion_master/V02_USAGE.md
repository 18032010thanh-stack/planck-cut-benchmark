# Character & Motion Master V0.2 — candidate catalogue and evidence adapter

**This is a candidate index, not the locked Dream House library.** The V0.1 pilot (`library.json`, `solve.py`) is preserved. `release_set` remains empty. The current index contains 28 normalized workshop candidates and two explicitly shot-specific method implementations, 45 motion bindings, two supplemental reference contracts, two interaction contracts and a content-hashed evidence index. These counts describe the indexed subset, not all 599 frames or an approved-reuse percentage.

For workshop actions, `sample_action(template_id, phase, direction)` returns support-local metre-space body/contact targets. `rotated` and `placed` apply rigid scene retargets. `solve_pose` rejects unreachable targets and preserves limb lengths. The warehouse adapter binds actual evaluated props/support and passes final joints to Blender-native `world_pose`. Each transform has one owner. `reference_contracts.json` records measured targets and uncertainty; it does not inject reference pixels.

Production repairs are action-specific: F352–353 crouch, F357–358 hand to head, F359–361 a held running exposure, F362 recoil, F363 supine/face-up impact, F364–365 intentional white, F366 cut to one-knee reaction. A generic standing sweep is not used for these different actions.

All acceptance gates remain open until actual GitHub Blender renders have been viewed at final resolution and in sequence. Numerical success only covers structure and support; it cannot certify hands, line art, expression or similarity. Freeze/version promotion requires the completed Dream House QA and a successful reused case.

## R4 source correction and rigid foot frames

F363 is **supine**, with nose and toes upward after the F362 backward slip. The earlier prone/face-down inference was withdrawn after examining a contrast-normalized source crop. The new `fall.supine_hold.v02` keeps arms low; it does not reuse the earlier crossed-chest pose. `run.lifted_trailing_stride.v02` and `kneel.one_knee_reaction.v02` have their own measured limb/support arrangements. Optional rigid foot up/forward axes also drive the ankle offset in the strict solver. The existing drawing and solver defaults remain unchanged for other actions. These remain candidates until actual GitHub frames and sequence review pass.

## R6B candidate: measured action and contact repair

R6B remains a candidate. `release_set` is empty. Native R3 images exposed semantic errors that geometry-only checks could not catch: relaxed arms drawn as akimbo, standing legs drawn with broad lateral bends, a cross-legged beam seat, a bent loaded overhead arm, and generic sweep grips that did not follow the source shaft. New derived actions and two new beam actions replace those bindings; older actions remain available as historical or unapproved samples.

Eight sweep exposure groups now own explicit measurements in `reference_contracts.json`. Each drawn sole binds to a real upward floor/debris ray. F273/276 use the existing debris terrain at approximately 0.26–0.28 m, rather than an unrelated floor behind it. One inferred pelvis/torso depth adjustment expresses the measured working lean while preserving measured screen anchors and real sole locations. Arms and legs retain the same fixed lengths. A bounded IK-circle fit records the residual to each observed sleeve/knee centerline; hidden joints receive no fabricated measurement. These are anatomical pose parameters, not image warps or cel-depth tricks to bypass scene occlusion.

The floor broom uses a single calibrated 1.34 m shaft, a socket and 0.28 m broad upright bristles across all eight groups. Both hands bind to that same physical shaft. The bristle head does not rotate into the diagonal handle. Actual physical bristle contact is recorded when bound; lifted, partly hidden or cropped return contact remains explicitly unverified or inferred. The separate overhead action retains its fixed 1.8 m long shaft.

Measured rear exposures can set `arm_order='behind_torso'`. Both actual arm paths are drawn before the torso; there is no alpha erasure. Hidden hand contacts must remain behind the torso after the contact-depth offset. The default order and `structure.joint` are unchanged, including S23. A native canary must still establish that the painted contours occlude correctly.

The R6B beam seat uses a real beam-top seat probe and two separate hanging legs. The one-hand hang binds the measured loaded hand to the actual visible beam face. F332 binds the visible pilaster face rather than a hidden wall behind it. R4 S11 and the R4 fall/reaction templates are preserved. No similarity percentage, visual pass or release approval follows from these geometry checks.

## What runs, and what remains incomplete

| Component | Executed implementation | Current limit |
|---|---|---|
| Workshop actions | Normalized sampler/solver, rigid retargets, scene bindings and `world_pose` | Candidate geometry and source measurements; native image/sequence gates remain open |
| S17 stationary hold | `stage.shutter.act` and `prepare_s17_camera` | Executable fixed world drawing, still tied to this scene and source view |
| S23 active arms | `stage.pair.five`, `structure.joint`, `figure.sidebody` | Fixed-length projected chains with a bounded near-shoulder view; still a shot-specific adapter |
| Character and hands | `ink.face`, `ink.actor`, `ink.hand`, `figure.sidebody`, `world_pose` hand modes | Partial runtime library; standalone Character Bible and versioned hand/expression packaging are incomplete |
| Recent S03/S05/S09 portraits | Scoped native drawing families in `action.py` | Their own frozen receipts and native gates; not silently included in workshop approval |

Host and Guest have separate logical profile identities. Those names are not complete profile packages, and there is no complete `character_profiles` directory behind them. Reusing anatomical knowledge in Uphill does not transfer Dream House's hoodie, face or clothing to another source character.

Workshop lengths are in metres: upper arm 0.333, forearm 0.318, thigh 0.451 and shin 0.442. S17 converts native art units once onto a fixed world plane. S23 uses 181/171 art-unit arms and 194/192 art-unit legs, with scene targets and soles in metres. The catalogue's `coordinate_spaces` records each owner and conversion. These domains are not interchangeable.

All final characters remain native 2D fill/stroke artwork triangulated by Blender. Hidden structural joints may establish reach, support and depth. They do not become a complete shaded 3D character with NPR. Reference pixels and generated images are not actor output.

## Reference contract → binding → evidence

The reference determines the action, view, expression, composition, timing and intentional occlusion. The library supplies a method. The 80/20 principle preserves that reference while using anatomy and ordinary physical reasoning to resolve ambiguity; it is not an optimization weight or permission to omit content.

Read the whole shot and neighboring cuts, then segment its preparation, contact, loading, effect, reaction and finish where those beats exist. Record visible landmarks with uncertainty. A hidden elbow is not a measured depth; a cropped shoe fragment is not a measured sole center. Preserve held exposures instead of inventing smooth animation through them.

Use an approved matching pattern directly when its action, identity and view fit. Retarget through A+B when support, object, camera, force or body differs. Draw a new hand/head projection when needed. If the action itself differs, make an appropriate family or retain an honest shot-specific view. A standing sweep does not replace a kneeling sweep, and a steering gesture does not replace shifting gear.

`PRODUCTION_CONTRACT.json` defines the required reference, binding and interaction fields. The catalogue copies those requirements and checks that its supplied records contain them. **Field presence is not complete semantics or acceptance.** Missing profile packaging, unresolved generalization and unindexed cases remain explicit gaps.

The reference file covers 118 workshop source positions. The adapter indexes 43 existing runtime bindings from S12/S13, then adds S17 and S23. Five workshop positions lack normalized runtime binding records: the three-frame car push and two source-occluded ceiling frames. S11's newer transition revision is deliberately not assigned an older closure. Other portraits/dialogue families still need complete adapters.

Every indexed binding includes its reference ID, template/version, reuse mode, actor identity, phase map, parameters, coordinates, grip/support constraints, hand/expression information, dependency hashes, render evidence, validation scope and deviation reason. Some runtime notes used `reuse_mode="A+B"`; A+B describes construction, not an allowed reuse category. This adapter records `reuse_mode="retarget"` and `construction_method="A+B"` without changing animation code.

For a moving prop or vehicle, establish the local contact surface, anchors and evaluated transform track before binding a hand. Keep cue times, state changes, force and occlusion in an interaction contract. A moving steering-wheel grip must not remain at an arbitrary fixed world or screen coordinate.

Support evidence identifies the physical object, point, normal and intended role. Dust, FX and unrelated tiny fragments do not become floor because a ray hits them. Tie the painted sole/knee/hand landmark to the real support, record clearance and verify the visible contour. A positive normal and zero numerical residual alone do not establish a stable load-bearing surface.

## Actual structural reuse versus artistic approval

The eight loaded-sweep groups are concrete bindings at near, rear and distant placements. They demonstrate reuse of a structural method, not eight approved artistic examples or three verified camera angles. One workshop camera observes multiple actor views and depths. Record real relevant multi-view cases and inspect native results at the new position/view/object before claiming successful reuse.

R6B geometry covers 104 scene states and 54 normalized samples. Its 41 measured holds have zero recorded joint drift; retained R4 joints were compared explicitly. Those results establish limited structural invariants. They do not certify the painted sleeve, shoe, head, force or contact appearance. Deprecated and superseded entries remain visible for provenance, not for automatic production selection.

## S17: a stationary actor stays stationary in world space

The former S17 `ground(screen)` adapter produced about 0.889619 m of sole drift during camera movement. The replacement fits a physical camera to facade anchors while retaining the 80 mm lens and original shutter path. One immutable native 2D mesh has a fixed root, two painted sole landmarks and fixed body height across all 30 frames.

The actual mesh preflight checked 2,594 vertices, 2,474 triangles, upward sidewalk support, 3 mm clearance and 240 visibility rays. Root and both sole drift values are zero. Camera motion changes the screen projection; the actor is never clamped back into the frame when the source crops it.

Native canaries 446/461/475 and the complete 30-frame sequence still govern acceptance. Late sole centers are offscreen in the source, so they are not reconstructed from a clipped fragment. Rounded shoe and released-thumb/fob contours need visual review. The fixed-plane method is useful here but is not yet a portable arbitrary-view character template.

## S23: preserve the clasp and draw the correct arm projection

`highfive.active.foreshortened.v03` keeps existing world palms, soles, roots and exposure mapping. It reconstructs a feasible depth branch for fixed 181/171-unit arms while only painting the XY projection. The Host's contact shoulder uses a bounded near-shoulder view inside the authored torso; the burst hides that joint. The Guest's clasp elbow is also hidden. Both are anatomical inference, not exact recovered 3D observations.

All 18 geometry states and native path checks passed their limited scopes. Holds 589–591,592–594 and 595–596 remain exact. The earlier 20.32 px initial-clasp residual belongs to a superseded shoulder version; v03 resolves that structural issue without acquiring visual approval.

Old R6A beauty/matte receipts remain historical evidence. Their active-arm source differs from v03. Exact camera/pose/state hashes establish a matching basis, not correct semantic classification or current actor quality. Foreground-floor semantic classification has a separate current repair; the old review cannot settle it. New matching passes are required after source changes.

## Evidence and version rules

The catalogue hashes every indexed evidence file and verifies six historical native PNGs against their receipts. Workspace paths are marked as not yet packaged; export them with the final release. A metadata link is not a delivered reconstructible Blender example.

Hashes belong to the snapshot that produced the evidence, not whichever file currently occupies the same pathname. R6B workshop, S17 geometry, S23 geometry and older R6A images have different closures. Later shared-source edits need a scoped path/AST compatibility proof or new relevant native output. Never relabel an old image as current.

`bindings_v02.json` and `validate_bindings.py` are older excluded drafts. This update does not approve them. Current indexed records are contained in `library_v02.json`.

## Release checklist

The JSON contains the machine-readable checklist; every release gate remains open.

1. Perform one actual whole-result Dream House + Character Master review at original timing, covering image/composition, motion/contact and film/audio; retain exact subject hashes and evidence. Fix observed defects and check the affected result as needed, without a mandatory number of additional whole-result viewings.
2. Resolve contracts, profile/hand/expression identities, interaction surfaces and one-owner transform rules for each proposed member.
3. Review current GitHub native images and contiguous clips for silhouette, hands, anatomy, force, support, occlusion and cut seams.
4. Demonstrate successful reuse in a different real position, view/camera or object. Record relevant multi-view cases; do not manufacture redundant tests or count a mesh orbit as artistic proof.
5. Extract portable parameter/phase APIs for shot-specific methods proposed as general templates. Otherwise retain their limited classification.
6. Package rights, asset licenses, known failure modes, reconstructible Blender source, reviewed samples/clips, hashes and reuse outcomes.
7. Rebuild from a clean immutable checkout through GitHub Blender and freeze only approved members in `release_set`. Unused experiments can remain candidates.
8. Preserve the Dream House baseline for Uphill. Lock the actor-free `ENVIRONMENT_MASTER` after one actual whole-film E review and any observed-defect fixes, then version missing driving/seat/steering/gear patterns separately without overwriting the benchmark environment.
9. Record reuse categories, authoring time, revisions, runner cost and observed quality. Solver speed is not whole-production time saved, and an aggregate score cannot hide a hard failure.

The catalogue makes these decisions reproducible. It does not delay production to create unused patterns or classify unverified work as a finished Master.
