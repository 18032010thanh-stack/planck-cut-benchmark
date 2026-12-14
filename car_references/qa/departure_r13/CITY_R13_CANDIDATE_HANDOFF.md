# R13 city candidate: exterior registration, road detail and actual palm shadows

**Status: bounded candidate, not environment acceptance.** This package changes two large causes of the R13C mismatch: obsolete exterior registration and suppressed road texture / missing foreground shadow casters. Native canaries are still required. The frozen car, camera, wheel, smoke and contact-history source is unchanged.

## What changed

The previous frontage was calibrated under a 32 mm camera. With R13's camera, its two F515 base corners projected to approximately `(886,555)` and `(1284,479)`, whereas the source observations are `(584,685)` and `(874,633)`. The fixed new closed frontage places both corners at those observations. Manual holdouts F500 and F530 have a maximum coordinate residual of 5.38 px, with an annotation uncertainty of about 5 px. This measures the two base corners only, not the complete facade or rendered appearance.

The fixed construction hypothesis is a 33.91 m frontage, 22 m depth, 6.2 m pilotis level and 3.8 m storeys. The approximately 56 m roof height remains unchanged. Every floor stays horizontal; the renderer uses constant world coordinates and never reads camera pixels to create architecture. A closed cream tower now has narrow grey window strips and repeated turquoise/violet spandrels in place of the apartment asset's coarse broad panes. The existing distant grid is relocated once, retaining its 227 source objects, with an explicit 28×18×65 m mass and real foundation. The two diagonal palms retain their original native crown meshes/UVs while their existing bark-shaft reconstruction uses the fixed R13 garden coordinates. Roots remain at Z0.14, outside the carriageway.

The opposite wall retains a constant, horizontal 2 m crest and gets a separate cool mineral plaster material with physical world-coordinate staining near its foot. Its complete source registration is not solved. No negative plant root height or sloping wall has been used to conceal the remaining ground-world conflict.

The road's original licensed diffuse map has a measured linear luminance `std/mean` of **0.168608**. Its previous tint ramp reduced this to **0.033765**. The new explicit Rec.709 luminance mapping restores **0.168592**, with bounded diffuse albedo and a median linear RGB of `(0.215,0.187,0.175)`. It retains the source roughness, bump and 5.5 m mapping. These are albedo measurements, not a prediction that native image colours will match source. No light, exposure, smoke or image texture source changes.

Two complete PWA palms, from the existing locked source, are added on the owner sidewalk at `(4.5,−14,0.14)` and `(4.5,−3,0.14)`, with heights 12 and 11 m. They exist at the same transforms in **every S19–S24 city frame**, with ordinary camera visibility and shadows. Native guards require their roots to be inside and supported by the original sidewalk, their trunks to clear the driving carriageway, and every native trunk/crown component to remain visible. They are actual trees, not shadow planes. Actual frond coverage, contrast and penumbra remain native-render questions.

## Scope and integration

| Component | Scope | Entry point |
|---|---|---|
| Frontage, cream strips, diagonal palms, wall, distant grid | S23 only, F500–533 | Existing `refine_city_facade(camera, frame)` hook |
| Road albedo mapping | All city shots, S19–S24 | Called by `location_city._road_and_walk()` |
| Two complete sidewalk palms | All city shots, S19–S24 | Called by `location_city._palms_and_garden()` |

The existing road mesh, curbs, walks, lane markings, original palm calls and traffic remain unchanged. `location_city.build_city_sale()` adds `location_data['city_surface_r13']` and writes the same data to `scene['city_surface_r13_json']`. Root can copy the former into the environment receipt and add the latter to frame-owned scene resets. The facade receipt already includes all exterior changes through its existing hook. This package does not edit `environment.py`.

## Ground-world finding that remains open

The actual small palm feet in source F500/515/530 were checked against the ground plane at Z0.14. Their reconstructed positions are consistent across those frames, with a maximum spread of about 0.17 m. They lie on a different axis from the current near curb: approximately `(0.413,−0.911)` in world XY. They therefore do not support simply moving the far curb from X−17 to a new constant X−10.

A two-axis street, corner or flared parking edge is a plausible interpretation. Source F475 shows the van crossing the pink-facade side before the hard cut; the later van's screen motion also differs from the old constant-X departure trajectory. Parallel curbs are **not** assumed, and this evidence is **not** a declaration that the R13 camera is wrong. A coherent junction change would need the opposite curb, ground-level plants, street continuation and van path together. Shifting only the far curb could cut through existing traffic or the positive-Y pink building. That full topology is not implemented here.

Consequently the old ground-level row of palms and the wall crest retain residuals. The package improves the large upper-world composition and surface/shadow causes while keeping the unresolved topology explicit. It must not be labelled a full city-world correction or a 90% visual pass.

## Proof and native request

`CITY_R13_STATIC_CANDIDATE_PROOF.json` records 14 passing pure checks, locked map statistics, corner holdouts, grounded footprints, exact frozen-motion hashes, and the two-axis observations. It also verifies that the existing road/walk/curb box calls and original city palm calls are unchanged. It does not execute Blender locally.

Request native **F401, F475, F500, F515 and F530**, 720×1280, 32 samples, no static motion opt-out. F401 checks the cabin/world holdout; F475 checks the side view and the shared material/shadow consequences. F500/515/530 check architecture placement, window rhythm, plant occlusion, wall treatment, road texture and actual frond-shadow coverage at exact source timestamps. Keep all existing wheel, contact, volume, image-resource and reopen guards active.

The already-frozen 45-frame motion diagnostic is an independent comparison; this static package does not replace that motion review.
