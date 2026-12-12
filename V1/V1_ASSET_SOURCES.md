# V1 Hybrid asset source register

All source models are independently downloaded for V1. Tevy models are CC0 as declared by the original publisher. Nissan Skyline R34 GT-R by Lexyc16 is CC BY 4.0 and its original source and required attribution are supplied alongside the asset. Geometry+texture decode preserves source data; hashes of downloaded originals are recorded in assets_manifest.json.

| Asset | Author/source | License | V1 modification |
|---|---|---|---|
| Office Desk | https://tevy.dev/models/office-desk | CC0-1.0 | Transform, staging; material/geometry adjustments where documented by builder |
| Power Rack | https://tevy.dev/models/power-rack | CC0-1.0 | Transform, staging; material/geometry adjustments where documented by builder |
| Plane Tree | https://tevy.dev/models/plane-tree | CC0-1.0 | Transform, staging; material/geometry adjustments where documented by builder |
| Adjustable Weight Bench | https://tevy.dev/models/weight-bench | CC0-1.0 | Transform, staging; material/geometry adjustments where documented by builder |
| Office Chair | https://tevy.dev/models/office-chair | CC0-1.0 | Transform, staging; material/geometry adjustments where documented by builder |
| Dumbbell Rack | https://tevy.dev/models/dumbbell-rack | CC0-1.0 | Transform, staging; material/geometry adjustments where documented by builder |
| Silver Birch | https://tevy.dev/models/silver-birch | CC0-1.0 | Transform, staging; material/geometry adjustments where documented by builder |
| Large Rubble Heap | https://tevy.dev/models/rubble-heap-large | CC0-1.0 | Transform, staging; material/geometry adjustments where documented by builder |
| Small Rubble Heap | https://tevy.dev/models/rubble-heap-small | CC0-1.0 | Transform, staging; material/geometry adjustments where documented by builder |
| Street Lamp | https://tevy.dev/models/street-lamp | CC0-1.0 | Transform, staging; material/geometry adjustments where documented by builder |
| Wooden Frame Sofa | https://tevy.dev/models/sofa | CC0-1.0 | Transform, staging; material/geometry adjustments where documented by builder |
| Abandoned Warehouse Interior | https://tevy.dev/models/abandoned-warehouse | CC0-1.0 | Transform, staging; material/geometry adjustments where documented by builder |
| Steel Warehouse | https://tevy.dev/models/warehouse | CC0-1.0 | Transform, staging; material/geometry adjustments where documented by builder |
| Used Car Tyre Stack | https://tevy.dev/models/used-car-tyre-stack | CC0-1.0 | Transform, staging; material/geometry adjustments where documented by builder |
| Burnt-Out Sedan | https://tevy.dev/models/wrecked-sedan | CC0-1.0 | Transform, staging; material/geometry adjustments where documented by builder |
| Mid-Engine Supercar | https://tevy.dev/models/supercar | CC0-1.0 | Transform, staging; material/geometry adjustments where documented by builder |
| Race Tyre Stack | https://tevy.dev/models/race-tyre-stack | CC0-1.0 | Transform, staging; material/geometry adjustments where documented by builder |
| Desktop Monitor | https://tevy.dev/models/desktop-monitor | CC0-1.0 | Transform, staging; material/geometry adjustments where documented by builder |
| Single Bed with Rumpled Bedding | https://tevy.dev/models/rumpled-single-bed | CC0-1.0 | Transform, staging; material/geometry adjustments where documented by builder |
| Spectral GT RS | https://github.com/JaronKBragg7337/spectral-gt-rs | CC0-1.0 | Transform, staging; material/geometry adjustments where documented by builder |


## Original V1 work
Articulated flat-color 2.5D characters (meshes and curve outlines), facial components and animation rigs; cottage, mansion, modern villa, warehouse shell and garage architecture; road markings, utility poles/cables, small props, industrial machines, broom; material networks, camera choreography, scene animation.

## Substitutions and limitations
The original Spectral GT RS candidate failed silhouette QA and was rejected. The used Nissan Skyline R34 is a coherent earlier-generation substitute for the reference R35, retaining its original geometry and textures, recolored silver. The secondary Tevy supercar asset currently differs from the reference white convertible; this remains a declared QA limitation. These are disclosed mismatches, not assertions of exact likeness.

## Rejected / unused sources
Ferrari source from the three.js example was downloaded for research only, not used, because the original linked model license page was unavailable. AmbientCG material download did not complete, so no ambientCG texture is used. Unused Tevy candidates remain listed as downloaded candidates; actual used assets are explicit in build.py.

## Required used-asset attribution
Nissan Skyline R34 GT-R by Lexyc16 (https://sketchfab.com/Lexyc16), licensed CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Source: https://sketchfab.com/3d-models/nissan-skyline-r34-gt-r-ff8fb2251dfa4bb9979e7022c5a6666c. Modified for this recreation; changes documented per variant.


## Used versus downloaded assets
The authoritative used unique IDs and instance count are measured by build_metrics.json in each output. The manifest retains downloaded but rejected candidates for research provenance.

### Final R35 model
Nissan Skyline GTR r35 by Black Snow, CC BY 4.0, commercial use allowed with credit. Primary: https://sketchfab.com/3d-models/nissan-skyline-gtr-r35-7b142ea3376e4811a326256c59bbc7a2 . Verified credited mirror: https://www.hotwheelsaua.com/models/gtr.glb . Original, compatibility-decoded derivative and complete attribution retained. R34 and Spectral are rejected alternates.

### Existing lathe and pillar drill
CC0 cnc-machine-set from https://tevy.dev/models/cnc-machine-set . V1 extracts its lathe/drill geometry and omits the modern enclosed CNC cabinet.
