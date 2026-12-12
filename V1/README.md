# Dream House — V1 Hybrid

## Method and current review state

**Current status: character foundation rejected; production rendering paused.** The latest user review explicitly rejects the existing `Cartoon`/`poly` construction. R20 and the isolated R22 candidate remain recoverable checkpoints, not approved final results. Root's small S02 corner-smoothing test is diagnostic only. The four completed R22 probes and their remaining failures are recorded in `evidence/exterior_r22/R22_CHECKPOINT.json`; no further polygon-rounding variant or new motion render follows that review.

This is a native Blender recreation combining original articulated 2.5D cartoon character artwork, bespoke architecture and props with independently downloaded licensed 3D models. Source frames and generated images are never used as scene textures. Work remains in visual and motion review until the parent project records the actual complete final-video checks; render success alone is not a fidelity pass.

The observed source mixes flat toon people and detailed perspective environments. The original production software is unknown. V1 therefore uses native mesh/curve silhouette artwork over physically shaded 3D scenes, verified through actual Blender images and clips.

### Pending replacement: authored 2D drawing and shape animation

This is a technical proposal awaiting the parent's audit fix specification, not an implemented or approved replacement. The redesign should begin with deliberate drawings for reference frames24,194 and588, then derive animation controls from those drawings. The previous process assembled a character from generic limb polygons and repeatedly rounded them; it did not establish the anatomy, silhouette, expression or line language first.

The reference observations that determine the new design are:

| Probe | Observed drawing requirements | Failure to avoid |
|---|---|---|
|24, dismissive crossed-arm portrait|Head begins near32% picture height; broad but softly tapered cheek/chin; asymmetric closed curved eyelids; relaxed curved eyebrows; a wide rounded white grin; fingers genuinely wrap the opposite upper arm; broad overlapping forearms and a coherent red hood/shoulder silhouette; torso continues through the bottom edge.|Independent sleeve blocks, oversized collar wedges, floating fingers and a long rectangular face.|
|194, squeezed grimace portrait|Different complete expression drawing: sharply pinched brows and squeezed eyelids, curved teeth opening and cheek tension, a tapered face, a continuous rounded hoodie torso, relaxed arms that continue off the lower frame. Hair retains intentional angular design while skin and fabric contours remain curved.|Reusing the neutral mouth or grin with a single scale change; applying the same angular construction to hair, cheeks, hands and fabric.|
|588, side-profile high-five anticipation|Purpose-drawn left and right profiles; forehead/nose/lips/chin form one coherent contour; neck joins the collar; friend and hero have similar apparent height; friend is about4–4.5 head heights tall; wrists and fingers have readable direction; red hand is still cocked beside the head before contact589. Window wall recedes diagonally behind them and the low bench occupies the foreground.|Rotating a front-face plate, rigid straight trouser bars, disconnected head/collar, uniformly oversized head, or early palm contact.|

The proposed drawing representation is native Blender **filled Bézier paths with separately authored ink strokes**, or native Grease Pencil if the audit's selected workflow supports the same editable fills, strokes and deformation reliably. Each silhouette should be drawn using intentional cubic handles. Its curve is the actual artwork, not a smoothing filter applied to the old polygons. Front, three-quarter, rear and profile views need their own drawings where the contour changes. The fill colors, limited shadow shapes and line thickness are authored as one design sheet before assembling the actor.

The important layers are complete torso/hood silhouettes; upper and lower arm drawings with generous hidden overlap; hands with real grip, open-palm and high-five drawings; front/profile head and neck; facial features; and trouser/shoe silhouettes with bent-knee alternatives. The depth order is explicit for each pose so that the opposite biceps, forearm, hand and hood intersect as drawings should. Internal finger and fabric marks are designed sparingly rather than outlined as separate geometric parts. Closed lids, grin, grimace and calm smile are separate authored shape states with compatible control topology when interpolation is useful.

The existing world-space timing, root trajectories, broom/remote targets, contact589 and recoil timing are reusable **control data**, subject to the new silhouettes passing contact checks. They do not justify retaining the old visual construction. World-space shoulder, wrist, palm, pelvis, knee and sole landmarks can drive new artwork anchors; bending and foreshortening are completed with shape states so an elbow rotation does not expose a seam. Each camera view receives an explicitly chosen drawing orientation. Native curve/Grease Pencil controls and their shape/visibility changes must be baked into the delivered599-frame `.blend`, with script auto-execution disabled during replay validation.

Implementation should be tested as three actual Blender renders over the existing environment at24,194 and588, followed by the short588→589 contact/recoil check only after the drawings pass. The comparison must use matching crops, observed anatomical landmarks, silhouette, facial expression, stroke consistency and body/prop contact. A successful render or smoother outline is not sufficient. No reference frame, extracted character image or AI image becomes an output texture. Existing licensed 3D environments, cars and furniture can remain reusable while this visual foundation is replaced.

## Rebuild and render

