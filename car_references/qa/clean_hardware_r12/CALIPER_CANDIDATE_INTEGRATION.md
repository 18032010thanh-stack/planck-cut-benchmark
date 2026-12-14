# Clean E46 caliper winding candidate

**Frozen candidate: source/numeric proof complete; native import/build and
visual gates pending. No local Blender execution.**

## API and scope

```python
from .caliper_normal_refinement import refine_clean_caliper_normals
receipt['clean_caliper_winding'] = refine_clean_caliper_normals(vehicle)
```

Call once after `build_vehicle` returns the original clean E46 vehicle. The
helper accepts the existing vehicle dictionary, requires its four original
`wheel-caliper` objects, and returns a JSON-safe receipt. It writes no Scene
custom property and needs no infra hook. Dirty/repair states return a no-op
before importing Blender-dependent code. The helper was not integrated by
this subagent; root owns the integration and GitHub native retry.

The source asset SHA remains
`8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e`.
The original GLB, vehicle module, material values, wheel/steer transforms,
camera, lighting, body, intake, contact triangles, UVs, and vertex positions
remain unchanged. Only the orientation of the two source-mirrored caliper
shells is corrected. The supplied normals stay associated with the same
source face/vertex corners.

## Source finding and rejected partial repair

Native H36/H47 view the physical front-right wheel (camera lies at negative
world X; car yaw is zero). Its gold caliper has the correct material assignment
but the raw source geometry is oriented inward relative to its supplied
normals. Calipers are siblings of wheel-spin meshes under steering nodes.
The existing `_repair_wheel_winding` is called only on the spin meshes.

| Physical caliper | Vertices | Triangles | Strongly opposed face/normal pairs | Candidate flipped triangles |
|---|---:|---:|---:|---:|
| Front left, +X | 446 | 792 | 0 | 0 |
| Front right, −X | 443 | 786 | 777 | 786 |
| Rear left, +X | 443 | 786 | 0 | 0 |
| Rear right, −X | 437 | 774 | 766 | 774 |

The first bounded proposal reused the wheel helper's per-face dot threshold
of −0.25. The independent edge audit rejected that selection before freeze:
it missed 9/8 faces with nearly tangent supplied normals and introduced 25/24
shared edges whose adjacent faces ran in the same direction. The source
caliper shells had zero such inconsistencies.

The final candidate therefore reuses the established **bmesh reversal plus
corner-identity normal restoration mechanism**, with a source-coherent whole
shell selection. All 786/774 triangles on the two negative-X mirrored shells
reverse. The two positive-X shells remain unchanged. This preserves every
undirected triangle, area, boundary/nonmanifold edge count, and the magnitude
of the signed-volume statistic, while restoring zero inconsistent shared
edges. These source shells have 90 boundary edges each; the signed-volume
number is an orientation diagnostic, not a claim of a watertight solid or
physical caliper mass.

## Native fail-closed guards

All four objects are validated before any mutation. Guards require:

- Exact source object identities, source GLB SHA, 1,769 total original
  vertices, 3,138 original triangles, no UV layers, and the one original
  caliper material binding on each mesh.
- Native mesh-local positions within 1 µm of the exact source coordinates;
  every native triangle maps to the original source triangle.
- A coherent whole-shell orientation, with no mixed source/reversed triangle
  population. Positive-X shells must remain in the source orientation.
- Native supplied corner normals corresponding to the source, and the
  expected opposed-pair counts for an unrepaired or already-aligned import.
- After correction: bit-identical native vertex-position hash, UV/material
  bindings, smooth flags, custom-normal presence, and unchanged object world
  matrix; only the intended whole-shell triangle direction may change.
- Zero strongly opposed pairs and zero inconsistent shared-edge orientations
  afterward. The signed-volume statistic's magnitude remains unchanged.

If the Blender importer already corrected a negative-X shell coherently, the
helper records that fact and makes no mesh mutation. Unexpected native
topology or orientation is an error, not a reason to broaden the selection.

Blender custom split-normal storage is quantized. H36's actual existing
four-wheel repair receipts report maximum re-encoding vector errors of
0.005548383, 0.004494811, 0.000360903, and 0.007571627. The candidate uses a
bounded 0.008 vector limit (about 0.458° for unit vectors) and records actual
before/source and after/before errors. It does not claim byte-identical normal
values. No material or light adjustment compensates for a failed normal gate.

## Verification and next gate

Run the pure audit:

```bash
python car_references/qa/clean_hardware_r12/audit_source_hardware.py
```

It checks the hash-locked GLB, raw source orientation, rejected partial
selection, coherent whole-shell reversal, native H image/receipt SHA records,
existing wheel-function identity, and the actual H36 camera/wheel identity.
The result is `SOURCE_CALIPER_AND_MATERIAL_AUDIT.json`.

The native build must execute the helper and record whether import correction
was needed. After that, an actual F36 canary should reveal whether the gold
caliper and wheel separation improve; F47 is a temporal neighbor and F32
checks a rear-view configuration. A construction pass is insufficient for a
material or visual pass. This correction does not assert that rim shape,
rotor reflectance, headlamp appearance, or taillight tint already matches.
