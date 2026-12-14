# Door: actual I576 rejects the present pose, beyond actor occlusion

The native I576 image contains a large broad red door above and to the left
of the seller. The same source region contains hazy facade/palm detail, with
no corresponding broad panel. This is a concrete current pose/visibility
defect. Adding the deferred actor cannot account for most of that panel.

The new read-only evidence is `DOOR_ACTUAL_I576_ROOT_CAUSE_R14.json`. It uses
the existing verified I artifacts and locked original frame 576 at 24.0 s; no
additional scene archive, renderer, optimizer or production change was used.

## What the actual image establishes

The actual native receipt records the original licensed door selection:
593 vertices, 807 faces, source dimensions approximately 0.349×1.477×0.749 m,
with geometry SHA256
`a98dcbd96248952677c4df163ae2d5b4f1c422ef04028e5becfcb6b978605dcb`.
The earlier unrelated roof triangle has already been excluded. The actual
position and Euler rotation at 576 match the current 574/578 key interpolation
exactly after native float32 storage. There is no evidence that a new mesh
scale or an inflated door asset caused this image.

A simple colour-witness subset isolates 23,804 visible red native samples in
the door region. Of these, 18,682 (78.48%) lie outside an intentionally enlarged
actor-cover rectangle in source coordinates: x=380–760, y≥635. The rectangle
includes more area than the visible hair/face, making the exclusion cautious.
This is a visible-red subset, not a complete semantic matte or Cryptomatte.
It does not recover the hidden door or turn haze into an exact opacity
measurement. It does establish that actor occlusion alone cannot hide the
large native panel. The direct same-frame crop was inspected privately.

## Existing evidence that changes the diagnosis

The prior `DOOR_CURRENT_CAMERA_READONLY_CAUSE.json` correctly identified
camera-dependent projection drift and unsupported key motion. Its broad
warning about actor occlusion at 576–582 must not be read as proof that every
current projected door pixel lies behind the actor. The actual I576 evidence
now excludes that interpretation.

The mirror housing and neck at 572/573 are the strongest local identity.
At573 the source housing is approximately x=400–496, y=55–195; the current exact
geometry projects to about x=526–606, y=302–396. Its current movement has a large
downward component, while the source mirror moves mainly left and stays near
the same image height. The earlier camera fit cannot be treated as present
validation.

`SAME_DOOR_RIGID_FEASIBILITY_R13.json` already proves, conditionally on the
licensed mirror/door proportions and reported mirror uncertainty, that one
complete selected door cannot cover both the upper mirror and the clipped
lower-right red strip at 573. Reusing red-pixel extents as one object's bbox
would therefore inject a wrong correspondence before any pose fitting.

The continuous source study 573–590 also separates three uncertain groups:
the early mirror-bearing assembly, a small edge-on sheet low-left at 575–579,
and a panel emerging behind the actor-right from 584. The upper shell from 587
is another visible region. Only local identity inside these short groups is
established. No second door or semantic reassignment is justified here.

The present door path forces the early object into the late panel keys. Its
574–578 interpolation produces the broad face seen at 576. Its keyed pivot
also changes velocity sharply before/around 574. That pivot is not a measured
centre of mass, so its finite-difference velocity alone is not a force proof;
the problem is the unsupported motion/identity assumption together with the
actual visible mismatch.

## Bounded next revision

Preserve the selected mesh, source UV/materials, animation pivot, object
scale and current camera. Keep other debris, dust, plate and the independently
owned front-shell candidate outside this change.

First solve one continuous rigid pose/trajectory for the locally identifiable
door at 571–574. Use the source 572/573 mirror contour and neck, plus loose
regions along the pale upper trim. Avoid exact corner correspondence where
the source edge is hazy or clipped. A quaternion orientation path and a
ballistic or justified aerodynamic centre path are better constraints than
separately fitting an Euler pose to each red bbox.

Use 575–578 as visibility rejection frames: a candidate must not expose a
broad face in unobscured source regions such as the actual I576 mismatch.
Source actor silhouettes are QA occlusion bounds only, never production
masks. Keep the late 584–590 red panel identity open rather than forcing its
position into this early solve. Any later bounce/contact needs a credible
surface and continuous support evidence; it cannot be an invisible velocity
reset inserted just to reach the old keys.

This report authorizes neither deleting the observed late panel nor adding
a second door. If one bounded trajectory cannot explain the early identified
assembly and the later visibility constraints, reassess the identity/model
before another fit. There is no current production patch from this read-only
task.

For a physically credible candidate, 572/573/576 are the first useful native
canaries; 586 is a separate identity/visibility holdout. A matching source-rate
571–586 sequence is then needed to assess angular motion and occlusion.
Rendering success, a plausible still, or an actor covering a subset is not
S24 acceptance.
