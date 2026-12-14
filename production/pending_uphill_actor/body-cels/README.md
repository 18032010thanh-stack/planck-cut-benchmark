# Inactive Uphill body-cel preparation

**These files only record native drawing commands.** They create no actor,
Blender object, native Cel, scene binding, render, request, or workflow. No
Master ID or visual approval is asserted. Dream/Character Master and the
subsequent scoped actor authoring gate remain prerequisites for integration.

## What is new

`assembly.py` supplies a small explicit-point assembly API around the existing
`native_limb_parts.py` and identity callbacks. The passenger polo, girl's blouse,
pickup jersey, their sleeve drawings, and their palettes are reused intact.
The driver can use the same API for the already authored front/quarter hood.
There is no automatic frame dispatch, IK, length fitting, blink, lip cycle,
breathing, or idle motion.

`driver_effort.py` adds the missing **visible garment/foreground-leg layers** for
the five measured U18/U19 body poses. It does not duplicate any face or hand.
These literal paths are manually authored contour candidates, not sampled
pixels, image masks, traced vectors, or an approved likeness.

`driver_head_views.py` subsequently adds two separately authorized views:
`driver_quarter_x_336(ink)` for336–358 and `driver_low_clench_361(ink)` for361–362.
They preserve the driver identity/palette; the previous six head functions are
unchanged. Neck-base origin is `(0,0)` in the same normalized units. Conservative
control-point/outline bounds are `[-.475,-1.35,.44,.105]` and
`[-.475,-1.37,.48,.105]` respectively. These remain unrendered candidates.

`girl_u14.py` adds the observed eye/mouth and near-hand exposures found by the
single dense U14 pass. `girl_head_u14(ink,key)` reuses her own head/hair/eye
construction; `near_hand_u14(ink,key,existing_wrap=...)` adds only the intermediate
views and reuses the existing endpoint wrap. `girl_body_layer(...)` reuses her
blouse/sleeve on explicit projected girl joints with required radii. It has no
generic male proportions or automatic body motion. The far hand retains its
existing wrap. `GIRL_U14_EXPOSURES.json` records all20 observed source frames.

`GIRL_U14_GUIDES.json` supplies approximate 1080px placement guides for body keys
A/B/C/D/E/F at246/248/250/252/260/262. It reuses the endpoint observations and the
same dense timing pass, with targeted1080px inspection of250/252. Caption-hidden
neck/wrist joins remain null; visible finger fragments, sleeve hems and elbow
contours are separate guides, never hidden joints or precise native contacts.

**U14 supersedes the endpoint-only contact inference:** two upper-rim wraps
occur at246–247 and after the return260–265. At248–249 the near hand extends;
at250–259 it performs the observed withdrawn/side gesture. Caption/wheel overlap
hides some mid-gesture wrist and contact details, so the partial hand drawings
have unoutlined support closures and supply no invented exact contact.

| Body key | Source hold, inclusive | New visible layers | Body change |
|---|---|---|---|
|`336`|336–358|Small red chest/hood fragments|Held beneath windshield/mirror/dashboard.|
|`359`|359–360|Changed chest/hood fragments|Steps to the more frontal effort posture.|
|`361`|361–362|Torso, near sleeve, hood, gray foreground leg|Initial low-angle clenched posture.|
|`363`|363–368|Same layer families, separate contours|Foreground leg rises leftward and covers more chest.|
|`369`|369–370|Same layer families, separate contours|Head/torso lift; leg shifts right/down; sleeve bend changes.|

The tuples in `EXPOSURES` are evidence data, not an active timeline evaluator.
The exact changes were observed between358/359,362/363 and368/369 by viewing
all35 source frames. F369 remains separate even though its mouth family matches
F363. No interpolated body poses should be generated between these holds.

## API and units

Import these modules explicitly from this inactive directory only when permitted.
`assembly.py` expects the existing repository on `PYTHONPATH` to reuse
`production.pending_uphill_actor.native_limb_parts`.

```python
# ink is an existing command recorder supplied by the later caller.
# These arguments are illustrative names, not scene or frame bindings.
assembly.head_and_garment(
    ink, head=approved_head_callback, outfit=existing_outfit_callback,
    neck=projected_neck, scale=uniform_projected_scale, roll=explicit_roll,
    outfit_options={})

assembly.short_arm(
    ink, 'girl', outfit=existing_girl_outfit,
    shoulder=projected_shoulder, elbow=projected_elbow, wrist=projected_wrist,
    sleeve_scale=projected_sleeve_scale, radii=projected_arm_radii)
assembly.attach(ink, approved_hand_callback, projected_wrist,
                scale=projected_hand_scale, roll=explicit_hand_roll)

# Driver effort uses separate part layers, never an automatic frame loop.
driver_effort.draw_layer(ink, '363', 'torso')
driver_effort.draw_layer(ink, '363', 'near_sleeve')
# Caller records the approved head at the evaluated neck on its own depth.
driver_effort.draw_layer(ink, '363', 'collar')
driver_effort.draw_layer(ink, '363', 'foreground_leg')
```

