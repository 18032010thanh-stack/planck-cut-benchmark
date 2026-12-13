# S24 fixed context details under the frozen G camera

**Scoped candidate. No native build, image, motion, environment or final PASS is claimed.**

This correction lives only in `video01/reaction_world_details.py`. The camera-only helper remains byte-for-byte at SHA256 `d2668b8567f77440d8b246f778d1dac396dbbed97d6fd75df83be4490caca647`. Call `refine_reaction_world(frame, camera)` after the existing city/distance construction and corrected camera. Frames outside534–622 return without importing Blender or mutating a scene.

## Evidence and root causes

The complete source534–622 window was inspected through VideoTool. Exact source stills and the actual GitHub R12A534/546/558 images were compared at matching timestamps. R12A is720×1280; analytic/source pins are expressed in1080×1920 coordinates. Source-frame and artifact identities are recorded separately. A successful existing render is not treated as acceptance.

| Component | Actual cause | Candidate |
|---|---|---|
| Missing red signal | Existing housing is attached near the far end of the arm and projects outside the crop | Closed housing, three circular lenses/hoods and a real back bracket at the observed image-left position; a grounded opposite-curb mast supports it |
| Main cream support | Thin round pipe, with the arm too close to its post cap | Substantial rectangular post and beam; beam height is corrected separately from post height |
| Right sidewalk light | Thin round post and mismatched elbow/arm position | Grounded square post and correctly angled rectangular arm, keeping its actual18.6m world depth |
| Main near palm | Short bare shaft leaves a large low skirt in frame | Extend only the native bare shaft; retain native Washingtonia crown, UVs, atlas and uniform radius scale |
| Background palm head | Fan/skirt silhouette where source shows long pinnate fronds | Reuse the verified kit's native PRY crown, with rigid crown translation and a rooted native shaft |
| Upper-right dark mass | The plane-tree is atY12m; its crown projects above the frame and far beyond the right border | Move it to the correct background layer; retain the native leaves/branches as rigid crowns and shorten only the bare bole |
| Far low office | Flat generic glazing omits visible louvers and service frontage | Preserve its corrected body/parapet; replace glazing with small closed vent/door/frame details |
| Right architecture | Near apartment mass dominates the image; the blue layer lacks the observed offset | Separate closed pale stepped wings and a uniformly resized/repositioned blue block, with physical non-overlapping footprints |
| Paving | Cool grayish pigment under the established daylight | Locally clone the existing licensed photo material and change its tint ramp; roughness, bump, coordinates and geometry stay intact |

Absent final actors are not classified as an environment defect. No character artwork is created here.

## Concrete geometry and support decisions

The red signal center projects to334.5,709.5px atF606 and305.73,674.43px atF534, closely following the source tracking. Housing dimensions are0.38×0.28×1.20m. The body has a backside bracket/cross-arm and a grounded post; it is not a floating image-facing rectangle. Source depth and unseen arm continuation are inferences. The source has two small warm/red regions; their modest static emission is a color candidate, not a newly timed traffic event.

The right-light elbow projects to765.38,688.88px atF606 versus the measured765,688px. Its base is764.33,1039.40px; the source late base match is lower confidence because dust/debris reduce correlation. The cap/beam of the nearer cream support retain about12px first-frame residual under the dominant camera zoom. No per-frame object movement or world warp is added to erase that residual.

The existing plane-tree's alpha-supported projected bounds atF606 are approximately(743,-580)–(2163,692). The candidate gives approximately(650,500)–(1126,920), with the right extent outside the crop as in the source. These are sampled licensed-atlas support bounds, not a rendered silhouette, transparency or shading pass. The native leaf/branch crown remains rigid. Its shortened bare bole is0.779m; the source root is hidden, so that proportion and the37m world depth are explicit reconstruction choices. This addresses canopy scale and layer placement before changing light or brightening a leaf shader.

The two far fan palms stand on new native1.60×1.60×0.30m concrete planters. Their basal rings lie exactly on the planter tops, with complete footprints inside the solids; planters end2.2m before the preserved low-office front. This avoids the inherited far palm being located inside the building footprint. The near foreground palm remains on the existing garden, while the native pinnate crown and broadleaf receive a continuous garden parcel. The soil top is0.144m,4mm above the old coincident sidewalk/grass plane. Roots are buried by3.4–4.0mm, rather than floating. The actor stand atX2.1 and the hedge support atX3.53 lie outside this soil adjustment.

The main mast foot is grounded on roadZ0; the opposite-curb mast is grounded on sidewalkZ0.14. The right light is planted4mm into the garden surface. The production hook ray-tests every actual native basal vertex against its specific ground mesh. These native ray tests are pending GitHub execution; the offline numeric audit confirms the same bounded footprint/elevation design.

The new white wings and far-blue block have separated front/back footprints. They are closed native volumes with small window/frame solids and no invented interior. Their depths, storey pattern and unseen sides are inferred. Original source models and material datablocks are retained; superseded meshes are hidden only forS24. The existing flat left tower, low-office body/parapet, every hedge mesh and the contact-bearing surfaces remain unchanged.

## Preservation and implementation checks

The hook selects exactly four existing palm roots by coordinates and recipe identity, the named plane-tree/apartment root, specific support objects, low-office windows, one blue facade group and the near sidewalk material slot. It checks the original locked source hashes. Native meshes are copied before bark adaptation; source mesh/UV signatures are checked unchanged. All crowns/branches are verified to have only one rigid translation followed by a uniform whole-tree scale. Materials, alpha and source UVs are retained.

Before editing, all other scene-object transforms, data pointers, render visibility and material-slot identities are recorded and checked unchanged afterward. Camera pose, world, lights, compositor, actor locators, all smoke/flash/debris state functions and their timing are untouched. The scene marker is checked against an actual newly built object, so a stale scene ID-property receipt cannot skip the next frame's construction.

The actor stand(2.1,-0.3,0.14), crash origin(2.1,3.2,0.14) and red-panel hedge support(3.53,4.8,0.89) remain exact. Their existing geometry/projections should still be reviewed with the final actor and debris; preserving coordinates is not contact acceptance. The candidate changes natural shadows through geometry, which is expected even though light parameters remain unchanged.

No local Blender build or render was run. The checks performed here are Python syntax/import/scope checks, locked-asset/quantized-mesh decoding, licensed-alpha support projection, ground/planter containment, building-footprint separation and frozen-camera hash checks. These do not substitute for native Blender execution.

## Native gate

Render534/558/609 first. Compare the real red signal, support shape, alpha crown silhouette/gaps, bare shafts, facade layers and paving under the existing daylight/dust. Review all89frames at24FPS after scoped repairs, including contact and shadow continuity. Preserve source crown-shape residuals instead of squeezing individual fronds into numeric envelopes. S19–23 are outside this hook; a final shared-world promotion must review continuity before it changes those cuts.

The proof files are `V01_R12_S24_WORLD_FIT_INPUT.json`, `V01_R12_S24_WORLD_NUMERIC.json`, `audit_v01_s24_world_numeric.py` and `native_s24_asset_projection.py`. The audit accepts `--assets` for a directory containing the locked palm/plane-tree GLBs and `decoded/plane-tree.glb`; it also reuses the existing PWA V2 numeric helper. All substantive source measurements, inferences and unresolved gates are retained.
