# DREAM HOUSE V2 — Environment audit and executable repair specification

Status: implementation candidate. No visual pass is claimed by this document.
Audit date: 2026-12-13. Source baseline: `873c97b4901941c3f4c50ae83be57968be3b90cb`.
Image evidence: run `49018237855`, source `f045eb80d2d654e7618a87eaddd8ed1631f52389`, 34 native 540×960 probe PNGs, corresponding 34 corrected reference/render pairs in the handoff. All 34 pairs and all five user-markup screenshots were visually inspected. Frame convention: F1 = decoder index 0; t=(F-1)/24. These are static findings; motion remains unverified until a continuous rendered clip exists.

## 1. What stays and why

Keep the measured 8 m × 18 m warehouse shell, window rhythm, main house composition and animation, licensed sky, full licensed tree meshes, existing two hero cars, native ruined-car derivatives, photographic debris terrain and scanned splinters, and selected V4 furniture/cloth cache. The comparisons show useful, recognisable compositions and far more geometry/detail than a blockout. Rebuilding these from zero would discard working content without resolving the causes below.

Keep the cottage at F7/F36; its silhouette, gable placement and porch are close enough that context is the priority. Keep the modern hero house at F80; the blank surroundings and actor are more consequential than its small architectural differences. Keep the GT-R/NSX identities and selected gym/bed/desk source assets. Do not use old R07 film geometry as an unreviewed substitute. Keep original asset bytes, licenses and old evidence immutable.

## 2. Cross-scene root causes

### ENV-01 — Unfinished street context, including a floating background building

Evidence: F7/F36/F41/F45/F80 have a bare, uniform road with an exposed distant grey box. F423/F428 show sky below the opposite building, two repeated dark canopies, weak ground continuity and little background layering. The reference has continuous ground, leafy deciduous crowns, shadow patches, pavement sheen and architecture partly hidden behind foliage.

Code cause: `street_v3.build_surroundings` creates `V2 distant ground` centred at Y=12 with depth 65 (front limit -20.5), but its building is at Y=-27 and opposite trees are at Y=-20/-21. Thus part of the supposedly grounded context is outside the ground. It then constructs a generic box plus window planes. `exteriors_v3.context` also builds three generic boxes. The authored asphalt uses a remapped concrete diffuse texture with almost uniform roughness and the same road-paint colour along its full length. Tree instances repeat one species and do not create a convincing opposite verge.

Method: continuous ground extending beyond the far assets; licensed `modern-house`/`red-cottage` models already present in the project lock for secondary buildings; keep their topology and use restrained desaturation only. Alternate plane tree and silver birch, with deterministic variation in height/rotation and real ground anchoring. Retain realistic scale and the hero sightline. Reuse licensed albedo/alpha and add alpha-safe leaf translucency. Add broad low-amplitude asphalt roughness/albedo variation and faded road markings; no reference pixels, no generated image and no new arbitrary interior geometry.

Files: `street_v3.py`, `exteriors_v3.py`, `materials/materials.py`; parent integration in `film_environment.py` for shared foliage treatment. Additional current foundation dependencies are the existing locked house binaries, not a new asset search.

Validation: native F36/F80/F135/F175/F423/F428 show no visible sky strip beneath any grounded building; far ground covers every house/tree foot; buildings are recognizable source assets, not custom boxes; the silhouette of the hero house remains unobstructed; tree silhouettes vary and the road has coherent lighting without a mirror finish. Review camera motion F69–85 for foreground/background consistency.

### ENV-02 — Mansion repair adds conspicuous geometry

Evidence: F45 has a large stark-white stair block at right and a repeated dark-jointed foundation grid not wanted by the user. User explicitly permits a clean, small architectural difference rather than forced white steps.

Code cause: `exteriors_v3.mansion` appends eight increasingly tall/wide staircase boxes and 23×3 discrete ashlar blocks, separate from the coherent facade.

Method: remove the rejected added staircase and gridded ashlar overlay, retain a quiet continuous stone foundation supporting the successful upper facade. The previously downloaded Grab3D `mansion` is a yellow hipped-roof portico house, visually different from the white three-arched reference facade. Its source preview was inspected before considering replacement. It may be used as background context; substituting it for the hero is a separate candidate decision, not an automatic improvement. Never label the existing authored facade as an imported asset.

Files: `exteriors_v3.py`. Validation F41/45/50: mansion still falls and lands with the same footprint/timing; no staircase box, no floating plinth, no exposed missing wall, no extra unapproved step geometry. Respect the user's accepted difference rather than rebuilding the stairs.

### ENV-03 — Ruin materials suppress the warm, layered appearance

Evidence: F220/F255/F281 are predominantly cool grey debris and flat green walls/ceiling. Reference debris has brown/copper-like weathered metal and wood among neutral plaster, while the roof has dark rotten patches next to light brown surviving plaster. Existing grey timber occupies a very large image area. Geometry has useful density and should stay.

