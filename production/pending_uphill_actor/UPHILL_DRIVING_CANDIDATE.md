# Driving pose candidate — isolated preparation

`uphill_driving_candidate.py` is an executable geometry module, separate from the repository. It creates no Blender objects, actions, keyframes, images, or catalog entries. Nothing is visually approved. Put the existing repository and this scratch directory on `PYTHONPATH`.

## API

```python
from uphill_driving_candidate import snapshot_controls, solve_seated, world_joints

# ctx and its evaluated/baked frame remain owned by uphill.scene.
anchors = snapshot_controls(ctx, vehicle='hero')

# Supply two vehicle-local sole points from the eventual shot binding.
# Index0 is vehicle -X; index1 is vehicle +X, not an inferred hand name.
pose = solve_seated(anchors, rest_soles,
                    mode='gear_reach', gear_hand=0)
world = world_joints(pose)
```

`neutral_steering` binds both supplied wheel targets. `gear_reach` requires an explicit `gear_hand` index and an existing gear anchor; the other hand retains its wheel target. `pedal_foot` requires `pedal` (`clutch`, `brake`, or `accelerator`) and `pedal_foot`; both hands retain their wheel targets. `wheel_hands` explicitly maps the anchor labels to the two limb indices. The API never selects a mode, hand, foot, gear, or timing from a frame number.

`snapshot_controls()` reads the current evaluated matrices only. It does not call `scene.evaluate()`, change the playhead, bake a track, or mutate a control. Each contact retains its actual anchor object, parent control name, control-local point, vehicle-local point, and evaluated control axes. Re-snapshot after a frame/control change. `world_joints()` applies that same root matrix once, so vehicle translation and road pitch are not added twice.

`solve_seated()` reuses `motion_master.action_templates.solve_pose` and `LENGTHS`: arm333/318mm, palm61mm, thigh451/shin442mm, ankle77mm. Shoulder/hip widths retain the existing296/186mm solver anatomy. The provisional spine/head links stay400/240mm in every mode. Pelvis/body offsets are exposed, explicit inferences from the seat/back targets; they do not change limb lengths. Unreachable targets fail without moving a contact or stretching a limb. The result contains root-local joint points, the solver pose, contact bindings, numerical errors, and candidate limitations.

## Current anchor integration

| Vehicle | Actual existing API | Scope |
|---|---|---|
| Hero | `ctx['cabin']`, from `uphill/cabin.py::build_cabin` | Driver seat/back; `steering_grips`; `gear_grip`; existing `Pedal.<name>.FootAnchor` children of `pedals`. |
| Pickup | `ctx['cars']['pickup_cabin']`, from `uphill/vehicles.py::_queue_cabin_api` | Driver seat/back and steering grips; no gear/pedals. |
| Skyline | `ctx['cars']['skyline_cabin']`, same function | Driver seat/back and steering grips; no gear/pedals. |

The queue APIs now exist in current source; this supersedes the earlier reuse note's missing-queue-anchor statement. Root scale must remain rigid/metre-sized. The assorted scaled background traffic clones are outside this candidate. Existing `uphill/interaction_timeline.py` already exports the same potential contacts and control transforms; this helper does not replace or write that handoff.

## Later native drawing integration

After the environment/master phase permits actor implementation, use the already evaluated frame inside `projection/meshink_camera_candidate.py::calibrated_meshink(meshink, scene)`. Keep every projection, `Cel.mark`, drawing and `Cel.done` call inside that context; do not call `meshink.camera()` again inside it. The scoped adapter corrects the actual Uphill horizontal camera fit. Project `world` points with `screen(Vector(point))` and `depth(Vector(point))`. These are540×960, top-left drawing coordinates, regardless of the1080×1920 image. Create a shot-owned `meshink.Cel(frame, name, depth(chest))`, mark actual joint/contact world points with `Cel.mark`, record the chosen native `ink` paths, and finish with `Cel.done`. No such calls are executed by this candidate.

Reuse `ink.arm`, `ink.leg`, `figure.sleeve` and `figure.sidebody` for drawing construction, with the returned fixed joints and a separately authored seated garment view. `ink.hand(kind='grip')` is a starting shape for the driver's rim/knob grasp; use the bound control axes and source view to draw the actual thumb/finger wrap. `ink.face`/`figure.prof` supply drawing vocabulary for the red driver, gray-haired passenger and capped pickup driver, but need their scoped identities. The anime girl's head and slender hands require their own paths. Do not send the geometry directly through Dream's red-workshop `structure.world_pose` and imply that it supplies these identities. Avoid Dream `stage.build.stage` frame dispatch and speech state. Any later `ink.actor` use must set `breath_scale=0` and explicit source-observed blink/mouth settings.

## Actual limits and bounded verification

- Only observed steering, the hand-shift need at F27–56, and the documented footwell/control need motivate this API. Existing lever angles, exact gear selection and pedal/foot assignment remain inferred. No shifting trajectory, pumping pedal cycle, idle, blink, or lip motion was added.
- Pickup two-hand steering in the numerical check is cabin/solver feasibility only; it is **not** an authored pose for the observed raised-hand/window action at F214/F428. The API does not implement that gesture or the passenger's resting pose.
- Seat/back targets are authored guides; resting soles and hidden elbows/knees are not measured source landmarks. No vehicle collision, seat compression, finger wrap, physical load, shoe silhouette or occlusion pass is claimed. The pedal pose pins a sole probe to the pad and keeps the77mm ankle link along its outward normal; the visible shoe still needs source fitting.
- One inherited anatomy is used for feasibility, including the Skyline check. It does not establish the anime girl's proportions or approve a generic scaled male body.
- `uphill_driving_geometry_check.json` records a small geometry check of all three hero modes, queue steering feasibility, changed existing gear/pedal states, rigid root motion, and rejection of absent controls/unreachable arms. It is not a render or visual review. The read-only Blender check, when recorded there, uses the existing E02 hero archive and verifies that object count, action count and playhead remain unchanged; current queue geometry is checked from source-coordinate fixtures only.

No production integration, render, timeline modification, release change, or remote mutation was performed.
# U20 implementation note after source action-map review

For F371–379, preserve one wheel hand and one console/gear hand while the
leg silhouette changes. The existing `gear_reach` mode already accepts two
caller-supplied `rest_soles`; use sparse source-fitted footwell endpoints there.
Do not use `pedal_foot` for this shot, because it assigns both hands to the wheel.
The source does not establish which pedal is contacted. No combined pedal mode
or invented pumping cycle is required until actual contact evidence demands it.

