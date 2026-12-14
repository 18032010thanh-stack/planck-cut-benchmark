# S23: verified source data, rejected fits, and metric-camera investigation

**Status: diagnosis only. The earlier rigid-pose draft is invalidated and
blocked from production. No car, camera, wheelbase, track, geometry, smoke or
production trajectory has been changed by this investigation.**

## Source and native identities

Reference: `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`.
Original E46 GLB: `8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e`.
Coordinates are native1080×1920 source pixels and zero-based24FPS frames.
All34 source frames500–533 were inspected, including exact-timestamp VideoTool
views. Measurement crops use exact decoded pixels and nearest-neighbour zoom;
no generated detail, image warp or production reference texture is involved.
Private source crops are not included in the public QA deliverables.

The locked v2 input is `V01_R12_S23_VERIFIED_LANDMARK_DATASET.json`, SHA256
`cfb4acacb89a890ff149e2c6c6e12c40577e260cc606fe2f6a66e324923b4ba0`.
It preserves the original observations, each correction, the stated manual
pixel bounds, visibility, native feature identity and fit/holdout role.
The bounds describe identification uncertainty; they do not absorb arbitrary
native/source shape error or represent statistical confidence intervals.

### Errata that invalidate the first pose fit

| Frame | Old observation | Finding and disposition |
|---|---|---|
|504|Plate centreX841.5 and endpointsX757/926|A coarse-grid reading was displaced+100px. The exact carrier quad is `[656,1437],[827,1434],[828,1485],[657,1489]`.|
|526|Near bottom glass corner `(796,949)`|An internal seat/reflection boundary was mistaken for the glass perimeter. Approximate perimeter `(778,948)` is diagnostic only.|
|530|Near glass corners `(604,933)` and `(633,947)`|Exact pixels suggest perimeter near `(592,930)` and `(610,945)`, but low contrast prevents a rigid-fit identity. Both are excluded.|
|533|Near bottom glass corner `(514,944)`|The approximate perimeter is near `(495,945)`; the old pin followed an interior boundary. Excluded.|
|512|Plate right corners extended toX472|Exact pixels separate the carrier from the black holder atX470. This2px refinement is inside the original2.5px bound.|

Late glass pins526–533 are **all excluded** from rigid fitting. Corrected
diagnostic estimates must not become body/window derivative evidence.
Early504–522 glass contours remain identifiable, with8–15px source bounds and
explicit allowance for separate model-shape differences. Source rim/contact
witnesses are named separately; a hub is not an axle pivot, and a soft tire
contact edge is not an exact centre measurement.

The old source input and two old numerical reports carry `INVALIDATED`
status. `audit_v01_s23_rigid_pose_candidate.py` refuses to rerun that input.
`qa/rejected_s23_window_motion.py` retains the rejected draft for provenance but
its public pose callback raises a clear error. No rejected key can silently
enter vehicle, tire-history or smoke-birth production.

## The physical plate is a separate static issue

AST inspection of the actual builder verifies that `.520×.110m` describes the
white physical carrier, centred atZ.754m with front faceY2.159m. The black holder
is `.540×.126m`. Both are actual meshes; the two text objects are separate native
FONT geometry. The blue band belongs to the carrier. The original GLB has no
plate. This is not an analysis of a text bounding box and no country-based
dimension assumption is used.

The carrier's current aspect is4.727. Using the verified early glass poses only
to define orientation, then separating one common aspect from an unconstrained
diagnostic uniform scale in each view, gives aspect3.158. Perturbing each source
corner and glass observation within its manual bounds over48 fixed-seed trials
gives3.017–3.298. This sensitivity does **not** include absolute camera or model
bias. The per-view scales are only an identifiability test; they are never a
proposal to change the physical plate per frame or warp a rendered image.

Held-out S02F32, with its production camera/car pose unchanged, gives a centred
shape fit of approximately `.365×.106m`, aspect3.452. Centered shape RMS falls
from16.28px for the original panel to1.85px for that diagnostic shape. This does
not establish the correct world size: the early S23 views infer larger absolute
dimensions, and changing the assumed S02 yaw by±10° produces aspects2.93–4.50.