Code cause: `aged_bark_material` maps every source colour to a nearly neutral grey ramp; `broken_terrain_surface` mixes in another near-grey palette. The same `decayed` material is assigned to walls and the entire perforated roof. Cast machine material is a single constant dark grey. These collapse different material classes into one response. Dust density .020 veils depth and fine contrast.

Method: preserve photo/scanned normal/UV relief, warm timber and soil ramps moderately; keep white plaster/grey stone distinct; add only a small proportion of thin irregular rusty-metal fragments with noisy oxidation and metallic patches. Give roof and wall different existing-map palettes; retain green staining without colouring every surface green. Cast iron gets dark brown weathering with retained gauge and handwheel readability. Reduce dust density to retain rays without uniformly washing out the shot.

Files: `ruin_v3.py`, `scene_lighting.py`. Validation F220/F255/F281: at least plaster, timber, soil and corroded metal can be distinguished; no all-copper filter; car remains weathered rose-brown rather than bright pink; roof has irregular real openings and hanging vegetation; existing height-field channels/ridges remain readable. Do not change the stable debris RNG or scan-instance positions.

### ENV-04 — Cleanup removes content before the action and exposes a finished floor too early

Evidence: F288/F305/F318 show a white slab and very empty space while source retains dirty concrete, cars, machines and recognisable interaction props. F305 actor pushes offscreen empty space; F318 actor processes no visible lathe. F340/F350 have prematurely cleaned walls and incorrect roof state. These are narrative defects, not mere brightness differences.

Code cause: `build_ruin` replaces wall materials but leaves `V2 foundation floor` using the restored shell material. `film_environment.build_cleanup` copies the whole clean shell and switches all copies on at F340; the roof and clean ceiling are not staged independently. Wreck translation occurs F300–308, machinery moves +6 m at F314–321, independently of the actor's target/contact trajectory.

Method: a genuinely dirty pre-renovation slab using the existing photographic map; shell-state change separated by floor/wall/roof/lights. Retain source machinery until the actor's operation finishes. Parent must coordinate transforms and mesh visibility with the actor and observed reference frame sequence. It is not sufficient to increase a prop's size after it has already moved out of view.

Owned file: `ruin_v3.py` creates the proper dirty floor. Parent files: `film_environment.py` controls visibility, object travel, renovated-material reveal; `build_v3.py`/actor integration control foot/hand placement. Validation: F281,288,294,305,318,329,340,350,358 plus real 24 FPS clips of F263–366; no object pops or untouched clean slab; contact targets and props exist at each action frame; roof removal/repair remains legible. No static-only pass.

### ENV-05 — Interior quality is limited by material response and unbalanced light distribution

Evidence: F489/516 retain the correct two-car story. F540 gym becomes a near-black silhouette; F555 cloth is too dark; F574 desk is underlit while window is clipped. F588 foreground is dull although objects are present. The reference uses a light floor and wall with defined car reflections and readable black equipment.

Code cause: ceiling reflectance is clamped to .070–.115 and wall to .20–.34. Bright external area sources light the front floor but five native practical fixtures have only three 35 W illumination proxies. Rear equipment receives little soft fill. Increasing exposure globally would clip the floor/window before revealing the gym.

Method: retain geometry and source maps, raise ceiling reflectance within a plausible neutral range, use slightly brighter wall and a lower/controlled floor albedo. Distribute practical area lights at all visible fixture positions and add broad, low-power reflected fills at the rear/window side. Preserve distinct material roughness: rubber remains matte, metal gets glancing highlights, glass and paint have controlled bright reflections. S17 needs the same interior light state for the reveal, not the exterior-only branch. Lighting changes are native scene data, not per-frame Python handlers.

Files: `materials/materials.py`, `scene_lighting.py`; parent calls `setup_lighting('reveal')` for S17. Validation: F461 reveals actual cars under the shutter; F489/516 metallic shape is read without a flat-white body; F540 rack/plates/bar/bench are individually visible; F555 pillow, quilt folds and platform remain distinguishable; F574 display/bezel/keyboard/chair remain readable with no burnt wall; F588 image keeps depth. Full-range luminance is a diagnostic, never a visual-pass substitute.

## 3. Per-scene scope and acceptance

