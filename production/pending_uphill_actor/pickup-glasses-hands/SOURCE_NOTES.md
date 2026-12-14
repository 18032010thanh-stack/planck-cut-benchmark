# Pickup glasses hands — standalone candidates

Exactly two drawings are supplied in `candidate.py`: `temple_pinch_432(ink)` and `held_435_454(ink)`. Use the latter once for either held view. They record literal vector paths through the existing ink API; they create no scene objects, actor action, prop, frame lookup, or raster image.

**Source:** Uphill, SHA-256 `83bf8e41a40a04378efabce14014fd713410a3f96b446dd6a15f9d14c9e589a8`, exact F432 at 17.958333 seconds, F435 at 18.083333 seconds and F454 at 18.875 seconds. All three were inspected using `video_view` at 1080×1920. Curves are manually authored from the visible silhouette, not pixel traces or a claim of exact registration.

| Function | Visible basis | Contact limit |
|---|---|---|
| `temple_pinch_432` | Stepped upright fingers, opposing leftward digit and open concavity around the glasses temple/frame. | Broad contact region is recorded; an exact attachment point and depth are unresolved. Do not replace it with the catalog closed fist. |
| `held_435_454` | Three long, leftward grouped fingers and the visible broad hand edge. F435 supplies the contour; F454 supports reusing the view with later manual placement. | The caption/prop hides the exact pinch. No thumb, hidden digit or contact loop is drawn. The upper fill closure is unoutlined and unobserved; it must remain occluded. `exact_prop_contact` stays null. |

**Placement:** 200 drawing units = 1 normalized unit; +X right, +Y down. Both origins are wrist/forearm joins, not a prop grip. `LANDMARKS` gives normalized visible tip and wrist offsets. Approximate source guides used to size the candidate are wrist `(756,1205)` for F432 and `(559,1476)` for F435, at about 2.2 source pixels per drawing unit. These are manual silhouette/connection guides, not hidden-joint or metre-space measurements. Wrist cuts are unoutlined so an existing explicit-color `ink.taper` forearm can later meet them.

Palette is copied unchanged from `uphill_identity_drawings_candidate.py`: ink `100c0b`, pickup skin `c68b54`, shade `a7683f`. No soot or color-management change is added. The existing `pickup_glasses(ink, view='held_454', ...)` already draws the detached prop. Draw it once; its local grip origin is **not** this hand's wrist origin. The worn-to-held ownership change and the obscured held contact remain later staging work.

Command-only validation checks syntax, balanced push/pop, vector command arity and opaque six-digit colors. It is not a Cairo/Blender render, silhouette approval, motion approval or contact validation. Environment and Dream/Character Master gates remain ahead of use.
