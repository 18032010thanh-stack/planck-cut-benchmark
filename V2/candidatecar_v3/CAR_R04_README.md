# Selected R04 car module

The stable `hero_cars.py` is the selected R04 source, SHA-256 `ae7b5a759fec86a4a9610dcae019ad1bf7499c9abf23e51079979b5c57368f0e`. Its API remains `build_gtr(corrected=True)` and `build_nsx(corrected=True)`, each returning the root and visible objects. Coordinates are metres, front -Y, floor Z=0. Root names are `V3_GTR` and `V3_NSX`.

The two licensed source inputs remain the CC-BY-4.0 R35 by Black Snow and NSX by Lexyc16; their exact original/decoded paths and primary source URLs are in the module. Original files are unchanged. Authored corrections and licensed imported geometry retain distinct object metadata.

## R04 correction and evidence

`integrated_r04_source_shell/frame_0489.png` is the exact promoted source's actual Blender render. The parent scene's room, camera, car transforms, world and lighting were retained; only the car groups were rebuilt. Its receipt contains the parent scene hash, source hash and measured render time of 31.57 seconds at 540x960 / Cycles24 / CPU4.

The lower rear bumper now deforms the original licensed silver shell continuously. A measured lower boundary from `REAR_SOURCE_BOUNDARY_INSPECTION.json` defines the extension. The original topology and UV remain, and there is no overlapping silver repair panel. This removed the conspicuous patch boundary and adjacent rectangular black gaps seen in the two rejected overlay diagnostics. Number-plate text now lies in front of the plate's actual plane and is readable.

The slimmer angled front fascia, smaller/lower corner ducts, neutral silver material and smaller dark exhaust lips were introduced earlier in R04. `integrated_r04/frame_0516.png` verifies that front correction before the later rear-only edits; it is explicitly not an exact full-source freeze image. The NSX geometry remains the selected R03 targa with red seats placed below its retained windshield header.

The exact manufacturer trim in the reference is an inference. These cars are licensed model derivatives with authored visual corrections; they are not claimed to be an exact factory Nismo model. Rear highlights remain somewhat faceted in the diagnostic view. Whole-scene lighting, camera matching, film animation and the complete video are outside this bounded geometry verification.

## Preservation and reuse

R03 and rejected overlay source snapshots remain in `source_checkpoints`; actual diagnostic images and receipts are retained. `CARS_V3_ASSETS.blend` remains the older R03 asset export. Do not use it as an R04 fallback. The final scene adapter should rebuild from the current module and the two locked pristine source models, then pack its own final scene.

`CAR_R04_RELEASE.json` records the selected source, scope, exact rear evidence, earlier front evidence and remaining limitations.
