# Five-view frozen-glass facts

**Geometry evidence only; no optical PASS.** Read-only Blender4.3.2 inspected exactly F214,F246,F336,F361,F419 from the frozen scene member SHA `483ba6bb60ebdbd0cedd70cd6acb8b43db636df2faca803a3596030d8b4e59c9`, paired timeline SHA `4354121c1211db8d55ba1a56277b97f28e0262c324165987ce64789e57c2427f`. Both file hashes remained unchanged. No scene rebuild/binder, actor, render, object/material write or save occurred.

## Material-assigned geometry

All **10 inspected glass-bearing objects are homogeneous**:323 glass-assigned faces and0 opaque faces. Source/evaluated face counts match; these glazing objects have no modifiers. Hero has6 one-face panes; pickup has58 faces across3 objects (side1, formed windshield56, rear1).

**Skyline.Object_6 is not mixed-material:**259 faces,1slot (`Skyline.Window glass`),0opaque slots/faces. Its12 disconnected components cover windshield, rear and side regions, including small outboard patches. Two nearby patches occupy the driver-side window region. The report uses component IDs/bounds rather than claiming a stock-part taxonomy.

The correct decision basis is assigned material faces. For these verified homogeneous objects, object-level selection is equivalent and avoids unnecessary geometry splitting. Do **not** turn any of them into opaque holdouts. Retain the original opaque car meshes. A future object containing both opaque/glass slots would need material-specific handling in its disposable actor pass.

## Concrete view findings

| Frame | Measured frozen-anchor/glass relationship | Render-mode implication |
| --- | --- | --- |
|214|Driver-back ray through the open window is clear. Windshield is0.261m and0.229m before the two steering grip targets.|Integrated fallback for any actual actor portion behind those foreground windshield regions; open-window body region remains a scoped candidate.|
|246|Camera local(.180,−.600,1.100), lens28.2355mm. Nearest windshield distance31.35mm. No foreground glass on any sampled frozen anchor ray; side glass is0.190m/0.512m behind the two grip targets.|Object_6 can be excluded as one homogeneous glass object only if the actual actor bounds/canary establish clearance; opaque car remains. No fallback required solely by the old object bbox.|
|336|Windshield is0.571m/0.625m before the grips and1.079m before driver-back.|Through-windshield actors require integrated fallback under the current no-overlap compositor contract.|
|361|No foreground glass at sampled grip/back targets. Side glass is0.525m behind the left grip. Nearest glazing to camera is0.334m.|Scoped actor-pass candidate only; driver-window top is itself a glass target, and full actor silhouette is unmeasured.|
|419|No foreground glass at sampled anchors. Pickup's sole side-glass pane is on negative-X; positive-X driver window is open.|Scoped open-window candidate only. Head/glasses-hand silhouette and reflections still need the actual canary.|

F246's camera and steering/back/window-top anchors are on the **same interior side** of the closest windshield triangle plane. Camera signed distance is−31.35mm; the closest point has camera-depth **-0.01111m** (behind the eye axial plane). The component straddling the near plane therefore does not mean the camera is embedded in glass. This is a thin-surface/plane fact, not a watertight-volume assertion. The driver-window top anchor is only6.5mm from side glazing; no full head clearance follows from that marker.

## Refined face bounds at1080×1920

Bounds below clip actual material polygons to the near plane and image rectangle, unlike the earlier whole-object bbox. Depth ranges and every component's owner-local bounds are in `material_faces.json`.

- F246 windshield component1: x0–1080,y0–869.4; driver-side components2/4: x0–650.3,y798.4–1156.9; rear component0: x875.1–1080,y845.1–978.4.
- F214 pickup windshield: x0–556.9,y595.2–1227.9.
- F336 hero windshield: x0–1080,y635.8–1279.9.
- F361 hero windshield: x111.7–1080,y0–614.1; driver side pane:x578.5–1080,y663.7–1230.0.
- F419 pickup windshield: x0–201.2,y728.8–1056.6; rear glass:x481.9–815.1,y827.8–1093.4.

There is no frozen head joint/actor surface in this inspection. Back/window-top markers and potential grip targets cannot certify head, wrist or full drawing visibility. No F73/F84/F124 sweep was added. `FINDINGS.json` records the scoped recommendations; `material_faces.json` retains exact slot counts, component bounds and ray evidence; `material_faces.py` is the read-only inspection script.