All geometry inputs and returned drawing ports use normalized identity units:
**1unit=200 illustration units**, +X right,+Y down. Native calibrated projection
produces540×960 illustration coordinates; convert once at the later caller.
`attach()` accepts a positive **uniform** scale and a roll. It supplies no
anisotropic stretch, mirroring, or source-bbox fit. `head_and_garment()` gives
head and outfit the same neck, scale and roll, then lets the foreground collar
cover the lower neck. Distinct arms/hands stay available as separate native
layers instead of being flattened into one globally placed actor picture.

`long_arm`, `short_arm` and `trouser_segments` preserve every caller-supplied
projected joint. They only draw the existing tapered construction around those
points. Null or collapsed joints fail. `forearm_fragment` accepts a visible
occlusion-edge start when the elbow is hidden; that start is not re-labelled as
a measured elbow. Shoes are not added automatically; the existing separate
`native_limb_parts.shoe()` is available only after an actual foot binding exists.

## Anatomy, registration and occlusion

This preparation does **not** establish world-space anatomy from a picture.
Later integration must keep the existing fixed limb lengths, solve/evaluate the
actual frozen native seat/control pose once, and project those points through
`calibrated_meshink`. No limb should be stretched to fit a source guide. A
short-sleeve arm with an unknown elbow cannot be completed from these notes;
omit its hidden portion or bind a separately declared continuity inference.

The driver effort paths are view-specific **cloth and trouser contours**, not
skeletal joint locations. Their neck and cuff ports are approximate drawing
registration guides. They must be registered against the fixed native solution
after the gate; an incompatible contour needs a bounded drawing correction,
not changing anatomy, controls, the frozen camera, or independent limb scaling.
No claim of native contact or visual parity is made before that canary.

For U18, the lower patch closures stay behind the real dashboard/wheel; the
mirror supplies the crown occlusion. For U19, the near hand is a separate
approved callback at the cuff; the far wheel hand is not drawn by these cels.
The gray foreground shape is only the visible cropped leg surface: it has no
inferred hip/knee/ankle or shoe. Lower/right closure edges extend beyond the
observed crop. `foreground_leg` must cover the appropriate torso region, while
actual wheel, dash, seat and body geometry still supplies native occlusion.
No raster mask or fake painted wheel is included.

## Reuse by shot family

| Source family | Smallest drawing route | Remaining explicit limit |
|---|---|---|
|U01, U04, U09, U16|Existing driver head/hood; `long_arm` and approved hand callbacks where visible|F1 console/wheel points are guides. Hidden elbows are not measured.|
|U03|Existing `uphill-rear-u03` head/hood/polo fragments; separately posed visible sleeves|Reuse the cropped rear art; front collar and invisible faces are inappropriate.|
|U07, U17; U01 passenger crop|Existing passenger head/profile + `passenger_outfit`; explicit short arm only when visible|Keep source roll; blurred/cropped arms are not an invitation to invent joints.|
|U12, U24|Existing pickup head/jersey/sleeve; explicit outer arm + existing hand views|Inner arm remains hidden. Soot uses the existing procedural-tag material assignment.|
|U14|`girl_u14` observed held head/hand states; existing blouse/sleeve and far wrap|Far grip stays; near arm gestures248–259 and returns260. Far elbow and caption-obscured joins remain unresolved.|
|U18, U19|New five-key body layers + separately selected existing head/hand art|Head-view compatibility still needs the actual actor canary; see below.|
|U02, U10|Existing hands and a visible forearm/sleeve fragment only|No torso is needed for a control insert whose torso is outside the crop.|
|U20|Existing fixed-joint trouser/sleeve primitives and separate shoe contour|Exact pedal and hidden joint placement remain unresolved; no pumping cycle.|
|Exterior cuts|Continuity-bound visible fragments of the appropriate vehicle occupant|Do not expand hidden anatomy or invent new actions for tiny occupants.|

### Two separate head-view repairs

The present `xeyes_288` head is frontal, whereas U18/F336 is a small three-quarter
view. `effort_closed_360` is a compact quarter-view clench, whereas F361 has a
larger low-angle clenched mouth. The subsequently authorized
`driver_head_views.py` provides those two exact-view candidates separately;
their compatibility is still subject to the later native canary. F359's existing closed-effort family and
F363/F369's existing open-effort family can be evaluated as reuse candidates.
No current candidate status is promoted to approved.

## Evidence and scope

`SOURCE_BINDINGS.json` preserves the exact original source reference/hash,
measured holds, source placement-file pins, and unresolved positions. Its values
are source guides, not active actor poses. Source-derived contour observation
and manually chosen support closures are distinguished above. The private
reference video/pixels/audio are not copied here.

`PATH_CHECK.json` is a single command-recorder check of path grammar, finite
points, palette values, transform balance, exact exposure coverage and unchanged
explicit limb endpoints. It is not a render, native occlusion check, visual
review, world-anatomy proof or Master release. Only this new inactive directory
was written; existing candidates and runtime files remain unchanged.