| Scene / range | Observed environment state | Implementation / checks |
|---|---|---|
| S01 / 1–11 | Cottage close enough; blank street/context | ENV-01; preserve pop animation and silhouette, no new hidden interiors |
| S02 / 12–35 | Tree background too dark/flat | Shared foliage response, mixed species; retain shallow focus and actor contrast |
| S03 / 36–53 | Correct falling mansion; bad added steps and empty context | ENV-01/02; check F36/41/45/50 and true landing clip |
| S04 / 54–68 | Same park as S02 | Shared foliage/light consistency, no duplicated furniture/context work |
| S05 / 69–85 | Modern hero acceptable; whip motion exists | ENV-01; check both moving houses and settled F80; no side-house boxes |
| S06 / 86–117 | Same park; little visible landscape depth | Shared foliage; preserve hero negative space |
| S07 / 118–154 | Shell broadly correct; road/overhead cables too clean | ENV-01, faded road paint, contextual ground/trees; preserve façade and pole anchors |
| S08 / 155–185 | Generic park background instead of roadside depth | Shared leafy context and pole/background placement by parent; dissolve checked in finished stage |
| S09 / 186–199 | Entry aligns; street seen through shutter too vacant | ENV-01/03; inspect aging, foliage at header and clear outdoor depth |
| S10 / 200–248 | Rich geometry but too cold/green and foggy | ENV-03; retain continuous layered rubble and car/machine placement |
| S11 / 249–262 | Same ruin; actor contact is P0 | ENV-03 plus parent/actor foot-knee contacts; no unrelated rebuild |
| S12 / 263–335 | Premature clean floor, absent action props | ENV-03/04; work chronology/visibility and interactions, actual clip |
| S13 / 336–366 | Roof/wall/floor state progression incorrect | ENV-04; independent phase controls, preserve distinct repair actions |
| S14 / 367–413 | Façade close enough; legs cut by pavement/plane | Parent fixes actor depth/occlusion; do not disguise by moving camera only |
| S15 / 414–432 | Floating box, empty opposite verge, repeated canopy | ENV-01, actual sourced houses and continuous ground; parent high-angle composition |
| S16 / 433–445 | Wrong hand action near side door | Parent/actor remote and press; environment retains wall/shutter/door, not a new opening gesture |
| S17 / 446–475 | Interior black and shutter reveal ineffective | ENV-05 reveal lighting plus parent shutter/actor ground correction |
| S18 / 476–505 | Correct GT-R identity but different crop and flat lighting | ENV-05; parent camera closer/rear-quarter composition; preserve vehicle details |
| S19 / 506–531 | Two cars acceptable base; dark rear | ENV-05, readable door/actors and two-car depth; no brand substitution |
| S20 / 532–548 | Gym silhouette too dark and framing too distant | ENV-05; parent camera includes reference foreground car/chair only if actual framing supports it |
| S21 / 549–564 | Bed content present but dark | ENV-05; existing cloth cache stays; inspect folds and edge contact under new light |
| S22 / 565–581 | Desk/chair content present, wall too dark/window white | ENV-05; no extra gadget clutter; preserve source display and chair geometry |
| S23 / 582–599 | Content present; contact animation/FX not yet validated | ENV-05; actor high-five and finished burst are distinct QA stages |

## 4. Order and resource cost

1. Correct land/asset dependencies, floor-state material and light APIs. These unblock both character integration and representative probes.
2. Integrate parent state/prop/shutter fixes and actor repairs before rendering.
3. Probe a maximum of 12 representative frames: 36,45,220,288,318,340,423,461,489,540,555,574. Include character-critical frames through the parent request budget rather than building an unrelated demo.
4. Only after static failures are fixed, render affected continuous motion ranges. Preserve untouched stills/frames with matching source/render-state provenance.
5. Check 23-scene picture master, postproduction, audio and output integrity in separate QA rounds. Final must be 599 native frames at 24 FPS, 1080×1920; this document does not certify that outcome.

Changes reuse three small downloaded house assets (source combined approximately 7 MB), existing tree/map assets, existing cloth cache and original geometry. Linked tree reuse is preferred to extra unique imports. No new full texture pack, no simulation rebake and no new hero-car build is needed. No V1 file is modified.

## 5. Technical research / primary sources

- Blender Manual, Light Paths: https://docs.blender.org/manual/en/4.5/render/cycles/render_settings/light_paths.html — diffuse/translucent and transparent ray treatment; alpha handling must be retained when adding leaf translucency.
- Blender Manual, Principled BSDF: https://docs.blender.org/manual/en/latest/render/shader_nodes/shader/principled.html — base colour, roughness and alpha are distinct inputs; global exposure cannot repair an incorrect material response.
- Blender Manual, Mix Shader: https://docs.blender.org/manual/en/5.3/render/shader_nodes/shader/mix.html — use a simple colour mix for albedo/weathering rather than stacking whole shaders unnecessarily.
- Grab3D mansion source/CC0/model preview: https://grab3d.com/models/buildings/mansion/ — source dimensions and appearance were checked against the project-locked binary; hero swap would be a substantial design change.
- Grab3D modern house source/CC0: https://grab3d.com/models/buildings/modern-house/ — suitable secondary architecture, preserving the complete original exterior.
- Existing Tevy red cottage/plane tree/birch locks remain the binary and provenance authority; original bytes are never overwritten by shader/placement derivatives.

