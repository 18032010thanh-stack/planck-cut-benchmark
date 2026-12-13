# S13 R12 candidate: rigid turn, smoke depth and lunar lighting

Status: **candidate awaiting native GitHub F253/F256/F258 and the complete
F249–F261 clip**. Numerical fitting and source review do not establish visual
or motion acceptance. No local Blender rendering was performed.

## Scope and preserved systems

Production files owned by this change:

- `video01/bridge_motion_refinement.py`: new pure absolute-frame rigid motion,
  original tire histories and bounded wheel-motion helper.
- `video01/bridge_refinement.py`: S13 smoke composition/depth only. The visible
  licensed deck helper and material/UV preservation checks remain intact.
- `video01/bridge_lighting_refinement.py`: S13 light direction, contribution,
  lunar disc and halo. Glass, body materials, portal, camera and deck stay intact.

The parent integration owns `environment.py`. No V02 or character artwork is
included. The original locked E46 mesh, source scale, wheel pivots and source
licensing remain unchanged. The camera remains `(10.2,1,.22)` looking at
`(.2,0,.83)`, 35 mm, with the existing portrait gate.

## Source evidence and actual baseline

The complete 13-frame source turn was inspected at 24 FPS, with all zero-based
frames F249 through F261 returned by Video Tool. F254 was additionally inspected
at 720-wide resolution. The recovered native R07 diagnostic, run49155049712,
source5e8832ef0be79a2b26655c2430afa34e1ee4218c, was compared at exact timestamps.
The source video SHA256 is recorded in the numeric report and motion module.

The older research under `s13_lighting_r02` and `bridge_smoke_r06b` was read and
reused. Six historical JSON files are preserved byte-for-byte under
`qa/s13_r12_inherited/`, with a SHA256 manifest. They include the actual native
camera/light receipts, source-triangle reflection witnesses, the previous
low-wake diagnosis and the lunar size/AgX colour fit. These are historical
evidence, not new rendered results. Reference images were not copied into this
candidate or used as textures.

## Three separate causes

### Rigid translation and turn timing

R07 moves the car's front too far left during F251–F257, then ends its yaw near
1.55 radians before the reference completes the turn. Increasing yaw alone
would move the nose without maintaining the observed lamp locations. The new
five-key world trajectory jointly fits translation and yaw through the full
turn, while the original camera and source geometry remain fixed. Monotone
shape-preserving Hermite interpolation provides deterministic fractional-frame
poses for every smoke birth.

| Frame | Root X, m | Root Y, m | Yaw, radians |
|---|---:|---:|---:|
| 249 | 0.038449 | 1.975690 | −0.008332 |
| 252 | 0.113994 | 1.266258 | 0.610892 |
| 255 | 0.501024 | 0.529979 | 1.107384 |
| 258 | 0.951975 | −0.149689 | 1.552073 |
| 261 | 1.195268 | −0.641984 | 1.980645 |

Seventeen measured source fog-lamp pairs over F251–F260 constrain the fit.
Their horizontal RMS projection error decreases from85.76 to2.18 pixels at
1080-wide coordinates. Vertical RMS changes from6.21 to7.30 pixels. These are
**fit residuals on the fitted observations, not independent validation or a
similarity percentage**. Halo centres are secondary, less certain constraints.
F261 manual observations through the fade are excluded from aggregate metrics.

The source and licensed asset have different front-wheel-to-fog spacing and
fog height. The near-wheel projection retains a visible residual; no source
vertices are warped to erase it. Native full-car silhouette/contact review
must decide the quality of this compromise. Source tire blur also prevents an
exact steering recovery. The candidate applies bounded partial countersteer
(minimum−0.44 radians), integrates actual front-pivot velocity onto each rolling
axis, and retains the prior15-radian-per-shot rear burnout hypothesis only on
the driven rear wheels. No-slip rolling is not claimed during this drift.

### Smoke was behind the car, not merely too weak

The recovered reference shows no substantial plume before F254, weak near-wheel
and far-right wisps at F254, then smoke crossing the side/cabin during
F255–F261. The previous low-wake work correctly grounded the cloud and preserved
two rear-tire birth histories. Its advection points away from the camera and
its field never enters the foreground windshield rays in the numeric test.
Simply adding density to those rear containers cannot repair depth ordering.

