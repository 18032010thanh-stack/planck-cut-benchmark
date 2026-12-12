# Opening houses: V2 integration handoff

Status: frozen source for bounded integration, **not full visual PASS**. Three houses are newly authored geometry. Reference pictures were used for measurement and comparisons only. No reference pixels are scene textures.

## API and current source

`build_opening_house(frame, include_context=True)` accepts frames1–11,36–53,69–85 and returns the root, house objects, representative frame and camera parameters. `include_context=False` omits diagnostic road/trees/fence when a shared street is installed.

`camera_parameters(frame)` returns the single-view perspective hypothesis. `sky_inputs()` returns source-bound2kHDR and deterministic4k cameraJPG. `environment(rotation=2.2, lighting_strength=.85, camera_haze_mix=.65, add_sun=True)` is reusable independently.

Current source SHA-256: `f8b2b43315dc195209403be83c53ff48e511025fdca26d941ededfe6d148a931`. Freeze and exact evidence hashes: `V2/foundation/exteriors_evidence/EXTERIOR_FREEZE.json`. Camera measurement SHA-256: `eaaf6d3d95292d5da73588d3c0af6e12aacf5154ef593c07c027ccc474f560dc`.

## Actual evidence and limits

- F7 current repair6 actual540×960/Cycles24/OIDN: measured asphalt/concrete boundary and texture distinction visibly improve over repair5. Main geometry/camera did not change.
- F45 repair5 actual: curved fanlights, heavier arch mouldings and spring transoms, darker slate with muted joints. House geometry/camera remain identical in current source. Current road/boundary delta is pending the integrated batch.
- F80 repair5 actual: physical lower connector, return wall, sideglass and widerfloor enclose the previously bright gap. House geometry/camera remain identical. Current road/boundary delta is pending the integrated batch.

All these renders use the4k cameraJPG. No image-level identity or measured memory improvement against the old8k version is claimed. Repair6 processwall16.088s, CPUuser51.281s/system4.011s, peakRSS1,229,264KiB from the child-resource API. The first failed import attempt(.717s,before anyrender) is preserved underrepair6/failed_import.

## Remaining differences

Within-shot camera motion has not been baked. Full integrated characters, captions, street and transition QA remain open. Cottageupperwindow divisions/finish, mansionBaroque ornaments/balustrade density and modern glass/curtain/wood variation remain approximate. Diagnostic surroundings are less detailed than the reference. Do not use this file or successful render as approval of the complete shot.

## Source reuse

Photographic foreground maps reuse the already locked CC0 PolyHaven `concrete_floor_02`. Camera sky uses CC0 `kloofendal_48d_partly_cloudy_puresky` byGregZaal/JarodGuest. Source and derivative identity are in `V2/foundation/exterior_assets/sky/SKY_SOURCE_MANIFEST.json`; `fetch_sky.py` regenerates exact4096×2048JPG using Pillow13/Lanczos/JPEG95, without colour/exposure/crop changes. Original8kJPG/2kHDR remain preserved.