Use official Blender 4.3.2. Its Cycles build includes OpenImageDenoise; the distribution build used for one early raw diagnostic did not.

```bash
python project/shared/tools/prepare_assets.py --variant V1
blender -b -t 4 --factory-startup --python project/V1/build.py -- --output output/V1 --start 1 --end 599 --width 1080 --height 1920 --samples 32 --engine CYCLES --save-blend
```

The shared `render_profile.py` controls both methods equally: CPU, fixed4threads, adaptive threshold0.03/minimum8samples, OIDN accurate, maximum32samples for final. Lighting, geometry and material choices remain variant owned. Diagnostic images may use lower resolutions or sample counts; their metrics record those differences, and they are excluded from controlled final cost claims. EEVEE is being evaluated separately on the same native scene; its test output is not automatically approved as the final renderer.

`--probe 24,220,489,588` renders selected frames. `--build-only` builds and saves the complete animated native file without rendering. `--save-blend` additionally saves it before a normal render.

`--hero-plate-only` renders the exact transition layers: `park_plate_0155.png`, animated RGBA `hero_plates/frame_0141.png` through `frame_0161.png`, and continued-camera RGB `warehouse_plates/frame_0155.png` through `frame_0161.png`. `--hero-plate` adds these after normal frames. The native beauty sequence is saved before any plate overrides.

## Native scene and reusable systems

The scene contains599 picture frames at24fps. Frame1 is source time0. Final dimensions are1080×1920; the source audio is25.007891seconds, slightly longer than the24.958333second picture track. Shared postproduction handles title/captions, exact cross-dissolve/flash timing and soundtrack mux.

`DREAM_HOUSE_V1.blend` packs textures, embeds the builder in its Text Editor and retains baked transform, visibility, facial and camera keys for the full599-frame timeline. There are two authored character designs with separate front/back/profile scene instances. Their named controls include torso, head, shoulder, forearm, hand, thigh and knee. Open/closed eyes, grin, alternate mouth, crossed arms, hand-to-temple excitement, broom handling, crouch/run and high-five remain editable. Full-body proportions are calibrated separately from close portrait framing.

Bespoke architectural systems include the cottage, neoclassical mansion, modern villa, external warehouse and internally renovated garage. The original street/cable/signal setup, broom, remote, gradual roof/wall/floor/light renovation, car wing/trim, secondary red seats, pillow/plinth adaptations and desk/gym small props are retained. External models keep their original hierarchy, materials and provenance where practical. Geometry edits are independent of V2.

## Used licensed model sources

The latest actual build imports16 unique original model IDs:14 Tevy CC0 models and2 CC BY4.0 cars. Instances, unique originals and custom mesh/curve objects are counted separately in `build_metrics.json`. A mesh-object count is not an authored-asset count.

- Nissan Skyline GTR r35 by **Black Snow**, CC BY4.0. Required complete credit is in `assets/nissan_gtr_r35_ATTRIBUTION.txt`. V1 uses verified original geometry with silver paint, smoked cabin glass, and authored moderate wing/red trim. The verified mirror has no original spoiler.
- Honda NSX1990 by **Lexyc16**, CC BY4.0. Required complete credit is in `assets/honda_nsx_1990_ATTRIBUTION.txt`. V1 edits existing roof/glass to an open targa, paints the body white and adds red seats. This licensed original is modified as a white targa; the reference asset and exact model trim remain unknown, and geometry differences remain.
- Tevy CC0 models: plane-tree, silver-birch, street-lamp, wrecked-sedan, rubble-heap-large, rubble-heap-small, cnc-machine-set, power-rack, dumbbell-rack, weight-bench, race-tyre-stack, rumpled-single-bed, office-desk, office-chair. V1 independently extracts existing lathe/drill geometry from the machinery set; modifies bed/chair colors and furniture details; and uses a procedural teal monitor material.

See `assets_manifest.json`, `V1_ASSET_SOURCES.md`, original licenses and conversion receipts for URLs, SHA256 hashes and modifications. Tevy compression conversion preserves original geometry, UVs, materials and topology; it decodes meshopt buffers and KTX2 top mip textures for Blender compatibility.

Rejected/candidate originals are explicitly marked. The Spectral buggy and earlier R34 failed matching criteria; the secondary Tevy supercar and standalone monitor were replaced. An attribution-uncertain Ferrari research download was removed and never rendered. No unclear-license asset is used in the current scene.

## Measurement and limitations

`MEASURED_LOCAL_RUNS.json` collects directly recorded build/render wall times and artifact timestamps. Asset-search time, code time, model token counts and credits are unknown unless independently recorded by the parent; they must not be inferred. Local diagnostics differ in resolution/profile and cannot establish the final cost winner. GitHub controlled final measurements are authoritative.

Current differences include the modified NSX targa geometry, original 2.5D character interpretation, simplified fabric/vehicle details and remaining camera/action discrepancies recorded in QA. Keep these distinctions visible in the final comparison. The original soundtrack's commercial clearance is not established by the source MP4 or by any model license.