The candidate keeps the two real rear histories and their tested low envelope.
It adds a lower-density wisp from the actual near-front sliding contact. This
is an explicit reconstruction inference from the visible front/side wisp,
not a claim that the front wheels are driven. The veil rises behind the nose
but in front of the cabin; the fog lamps remain mostly unobscured.

All finite lobes now form a **single native volume** using the maximum of their
compact density envelopes. Overlapping local containers previously added their
extinction and created a slab. MAX composition prevents that density pileup.
The cloud uses shared advected world-coordinate noise with soft low-density
openings; there is no hard absolute extinction cutoff, swept capsule, image
card, reference texture, VDB replay or camera-facing overlay. Density remains
zero below the inherited road cutoff. The enclosing cube changes bounds but
does not control density coordinates, so resizing the container cannot stretch
the noise field.

The pure depth check integrates only up to actual rigid car-local witness
points. Before native noise modulation, windshield optical depth from the
rear-only field is zero, whereas the new field gives approximately0.29 atF255,
0.49 atF256 and0.35 atF258. The corresponding near fog-lamp ray remains zero
throughF258. These values demonstrate the intended foreground/background
ordering only. They are not measured reference alpha, rendered opacity or an
accepted smoke morphology.

### The white windshield came from a separate lighting error

Inherited source-triangle traces at F252/F258 intersect the8×8 m rectangular
area fill in the white roof/windshield regions, using both geometric and
interpolated source normals. Adding smoke must not conceal that separate cause.
The old night SUN also points toward a different sky direction from the visible
moon, lighting the front of a far wall that should face away from the moon.

The candidate therefore uses the native lunar sphere's fixed world direction
for the directional key. Key energy is0.105, colour`(.72,.78,.90)`, angular
diameter2.4 degrees. The broad area is retained as a declared indirect diffuse
bounce approximation, at780 W and`(.85,.82,.70)`, with its glossy/transmission
and volume-scatter contributions disabled. Actual world/glass reflections
remain active. The existing warm side fill is170 W. The separate inherited
scatter-only source still illuminates the smoke. This is a scoped light model,
not a global reflection switch or a change to glass roughness.

The native lunar sphere keeps its centre and vertices, with the inherited
isotropic size correction0.8746948013533604. Its emission returns to1.7 and uses
the inherited scene-equivalent RGB tint ratios
`(1.0747379315453787,.831253687077048,.4374761071517536)`. The original procedural
surface variation remains. A low-solid-angle, fixed-world angular halo is added
around the actual visible lunar ray; it affects both physical world and camera
radiance. The night background strength is0.62. No global exposure or unrelated
scene is changed. All energy/halo choices remain native-render candidates.

## Required parent integration

1. `_bridge_vehicle_state(progress)` delegates to
   `bridge_motion_refinement.vehicle_state(progress)`.
2. `_bridge_rear_tire_emitters(progress)` delegates to
   `bridge_motion_refinement.rear_tire_emitters(progress)`.
3. Replace the stale `.87` turn-completion/old smoke-scale motion receipt with
   `bridge_motion_refinement.motion_receipt(frame)` for S13.
4. After the S13 vehicle is built, call
   `bridge_motion_refinement.apply_wheel_motion(vehicle,frame)`, save its receipt
   and refresh the copied `vehicle_diagnostics` receipt.
5. Pass `front_emitter_at_phase=bridge_motion_refinement.front_tire_emitter` to
   `refine_bridge_smoke`. The function requires an explicit real front history.

The existing lighting hook automatically uses the new S13 lighting helper.
The existing axle-centre callback may remain for the suppressed legacy
containers; the visible field only uses actual tire histories.

## Validation and next native gate

`qa/audit_v01_s13_r12_numeric.py` regenerates the numeric report. Python compile
succeeds. Dense sampled states remain finite, Z remains exactly0, yaw stays
monotone, and reversed frame-order evaluation produces identical state/lobe
hashes. The Hermite implementation was independently compared with SciPy PCHIP
and agreed within2.3e−16 on sampled fractional frames. The native density
envelope is zero below the road.

The required canaries are **F253, F256, F258**. At F253 verify the initial
composition and absence of a substantial premature cloud. At F256 verify the
front/side haze appears at the correct depth while the optics/body remain
readable. At F258 check full turn composition, rear cloud openings, windshield
reflection, moon detail/halo, dark-wall hierarchy and road exposure together.
If those frames show no critical regression, inspect all13 frames at24 FPS,
including source fades and the final continued turn at F259–F261. Node
compilation, frame completion or lower projection error cannot substitute for
these checks.
