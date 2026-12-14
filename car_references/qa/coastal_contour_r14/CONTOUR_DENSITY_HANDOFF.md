# S16 sparse nonconvex cloud volume: one bounded native candidate

## Decision and actual evidence

Actual R300 from run 49257306004, source faa227be15c5a3efb03de865e215bbbcaea76546,
passes the native source/image/volume/save-reopen gates but is visually rejected.
The lit and shaded parts now come from the same volume, yet its three-lobe
footprints still give smooth rounded blobs and leave the middle sky sparse.
See `qa/r13_recovery/ACTUAL_R_COASTAL_F300_REVIEW.json`. R316 was still queued
when this candidate was frozen. Its eventual result must be reviewed under
the R source identity, not relabelled as this candidate.

This candidate changes the footprint representation. It does not increase
the opacity ceiling, add noise to the old ellipses, paint shadow masks, change
the camera, or alter the sky palette. **Native visual and motion acceptance
are both pending.** The source 309 holdout is explicitly open, with a material
left-boundary error described below.

## Sparse source specification and fixed geometry

Three finite cloud complexes use 110 sparse controls: two main nonconvex
footprints and a smaller right branch. Controls describe changes of boundary
direction and a large clear channel. They are manually read semantic shape
specification, not an extracted image mask or per-pixel geometry. Redundant
controls were removed within 7px of the initial 150-control polyline, below
the 12px typical source-boundary uncertainty. The original sparse observations
are retained in `SPARSE_SOURCE_BOUNDARY_OBSERVATIONS.json`.

The main anchors are exact original frames 300 and 316 at n/24. Source frame
hashes,1080×1920 coordinate conventions and uncertainty are recorded. Each
point is backprojected **once** through the existing camera onto the physical
low-cloud plane, then stored in intrinsic world R/F units divided by the
retained inferred height H=2000 m. Render-time geometry is not fitted to a
camera or changed per frame. A short quadratic Bezier rounding at each
corner removes literal polygon corners without reverting to ellipse lobes.

The large orange channel in316 opens to the outer boundary at its left end.
It is represented as an open bay, with two verified boundary intersections,
rather than falsely forcing a closed ring. Brown pockets at source(650,130)
and(865,215), and the early brown pocket(562,60), remain material volume;
their shade must come from light transport. No dark photographed region is
substituted with a hole or a colour decal.

Continuation beyond the image and behind the title is labelled inferred.
Weak lower wisps in300 have broader uncertainty. These parts are not claimed
as measured exact silhouettes. Reference rasters and the private comparison
boards stay private; the public deliverable contains only sparse specification,
world geometry and numerical evidence.

The horizontal signed distance to each contour sets a finite three-dimensional
cap. The half thickness is min(0.025H,0.65×positive boundary distance), with a
smaller0.018H cap for the right branch. The maximum half thickness is therefore
50 m at the existing inferred scale, not a measured meteorological altitude.
Vertical extinction follows a compact quartic cap. The material maximum is
40 perH before the retained licensed detail gain. Volumes combine by bounded
maximum, so overlapping complexes do not double extinction.

The same CC0 Poly Haven Cloud Layers 4K input, by Greg Zaal, modulates internal
extinction within the existing 0.65–1.35 range. Its locked SHA256 remains
`1c2433a73ea245e376f0f57471938c3f2a713c3a6101ef962fa6022389ee7e6f`.
There is no new external asset, image generation or procedural footprint noise.

## One world humidity front, with explicit time inference

A static316 silhouette transported backwards predicts a false broad mass in
the mostly clear upper-left source 300 sky. The low-left branch is already
present in300, and the bank has developed by 309/316. Root authorized one
bounded weather-front inference to represent this material formation.

The front uses only intrinsic world coordinates and the continuous output
weather clock. Let

`Rplus = (R + sqrt(R² + 0.02²))/2`

`q = F + 12 Rplus² - [2 - 0.075 (frame - 300)]`.

The formed material fraction is a quintic smoothstep of clamp(q/0.15,0,1).
It is a curved humidity front advancing through the finite cloud volumes,
uniform through their thin vertical extent. It has no camera, pixel, source
image, arbitrary frame exception, or shadow-colour input. The formula is
continuous with bounded derivatives. The cap geometry remains fixed, while
the actual material density grows as this front passes. Absolute weather
duration and physical front metres per second remain unmeasured; the source
compresses the sunset/weather progression into 40 output frames.

