# Candidate V0.2 — reference-led Dream House repairs

The V0.1 pilot (`library.json`, `solve.py`) is preserved. `library_v02.json` indexes the new candidate actions; no item is artistically approved yet.

`sample_action(template_id, phase, direction)` returns support-local metre-space body/contact targets. `rotated` and `placed` apply rigid scene retargets. `solve_pose` rejects unreachable targets and preserves limb lengths. The warehouse adapter binds actual evaluated props/support and passes final joints to Blender-native `world_pose`. Each transform has one owner. `reference_contracts.json` records measured targets and uncertainty; it does not inject reference pixels.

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
