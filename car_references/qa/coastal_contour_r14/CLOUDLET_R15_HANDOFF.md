# S16 R15: bounded porous-cloudlet candidate

## Decision from actual images

Original frames 300, 309 and 316 were inspected, together with the actual
V/F316 comparison. The source has small bright, branching cloudlets, clear
channels, and some amber shaded pockets. V/F316 still shows broad, smooth
brown caps. Its macro contour alone did not establish the required structure.

The existing material is a compact smooth cap, modulated only by a positive
0.65–1.35 detail gain. That gain cannot create empty internal gaps. Its only
illumination moment comes from direct sunlight through the same cap; the
low-angle view sees extensive self-shadow. Another broad contour fit would
not fix either limitation.

This is **one bounded representation revision**, with no optimization loop.
Its implementation is the new `video01/coastal_cloudlet_density_r15.py`.
The previous helpers and contour data remain unchanged and available.

## Exact change

The same three fixed macro cloud contours, open bay and world humidity front
remain. A fixed, smooth three-dimensional material field adds cloudlet
porosity. Primary wavelengths in world R/F/Z divided by H are
0.065 / 0.110 / 0.018, with three resolved octaves and a constant seed.
At the existing F309 camera, this is approximately 51×43 pixels at 1080
resolution, then half and quarter that scale. These are inferred texture
scales, not source-image samples. A quintic transition allows actual empty
material gaps; the macro support does not expand. Each finite cap is 0.65
times its previous thickness. Extinction cannot exceed the previous value
at any point. The same locked CC0 cloud asset still modulates fine density.

Direct sunlight and camera transport use their exact previous integrators.
A bounded diffuse-sky approximation uses vertical optical-depth columns of
that same material. It solves the conservative two-stream upper/lower
boundary problem, with inferred transport asymmetry 0.80, ordinate
1/sqrt(3), and lower-to-upper diffuse intensity ratio 0.20. The normalized
column source contributes 0.65 and direct sun 0.35. Both remain in [0,1].
The existing camera integral then weights their combined source through
the same density and weather. There is no independent colour or shadow mask.

This is an explicitly approximate cloud illumination model, **not** a full
multiple-scattering solution or a measured reconstruction of source weather.
Its purpose is to test whether connected, porous, softly filled cloudlets
recover the observed visible structure. Actual images decide that question.

## Preserved scope

- Camera, solar trajectory, clear sky palette, radiance coefficients and
  glare threshold.
- Physical lighting on the car, palms and ground; geometry and materials
  outside the cloud field.
- Fixed macro contours, high cirrus, world advection, formation front and
  exact drying law from frame 318.
- 320×320×48 native density/illumination tables, 39,321,600 persistent bytes,
  240-second field budget, finite-boundary checks and rational R8 bound.
- No source pixels, new external asset, AI image, local Blender execution
  or local production image/table bake.

## Pure checks and integration

`CLOUDLET_R15_PURE_AUDIT.json` records deterministic sparse material witnesses,
real zero-density gaps, continuous neighbours, nonnegative density contained
within the old macro support, exact camera/weather/advection contracts,
unchanged direct/view integration functions, the analytic two-stream boundary
solution and constant flux, finite channels, detail resolution and existing
memory/encoding bounds. These checks are not visual acceptance.

The root applies `CLOUDLET_R15_INTEGRATION.patch`. It switches only four
imports in the existing low-cloud wrapper, updates wrapper method/schema
metadata, and updates/adds exact input hashes in the radiance helper. It does
not change a radiance coefficient or require an `environment.py` hook.
Before/after hashes are in `CLOUDLET_R15_INTEGRATION.json`.

Minimum native frames remain **300, 309, 316**. Compare source/V/new at exact
time and common scale, particularly white branching structure, actual empty
gaps, preserved amber pockets, front formation and mid-sky coverage. Check
the new diffuse-transport receipts, table hashes, native budget and packed
scene reopening. Source309's earlier macro silhouette mismatch is still an
explicit risk. The revision does not claim to solve it by preservation.

Only after visible improvement should the continuous **293–332 at 24 fps**
range be rendered and checked for sliding, popping, aliasing and the dry
transition. Do not expand into repeated parameter fitting without inspecting
these native results. Image and motion acceptance are both pending.
