# V2 car foundation V3

This is a car module for the user-approved single hybrid V2. It does not alter the rejected R07/R08 film sources. The current evidence is `correction_r03_final/frame_0489.png` and `frame_0516.png`, actual Blender 4.3.2 Cycles renders under a neutral inspection stage. `CAR_REFERENCE_COMPARE_R03.jpg` places the supplied reference beside these renders. Neither camera nor warehouse environment is accepted from these diagnostics.

## Reuse

Import `hero_cars.py` in Blender and call `build_gtr(corrected=True)` and `build_nsx(corrected=True)`. Each returns `(root, visible_objects)`. Move/rotate the root. Coordinates are metres, front **-Y**, floor **Z=0**. The module creates collections `CAR_V3_R35` and `CAR_V3_NSX`. The returned visible objects include imported geometry and authored corrections. Superseded bolt-on source parts are omitted from the derivative; pristine source GLBs remain unchanged. Alternatively append either named collection from `CARS_V3_ASSETS.blend`. That packed asset file has no camera, diagnostic floor or lights and both car anchors are at the origin.

## What changed

The licensed R35 body, cabin, engine, headlight optics and smooth fenders remain. The source bolt-on arch extensions are removed. Front wheels are aligned by the measured source rim axle. Newly authored bumper surrounds contain recessed intake ducts, lower splitter, red L accents and red perimeter edge; the rear receives a deep carbon diffuser, louvers, corner fences and four tubular exhaust mouths. The large wing has a swept airfoil, profiled pedestals and endplates. Existing tail geometry is desaturated to chrome and supplemented with clear reflector rings/ribs. The exact manufacturer edition is an inference from the visual reference, not an assertion.

The licensed NSX retains its body, wheels, dashboard and windshield. Source roof/glass faces are split at a targa opening boundary and removed. The old black seat faces that occluded the new upholstery are removed privately; two new red bucket seats have real harness apertures and fabric straps. The windshield uses a thin-sheet dielectric approximation over the imported surface.

## Current limits

Neutral-stage silver and wing highlights remain brighter than the reference because the measured warehouse lighting is not integrated yet. The rear bumper is a visual reconstruction; exact manufacturer panel topology is not claimed. The NSX headrests are lowered below the retained windshield header, but the final camera must verify apparent height. The source wheel style is retained and blackened; it is close in category, not the identical wheel design. The added rear lettering is editable geometry, with no reference-frame texture.

Source URLs, attribution files and unchanged binary SHA-256 values are in `CAR_V3_PROVENANCE.json`; measured bounds and the packed-file hash are in `CAR_V3_REUSE_RECEIPT.json`. Both imported source cars are CC BY 4.0. No CGTrader model was downloaded or used.