## 6. Current limitations

Only the old static pairs have been visually audited at writing time. New shader/lighting/asset placement is a candidate until GitHub Blender output is inspected. The source video and native image pairs, rather than these written observations, decide final acceptance. Timing, sound and continuity need parent-owned full-video evidence. A successful build or dependency check is not visual acceptance.

## 7. First implementation candidate

Implemented in the existing modules, without editing V1 or frozen evidence:

- `street_v3.py`: ground expands to cover Y=-57…53; three complete sourced background houses replace the floating authored box; birch/plane-tree mixture has grounded roots and varied rotations. `source_house` corrects provenance for Grab3D assets. `tune_foliage` preserves the original alpha mask around a 24% thin-leaf translucent lobe and suppresses emissive foliage.
- `exteriors_v3.py`: removes the eight added white staircase boxes and 69 ashlar overlay boxes; original successful facade remains. `scene['v2_mansion_variant']='licensed'` selects the full imported mansion candidate, with a yellow-plaster-only colour mask; it is not selected for production without visual comparison. Secondary opening context now uses complete existing licensed houses and a continuous far plot.
- `materials/materials.py`: dirty exposed pre-renovation slab, photograph-preserving broad road wear, differentiated floor/wall/ceiling reflectance.
- `ruin_v3.py`: warm timber/soil palettes, a separate warm decayed roof, patchy oxidized iron, 38 sparse thin folded metal fragments with a separate RNG seed, and an explicit dirty-floor object group returned through both `dirty_floor` and `dirty_floor_objects`. Existing debris random sequence and scan-instance positions are preserved.
- `scene_lighting.py`: explicit `reveal` state, all five physical pendant positions receive area-light counterparts, rear reflected fills, restrained front/window energy and dust density reduced from .020 to .010. No global exposure shortcut.
- `architecture_v3.py`: the overly bright fresh yellow road line is remapped to faded yellow.

Non-render Python compilation succeeded for all six modified modules. This confirms syntax only. GitHub Blender build, native-frame probe, before/after comparison and motion QA remain mandatory.

Decision after parent reviewed the actual Grab3D preview: retain `clean_reuse` for the hero mansion because the imported house's portico/hipped-roof proportions differ substantially. Preserve the imported candidate and source evidence, use imported models for secondary houses, and do not falsely call the reused custom hero an imported asset. This decision honours the certain request to remove the rejected added staircase while avoiding an unreviewed whole-house design swap.


## 8. Additional source-frame verification before probe

`audit/evidence/environment_v4/reference_renovation_sequence.jpg` samples F330–366 directly from the provided MP4 using decoder index F-1. It confirms: fully open roof F336–338; only the front replacement ceiling F339–342; closed roof by F343; rear wall repair F345; left-wall repair F346; remaining right-wall repair F348/349. The hero is already on the floor at F350. Conduit appears by F354; fixtures/illumination develop F356–358. The source floor retains large mottled wear in F358, even though light washes the near foreground. F362–366 contains postproduction flash/montage overlap and must be assessed at the finished-effect layer. These observations were passed to the parent before rendering.

The actual source-asset previews are preserved as `mansion.webp` and `modern-house.webp` in the same evidence directory, downloaded directly from the respective Grab3D model pages. They are source previews, not our renders or reference substitutes.

## 9. R01 rendered evidence and R02 superseding specification

The statements above preserve the initial takeover audit and first candidate. Actual GitHub run `49062803298` has now been reviewed at 27 exact-frame pairs spanning all 23 scenes. `audit/environment_r01_review.md` records those findings, seven comparison sheets, root causes, R02 changes, ownership and acceptance gates. It supersedes the initial candidate's assumed light and leaf settings: R01 foliage remained dark, while clean/reveal scenes became excessively bright. R02 corrects the actual shader signal and misplaced light energy instead of accepting those prior assumptions.

`audit/environment_v4_s12_events.md` is the exact cleanup event authority. Every source frame around removals was inspected; the thin service riser remains through F326 and disappears at F327, separately from the low pipe bank. Vines clear at F289/F294, beams/piers first clean at F332, a near old-roof portion survives F334–335, and the exposed floor remains dirty through F363. F364–365 are a full white flash. F366 visibly reintroduces the old machines and a kneeling actor under that flash. These timing observations were delivered to the root timeline owner and are not all certified implemented by an environment-only source patch.

The environment R02 geometry/material candidate is frozen in six existing foundation modules. Isolated component imports and native geometry bounds were checked with Blender4.3.2 without rendering; compilation and whitespace checks passed. GitHub R02 images and motion remain the acceptance gate. No complete-film visual or audio pass is claimed.
