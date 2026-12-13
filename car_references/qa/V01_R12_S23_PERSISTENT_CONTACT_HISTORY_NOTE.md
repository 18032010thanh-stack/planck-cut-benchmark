# S23 persistent native tire-contact history

**Candidate, not a visual pass.** This bounded change repairs deposition history while keeping the current car path, spin, camera, smoke, daylight, curb, and asphalt material. The separate rigid-pose investigation is still open. No S19–22 construction is changed.

## Evidence and root cause

Source F500–533 was reviewed through VideoTool, including F533 at native aspect. Actual GitHub G frames F515, F522, and F530 were compared at the same timestamps. The source has persistent curved rubber deposits and strong tree shadows on clear road gaps. Those gaps cannot be reconstructed merely by making the smoke transparent; the current smoke optical audit already reports near-zero optical depth for the F515/F522 clear-road witnesses.

The inherited S23 loop creates 18 points spanning F500 to the *current* frame. As the car moves, every interior sample gets a new birth time. The old mesh also divides its longitudinal UV coordinate by its current total length. Consequently already deposited material is resampled and its procedural texture stretches with the newest endpoint. This is independent of the plume shader or road palette.

The pure audit evaluates the same already-deposited birth-time witnesses under F515/F522/F530/F533 meshes. Historical path reapproximation changes by up to **0.05878 m** and the normalized longitudinal UV changes by up to **0.44785**. These are numerical defect measures, not a rendered similarity score.

## Bounded implementation

`video01/departure_contact_history.py` takes the actual car pose callback at absolute reference frames. It samples each native rear contact every **1/8 frame**, from F500 onward. Each width direction comes from that absolute path derivative rather than from the current mesh endpoint. UV.y is cumulative distance in **metres**. Existing completed vertices, UV values and faces therefore remain identical when later frames append more deposits.

The contact does not use an arbitrary ±0.74 m x-coordinate. The locked E46 `tire-low` mesh has rear rolling radius 0.32033199 m and a roughly **0.232835 m** outer radial tread band. The two axial contact centres are +0.73073077 m and −0.73434481 m. Their small difference from the assembly pivots is retained. The original tire mesh, scale, rim, radius and spin remain unchanged.

The action includes burnout and drift. The helper reports longitudinal/lateral contact velocity and slip angle; it does **not** force zero slip. The deposited footprint width is the projection of the native tread width and an inferred **0.08 m loaded contact-patch length** onto the cross-path direction. That length is an ordinary tire-load construction assumption, not a recovered reference measurement or a deformation of the source mesh. It prevents a sideways-sliding tire from being treated as a zero-width mathematical line.

The strip is a native flat mesh **2.5 mm above** the actual road surface. Rubber base colour, roughness, maximum opacity and noise range retain the prior material recipe. Noise uses metric longitudinal coordinates. Faces have upward normals. Material changes are private to this S23 helper. There is no shadow-only card, source-image texture, world warp, or alteration of the road material.

## Numerical validation and limits

The public audit parses only selected pure math functions from the inherited motion code; it never imports `environment.py`, `bpy`, or a mocked Blender module. It decodes the pinned original E46 GLB to check tread dimensions independently.

| Check | Result |
| --- | --- |
| All complete historical vertex changes across F500–533 | 0 m |
| All historical UV changes | 0 |
| Historical face prefix changes | 0 |
| Minimum triangle normal z | 1.0 |
| Native contact-centre error from source mesh | <0.00000012 m |
| Native tread-width error | <0.00000036 m |
| Arc-distance error vs 1/64-frame integration | 0.00070 / 0.00078 m |

The audit deliberately reports the inherited path's substantial drift; it does not certify that trajectory. This helper can consume a later corrected callback without changing its deposition rules. If the car path changes, its trail **and smoke birth history** must all receive the same new callback through the parent integration. This helper does not change the smoke implementation.

The new material and changed physical width require native image review. A persistent trail can still be too light, too dark, too soft or improperly occluded. Strong tree shadows remain a separate unresolved world-context issue. No local Blender execution or render was performed.

## Exact integration contract

Inside `shot == 23`, after the clean native car exists, **replace** the complete legacy `for x in [-.74,.74]` / `build_tire_trace` loop with:

```python
from .departure_contact_history import build_departure_tire_deposits
deposits = build_departure_tire_deposits(
    frame, vehicle,
    lambda absolute_frame: _departure_pose((absolute_frame-500)/33.),
)
receipt['departure_contact_history'] = deposits['diagnostics']
```

The actual vehicle bundle variable should be passed if the surrounding name differs. No actor/contact-registry hook is required. F500 intentionally emits no mesh because no movement interval has elapsed. The function returns `{'objects': [...], 'diagnostics': {...}}` and records all created object names. It refuses coexistence with old `Departure tire trace ...` objects, preventing double darkening.

Mandatory **GitHub runtime guards** check the locked car asset, actual current root/yaw equivalence to the callback, original rear pivots/radii, actual tire material polygons and tread widths, native wheel grounding, and a BVH hit on `Sale road continuous surface` for **every** historical contact. It records supporting polygon indices, gap, true minimum mesh z and wheel spin. It verifies all pre-existing object matrices, render visibility, and data pointers remain unchanged.

Run native canaries **F508/F515/F522/F530**, including F500 as an optional empty-history guard, then review the full **34-frame F500–533 clip at 24 FPS**. Compare fixed road features and deposited rubber over time; inspect tread width, shadow interplay, alpha overlaps, wheel contact, source action timing and the approaching compact's occlusion. The native guards and actual motion review remain open gates.

Reproduce the pure audit:

```bash
python car_references/qa/audit_v01_s23_departure_contact_history.py \
  --output car_references/qa/V01_R12_S23_PERSISTENT_CONTACT_HISTORY_NUMERIC.json
```

The module, audit and report are portable project files and contain no reference pixels. Private source crops remain outside the repository.
