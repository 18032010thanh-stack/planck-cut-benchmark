# S14 bounded foreground/background ordering candidate

Actual AB F270/F273 passed the repaired native transform guard but still had
an empty strip behind the car. The existing pale far sign and yellow far arch
were registered at about **334 m and 284 m** at their anchors, behind the main
tower volumes. The source shows those small luminous forms in front of the
tower. This candidate addresses that visibility ordering and lower-office
readability; it does not rebuild the city or change the camera/car.

The pure ray/registered-box audit confirms the cause: the `shop_4` sign ray
hits `tower_2` at segment fraction 0.8523 before reaching its anchor; the
`shop_5` arch ray hits `tower_0` at 0.7336. Neither new anchor ray intersects
an existing tower before reaching the new facade. Native review is still
required for foliage and complete geometry visibility.

## Two existing linked facades

The helper retains **every original registered group**, including both arch
groups, all palms and all lights. It adds two linked copies of `shop_4` and
`shop_5`, sharing their existing closed mesh and material data. Analytic lights
are excluded from the copies. Existing palms stay in place and provide the
intermediate occlusion layer.

The explicit uniform scales are `.55` and `.68`, giving closed shells 4.18 m
and 6.936 m high. Fixed world translations keep the retained sign/apex source
anchors at `(584,815)` and `(698,788)` on the 1080×1920 frame. Their shell depths
are approximately **151–161 m** and **177–188 m**, in front of the towers. The
matrices are frozen for all S14 frames, not solved from a live camera. These
are inferred far-street modules; the unseen junction/curvature and foundation
layout are not claimed to have been recovered.

## Lower-office face

One copy of the existing unlit glazing shader is assigned only to slot 0 of
`S14 tower visible side glazing 0` and `S14 tower front curtain wall 1`.
The fixed world-height band rises from 3–5 m and fades from 13–16 m. Its peak
channel radiance is **0.085**, less than 3.5% of the retained small bright office
patches. This modest interior-return hypothesis reveals the lower faces;
the original small bright patches and dim-window slots remain unchanged.
The original shared shader, meshes, UVs and object transforms are preserved.

## Integration and gate

Apply `INTEGRATION.patch` after reviewing the helper. It adds a call after
the locked S14 camera/DOF configuration and clears the helper's Scene receipt.
No request or render job is modified. Native runtime guards enforce every
original registered group matrix/data signature, arch/palm/car/camera state,
global light power, expected material-slot changes and no new mesh/image/light
data. Instance affine parity retains the existing **2e-4** limit.

First native gate: **F270/F273/F276**, then continuous S14 if the new layers
improve the actual comparison without occlusion or lighting regressions. Do
not infer a visual pass from the analytic anchor check. Sky/cloud differences,
full architecture similarity, car optics/reflections and actor integration
remain open. Full-video QA remains **0**.
