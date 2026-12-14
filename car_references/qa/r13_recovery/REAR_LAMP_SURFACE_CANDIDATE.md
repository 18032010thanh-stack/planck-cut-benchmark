# Rear lamp surface candidate — inactive

Root inspected the actual paired F32, F329 and F500 images. The upper source lamp reads as a subdued diffuser; native rendering exposes a high-contrast reflector grid. The lower native lens is strongly saturated red, while the source shows a smoked outer lens through which red internal parts remain visible. These observations motivate a local optical hypothesis, not another world/exposure correction. F329 remains a distinct lighting holdout.

The locked licensed E46 contains an existing upper cover (Object_48;402 rear faces), upper ridged internal part (Object_180;590 rear triangles), red LED internals (Object_252), lower cover (Object_256;364 faces), and lower frame (Object_264). A pure source geometry check found no wholesale rear winding reversal: only1 of590 upper internal triangles and0 of1188 red internal triangles oppose their supplied averaged normals by more than0.05. This does not establish perfect shading, but it does not justify reversing the entire assemblies.

`video01/rear_lamp_surface_r13.py` is **inactive**. Its opt-in function requires the exact previously separated clean rear covers. Only their material graphs are changed:

- Lower outer cover: neutral transmission(.45,.45,.45) replaces the previous strongly red(.85,.07,.03) filter. The red internals remain red; lower Fresnel/reflection/roughness remain unchanged.
- Upper cover:65% diffuse transmission is mixed with35% retained clear transmission before the existing front/back compensated Fresnel mix. Upper reflected roughness becomes.16. This is a finite nonemissive etched-polycarbonate hypothesis, not a measured material or a claim to reproduce the original shader.

All coefficients are explicit physical priors. No geometry, UV, normals, material face ownership, interior lamp part, source pixel texture, front lamp, body paint, camera or world is changed. The attributed source is the existing Márcio Meireles/MMC Works CC BY4.0 E46, SHA2568f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e.

The helper checks both owners, exact selected face lists, prior tints and original thin-sheet graph before any mutation. Python syntax has been checked. **Native construction, saved-scene reproduction and appearance are pending GitHub review.** First useful views are32,329 and500 alongside the relevant existing native baseline; do not infer a pass from the numeric coefficients or a successful render. Do not widen this experiment to exposure or paint.
