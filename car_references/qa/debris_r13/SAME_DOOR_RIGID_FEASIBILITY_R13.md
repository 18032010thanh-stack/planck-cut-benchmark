# F573: can the upper mirror and lower-right red strip be one rigid door?

**The complete selected licensed door cannot cover both observed regions under the measured mirror bounds and the current S24 camera.** This is an exact-geometry, conditional exclusion. It does not identify the lower fragment as a hood, establish a second door, or justify adding another production object.

No optimizer, Blender invocation, native render, production mutation, or Q frozen-file change was performed. `audit_same_door_rigid_r13.py` reproduces the result from the locked GLB and existing camera. The machine-readable certificate is `SAME_DOOR_RIGID_FEASIBILITY_R13.json`.

## Observations and identity scope

The source-only reader identified the same mirror housing/neck at F572 and F573. Approximate shell centres move from `(915,170)` to `(450,145)`, each with about20px uncertainty. These are silhouette-centre witnesses, not a persistent physical vertex.

At F573 the shell sides and lower edge are considerably clearer than the upper arc. The cautious nominal shell bounds are `x400..496, y55..195`, with width96±12px and height140±25px. The neck continues down to about235px and is **not** included as part of the housing. The exact selected native mirror shell is also separate from that neck/door trim. The upper shell is hazy; its bounds must not be described as pixel-exact.

The separate-looking lower region has a tip near `(1015,1390)`±8px, an edge reaching `(1079,1448)`, and the exposed long edge near `(1008,1730)` and `(990,1919)`±10px. Its image-right and bottom continuation is clipped. The observed pale/red upper trim samples `(307,91)→(484,225)→(646,274)` are not assigned to exact mesh corners.

The mirror is above the title and actor. The lower exposed edge is to the right of the actor. Therefore neither title nor actor can hide these particular witnesses. Haze remains an uncertainty in the observed shell boundary, and is tested below.

## Exact source geometry

The asset SHA256 is `8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e`. Extraction reproduces the current `crash_debris.py` painted connected-island predicate and inner-door face predicate. It excludes the old unrelated roof triangle. The animation pivot remains `(0.735553652,-0.101176113,0.776070788)`; it has no effect on the rigid distance proof.

The mirror is source `Object_12`, connected component27,130 vertices/174 faces. Its maximum pairwise diameter is0.212377m. Its convex hull contains a sphere at the source-local bbox centre:

`m = (0.8566554486751556, -0.5413333773612976, 0.9609718024730682)m`

with radius **0.0478623813m**. Every normalized hull plane is at least that distance from the centre; the JSON includes all plane coefficients as a directly checkable certificate. This is a conservative contained sphere, not a fitted replacement mesh.

Every selected painted red door vertex lies within **1.1139020024m** of that same centre. The farthest vertex is `(0.8189550042,0.3812839985,0.3379681706)m`. The main door skin is1.335965m long and0.641615m high. Including every selected inner-trim vertex enlarges the enclosing radius to **1.3711625818m**. The proof checks this more permissive complete-assembly envelope as well.

## Orientation-independent test

The current F573 camera is at `(2.1,-3.55,1.59)`, looks at `(2.1,-0.3,1.49)`, uses a36mm vertical sensor and45.7590163mm focal length, or2440.48087px at1080×1920. All tested geometry is in front of that camera.

If the complete mirror housing projects inside a measured rectangle, its convex hull must lie inside the four camera halfspaces through the rectangle edges. The contained sphere must therefore remain at least its radius away from each halfspace boundary. These four inequalities provide a lower bound on its forward depth and an allowed X/Y interval at every depth.

For a target ray to the lower-right of the mirror, the closest allowed sphere centre is the lower-right corner of that interval. Its squared distance to the target ray is a quadratic in forward depth. The script minimizes that quadratic analytically, checks the active-corner derivative signs, and compares the resulting minimum distance with the exact maximum vertex reach. No rotation or trajectory is fitted, sampled, or optimized.

This deliberately permits **more** than the actual mesh: every rigid orientation and translation, arbitrary foreshortening, and an enclosing sphere containing all red vertices. If even that enlarged set cannot reach an observed point, the exact rigid door cannot reach it. The actual edge directions and mesh self-occlusion would only reduce the possibilities. Uniformly scaling the entire door and its mirror together does not repair the ratio: both the contained radius and maximum reach scale together.

Using the reported size uncertainty enlarges the shell rectangle to `x394..502, y42.5..207.5`. The contained sphere then requires forward depth at least **2.16516155m**. We also move each lower-strip witness to the point in its uncertainty box closest to the mirror before testing.

