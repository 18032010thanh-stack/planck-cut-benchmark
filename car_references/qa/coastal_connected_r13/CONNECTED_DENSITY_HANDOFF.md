# S16 connected low-cloud candidate, after actual I rejection

## Decision and scope

Actual I300/316 passed the native image, shader, source and save/reopen gates,
but its low clouds remained detached round bright/brown patches. This is a
changed representation, not an opacity increase. It replaces the independent
lit-body and shaded-cap fields with one finite three-dimensional extinction
field. Camera optical depth and sunlight transmission both traverse that same
density. The low RGB endpoints, alpha ceiling, weather, world transport,
camera, solar trajectory, physical vehicle illumination and high cirrus stay
at their actual-I values.

The new candidate is **not visually or temporally accepted**. There has been
no local Blender run, production volume bake, sky image generation or new
optimization. The prior actual review is
`qa/r13_recovery/ACTUAL_I_COASTAL_THREE_CANARY_REVIEW.json`.

## Geometry and transport

The same14 sparse semantic observation pairs and their fixed world metrics
are retained byte-for-byte in canonical form. Each former body/cap pair now
delimits three overlapping volume lobes along one parent cloud. Their old
lighting labels are not used. A smooth union, bounded four-octave coherent
three-dimensional erosion and smooth compact edges replace the Wendland
falloff. Parent densities form a bounded smooth union, so overlap does not
double extinction. The same fixed density is advected by the previous world
velocity; it is not rebuilt into new camera-specific shapes.

The locked CC0 Poly Haven Cloud Layers4K asset modulates this material density
within the existing .65--1.35 gain interval. Asset SHA256 is
`1c2433a73ea245e376f0f57471938c3f2a713c3a6101ef962fa6022389ee7e6f`.
Its hue and logarithmic photographic lighting residual do not supply a second
shadow or colour mask. There are no source-video textures, rasterized source
contours, AI images or new external assets.

The field uses inferred H=2000m and a finite intrinsic RFZ box. Its vertical
extent is approximately0.9559--1.0441H. The parent thickness, extinction and
small-scale erosion are the declared physical inference; reference pictures
cannot determine their absolute meteorological values. The current camera
and offset are transformed into that fixed world frame. Every atlas sample
then reconstructs the same world ray used by the existing native shader.

A bounded directional Beer--Lambert solver integrates solar depth through
this density, using the unchanged current-frame solar vector. The retained
solar path has positive dominant F, permitting one characteristic sweep in F
with bilinear R/Z interpolation. Camera midpoint integration returns raw
material depth and a first-scattering sunlight moment. Moisture enters the
solar attenuation and view-scattering weights; returned raw material depth
is left unevolved so the native shader applies its existing weather factor
exactly once. No separate shaded ellipse enters either moment.

This is a finite-volume transport approximation, not a full multiple-scatter
cloud simulation. The existing bright/shadow RGB endpoints supply the colour
transfer. Direct sunlight is zero below the retained solar horizon, matching
the existing SUN gate. The late weather tail and source-fps motion still need
native inspection.

## Native cost and failure bounds

The production table is320×320×48 float32 cells in R,F,Z:4,915,200 cells. The
density and solar-transmission tables together occupy39,321,600bytes; a strict
48MiB persistent-table ceiling is enforced. The camera integration uses40
steps, with the4096×2048 atlas evaluated in32-row blocks. The native density
bake uses8 R-slices per block. Its source-facing boundary must be zero on all
six volume faces; clipping a cloud at a table boundary fails closed.

Density construction, sunlight solve and atlas sampling share a240-second
native field deadline. The source image decode and final standard Blender
image packing are reported separately; the existing job deadline also applies.
The source RGBA float read is128MiB; licensed coverage is32MiB and is released
before atlas evaluation. The RGBA8 atlas is32MiB and its standard pack buffer
is128MiB. Row/block intermediates are bounded; the receipt lists these array
sizes explicitly. These figures do not pretend to bound Blender's renderer
or native image buffers. A same-source density table can be reused across
frames within a process; solar and camera moments are recomputed for each
frame. The packed image signature includes the exact frame/camera/solar/
weather/advection state. An incompatible cached image is rejected.

The analytic maximum raw optical depth is91.730523 and its rational red
channel bound is0.9892161, rounding to R8=252 at most. The depth therefore
remains invertible without clipping or changing the denominator guard.
The unchanged radiance interval audit still bounds every allowed combination
of low alpha/source fraction below the existing glare threshold10. It is not
a sampled image maximum.

## Integration owned by root

Owned files ready for review are:

- `video01/coastal_connected_density_r13.py`: new fixed-volume and transport helper.
- `video01/coastal_cloud_masses_r13.py`: native wrapper, same sparse observations,
  weather, strict image and shader verification; old ellipse fallback removed.
- `qa/coastal_connected_r13/`: audit, result, preservation proof, patch and handoff.

`CONNECTED_DENSITY_INTEGRATION.patch` contains the only shared edits:

1. Pass the existing `frame` argument through
   `layered_cloud_refinement.build_low_image(..., frame=frame)` into the wrapper.
2. Update `coastal_radiance_refinement.FROZEN_INPUT_SHA256` to the new exact
   wrapper/layer hashes and add the new helper pin.

No environment hook, camera, car geometry/material, palette, illumination or
new compositor path is needed. The high-cloud builder and its recipe remain
unchanged. Root applies this shared patch; this agent did not directly change
the shared files. The resulting before/after hashes are in
`RETAINED_STATE_AND_INTEGRATION_PROOF.json`.

## Verification and next actual evidence

Seven pure checks pass: all14 parent bridges remain connected even under the
maximum permitted erosion; finite deterministic density and R8 bound; exact
homogeneous camera path lengths and constant-light moments under three
weather states; convergence against an analytic nonconstant source function;
Beer--Lambert directional transport and vacuum/monotonic bounds;24 exact
world-ray reconstructions; and the unchanged radiance interval proof. Only
small unrelated synthetic17³/17×33×17 tables were constructed locally.

Actual I300/316/329 receipts independently confirm that the retained sparse
observations, layer camera/transport/bank/weather states and full solar/RGB/
palette states equal this candidate's inputs. Their source hash identities
are recorded, not inferred from a past narrative.

Render the two meaningful native canaries300 and316 with the normal source,
packing, reopen and native binding gates. Compare source/I/candidate at n/24,
including connected macro-support, irregular edges, shared lit/shaded masses,
and the unchanged horizon. The existing316 clear-sky palette residual at
source(100,60) is explicitly open and must not be hidden by added cloud density.
High-cirrus stripes and road brightness at329 remain open despite preservation.
If the low-field method improves actual images, then check continuous293--332
at24fps and late329; successful rendering alone is not acceptance.
