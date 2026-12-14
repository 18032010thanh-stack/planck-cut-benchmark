# S14 native transform repair R02

## Failure and cause

The actual F273 job `151618538839` in run `49279564901`, source commit
`9b180e0eb43f6a19fad0b95e2003c001e3f1fbcd`, stopped before scene save or render
with `RuntimeError: S14 group transform parity failed`.

The previous adapter assigned `world_delta @ original_world` to each unparented
root object's `matrix_world`. Blender stores that object's transform through
location, rotation and scale. The frozen `shop_1` delta scales XY by 0.72 and
retains Z. Applied after the existing sloping arch-rod rotation, this creates a
sheared product that cannot be represented by one such transform. The actual
return-arch segment 1 yields a normalized column dot product of 0.292295, while
a rotation with independent axis scales requires orthogonal columns. The tilted
facade light is subject to the same class of failure. This is an invalid
transform representation, not evidence that the parity threshold is too strict.

## Repair

The adapter creates one native, data-free Empty for each of the 28 already
declared static groups. It places the unchanged group delta on the Empty and
parents the group's existing roots underneath it with identity parent inverse.
The original local transforms, internal child hierarchy, mesh coordinates,
UVs, shader data, modifier list and light powers remain unchanged. Blender
evaluates the original ordered product without collapsing both factors into
one object's transform channels.

The existing maximum matrix error limit remains **0.0002**. Every original
object is checked against the same frozen expected world matrix, and every
new controller is checked against its declared delta. The data-count guard
permits exactly 28 data-free controller objects and zero additional meshes,
materials, images or lights. Undeclared objects fail. Failure diagnostics now
identify the object and measured maximum error. Native palm support and source
data signatures retain their original limits.

No camera parameters, world-registration parameters, architecture, licensed
asset, light power, material or production ordering is changed. Original R01
research manifests remain historical evidence; this amendment records the
new helper hash separately.

## Validation and remaining gate

`audit_affine_parent_r02.py` reproduces the contradiction from the actual pinned
arch endpoints, confirms that all 28 individual group deltas are valid TRS,
and verifies endpoint/ring/nested-child affine composition to floating-point
precision. The resulting JSON records exact hashes and does not assert native,
image or motion acceptance. Python syntax compilation is a separate code check.

The minimum native gate remains frames **270, 273, 276** on GitHub. Inspect the
new error and count receipts, the unchanged source-data and palm-contact checks,
and actual packed-scene reopening. The existing production driver hashes all
object world matrices before and after reopening, including the new parents.
Then compare the actual same-frame images for vehicle proportions, street
registration, curb placement, palm clipping and bokeh. Pure matrix algebra
does not establish visual or motion quality.