The existing global drying law starting at 318 remains **exact**. Formation
enters the shared material table; retained moisture enters solar/view
attenuation and the existing shader exactly as before. There is no second
screen-space opacity fade. This is a conditional physical inference, not a
claim to reconstruct the source weather simulation.

## Light, view and native bounds

Both the camera optical depth and directional sunlight transmission traverse
this same formed density. The R transport routines are reused byte-for-byte:
the 40-step camera integral and the dominant-F Beer–Lambert characteristic
sweep. The solar trajectory, source RGB endpoints, clear palette, high
cirrus, world advection, bank envelope and 0.90 opacity ceiling are unchanged.
Physical lighting on the vehicle/palms remains outside this camera-only cloud
field and is unchanged.

The native table remains 320×320×48 float32. Density and sunlight tables use
39,321,600 bytes under the existing 48 MiB ceiling. Three transient 320×320
float64 footprint-distance tables total 2,457,600 bytes; the transient formation
table adds 819,200 bytes. Existing licensed decode, row packing and atlas
buffers retain their earlier reported budgets. No local production density
table, optical atlas or Blender render was made.

The material bound 54 and finite box give a conservative raw depth bound
113.7438451. Rational encoding remains below 0.991285 and rounds to at most
R8=253, below the unchanged invertibility guard. Density must be zero on all
six table boundaries. The shared native bake deadline remains 240 seconds.
The unchanged interval proof bounds camera radiance at 9.7850899176, below
the existing glare threshold 10. No guard or tolerance was weakened.

## Completed checks and remaining holdout risk

`CONTOUR_DENSITY_NUMERIC_AUDIT.json` records five groups of pure checks:

1. Sparse fixed-world backprojection, nonconvexity, no self-intersecting loops
   and the intended two intersections of the open bay.
2. Analytic signed-distance and subtractive-void behaviour.
3. Thirteen sparse analytic world rays through finite thickness. Early clear
   points(200,150)/(250,220) have zero material depth; the low-left/central
   cloud remains. The 316 long branch remains, its large clear channel is
   empty, and its brown pockets still contain material.
4. Continuous monotone material formation and exact retained camera, solar,
   advection and global dry weather values at six frames.
5. Exact transport function identity, analytic density/R8/radiance bounds,
   and explicit native memory/time ceilings.

Anchor reprojection is a construction identity, not independent accuracy.
Source309 is an independent holdout and **does not pass the entire silhouette**.
At sourcey=165 the midplane contour predicts a left boundary near 263 px,
versus the approximately 186±15 px source boundary. At y=230 it predicts 250 px,
versus 211±15 px. At y=70 it predicts 153 px versus 174±15 px. These are soft cloud
edges, not precise opaque vertices. See `SOURCE309_HOLDOUT_OPEN.json`.

Finite thickness may shift a native edge, but it does not justify claiming
those errors solved. Cloud identity, formation/deformation and some internal
gaps remain open. No additional optimizer or corrective contour fitting was
run after these holdout findings. The candidate is intentionally bounded so
native images can test the actual shape change before further research.

## Root integration and the next native evidence

New production files are `video01/coastal_contour_density_r14.py` and its
SHA-locked `video01/data/coastal_contour_density_r14.json`. No existing shared
production file was edited by this agent.

`CONTOUR_DENSITY_INTEGRATION.patch` switches the existing mass wrapper to the
new helper and method/schema. It updates the exact wrapper pin and adds the
new helper pin in `coastal_radiance_refinement.py`. The data file is checked
by its exact SHA inside the helper. The old connected module stays pinned
because it supplies the unchanged transport routines; its ellipse density
builder is not called. The shared radiance functions, layer builder and
environment require no changes. Before/after SHA256 values are in
`INTEGRATION_SOURCE_CONTRACT.json`.

Render 300 and 316 for the direct method comparison, plus 309 as the declared
shape/transport risk canary. Compare original/I/R/new at identical n/24 and
scale, including the forked contour, branch tips, open channel, illuminated
versus shaded parts of each mass, middle-sky support and unmodified horizon.
Inspect the native volume/image binding and save/reopen receipts as usual.
Only after actual improvement should the continuous 293–332 source-fps clip
be rendered and checked. Source316 clear-sky colour mismatch,329 high-cirrus
stripe morphology and road brightness remain separately open. Neither
preservation nor a successful render is quality acceptance.
