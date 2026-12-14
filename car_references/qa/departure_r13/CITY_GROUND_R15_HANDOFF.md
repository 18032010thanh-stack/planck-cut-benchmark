# R15 fixed ground candidate — F515 static native inspection only

Status: inactive. The candidate is ready for a bounded native F515 inspection,
not for physical history, ordinary frames, motion acceptance or final assembly.
The existing frozen R15 camera, hero, +0.12 m rear derivative, van, Yaris and
common frame clock are unchanged. No local Blender or rendering was used.

## Change and evidence

The old camera-dependent road was a straight box extending underneath its
curb. The new road, curbs, walks and planted parcels are eight real closed
volumes. Road paint occupies flush top-face material partitions. The road
does not continue beneath its new curb or sidewalk. A transverse street has
real connected road arms; its former overlapping road box is retired.

The near road-side curb face remains X=1.05 m where the source constrains it.
The opposite curb is a separate fixed line, normal
`(0.9774839681497564, 0.21100969648384876)`, constant
`-15.722897364177543 m`, derived from the F500 top-step cues
`(600,916)` and `(1000,955)` at Z=0.14 m. These are medium-confidence manual
points with an 8 px bound, not an asphalt colour contour. The palm row is not
forced parallel to that curb. The 13.8 m far branch width and smooth finite
continuations are explicit inferences, not uniquely recovered street data.

Three small complete licensed PWA palms have fixed roots within all seven
existing independent ±5 px foot observations. Their worst absolute image
error is 4.9391 px. Minimum root-to-van conservative full-height footprint
distance across the sampled visible interval is 0.492844 m. This is not a
trunk triangle collision certificate. Canopy heights 4.3/3.7/3.9 m remain
explicit candidate inferences requiring the native image.

The existing white boundary wall remains a gravity-vertical volume, with
constant top Z=2.65 m and fixed X=-12.4398931 m. Its inferred depth/height is
recorded; the old upper facades remain preserved and unregistered.

The existing seven-part source street mast would stand inside the new branch
at its old `(1,-25)` location. Its complete group instead has one fixed root
`(1.3995190,-14.7292687,0.14)` and an inferred height 6.5729869 m. This uses the
F515 base/top cues `(38,1083)` and `(28,258)` and preserves every source mesh
and material. The F530 top holds a 13.03 px vertical residual, explicitly
OPEN; there is no per-frame pole transform. The actual base is verified
against both curb and walk after native build/reopen.

## Pure preflight

`verify_city_ground_registration_r15.py --check-exact-tire` passed 16 checks,
including closed mesh edge incidence, deterministic world geometry, flush
paint, highest-surface negative cases, twelve licensed current hub positions,
fixture support, source-foot residual bounds and unchanged frozen modules.

At F515 the conservative full-height vehicle footprints are inside the road
plan. Minimum horizontal boundary gaps are:

| Object | Gap |
|---|---:|
| Ego | 2.337865 m |
| Van | 0.690622 m |
| Yaris | 4.484100 m |

The van has only 0.004795 m conservative plan clearance by F533. This is a
warning for later motion/ground review, not a reason to enlarge the road or
change a car now. Actor-to-actor separation remains the frozen R15 result.

### Actual tire geometry versus ribbon overrun

The persistent ribbon exceeds the near road face by approximately 0.098 m
over part of F503.625–507.5. That alone is not a wheel collision test.

The separate exact licensed `rear_left tire-low` vertex calculation does
find vertices inside the guaranteed interior core of the original bevelled
curb at 41 eighth-frame samples, F503.25–508.25. The core is
X=(1.062,1.238), Z=(-0.018,0.128). At F506, 148 source tire vertices enter it;
one is `(1.1351320,-2.3086161,0.00015948)`, while the tread centre remains at
`(1.0228798,-2.2761405,0)`. This identifies a real expected shoulder/tread
intrusion, not a whole-tire claim derived from a footprint or deposit.

It is still a pure source-geometry prediction under the frozen transforms,
not an evaluated Blender collision proof. The new candidate does not remove
that early conflict, add an invisible support plane or alter the path. The
physical bridge remains frozen and inactive for this world recipe.

## Native integration API and order

Use the existing explicit R15 joint static diagnostic build at F515. A
separate request opt-in should identify this ground candidate; do not apply it
to every joint diagnostic, physical-clock request, ordinary frame or final.
The shared planner, builder and driver remain root-owned and unchanged here.

1. Build the ordinary city/facade with the existing joint diagnostic
   prebuild exclusions. Keep native source and R02 damper guards.
2. Before the frozen pose adapter captures its world witness, call:

   ```python
   from car_references.video01.city_ground_registration_r15 import apply_city_ground_candidate
   apply_city_ground_candidate(scene, result, diagnostic_only=True)
   ```

3. Call the unchanged `apply_s23_joint_candidate(scene, result, 515)`.
4. Before beauty and after actual saved-scene reopen, call
   `verify_city_ground_candidate(scene)` and store its returned proof under
   a distinct metadata key. It invokes the frozen joint persistence verifier
   and additionally checks actual ground/fixture witnesses, all three exact
   four-wheel ID sets, native road support, and every native wheel vertex at
   or below Z=0.141 m against the highest structural surface at its XY.
   Continue the separate existing R02 damper reopen verifier as well.
5. Reset `city_ground_registration_r15_json` in the existing per-frame Scene
   property reset. `result['city_ground_registration_r15']` and
   `pose_diagnostic_only=True` carry the candidate provenance.

`apply_city_ground_candidate` fails before mutation if the frame is not 515,
the exact old joint prebuild declaration is absent, diagnostic opt-in is
false, or a physical-clock prebuild declaration is present. Its native
verifier raises on an incomplete twelve-wheel set; a false pass flag is not
silently returned. Native guards and existing frozen source files are not
relaxed.

The new trees use the exact licensed palm kit SHA in the module. Materials
are reused from the current world, and the full meshes of all cars are
outside the ground adapter's mutation ownership. Existing owner palms are
relocated only where their roots otherwise fall outside the new walk.

## Remaining limits and required evidence

Native F515 build, beauty, saved scene and reopen have not run for this new
ground candidate. Its first job should show the exact source515 next to the
candidate515 at matching pixels and timestamp, with actual native twelve-
wheel/highest-surface and damper receipts. Source500 and530 are projection
holdouts only, not native passes. Source mast top530 remains imperfect.

This is a single fixed city recipe, but activation for S19–S24 requires later
native context holdouts such as F475 and F622/F401. Upper buildings, farther
palm rows and the positive-Y decorative garden are explicitly unregistered.
The preserved positive-Y grass inset/crosswalks have not been retopologized;
the F515 highest-contact proof is scoped to the negative-Y current actors.

No new optimizer, car scale change, camera change, trajectory, hidden time
shift, smoke history, ordinary motion activation or GitHub mutation is part
of this handoff. All original images and private annotation crops remain
outside the repository.
