# S24 R17 camera and true-road wheel research canary

This candidate is ready for an explicitly isolated GitHub Blender canary. Its
driver hook requires the new diagnostic flag; the flag is absent from the
current ordinary request. It is not active in the environment/debris builder. The
common city, road, curb, lights and other debris remain fixed. Background
context holdouts still fail, so this must not enter ordinary motion or final
assembly even if its native contact checks pass.

## Required files

- `car_references/video01/s24_metric_camera_r17.py`
- `PREDECLARED_METRIC_CAMERA_SOLVE.json`
- `METRIC_CAMERA_SOLVE_RESULT.json`
- `CONTEXT_AND_SUPPORT_HOLDOUT.json`
- `CANARY_PURE_PREFLIGHT.json`
- `test_canary_gates.py` and `CANARY_GATE_CHECKS.json`

The first three JSON evidence files are SHA256 pinned by the helper. The old
R12 camera module is independently pinned and remains unchanged. The pure
solve script and early extrapolation report should be retained as research
provenance, but they are not imported during Blender execution.

## Driver integration

The implemented `s24_metric_camera_diagnostic_frames` field accepts `[606, 614, 622]`
or a subset of it. Require `env_canary`, `save_blend: true`, the V01
environment builder, no transition component, no shot override, and no
other same-frame pose/camera diagnostic. This is a research alternative, not
an environment replacement. An optional method actor is allowed at 622.

The driver now invokes this helper after the full ordinary environment has built its actual cash, debris and
interaction registry, but **before** method/production actor construction:

```python
from car_references.video01.s24_metric_camera_r17 import apply_canary
apply_canary(scene, result, frame)
```

Then build the 622 method actor against the updated seller stand and camera.
Its existing same-frame cash-to-hand receipt measures the new actual gap.
Do not transform an already-built actor: its authored landmarks would become
stale. Keep the existing original artwork and placement recipe unchanged.

Before saving and after opening the saved scene:

```python
from car_references.video01.s24_metric_camera_r17 import verify_scene
proof = verify_scene(scene, required=True)
```

The driver stores both proofs and compares them. Each R17 frame has its own snapshot key,
for example `S24__metric_camera_r17__f000606`; otherwise a chunk with 606 and
614 saves only the first ordinary S24 scene, leaving 614 without actual
reopen evidence. Keep the actor-method snapshot separate as usual. Native
tread and dust guards remain required in addition to the R17 proof.

## Declared change

The camera origin becomes `(1.6886206855, -3.55, 1.6663231436)` metres, with
world-Z yaw change `-0.02795070336` radians. The inherited lens-by-frame,
pitch, sensor, image shift and depth of field remain unchanged.

Only the seller depth guide and retained cash use the grounded similarity:

`Pnew = Cnew + 1.0526366507782237 * Rz(yaw_delta) * (Pold - Cold)`.

This increases their metric scale by **5.263665%** and preserves original
mesh proportions and screen registration. The guide remains on the actual
sidewalk at Z=.14. This is a declared editorial depth/scale adjustment, not
a recovered metric human skeleton or proof of hidden foot contact.

The original licensed foreground wheel retains its metric radius, geometry,
UVs, material slots and tread shader. A single straight late route goes from
XY `(0.5967547107, 5.7742612105)` at 606 to
`(0.4465677269, 9.0373388545)` at 622, at 4.899798 m/s. Rotation follows
distance/radius. Its Z is solved from the complete evaluated native mesh
against current native ground triangles, with 25 micrometres numerical
clearance. An independent pass casts a pavement ray below every evaluated
wheel vertex and requires the entire wheel to remain in the true-road
region, with no float/penetration hidden by shadow.

F606 and F622 supplied the bounded silhouette fit. **F614 was not fitted.**
The late path is not extended earlier and does not claim an inferred landing
or an unexplained crash-force history.

## Receipts and gates

The saved declaration binds the fixed provenance, actual camera, stand,
cash, wheel, anchor, unchanged mesh/UV/shader identities, protected world
matrices and current evaluated ground fingerprint. The sidewalk overlap
trim is allowed because ground is fingerprinted after scene construction;
it must then remain unchanged through save/reopen. The helper never repairs
ground topology or assumes the black strip has improved.

Pure preflight passed syntax, pinned evidence, the rotation determinant,
uniform scale and 27 independent sample-point projection checks at each
of 606/614/622. Maximum double-precision similarity projection residual was
4.55e-13 px at 1080-wide reference coordinates. The calibrated native wheel
mesh/UV/normal/material-index signature is also pinned to the verified AC
foreground wheel. No local Blender was run.

Pure gates additionally reject 20 invalid requests, 9 generated-driver
pre-import misuse paths, and 6 whole-video/motion assembly misuse paths.
Canonical canaries and the 622 method combination pass validation. The
ordinary unflagged motion request and all 11 existing method negative checks
remain valid. The generated driver itself parses without native execution.

Native canary review must check the actual curb, true wheel contact and
shadow, silhouette at holdout 614, seller/cash registration and cash depth
at 622, and the still-unaccepted signal/mast/light context. All native
visual, source motion, character anatomy and whole-environment pass flags
remain false until actual review. Known far-context shifts are explicitly
preserved in the evidence and must not be hidden by moving background.
