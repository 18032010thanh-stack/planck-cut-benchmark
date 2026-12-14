# E05 pickup model decision — bounded study

**Decision: retain an originally authored native pickup and make a small source-visible shape pass. No qualifying free, original-author, redistributable first-generation Montana/Tornado model was found in this targeted search.** This is a bounded negative result, not a claim that no such asset exists anywhere. No model asset was downloaded, no production source was edited, and no scene was rendered.

## Visual identification

Viewed source F214 (8.875 s) and F280 (11.625 s) through `video_view`, and actual `results/e05/pickup-front/F0214.png`. The source has the older compact single-cab Chevrolet shape: rounded cowl and fenders, a strongly swept A-pillar, oval black mirror, short roof, vertical rear lamps, and a gold bowtie centered on the tailgate. This is consistent with the first-generation Corsa-based Montana/Tornado family; the exact year/trim is not established by these views. Do not substitute the later four-door Montana.

The official [2009 Montana manual, page 109 / section 12-2](https://www.chevrolet.com.br/content/dam/chevrolet/south-america/brazil/portuguese/index/services/owner-manuals/05-pdf/montana/manual-montana-2009.pdf) includes matching first-generation side/front/top drawings and gives stock dimensions: width 1.646 m, wheelbase 2.714 m, overall length 4.422 m (Conquest) / 4.433 m (Sport), roof height 1.456 m. Current native pickup width about 1.68 m, wheelbase 2.75 m and length about 4.5 m are already close. Source is visibly modified with wheels and speakers; the stock dimensions are a sanity check, not grounds to rescale the settled scene.

## Candidate outcomes

| Candidate | Evidence | Disposition |
|---|---|---|
| [DMI Chevrolet Tornado](https://www.dmi-3d.net/chevrolet1.html), listed LWO 7.0 / 234 KB | Exact name; original creator is not identified in the listing. [DMI terms](https://www.dmi-3d.net/licence.html) restrict Free Collection models to private use; exploitation/commercial use requires author/distributor permission, with possible additional included author terms. | **Blocked for this public source project.** Free download is not the needed grant. |
| [3D CAD Browser Chevrolet Montana](https://www.3dcadbrowser.com/3d-model/chevrolet-montana), uploaded by roy capmau, November 2012 | Listing explicitly says source-file redistribution is not allowed; qualifying account required for download. Original creation is not established. | **Blocked by explicit redistribution restriction.** |
| [3D Warehouse Chevrolet Tornado — javier S.](https://embed-3dwarehouse-classic.sketchup.com/model/u06b58acc-45e0-465b-8e6c-6b7a90b35625/chevrolet-tornado) | Listed for download, modified May 2015; “color blanco original de agencia” describes factory-white appearance, not mesh authorship. No creator/provenance chain was established. | **Unverified provenance; do not adopt.** No assertion that it is a rip. |
| [Sketchfab 2011 Chevrolet Montana — ActsOfDoge](https://sketchfab.com/3d-models/2011-chevrolet-montana-461ab57ce0a74e96a9c230455ec80579) | Public search API returns downloadable=true, license label Free Standard, description “The first Montana model is here!” No original-author chain was established. Listed year is outside the targeted first-generation model. | **No qualifying exact-generation/provenance result.** Free Standard was not treated as a CC redistribution grant. |
| [Sketchfab CHEVROLET MONTANA 2023 — -garagista1753d1](https://sketchfab.com/3d-models/chevrolet-montana-2023-00a552a0fd534ea1b0d28cff3f84845d) | Public API returns downloadable=true and CC Attribution. Wrong generation; no detailed original creation statement. | **Reject as a visual substitute.** A CC label alone does not establish provenance. |

Targeted searches covered Montana/Tornado and Corsa/Utility aliases, Sketchfab public metadata, creator/listing pages, BlendSwap and Free3D. No GTA/Forza/game conversion was adopted. Search closed after these specific leads; no unrelated asset collection was made.

## Minimum source-visible native correction

Keep the accepted F214/F428/F280 cameras, queue positions, wheel centers, speaker-bed dimensions, steering/seat anchors and actor staging unchanged. Proposed parameter ranges below are implementation starting points, not a completed geometry fit.

1. **A-pillar and short roof profile — highest priority.** In E05 the upper front corner of the driver window sits too far toward the hood; the rear corners are much closer to source. Current upper/lower pillar Y values are −0.98/−1.21 m: only 0.23 m of rake over roughly 0.61 m height. Test moving the *upper front* pillar/window/leading roof section about **0.25–0.30 m rearward (+Y)**, keeping lower cowl and rear pillar points. This increases rake and shortens the roof-side opening. Replace the isolated round rod with a tapered curved body strip that blends into roof and cowl. Do not lower or move the whole cab to solve this local profile.
2. **Cowl, hood and front fender as a curved shell.** Current hood/nose cubes read as thick slabs with a near-vertical join. Preserve front overhang and wheel centers, but use several longitudinal/cross-car sections: shallow crowned hood, rounded shoulders turning down into the fenders, softened cowl transition and a tapered nose. Rounded edges on a box alone will retain the wrong silhouette.
3. **Door/bed-side curvature and wheel-arch integration.** Source side panels have a convex upper shoulder and an inward lower sill; native door/bed sides are nearly flat slabs with separate arch lips. Add a few shaped profile rings/sections so the arch belongs to the body surface and the lower rocker recedes. Preserve the current opening and wheel centers. Source-visible dark side rub strip/rocker is a stronger cue than extra generic detail.
4. **Mirror — small, immediate correction.** Source F214 mirror is a broad **black oval/rounded capsule**, with a dark stem, rather than the native painted gray rounded cuboid. Retain its attachment location; change silhouette and material. Do not enlarge it to mask actor absence.
5. **Rear identity cue only if touching the tailgate.** F280 shows a small centered gold bowtie below the black handle and a softly rounded tailgate/bumper edge. Author the simple visible badge geometry and edge shape; keep four speakers, bed extent and rear lamps. No downloaded logo texture is needed.

A single body-profile pass covering items 1–4 addresses the observed E05 boxiness. Full replacement would introduce cabin/window/anchor and wheel-spacing integration risks without a qualified asset. This note is a recommendation, not permission to modify the frozen scene or a claim of rendered improvement.

## Final geometry handoff to pipeline_reuse

Root subsequently authorized a bounded native body candidate. Manual source F214 upper-front side-window corner is approximately x520–536 / y675–698 in the 1080 image; native E05 is roughly x400 / y665. The source upper-rear corner is about x824–839 / y648–675 and is substantially closer to native. These estimates are from the 480-pixel source view, with roughly 15-pixel uncertainty at 1080; they are not a numerical projection fit.

Accordingly, the stronger starting candidate sent to `pipeline_reuse` is upper pillar/glass Y≈−0.65 m (root's range −0.60…−0.65), roof leading lip Y≈−0.72…−0.70 and crown beginning near Y−0.58, while retaining maximum Z1.552, rear edge Y+0.20 and all existing lower-sill/front/top-center API anchors. This supersedes the conservative 0.25–0.30 m initial test range above. It changes the front roof profile, not the entire cab, camera or vehicle placement. No patch was applied by this study.
