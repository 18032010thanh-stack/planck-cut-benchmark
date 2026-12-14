# S01 opening driver — all15 source frames ready, native QA pending

## Coverage and reuse

`owner_opening_library_r04.get_pose_spec('V01_S01', frame)` now resolves every
integer0..14. `S01` is an alias; other shots, nonfinite/fractional frames and
unsupported inputs return `None`. No router or activation file was changed.

All15 source frames were directly inspected in the original24fps video and
per-frame face/arm/grip crops. This adds the14 missing visible source frames
around existing canonical6. It is source-library coverage, not15 native
accepted frames.

The head, neck, torso, collar and face contours retain the F6 foundation.
Four authored source component keys0,6,9,14 provide the visible sleeve, cuff,
palm and thumb. Matching native Bézier commands permit small intermediate
contour morphs. The later rounder palm has its own authored shape; it is not
made by squashing the whole pose.

The original unaccepted F6 grip was visibly offset from exact source. Root
authorized correcting it. The source shows one extended steering arm. The
camera-facing palm and three small wrapped fingertip fragments belong to the
same grip; the former separate far-arm interpretation is removed. Fingertip
fragments are observed0..8 and become inseparable behind the rim/view at9..14.
The palm remains gripping. No invisible second arm is fabricated.

Five existing face states are reused with exact source exposure:

| Frames | Eyes | Brows | Mouth |
| --- | --- | --- | --- |
| 0 | weighted open | low | small open |
| 1–2 | blink | low | speech open |
| 3–9 | weighted open | raised | speech open |
| 10–13 | weighted open | raised | toothy grin |
| 14 | weighted open | raised | closed |

## Placement and color contract

The observed nose/rear-face X span gives a per-frame uniform head scale; the
forehead skin-top Y gives translation. No additional head roll is applied.
F6's retained head/torso placement is identity. Every returned curve already
has its frame's component placement applied in the540x960 canvas. Therefore
the outer `measured_placement` is identity at every frame. Applying the head
track to the whole pose again would incorrectly move the independently
measured arm and grip.

The three registration features are annotations with approximately1–2pixel
uncertainty. Their algebraic alignment does not prove exact whole-head contour
agreement. Earlier luminance/ear fits were rejected because facial state and
glare gave unsupported roll/scale changes; none is used at runtime.

S01 has an explicit palette containing the retained F6 profile targets, so a
future S24 palette edit cannot silently recolor this shot. Color remains a
native comparison item. Line widths remain component-specific: sleeve3.2,
palm1.8, thumb0.85 and fingertip0.5 canvas units, with the existing head/face
weights retained. No global equal-width outline was introduced.

## Routing and native contact API

Peer `character_method` owns `owner_pose_library_r03.py` and the timeline.
Replace only its S01 branch with a call to this new `get_pose_spec`, retaining
the original direct `s01_profile_body`, `s01_profile_face` and
`s01_expression_at` functions. The new library imports those direct functions
for its pinned foundation; it never calls the old router recursively.

The spec supplies `native_parent_anchor='V01_E46_ROOT'` and
`depth_anchor='driver_seat'`. It uses `EXPLICIT_NATIVE_PLANE_CONTACTS` with the
unique owned sourcePart selector `/steering-wheel-rim_`, never the steering
centre locator. Palm group `steering_grip_palm` has one descriptor throughout;
group `steering_grip_wrapped_fingers` has one additional descriptor0..8.
Both use1.5mm candidate clearance. These are complete descriptors so the
native canary can test them; they are not a passed contact certificate.

The generic binder currently projects each contact group onto a visible rim
tangent plane. Native QA must check the entire hand against the curved rim,
fingertip occlusion, and the transition from wrist to the seat-depth sleeve.
The pure canvas overlap checks cannot establish those3D connections. Driver
window, roof, dashboard and sill must provide real native occlusion; no local
mask, new camera or source-colored cutout is supplied.

## Verification and remaining native work

The pure audit passes15 frames,310 filled paths,52 strokes and47 unsupported
input/foundation-change checks. It finds no strict sampled fill crossings,
checks the visible eye inside the head skin, verifies every contact annotation
inside its own authored fill, and checks palm/cuff, cuff/sleeve and
sleeve/torso projected overlap in every frame. The source projected elbow
annotation spans146.24..152.39degrees; this is a2D descriptive value, not
recovered skeletal anatomy.

The runtime imports only the two new Python modules plus the existing
foundation/helpers. All per-frame tracks and source SHA annotations are
embedded. `SOURCE_COMPONENT_MEASUREMENTS.json` is numeric provenance, not a
runtime file dependency. Original pixels/crops remain private outside git.

After the environment gate, native6 and14 are useful initial grip/occlusion
checks. Then review the complete0..14 source24fps motion, including the1–2
blink,8/9 finger occlusion,10 grin and14 close. Do not infer full motion or
facial quality from only the canonical frame.

Native frames built/rendered here:0. Anatomy, whole-hand collision, actual
rim hits, window transmission, wrist continuity, gaze, native visual/motion
pass and production activation all remain false. Full-video QA remains0.
