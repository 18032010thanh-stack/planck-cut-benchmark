# Rear arch clearance: read-only evidence retained

The stock rear quarter lip is a construction limit in the current derivative,
not a prohibition against a plausible modified wheel arch. No source faces,
normals, UVs, flare geometry or wheel bindings were edited in this study.
The parent requested that any surgical correction wait until the mountable
curb profile has been assessed.

## Exact evidence

`../departure_r13/probe_rear_suspension_clearance_r15.py` decodes the exact
licensed E46 GLB, SHA-256
`8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e`.
It uses all 1,545 source rear-left tire triangles, the frozen +0.12 m rear
track, the unchanged F505.125 wheel spin, exact source paint triangles in a
generous rear-quarter region, the finite added flare and its bolt heads.
Its report is `../departure_r13/REAR_SUSPENSION_R15_SURFACE_PROBE.json`.

| Relative vertical wheel travel | Stock quarter edge intersection tests | Finite flare tests | Bolt tests |
| --- | ---: | ---: | ---: |
| 0 mm | 0 | 0 | 0 |
| 20 mm | 108 | 0 | 0 |
| 40 mm | 180 | 0 | 0 |
| 60 mm | 208 | 146 | 0 |
| 80 mm | 214 | 464 | 0 |
| 100 mm | 234 | 636 | 0 |
| 120 mm | 254 | 722 | 0 |
| 140 mm | 234 | 682 | 16 |

These are intersecting edge tests, not counts of unique collisions or a
positive-clearance certificate. Coplanar proximity is not resolved by this
probe. A zero count alone is therefore not a full native clearance pass.

At 20 mm travel, source paint triangle 5652 intersects the tire near
`(0.8495375, 1.3863970, 0.6274632)` m in body coordinates. Triangle 5646
provides another witness near `(0.8539599, 1.0547193, 0.5917295)` m. These
are actual source quarter-lip faces, rather than an inferred wheel bbox.
At 60 mm the fixed finite derivative flare itself also intersects.

## Why the trim is still inactive

The source lip is near a 0.335 m radial opening, whereas the added flare
has a 0.355 m opening and mounts at radius 0.470 m. Removing the stock
lip cannot automatically be described as completely concealed: part of
the 0.335–0.355 m band can remain visible inside the wider flare opening.
A real correction would need an identified cut boundary, retained source
face/UV/normal witnesses and a finite inner flange or wheelhouse seam.
It must not be an alpha cut, a hidden original body part or a deformation
of the whole quarter panel.

No such cut is installed. The independent F503/F506/F508 source read
does not establish a 14 cm vertical toe. A finite mountable curb may be
the smaller construction correction and is assessed separately before
any vehicle mesh surgery.

Neither this study nor the earlier sharp-curb support-plane calculation
is an accepted suspension path or native motion pass.
