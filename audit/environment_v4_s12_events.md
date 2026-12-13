# S12: exact prop removal events, F294–334

## Evidence and frame convention

This is a direct visual inspection of every source frame from F294 through F334, not a reconstruction from the inherited scene labels. `F1` is decoded video index zero; timestamp is `(F-1)/24`. The source is the supplied `REFERENCE.mp4`. Exact 540 × 960 analysis frames are in the shared working directory `character_reference_checks/s12_exact/`; filename `032.png` is F294 and `072.png` is F334. These are source-only evidence, never render textures or backplates.

Repository evidence:

- `audit/evidence/environment_v4/s12_props_f294_f334.jpg`: full compositions at 18 important frames.
- `audit/evidence/environment_v4/s12_wreck_boundaries.jpg`: F294–309 car holds, position changes, and disappearance boundaries.
- `audit/evidence/environment_v4/s12_machine_roof_boundaries.jpg`: machine removal and first roof changes.
- `audit/evidence/environment_v4/s12_all_machine_frames_crop.jpg`: every frame F310–327, cropped to source x0–540/y400–660 at native analysis pixel scale. This is the authoritative boundary comparison; coarse samples can give an incorrect disappearance by one frame.
- `audit/evidence/environment_v4/s12_vine_clearance_f283_f294.jpg`: every frame F283–294 around the roof aperture. The source removes the main vine cluster at F289 and the remaining strands at F294.

## Confirmed event table

“Last visible” means visible in the source image; “first absent” means the next checked frame no longer contains that loose prop. This does not claim an off-camera physical trajectory. The source uses short held drawings and cuts between work locations. A prop must remain underneath the hands for the entire contact hold. Long interpolations between unrelated work positions are unsupported.

| Prop / event | Source hold or transition | Last visible | First absent | Exact first-absent time | Existing V2 mapping | Required control |
|---|---|---:|---:|---:|---|---|
| Near rose wreck | Original pose through F299; new foreground-left pose from F300; close push contact at F303–305 | 305 | 306 | 12.708 s | `ruin['wrecks'][0]` | A held push pose through 305, then cut invisible at 306. Do not move the car away during the held close push. |
| Rear blue wreck | Mid-left position at F300–305; foreground-left exit fragment at F306–307 | 307 | 308 | 12.792 s | `ruin['wrecks'][1]` | Independent location keys at 300/306 and visibility at 308. Preserve original full source mesh. |
| Large near-right side flywheel / black foreground wheel | Still visible at the right border at F310; removed while main engine remains | 310 | 311 | 12.917 s | Existing near-machine handwheel is the closest reusable form, although smaller | Its own `near_side_wheel` group, independent of main engine and tub. |
| Foreground metal tub / cast cover | Front-facing kneel, hands directly above rim F310–311 | 311 | 312 | 12.958 s | `V2 discarded near cast iron cover` plus `V2 cast cover ...` ribs; current shape is a flat cover, not a bucket | Own `cover` group. Any limited rim/volume correction must retain the observed floor contact and keep a visible front lip in front of the actor. |
| Near engine with four pale dials | Remains while actor works on central floor at F312–313 | 313 | 314 | 13.042 s | `V2 near engine ...` + `V2 engine ...` | Own `engine` group. Existing visibility cutoff at 314 is correct; the prior coarse audit statement of 315 is superseded. |
| Lathe on red base | Actor kneels immediately to its front-left F317–319 | 319 | 320 | 13.292 s | `ruin['machine_roots'][0]`, source CNC-set lathe | Hold actual root/geometry at the work location through 319; do not shift +6 m from 318 while hands are held. Hide at 320. |
| Near-right narrow tall equipment, dark bottom base | Revealed after engine/lathe removal; actor kneels at base F320–321 | 321 | 322 | 13.375 s | Missing in the foundation geometry | Separate `window_equipment` group. Reuse a suitable existing machine component if its silhouette fits; do not use the full horizontal steam-pipe asset as a vertical machine. |
| Rear central upright flywheel machine | Remains while actor works at left pipe bank F322–323 | 323 | 324 | 13.458 s | `V2 rear lathe large flywheel` with hub/spokes and `V2 rear flywheel stand` | Own `flywheel` group. The prior coarse estimate of 325 is superseded. |
| Low rear-left pipe bank / flanged equipment | Left approach F322–324, center approach F325; low bank is absent at F326, but the thin vertical pipe is still present | 325 | 326 | 13.542 s | Missing as a distinct object group | Own `pipe_bank` group, composed from suitable licensed existing pipe/flange geometry; hide at 326. |
| Thin vertical service pipe, center-left | Full-height thin pipe remains alone at F326; it is absent at F327 | 326 | 327 | 13.583 s | Missing as a distinct object group | Own `pipe_riser` group. Do not hide this together with the low bank one frame earlier. |
| Structural exposed brick/large column wall strips | The larger right column and exposed masonry remain after the thin center-left pipe is gone | >334 | Not within this interval | — | Existing `V2 exposed back masonry brick` / left pier masonry | Keep outside all equipment groups; subsequent wall repair controls them. The thin center-left riser is not structural masonry. |
| No remaining floor equipment | F327–329 left-wall work, F330–331 right-wall work | — | 327 onward | 13.583 s at F327 | Cleanup phase completion | Floor should show its actual worn material, with no residual lathe/engine/pipe shapes. |

## Surface/roof changes at the end of S12