| Exposed witness | Closest tested pixel | Minimum distance from allowed mirror centre | Red skin maximum | Complete assembly maximum |
|---|---:|---:|---:|---:|
| Tip |1007,1382|1.167512m|1.113902m: fails|1.371163m: not excluded alone|
| Top edge at right crop |1069,1438|1.224216m|1.113902m: fails|1.371163m: not excluded alone|
| Long edge |998,1720|1.390007m|1.113902m: fails|1.371163m: fails|
| Long edge near bottom crop |980,1909|1.500385m|1.113902m: fails|1.371163m: fails|

The complete assembly fails the bottom witness by **0.129222m**; the actual red skin fails it by **0.386483m**. At the tip's closest X coordinate, even the relaxed red enclosing sphere reaches only abouty1305.7px; the source tip is farther down, at leasty1382px. Near the bottom edge X coordinate, the relaxed red envelope reaches abouty1317.7px, far short ofy1909px. These are bounds on an enlarged geometric set, not bounding boxes compared from one arbitrary pose.

## Sensitivity to the hazy shell

| Full shell box allowed | Minimum depth | Bottom witness minimum distance | Red skin excluded? | Entire selection excluded by this witness? |
|---|---:|---:|---|---|
| Nominal96×140px |2.435682m|1.6934m|Yes|Yes|
| Reported uncertainty108×165px |2.165162m|1.5004m|Yes|Yes|
| Twice reported size uncertainty120×190px |1.948757m|1.3459m|Yes|No; this relaxation becomes inconclusive for inner trim|
| Extra broad136×215px |1.719639m|1.1835m|Yes|No|

The strongest practical result is for the **painted red surface**, which still cannot reach the bottom witness when the allowed mirror width is40px larger than the nominal96px. A completely different source mirror/door proportion, or a substantially larger unobserved shell extent, is outside this proof. Do not erase that condition when quoting the conclusion.

## Current pose and projection audit

At F573 the current exact door position relative to crash origin is `(0.214410,-1.5619435,2.658483)m` and EulerXYZ is `(188.407190,48.8994285,157.581604)°`. Full selected geometry spans approximately `(293.66,58.57)..(797.91,440.51)` in the image, with forward depths4.530..5.958m. The mirror shell spans `(525.78,301.51)..(605.77,396.14)`, below/right of the observed shell.

This current pose is already wrong for the upper mirror and does not approach the lower-right strip. Its F572→573 mirror silhouette centre moves down strongly, whereas the measured source centre stays approximately level. That is a separate current animation/camera compatibility defect; it is not the reason the all-orientation proof rejects a single exact door covering both regions.

The decoder and projection were independently checked against the existing `DOOR_CURRENT_CAMERA_READONLY_CAUSE.json`: F572 and F574 mirror bbox values agree within the previous three-decimal rounding. Actual source-triangle overlays were saved privately for F572/F573. They show all selected triangles, including occluded/back-facing triangles, so they must be described as pure geometric overlays rather than native renders or visibility proofs.

Private review files:

- `/workspace/scratch/402d7626200e/research/s24_door_rigid_r13/PRIVATE_CURRENT_DOOR_MESH_F572.png`
- `/workspace/scratch/402d7626200e/research/s24_door_rigid_r13/PRIVATE_CURRENT_DOOR_MESH_F573.png`
- `/workspace/scratch/402d7626200e/research/s24_door_rigid_r13/EXACT_MIRROR_ORTHOGRAPHIC.png`

## Production implication

Do not extend or contort the licensed door to force it through the lower red strip. Preserve the locally established F572→573 mirror/neck identity and treat the lower strip's semantic identity as **OPEN**. This result does not require the front shell to be visible at F573; it also does not establish that the front shell enters only at F587. Those timing/identity questions need the already frozen independent source evidence.

The next permitted native door revision should use the observed mirror and upper trim to correct the early door pose under the current camera, without treating lower-strip pixels or the later occluded panel as proven landmarks of that same door. No such revision is activated by this report.

Reproduce from the repository root:

```bash
PYTHONPATH=. python car_references/qa/debris_r13/audit_same_door_rigid_r13.py /workspace/scratch/402d7626200e/s16_optics/road-bmw-m3-e46.glb --private-dir /workspace/scratch/402d7626200e/research/s24_door_rigid_r13 --source572 /workspace/scratch/402d7626200e/research/s24_early_r13/source/source_000572.png --source573 /workspace/scratch/402d7626200e/research/s24_plate_r13/source_F000573.png
```

All source images remain private. The report, script and numeric certificate are the only new repository artifacts.
