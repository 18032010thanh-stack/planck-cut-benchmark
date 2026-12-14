# S16 R16: preserve cloud columns and clear gaps

## Native failure and bounded diagnosis

AC run `49319319133` produced all three requested native frames 300, 309 and
316. Their artifacts, PNGs and F300 scene were SHA256 checked. Direct visual
comparison with the exact original video frames is **FAIL**: the old smooth
brown cap is reduced, but the required white branching cloud cluster also
disappears into a faint veil. Continuous S16 is not justified in this state.
`qa/stage2_20261214/AC_S16_CLOUD_NATIVE_REVIEW.json` records the per-frame review.

The intended producer ran and its density/lighting tables are nonempty. The
F300 packed optical PNG was extracted read-only from the GitHub-produced
scene; its CRCs and receipt SHA256 match. No local Blender ran. Unordered
upper-sky ray samples of that exact native atlas have median opacity 0.266
on active rays, while their median source moment is already 0.906. Sparse
analytic witnesses on the same rays show AC optical depth at only 0.285 of
the previous macro field at the median. Both cap thickness contraction and
the 3D porosity removed material. Averaging independent height patterns along
an oblique ray further weakens visible empty/opaque structure.

`AC_NATIVE_VISIBILITY_DIAGNOSIS.json` contains these numeric witnesses.
They diagnose representation; they are not new cloud textures or a visual
acceptance score. The entire failed R15 helper and AC media remain unchanged
as the A/B baseline.

## One representation repair

The new `video01/coastal_cloudlet_columns_r16.py` takes the exact existing RF
noise slice at the cap centre and holds that material fraction through the
finite cap height. RF wavelengths, octaves, seed and porosity thresholds all
stay fixed. A clear RF column stays clear through its thickness. The pattern
is fixed in the advected world, independent of camera and frame randomness.

The retained cap contraction is a change of variables with its correct
Jacobian. For `s=0.65`, the material is

`rho_new(R,F,z) = rho_old(R,F,1+(z-1)/s) / s * porosity(R,F)`.

Thus a retained full column has its old vertical optical mass, and a partial
column has exactly that fraction of the mass. The licensed detail uses the
same transformed material-height coordinate, so a Z-varying detail field is
compressed consistently. This changes where matter is present; it does not
raise post-integral image opacity or add a separate brightness mask.

The peak extinction changes from 40 to the derived `40/0.65`, before licensed
gain. That value follows from conservation, not a numerical search. Its
strict native upper bound is derived in the helper. The pre-existing
rational R8 limit remains `254.5/255`; the conservative new bound is
0.9943178761, safely below 0.9980392157. No tolerance is widened. R15 and its
own original material guard are unchanged.

The direct ray integrator, solar transmission solver, diffuse column source,
RGB endpoints, clear sky, halo, camera, solar path, formation front, drying,
high cirrus, physical scene lighting and ground/car geometry are unchanged.
The radiance envelope remains 9.7850899176 against the same glare threshold
10. No new source-image input, 3D asset or AI image is introduced.

## Checks and integration

`audit_column_cloudlets_r16.py` independently integrates the analytic cap and
a nonconstant transported detail gain. Their maximum absolute mass errors
are 2.89e-15 and 2.55e-15. It checks clear columns, support containment, exact
clock/transport contracts, finite bounds and memory. Sparse camera-ray
witnesses show both genuinely clear rays and retained dense branches: unlike
AC, the fixed witness sets now contain rays with optical depth over 1.5 at
all three frames. This is useful evidence of the intended bimodal structure,
not a native image or motion pass. Production tables are still GitHub-only.

Root applies `COLUMN_CLOUDLET_R16_INTEGRATION.patch`. It switches only the
four producer imports in `coastal_cloud_masses_r13.py`, updates its recipe
description/schema, and updates exact input hashes in
`coastal_radiance_refinement.py`. No numerical radiance coefficient changes
and no environment hook are required. Before/after hashes are recorded in
`COLUMN_CLOUDLET_R16_INTEGRATION.json`.

Render the same **F300, F309, F316** canaries against AC and the source. Judge
small white branching cells, visible warm gaps, edge contrast, macro coverage
and preserved surroundings. If those native images improve, render the
continuous **F293–F332 at 24 fps** and inspect advection, popping, aliasing and
the dry transition. Full-video QA remains **0**.
