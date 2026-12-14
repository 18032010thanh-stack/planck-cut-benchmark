# S24 dust tail and native tire surface R15 candidate

Two narrowly scoped production changes address observed V/W defects. They do not repair or approve the full S24 shot. `ACTUAL_VW_REVIEW.json` records eight verified native stills and dense source inspection; original source images and comparison boards remain private.

## Implemented change

`impact_dust_tail_r15.py` changes only the existing world dust medium density after F572. The incoming F568–572 value/slope remains continuous. A C1 monotone Hermite tail retains more haze through F622: density F592 is0.0959027 (was0.063), F606 is0.060 (was0.037), and F622 is0.038 (was0.024). World bounds, colour, noise, lighting, actor clearance, early flash and vignette remain the existing construction. This is an authored slower-settling inference; it is not a recovered fluid simulation.

`tire_surface_r15.py` adds object-space directional grooves to the two existing licensed wheel tire-low material slots. The exact pinned source material has no base-colour or normal texture. Dense source F582–622 shows directional tread. The candidate uses52 grooves per revolution and1.8mm native bump relief with modest groove darkening. Source mesh positions/topology/loop normals/UVs, wheel dimensions, pose, roll and ground support remain unchanged. Bump does not enlarge collision geometry. Native light interaction must establish whether this detail reads correctly at the requested frame scale.

The hooks are limited to `crash_atmosphere_refinement.py` and `crash_debris.py`. No request, camera, environment.py, door/front-shell motion or license-provenance change belongs to this patch. The tire module stores actual geometry and shader fingerprints; the dust module stores actual medium shader/state fingerprints. Existing render_job integration must verify both before save and after actual reopen, comparing receipts exactly. Direct construction metadata alone is not persistence proof.

## Verification and next gate

`PURE_PREFLIGHT.json` records1201 dust subframes, monotonicity, C1 joins, unchanged incoming slope and zero actor-anchor density. It also records the original untextured GLB tire material. All four modified/new modules compile without local Blender execution.

The proposed three ordinary native canaries are F576, F592 and F606, at the existing720×1280/32-sample scope with saved/reopened Blender files. F576 checks native APIs/slot ownership first; F592/F606 check later visibility and texture. Inspect the actual image, native shader inputs, geometry fingerprints and save/reopen receipts. Then use a continuous local range to judge flicker, rolling relief and dust coherence before expanding scope.

W592/W593/W596/W606 used the rejected R04 front-shell diagnostic. Their atmosphere/tire pixels are useful earlier evidence; their shell trajectory must not become the ordinary target. The candidate leaves current door motion unchanged because both previous rigid branches failed holdouts and cross-gap identity is unresolved. The visible broad door at576 remains a blocker. A deformable licensed-panel feasibility check is separate and must preserve the mirror/neck identity and plausible physical path.

Early flash560/562, curb/sidewalk/facade differences, door identity/path and front-shell dynamics remain open. No whole-shot visual pass, motion pass, three-round QA completion or final acceptance is claimed.
