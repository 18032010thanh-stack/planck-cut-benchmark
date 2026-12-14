# S22/S23 fixed street topology: bounded plan before native motion review

**Read-only proposal. No production geometry, camera, vehicle or traffic
trajectory was changed. No new image or asset was created.** Select the final
model only after the pending native F-motion/H-city evidence. The present
ego/camera calibration defines this diagnostic coordinate system; it is not
declared physically correct.

## Observations and their authority

Existing exact source F475/F500/F515/F530 images and the
`CITY_R13_CANDIDATE_HANDOFF.md` / `CITY_R13_STATIC_CANDIDATE_PROOF.json` were
reviewed. F475 shows the white van crossing the pink-facade side. After the
hard camera cut, the van recedes beside the small palm row. The far image-left
area contains an opening, signals and moving traffic; the wall/plant boundary
must not be assumed to continue infinitely through that opening.

The accepted small-palm foot observations are conditional on the existing
R13 camera and the inferred level sidewalk Z0.14. Their cross-frame world
spread is at most0.1673m; original pixel uncertainty is about5px. They support:

| Quantity | Value |
| --- | --- |
| Far-row tangent t | `(0.412954, -0.910752)` |
| Normal n, pointing toward the visible carriageway | `(0.910752, 0.412954)` |
| Foot line | `n · (X,Y) = -17.166739` |
| Near / middle / far mean foot XY | `(-8.341,-23.318)` / `(-5.148,-29.920)` / `(-2.540,-36.123)` |
| Angle from the near street's −Y axis | `24.3906°` |

These are **plant feet**, not measured curb-face coordinates. A plant setback
must separate the curb from the foot line. A constant far curb at X−10 is not
supported by these observations. Extending the inferred foot line infinitely
would intersect X−17.1 at Y−3.857 and the near curb X1.15 at Y−44.107; those
intersections explain why an isolated curb translation cannot form a coherent
whole street. They do not independently locate source intersections.

## Preferred construction hypothesis

Use **one connected shallow junction with a flared approach**, in one static
world for S19–S24. Near the seller and parked E46, keep the current owner-side
curb/support corridor around Y0. The farther road turns toward the measured
24.39° axis. The observed small-palm/sidewalk edge belongs to a finite segment
of that branch, ending at the source-visible far junction/opening.

The opposite curb, sidewalk, small palms, wall foot and traffic lanes must be
constructed together. A short smooth connection joins the positive-Y street
edge to the diagonal branch. The near-side edge follows the existing local
curb until a bounded transition joins the same branch. Width, corner radius,
plant setback and the terminal opening are inferred parameters to be solved
from source/support evidence; do not freeze an8m or10m width from a single
perspective view. Do not extend the branch through the positive-Y pink building
or through the preserved owner stand. The existing cross street at Y28 belongs
to the reverse/reaction context and is not automatically this negative-Y
opening.

Build a single connected road/walk boundary with welded or exactly matching
surfaces. Keep the established flat road Z0 and sidewalk Z0.14 where contact
is observed. Preserve the curb/gutter cross-section and existing contact
surfaces near the ego until an explicit joint change is justified. No raised
road strip, negative tree roots, hidden overlapping asphalt boxes or sloping
wall crest should conceal a bad registration.

The palm row retains actual licensed native assets and fixed roots. Place the
curb far enough from every basal footprint to leave real sidewalk support.
The wall stands behind that row on the same parcel, with a horizontal crest
and a finite return/end at the opening. Register wall-foot observations before
changing its height. The accepted upper facade base corners and dimensions
remain holdouts; their current F500/F530 residuals of about5px do not establish
the ground topology. A broad garden setback is permissible only if it leaves
actual connected parcels and visible architecture consistent across cuts.

## Traffic constrains the road; old traffic keys are not truth

The current van is held at X−8.3 with yaw0 and a world-Y path. Its normal
distance from the measured plant-foot line becomes negative:

| Frame | Current van root XY | Signed normal distance from foot line |
| --- | --- | ---: |
| 500 | `(-8.3,-24.010)` | −0.308m |
| 515 | `(-8.3,-37.406)` | −5.839m |
| 530 | `(-8.3,-56.524)` | −13.734m |

The negative side is behind the source row, whereas the visible source van is
on its roadway side. Rough source tire-contact-region rays at500/515/530 fall
about2.4–2.8m on the roadway side under the frozen camera. This is only a
corridor clue: those points are not identified GLB root/axle correspondences,
and no independent native van footprint fit has been frozen. Native body size,
wheel contacts and projected height/width must agree together before accepting
depth, yaw or a new lane path.

The current SUV also demonstrates why a simple infinite strip is unsafe: its
root lies −2.318m from the foot line at500, but +1.774m at508. Its complete
swept tire/body footprint may cross a proposed curb. **Do not distort the
opening or apron just to preserve these old candidate keys.** Use independent
source curb/tree/traffic-contact evidence and a connected plausible road first;
then refit van and SUV together if needed. Their old paths are diagnostic
comparators, not immutable ground truth.

A future van solve must retain one object, one constant native scale, ground
contact and continuous time across499/500. Its yaw should follow its lane
tangent unless visible slip is established. Wheel phase should use travelled
distance along that path. The unseen488–499 segment may connect the two
observed headings smoothly, but its speed/acceleration cannot be accepted from
screen continuity alone. Do not reset position, scale or orientation at the cut.
Keep source near/far lane ordering and SUV/ego occlusion in the same world.

## Constraints for the later joint candidate

1. Freeze the current ego/camera bytes for the first topology comparison; this
   scopes the experiment without declaring their physical calibration solved.
2. Use the source foot/curb/van/SUV observations with uncertainty. Do not turn
   world coordinates inferred from an obsolete camera into independent pins.
3. Check native swept tire patches and body/trunk footprints against road,
   curb, sidewalk and plant solids over the complete475–533 interval. A root
   point inside the road is insufficient. Preserve the current ego contact
   history and already deposited tire marks until an authorized path change.
4. Check positive-Y pink-building footprints, owner/seller supports, the
   negative-Y opening and all architecture foundations for intersections or
   disconnected ground. Do not hide a conflict by enlarging road indefinitely.
5. Evaluate the **same world** through every city camera. The existing S23-only
   facade hook is a previous candidate scope, not permission for accepted
   architecture to change between S22 and S23. Promotion requires cross-cut
   visibility/occlusion checks in S19–S24.
6. Preserve F475 side-view van/facade relationships; use500 for the cut and
   initial far-row/van relation,515 for both traffic directions and ego drift,
   and530 for the junction opening, vehicle occlusion and row continuity.

This plan creates no additional static-fit iteration and no render request.
Native F-motion and H-city canaries determine whether a shallow bend, a finite
branch/junction, or a broader joint calibration is justified. Ground-world,
traffic dynamics, source similarity and motion acceptance remain open.