**Decision:** a long/thin carrier mismatch is supported, particularly in the
near-frontal F504 view, but an exact cross-shot physical size is not locked.
There is no frozen static plate derivative yet. Any proposal must keep one
physical panel, native legible glyphs, and unchanged car scale, and must pass
both S02F32 and S23F504/515 canaries. The earlier free-Z fit was rejected because
it offered negligible residual improvement while worsening held-out alignment
and moving the top outside the stated recess. Its old RMS is not current proof
after the source-data errata.

## Independent wheel holdouts reject the glass-driven trajectory

`audit_v01_s23_verified_panel_and_holdouts.py` fits only the four visible early
glass contours. All wheel observations are held out. Fitted glass RMS6–11px
looks numerically good, but the independent wheel aggregate worsens from35.99
to71.05px. That fit is rejected as a trajectory.

| Frame | Legacy wheel RMSpx | Glass-fit wheel RMSpx | Rear-cap residualX/Ypx | Front witness residualX/Ypx |
|---|---:|---:|---|---|
|508|21.58|94.18|−84.35/−17.36|−163.36/−37.15|
|512|39.32|88.21|−50.73/−16.70|−164.32/−35.69|
|515|57.66|70.42|−33.12/−18.46|−130.26/−37.83|
|518|30.39|50.25|−31.14/−20.59|−88.79/−28.69|
|522|14.71|33.20|+26.39/−10.49|+58.99/−11.09|

Residuals are candidate minus source. Frames508–518 show the negative-X side;
522 shows the positive-X side. The changing sign and differing front/rear
errors cannot justify a simple image translation or a body/window derivative.
They expose conflicting geometric constraints. No static model change is
deduced from the ambiguous late corners.

## Wheel/ground method and remaining absolute-metric ambiguity

The next independent audit fits rigidXY+yaw at508/515/522 from the trusted wheel
witnesses only, with native wheelbase, track, radii and scale fixed. Frames512
and518 are temporal holdouts evaluated through the production PCHIP rule.
Glass, roof, plate and body are diagnostics only. There is no reliable pair at
504; no observation or fitted key is invented there.

Training wheel RMS improves36.54→6.47px, but temporal holdout RMS35.14→37.14px
does not improve overall. Individual pose Jacobians have rank3, with only four
scalar constraints for three unknowns. A full rank does not establish metric
consistency or a valid motion.

Back-projecting each hub to its native height and each ground witness toZ0,
under the unchanged32mm camera, yields:

| Frame | Source-implied XY pair distance m | Native pair distance m | Ratio |
|---|---:|---:|---:|
|508|2.257|2.735|.825|
|512|2.262|2.735|.827|
|515|2.131|2.735|.779|
|518|2.172|2.735|.794|
|522|2.223|2.697|.824|

The522 check uses two hubs and therefore does not depend on a front ground-edge
reading. Nevertheless, far-depth uncertainty is large. At508 all corner
perturbations within the stated source bounds give1.815–2.704m; farther frames'
ranges overlap the native value substantially. The repeated nominal~20%
shortfall is a **hypothesis for absolute camera/model calibration**, not a
precise source wheelbase measurement and not permission to shrink the car.

Previously verified static feature tracks constrain the camera's temporal
motion; they do not uniquely fix camera height, focal calibration or the world
metric. Parent authorized a separate camera/world metric bundle investigation.
That work will keep the canonical car unchanged and assess trusted support
pairs, road vanishing directions, static tracks, gauge freedom and physical
asset dimensions. It must not hide the distance discrepancy by optimizing
rigid poses, uniform car scale, tyre radius or wheelbase.

## Reproduction and gates

From the repository root:

```sh
python car_references/qa/audit_v01_s23_verified_panel_and_holdouts.py --output car_references/qa/V01_R12_S23_VERIFIED_PANEL_AND_HOLDOUT_AUDIT.json
python car_references/qa/audit_v01_s23_wheel_rigid_constraints.py --output car_references/qa/V01_R12_S23_WHEEL_RIGID_CONSTRAINT_AUDIT.json
```

Both are pure numerical source/native-geometry audits. They import no Blender
runtime and do not render. Native image/clip comparison, contact guards,
physical motion and multi-round visual QA remain open. Persistent tire-history
geometry remains frozen and uses the production old trajectory; this note
does not change or approve it.