F330–331 still show the old mottled roof. At F332–333, the front cross-beam, wall piers and second cross-beam are pale/clean while mottled ceiling panels still remain. F334 exposes a large bright rectangular opening **between beams**, with the near/top portion of the mottled roof still visible. The earlier observation of a fully open roof at F336 is compatible with this intermediate removal, but switching the entire roof at F336 omits the F334 panel stage. Keep this as separate beam/roof-panel events; do not use a whole-room material toggle. Exact F335–343 evidence is retained in `reference_renovation_sequence.jpg` and the main environment audit.

The candidate preserves the already perforated old roof mesh through world Y9.25, which is the second actual cross-beam, for F334–335. It removes the roof farther into the room. This boundary follows the existing room geometry, not an arbitrary image mask. The original old roof remains the source for F1–333. The retained partial mesh is hidden by default and must only be visible at F334–335; both damaged roof variants are absent from F336. The affected beam/pier objects carry `source_restore_frame=332` so native material/surface restoration can be keyed independently of roof removal.

The vines do not remain through F335. In the source broom sequence, the large aperture cluster disappears at F289 and the trailing strands at F294. R01 incorrectly retained a dense canopy through later machine work. The candidate reduces branch and leaf density, retains the actual roof-hole attachment points, and tags each vine object with `source_cleared_frame=289` or `294` for the timeline owner.

## Source-code cause and implementation contract

`film_environment.build_cleanup()` currently groups near engine, side wheel, discarded cover and cover ribs using broad name tests into `near_parts`, then hides all of them at F314. It groups rear flywheel with other remaining parts into `rear_parts`, then hides them at F325. These broad groups cannot reproduce the independent boundaries above. It also moves the lathe between F318 and F321, which breaks all three F317–319 contact holds.

`ruin_v3.build_ruin()` now returns a `cleanup_groups` mapping with disjoint lists named `cover`, `engine`, `near_side_wheel`, `lathe`, `flywheel`, `pipe_bank`, `pipe_riser`, `window_equipment`, and `masonry`. `cleanup_roots` exposes the eight equipment controls; masonry stays structural. `cleanup_first_absent` maps the exact visibility boundaries. Existing `machine_parts` / `machine_roots` remain for compatibility. Each equipment group carries `last_visible_source_frame` and `first_absent_source_frame` metadata, and the root owner keys them from the same narrative events as the actor. Explicit lists are more reliable than fuzzy substring classification. Window/pipe source asset imports use the existing lock and original UVs; they do not change the global debris RNG or the successful wreck source.

The existing cast-cover floor mesh is retained as the base of a shallow open tub, with flared thin walls, rolled rim and two handles. Its local base is placed on the exposed dirty floor, rather than sampling the rubble height field that has already disappeared by F310. The timeline owner controls the final camera-aligned placement of this tub and all other cleanup props. Geometry/material ownership does not change the existing S12 camera or actor hand anchors.

Locations in source images are observations; Blender world coordinates are candidate placements requiring camera projection and rendered verification. Do not call a numerical contact or a successful build a visual pass.

## Existing asset review

The existing locked [Steam Pipe Run](https://tevy.dev/models/steam-pipe-run), SHA256 `1d679e4951079c6395027733384ebad376104a223b4c60efb03ee1754e1d14ce`, is CC0. Its official preview is saved as `steam-pipe-run.webp`. It is two horizontal pipes, one white lagged, with flanges, a small valve and a tall vent at the right end. As a complete object it is **not** a match for the near-window narrow machine. The original pipe/flange portion is a candidate for the low far pipe bank after isolating the tall vent and retaining UV geometry; strong white insulation must be aged to the source's dark dusty palette.

The already locked [CNC Machine Set](https://tevy.dev/models/cnc-machine-set), SHA256 `60e0244ecd4c965f96749df8f0d0b5f9bdb8cecbeba152110c8fe00e26b39c71`, includes a pillar drill press in addition to the lathe and CNC enclosure. Its intact pillar drill is isolated through the empty X gap between source machines, preserving source faces and UVs. This supplies the narrow near-window equipment candidate; a real GitHub render must still verify its silhouette and placement. The low pipe bank retains the source flanged horizontal section. The thin riser reuses the source vertical pipe segment as six joined, uniformly scaled sections. All three are darkened through private material copies, with no emissive indicators, and record source/license/derivation on their root controls. Whole-object provenance and per-component derivation remain explicit.

`audit/inspect_environment_r02.py` imports and builds all three component candidates using Blender 4.3.2 without rendering. Its reproducible result is `audit/evidence/environment_v4/r02_prop_geometry.json`: all components have nonzero faces/vertices and floor contact at Z0.025; the low bank is 0.489 m high, drill 2.8 m high, and riser 4.62 m high. These are data checks only. World placements in that ledger precede the root owner's final source projection fit and must not be interpreted as accepted screen positions.

## Verification gates

1. Probe the independent groups at F310/311/312, F313/314, F318/319/320, F321/322, F323/324 and F325/326/327, not only one F318 still.
2. Play F294–334 at 24 FPS. Each held work pose stays in contact with its prop until the source cut; no sliding, disappearing under the hands or empty-air work.
3. At F327, all loose machines are absent; structural strips, dirty floor, old roof and walls still remain.
4. At F334, the intended roof-panel opening and preserved old near slab are separately visible.
5. Verify supplied source images are only in audit/evidence paths and never imported into the rendered scene.

Status: exact event audit and R02 geometry/material candidate complete; native timeline integration and GitHub visual verification are separate gates. No local Blender render performed. No visual pass claimed.
