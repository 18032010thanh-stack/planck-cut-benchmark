# HAMBURGER — NATIVE PRODUCTION SPECIFICATION

## Source and evidence
Two actual reference MP4s reviewed directly at 20 frame indices each:
Watermelon, 3224 frames, 53.733333 s, 1080x1920, 60 fps; strawberry, 3246 frames, 54.100 s, 1080x1920, 60 fps. Both contain AAC stereo 44.1 kHz. No separate hamburger reference MP4 has been recovered; this is an original adaptation of the series language rather than a claim of frame-matching an unseen hamburger video. The prior fruit candidate commit 003ea5744de0635921ed29e1ecbd499c11f69f13 has not been certified visually final. Preserve the ongoing dual-fruit run and use a distinct branch.

## Asset contract
Primary existing model: Grab3D Burger, https://grab3d.com/models/food/burger/ ; https://grab3d.com/dl/burger/burger.glb. Declared 28160 triangles, 2048 px PBR textures, 0.134 x 0.132 x 0.103 m. CC0 licence at https://grab3d.com/dl/burger/LICENSE.txt. Manifest https://grab3d.com/dl/burger/manifest.json says procedural Blender, no directly AI-generated geometry/textures; AI-assisted source scripts. No asset self-build or generative image. Actual GLB retrieval is required and locked by SHA256, no fallback silhouette if download fails. Preserve original UV/exterior maps, weld duplicate seam vertices, retain ingredient geometry, create cut-cap materials and real clipped surfaces. Original mesh provenance stays in each render receipt.

## Story / timing
Use the measured Watermelon timeline for the shared camera, acceleration, cuts, and 3224-frame duration. Adjust physical width to 0.134 m. Three orthogonal cuts Y,X,Z halve nominal edge length once per cycle, 113 cycles/339 cuts to fall at or below ~1.616e-35 m (conceptual, not a physically realizable slicing operation). Remove source count340-342, hold last volume from frame2859; retain original final-card pacing. This is a chosen design assumption, not a measured hamburger reference.
- Frames0-221 (0-3.68s), counts0-8: imported hamburger on the existing warm native table. Show whole stacked ingredients first; brushed native knife slices genuine mesh layers; retain an interior point in the upper bun across successive XYZ cuts; all surviving parts and rejected pieces use original mesh geometry.
- 222-~650, counts9-26: follow the bun, irregular three-dimensional porous crumb, amber walls and dark air pockets. No plant cells from the watermelon.
- Counts27-38, bread matrix / starch granules: pale ellipsoidal-looking cross sections, restrained PBR highlight, scale labels in micrometres. Actual native cube cut faces sample a 3D domain.
- Counts39-62: granule interior, warm layered starch approximation; progressive neutral/cool background; native steel still traces cut plane. No claim of microscopy accuracy.
- Counts63-74: starch polymers, native polysaccharide-fiber field recolored creamy pale; use existing motion, retain/discard/history and camera; keep stable native coordinates.
- Counts75-83: chains of glucose -> molecular field; native existing material-domain blend and real particle geometry; cyan beam.
- Counts84-92: glucose molecules (C6H12O6), black/carbon, red/oxygen, pale/hydrogen; inherited native ring clusters.
- Counts93-107: carbon atom / blue electron cloud; no literal electron orbits.
- Counts108-134: empty-space illustration, nucleus emerges; deeper navy/purple.
- Counts135-143: nucleus, nucleon cluster and proton; retained/discarded objects, warm/cool particle materials.
- Counts144-188: quarks/gluons, continuously sampled emissive volume; wire cages and cut beam.
- Counts189-302: unknown-scale illustration, accelerating cuts; explicitly speculative.
- Counts303-339: quantum-foam? schematic blue volume, final retained cube. At final card: Planck length, 339 cuts, theoretical quantum-gravity scale, illustrative process.
No human characters. Hero object and blade are the visual subjects. Reuse camera-key interpolation, variable-speed cut clock and older-fragment controllers from production/render.py; avoid copying old creator watermark or old fruit captions. Fonts already accompanied by OFL license in repo. All visible output rendered in Blender 4.3.2, Cycles CPU16, 1080x1920 60fps. No reference raster, no playback plates, no AI images. Material approximation and source-derived late camera poses still require visual assessment.

## Sound
Do not redistribute or copy reference MP4 audio. Original code-synthesized soft electronic rhythm and blade/beam transients keyed to exact visible cut frame events, density-limited at fast counts. Stereo 44.1 kHz AAC; audio and video duration independently checked. Musical match to the references has not been claimed.

## Implementation
hamburger/render_burger.py imports locked GLB, creates actual mesh sections using bmesh, adds procedural cut caps and ingredient-specific native micro stages, uses shared Film motion/physics illustration and native text mesh renderer. hamburger/plan.py locks the asset/manifest/license and full source dependency hashes, creates every shard exactly once (except approved explicit recovery). Native full-resolution candidate only after integrated preflight validates 26 frame states and renders opening/first cut/crumb. All actual rendering is GitHub Actions, not local. Up to 20 concurrent matrix jobs, subject to the owner's shared capacity and other active workflows. No changes to the fruit branch/running commit.

## QA and completion
1. Technical: import validity, actual geometry, full asset SHA, source code compile, output PNG size, frame count and hashes, source clock, full decode, no missing shards.
2. Visual/motion: automatic seam/black-frame screening plus actual side-by-side frames and motion against the two supplied videos; evaluate asset silhouette, cross-section closure, crumb continuity, scale progression, knife alignment, camera, color/materials. Hamburger-specific art direction needs human/assistant visual review because no original burger reference has been recovered.
3. Assembly/audio: exact uniform PTS 256 ticks in 1/15360 at 60 fps, full MP4 decode, AAC stereo duration, audio cue review. Repair only faulty native shards with explicitly reconciled source identity. Do not name a render FINAL until visual and audio review passes. The workflow delivers a full-length CANDIDATE and evidence, not false final approval.
