# Frozen Uphill context binder

`frozen_context.py` reconstructs only the object references needed by the current `snapshot_controls()` and later explicitly staged actor candidates. **It is for use after both environment and Dream/Character Master gates.** It neither establishes those approvals nor changes their order.

The caller must already have opened the actual paired frozen `.blend` and called `scene.frame_set(f)`. Then:

```python
from frozen_context import bind_frozen_context, read_anchor
from production.pending_uphill_actor.uphill_driving_candidate import snapshot_controls

ctx = bind_frozen_context('/actual/master/INTERACTION_TIMELINE.json')
driver_targets = snapshot_controls(ctx, 'hero')
pickup_targets = snapshot_controls(ctx, 'pickup')
skyline_targets = snapshot_controls(ctx, 'skyline')

# These are fresh world/owner-local/parent-local numbers, not new scene objects.
passenger_seat = read_anchor(ctx, 'hero.passenger.seat')
hero_window = read_anchor(ctx, 'hero.driver_window.sill')
pickup_window = read_anchor(ctx, 'pickup.driver_window.top')
```

The object-reference ctx can be retained across caller-owned `frame_set()` calls. Re-read targets afterward. Its `archive_binding.bound_frame` records the initial binding check; `read_anchor()` and `snapshot_controls()` report their own current frame. Nothing in the helper advances time, calls source pose evaluation, solves an actor, or writes scene state.

## Exact bounded mapping

| Role | Existing object names | Parent |
|---|---|---|
| Hero root | `Mercedes190E.HERO` | None; driver side `+X` |
| Pickup root | `Gray pickup.SPEAKER_BED` | None; driver side `+X` |
| Skyline root | `Pink Skyline.R34` | None; driver side `−X` |
| Camera | `Uphill.Camera` | None; must remain the scene's active camera |
| Hero seat/back targets | `Driver.SeatAnchor`, `Driver.BackAnchor`, `Passenger.SeatAnchor`, `Passenger.BackAnchor` | Hero root |
| Hero steering | `Steering.control`; `Steering.left.GripAnchor`, `Steering.right.GripAnchor` | Control under hero; grips under control |
| Hero gear | `Gear.control`; `Gear.GripAnchor` | Control under hero; grip under control |
| Hero feet | `Pedal.clutch`, `Pedal.brake`, `Pedal.accelerator`; each has `.FootAnchor` | Pedal under hero; foot anchor under pedal |
| Queue steering | `Pickup.Steering.control`, `Skyline.Steering.control`; corresponding `.left.GripAnchor` and `.right.GripAnchor` | Control under vehicle; grips under control |
| Queue seat/back targets | `Pickup.driver.SeatAnchor` / `.BackAnchor`, `Pickup.passenger.SeatAnchor` / `.BackAnchor`; identical `Skyline.` pattern | Corresponding vehicle root |
| Queue driver windows | `Pickup.DriverWindow.{sill,front,rear,top}.Anchor`; identical `Skyline.` pattern | Corresponding vehicle root |
| Hero driver-window samples | `Hero.Glass Front side 1` | Hero root; **mesh-local sample points, not Empties** |
| Hero passenger-window samples | `Hero.Glass Front side -1` | Hero root; **mesh-local sample points, not Empties** |

There are **43 required named objects**, **38 interaction targets** (30 actual Empty anchors plus eight pane samples), and **seven control owners**. The helper resolves these exact names and checks their types, parents, metadata owners, and control roles. Missing names, multiple exact linked names, and Blender-style suffixed duplicate names fail; no fuzzy fallback or rebuild occurs.

## Returned API and the window distinction

`ctx` contains `scene`, `camera`, `cars`, and `cabin`, plus read-only sampling metadata and a binding receipt. `cars` contains the three roots and `pickup_cabin`/`skyline_cabin`; each cabin preserves the current constructor's actual API shape. Hero retains gear and pedals. Queue cabins retain their existing driver-window Empty dictionaries. Queue gear/pedals remain absent because the archive declares them missing.

Hero windows are different: the existing hero cabin has no window Empty API. The exporter records the sill/front/rear/top points in the glass pane's local coordinates. Passing the pane itself as an ordinary anchor would return its object origin and the wrong point. Therefore the binder does **not** invent `cabin['driver_window']`, fake Empty-like objects, or new scene anchors. Use `read_anchor(ctx, 'hero.driver_window.sill')` and the other timeline keys. It computes the actual evaluated pane matrix times the recorded local sample.

Passenger seat/back targets are bound for all three vehicles. The current `snapshot_controls()` still selects the driver; passenger staging can read the existing passenger objects or use `read_anchor()`. No passenger-window targets are invented for pickup/Skyline, since the schema currently supplies only their driver windows.

This is deliberately not a full constructor ctx: it omits city, traffic, smoke and road-wheel lists. **Do not pass it to `uphill.scene.evaluate`, `bake_timeline`, or another environment-building routine.** Motion remains the saved environment bake's responsibility. The snapshot's hand labels remain API target labels, not assumed anatomical assignments.

## Pairing and verification

At binding, the loaded blend file's SHA must equal `INTERACTION_TIMELINE.json`'s scene SHA. The filename may be `ENVIRONMENT_MASTER.blend`: freeze renames the file while preserving its bytes, and the immutable timeline still names `UPHILL_ENVIRONMENT_CANDIDATE.blend`.

The helper verifies the saved 454-frame/24-fps metadata, actor-free flags, authoritative transform/bake owner, camera identity, required object/anchor metadata, and the selected frame's baked root/control/camera transforms. The matrix tolerance is `2e-5` per component and lens tolerance is `1e-5` mm. It does not repair mismatches. It does not create a second authoritative evaluate function.

Preparation verification used the already available E04 archive/timeline pair only: source commit `de132576e5d9accb91f938d215a4bcac277b630c`, blend SHA `ad1464eaac2177dd6a5ded9af5258316727f98bb9201aa2855c7e97b3fe6082c`. Every required exact name/type/parent and anchor/control mapping matches that archived inventory and the current constructor names. The file pairing also matches. Details and inspected source hashes are in `METADATA_CHECK.json`.

**The binder was not invoked on an unfrozen scene or on the future master.** Only its static mapping was compared with archived metadata, its syntax/call targets were checked, and the existing file hash pair was read. No Blender scene was rebuilt or rendered, and no actors or production jobs were created.

The current archive schema is sufficient; there is no missing-name blocker. Remaining limits are intentional: the helper does not certify whole-scene integrity after arbitrary in-memory edits, master approval, actor anatomy, finger wrap, surface contact, collisions, or visibility. The timeline's old `visual_status:NOT_REVIEWED` is not treated as a failed freeze gate, because freeze preserves the source timeline bytes and records actual film approval separately.
