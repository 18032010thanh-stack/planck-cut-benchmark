# R12 — separate kidney-bar orientation audit

**Read-only structural audit. No production winding change was made. The
material candidate and its frozen hashes remain unchanged.**

## Finding

The dark kidney-bar diagnosis contains a real source-orientation defect in
addition to the dark plastic material. The twenty selected bars are twenty
separate closed, coherent, genus-zero shells. All ten +X shells have positive
signed volume and geometric normals that agree with their supplied normals.
All ten −X shells have negative signed volume and geometric normals that
oppose the supplied normals over almost all their area.

This conclusion does not follow from the raw opposed-face count alone.
It is supported by closed-edge incidence, coherent orientation, signed
volume, absence of exact duplicate coordinate triangles, explicit inside/
outside surface probes and independent front/back normal directions.

| Check | +X ten bars | −X ten bars |
|---|---:|---:|
| Source triangles |2458|2418|
| Boundary/nonmanifold/incoherent edges |0/0/0|0/0/0|
| Euler characteristic per shell |2|2|
| Exact duplicate coordinate triangles |0|0|
| Signed volume per shell, m³ |+4.30e−6 to+7.68e−6|−7.72e−6 to−4.26e−6|
| Area-weighted geometric/custom-normal dot |+0.9704 to+0.9798|−0.9803 to−0.9599|
| Front-facing supplied normal mean Y |−0.9191 to−0.9048|−0.9218 to−0.9015|
| Corresponding geometric normal mean Y |−0.9320 to−0.8960|+0.8888 to+0.9301|

The opposite back surfaces are also recorded separately in JSON. They reverse
consistently with the front surfaces; these are not intentionally paired open
triangles with opposing normals.

## A failed assumption caught during the audit

These slats are curved thin closed solids. Their vertex-average point is
outside the actual solid, so a radial normal test or a solid-angle test at
that average would be invalid. The audit records this explicitly and does
not use the vertex average as an inside/outside proof.

Instead, the largest triangle in each shell supplies a surface probe. Points
5µm inside and outside the coherently oriented surface have solid angle
±4π and0 respectively. All twenty shells satisfy this test. The first
centroid assertion failed and was replaced with this geometrically valid
surface test; no threshold was relaxed to hide the failure.

## Existing dirty deformation preserves the error

The current kidney attachment field is affine between the old hood's two
side anchors. Its Jacobian determinant is exactly1 in the pure source audit.
The normal inverse-transpose preserves the original orientation relationship;
the existing attachment code cannot repair the mirrored shell winding.

Actual H195 native receipt reports2438 opposed faces before and after that
attachment deformation for the entire merged Object22. Pure source float64
parsing reports2440 for the entire object and2400 within the selected kidney
bars. These are separate measurements with different arithmetic/normal
encoding; they are not quoted as equal.

## Correct scope if a native correction is authorized

A hypothetical reversal of **all2418 triangles in the ten−X bar shells**
keeps every shell closed and coherent and changes its signed volume to the
same positive magnitude. It leaves the ten+X bars and all other13,710 triangles
of Object22 unchanged. Positions, supplied vertex normals, material references
and any original corner correspondence remain unchanged in the numerical
operation. The source primitive has POSITION and NORMAL attributes, with no
UV attribute.

Flipping only the2398 opposed faces in the−X shells is the wrong selection:
it creates60 inconsistent shared edges. A coherent shell selection is needed,
as in the previously audited caliper correction.

For all twenty bars together, whole-negative-shell reversal reduces the
opposed-face count from2400 to9 and the opposed area from49.9517% to0.05415%.
Those remaining nine faces are inherited local normal anomalies, including
two on the already-positive side. Do not flip them individually merely to
make the count zero. The exact geometry, individual areas and normal mapping
must remain visible in a native receipt; numerical orientation improvement
does not establish a visual pass.

## Integration risk

The frozen dirty material helper intentionally verifies the original exact
topology hash before assigning per-face materials. A later winding helper
must run **after** that material helper, after the existing attachment map.
The geometry operation must preserve polygon indices and remap supplied
corner normals by(original polygon index, source vertex), while proving every
unselected face cycle and material index unchanged. It must also preserve
smooth flags, transforms, every vertex, and all original material graphs.

No whole-object reversal is valid: Object22 also holds bumper/hood grilles
and fixed pieces. No clean or repair state is in scope. A changed importer
orientation would require explicit source-contract review rather than
silently bypassing the material topology guard.

The mandatory native validation remains F195, F210 and F226, after the
material-only baseline is inspected. This audit has not executed Blender,
changed a production module or seen a rendered winding candidate.
