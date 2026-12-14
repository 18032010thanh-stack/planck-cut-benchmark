# EP04 Chocolate Bar — original next episode
User delegated next-episode preparation while current GitHub runners work. Chosen subject: chocolate tablet, not a new reference video. Only the two original strawberry/watermelon films supply style evidence. The prior fruit native candidates are not final-approved.

## Identity and source
Original unwrapped chocolate bar by Quaternius, Ultimate Food Pack (2019), CC0: https://quaternius.com/packs/ultimatefood.html . Author says handmade Blender and no AI asset generation in https://quaternius.com/faq.html . Target GLB repack: https://mint.gg/free-3d-models/low-poly-chocolate-bar ; direct binary https://mint.gg/examples/library-imports/low-poly-chocolate-bar.glb . Published geometry 436 triangles, one closed shell. Choose this over partly wrapped Grab3D candidate to avoid mixing wrapper/food in a slice. No asset substitute or made-up chocolate mesh. Verify actual license/source pages, binary format and geometry in the intake job. Existing low-poly silhouette is a starting point; preserve asset and improve material/shading; use a higher-quality licensed model if actual appearance cannot meet the series standard.

## Episode design
1080x1920,60 FPS, roughly 54s, Blender4.3.2/Cycles16 baseline. All motion/camera/render on GitHub; no image generation; no reference raster or reference audio.
0-4s: dark glossy molded chocolate tablet on warm wooden board, original series counter and opening question. Real steel knife, crisp native split and physically retained/removing pieces. Two in-plane cuts first; choose longest dimension until the thin tablet's local volume becomes compact, before cycling three axes. Preserve true thickness, do not stretch a flat tablet into a cube. Use dimensions from imported GLB, scale longest edge to chosen 19cm; display longest retained edge. Calculate final count from actual axis dimensions in episode_profile.py; do not inherit 339/342 arbitrarily.
4-12s: dark-brown fracture and cocoa/sugar dispersed particles; small granular highlights, stable 3D rest coordinates, restrained crumb chips. No strawberry seeds or bread pores.
12-21s: increasingly small crystalline sugar particles, amber/ivory contrast with cocoa butter matrix. Real 3D particle structure, then sugar crystal interior. Exact stage timings depend on physical scale profile and measured pacing; avoid a long static montage.
21-29s: zoom from sugar crystal to sucrose molecule, use correct illustrative C12H22O11 cluster (45 atoms), native particles and wire cage. Material colors shared with series; no oversized crowded glossy spheres. Steel -> cyan beam.
29-37s: one carbon atom, dark mostly-empty region with emerging nucleus, preserve reference camera/beam rhythm and high contrast. Reuse late controllers only after validating nucleus location/illumination defect identified in QA.
37-47s: proton/quarks/gluons and unknown scale, faster cuts, purple beam, illustrative native volumes.
47-54s: held Planck cube, final card with theoretical scale and actual count computed from physical longest-edge plan. Original audio bed, crisp synchronized snap/cut sounds, increased energy during nucleus/proton climax, tail fades.
No people. Actor is chocolate and tool. Text typography, palette transition, camera placement and variable-speed timing near-identical to old episodes, unique early geometry and material story.

## Current implementation scope
asset_intake.py locks published existing GLB provenance and geometry; episode_profile.py computes deterministic physical cut plan and scale-specific labels; native_opening.py imports the actual model, verifies closed mesh, applies native chocolate PBR shader, runs first two Y/X cut-owner proof states using original series engine and saves actual packed .blend/three frame PNGs. Native proof not full production. Verify the initial geometry and material and adapt the dedicated thin-tablet cut schedule before full render. No full 3224-frame duplicate matrix yet. A single new intake/preflight job, separate branch, does not alter current fruit or hamburger workflows.

## Three QA gates
1. Source/asset geometry and actual frame visual comparison against both old films: silhouette, reflections, actual cut cap, macro-to-micro bridge, camera, readable text, scientific size progression.
2. Motion: no jump at cut boundaries or micro handoff, realistic departing pieces, frame-seek equivalence; correct sucrose structure and darker late-stage calibration; verify each shared module used.
3. Full technical/assembly: source locks, exact frame/PTS, 60FPS, no missing shards, original licensed audio cues, full decode, inspect video and repair only failed ranges. A candidate is not a final.
