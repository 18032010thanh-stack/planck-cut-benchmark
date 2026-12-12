# Dream House — V1 Hybrid

## Method and current review state

This is a native Blender recreation combining original articulated 2.5D cartoon character artwork, bespoke architecture and props with independently downloaded licensed 3D models. Source frames and generated images are never used as scene textures. Work remains in visual and motion review until the parent project records the actual complete final-video checks; render success alone is not a fidelity pass.

The observed source mixes flat toon people and detailed perspective environments. The original production software is unknown. V1 therefore uses native mesh/curve silhouette artwork over physically shaded 3D scenes, verified through actual Blender images and clips.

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
