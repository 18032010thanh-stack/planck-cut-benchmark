# Candidate V0.2 — reference-led Dream House repairs

The V0.1 pilot (`library.json`, `solve.py`) is preserved. `library_v02.json` indexes the new candidate actions; no item is artistically approved yet.

`sample_action(template_id, phase, direction)` returns support-local metre-space body/contact targets. `rotated` and `placed` apply rigid scene retargets. `solve_pose` rejects unreachable targets and preserves limb lengths. The warehouse adapter binds actual evaluated props/support and passes final joints to Blender-native `world_pose`. Each transform has one owner. `reference_contracts.json` records measured targets and uncertainty; it does not inject reference pixels.

Production repairs are action-specific: F352–353 crouch, F357–358 hand to head, F359–361 a held running exposure, F362 recoil, F363 supine/face-up impact, F364–365 intentional white, F366 cut to one-knee reaction. A generic standing sweep is not used for these different actions.

All acceptance gates remain open until actual GitHub Blender renders have been viewed at final resolution and in sequence. Numerical success only covers structure and support; it cannot certify hands, line art, expression or similarity. Freeze/version promotion requires the completed Dream House QA and a successful reused case.

## R4 source correction and rigid foot frames

F363 is **supine**, with nose and toes upward after the F362 backward slip. The earlier prone/face-down inference was withdrawn after examining a contrast-normalized source crop. The new `fall.supine_hold.v02` keeps arms low; it does not reuse the earlier crossed-chest pose. `run.lifted_trailing_stride.v02` and `kneel.one_knee_reaction.v02` have their own measured limb/support arrangements. Optional rigid foot up/forward axes also drive the ankle offset in the strict solver. The existing drawing and solver defaults remain unchanged for other actions. These remain candidates until actual GitHub frames and sequence review pass.
