# Required final impact FX — native2D candidate

Disposition: **REQUIRED_FINAL_COMPOSITING_FIX**. The missing burst/speed wedges are separate from the U18/U19 camera defects blocking native environment freeze. This asset is CANDIDATE_UNRENDERED; it grants no visual approval or whole-film pass.

`candidate.py::draw_impact_fx(ink, frame)` records one explicit exposure using the existing `ink.p` / `stage.meshink.Cel` path-to-native-mesh interface. It imports no Blender/environment code and creates no scene objects, camera state, timeline or renderer. No source raster, traced pixel data, AI image, textures or animated cycle is included.

## Observed coordinate/exposure basis

Original: `sediment://file_00000000d7ec82128de107385f917a98`, exact F394–397 viewed at540×960 through Video Tool. Coordinates use that full-frame space: origin top-left, +X right, +Y down. Multiply coordinates by2 for1080×1920. Contours and anchors below are manual visual estimates, approximately ±10–15 drawing pixels; they are authored approximations, not measured world coordinates or certified contours.

| Exposure | Time | Visible content / polarity | Approximate source region in540×960 |
|---|---:|---|---|
| F394 | 16.375s | One compact light curved/spiky exhaust burst | x343–536, y565–699; center about435,640 |
| F395 | 16.416667s | One larger dark burst with a longer upper spike; right edge cropped | x306–540, y503–731 |
| F396 | 16.458333s | Expanded dark burst, right-edge crop, one visible light notch | x287–540, y460–725 |
| F397 | 16.500s | Hard departure wedges and small triangular notch; no continuing round burst | Dark tip177,376 toward283,633 /521,583; light tip263,381 toward right edge540,454–581 |

Only these visible graphic parts are included. Car silhouette, car shadows, road, particulate smoke, title text and hidden burst extent are not painted into this candidate. The right-side clipping is deliberate. No invented hold after397 or transition between shapes is provided.

## Later reuse through the existing backend

The later actor/FX staging caller should first establish the real frame's camera calibration with the existing `projection.meshink_camera_candidate.calibrated_meshink` context, then create a separate `meshink.Cel`, call `draw_impact_fx(ink, frame)`, and finish that cel with `shadow=False`. This keeps ordinary editable native triangle objects and the existing explicit exposure behavior. No `Cel.mark` depth warping is needed for these optical graphic shapes. All such staging/integration remains for the authorized later phase.

The paths are authored in the original full-frame composition. Their placement against the final native actor/background composition still requires visual inspection; do not claim a physical grip/exhaust anchor or retarget approval from these coordinates.

Colors are already the observed post-impact polarity: light394, dark395–396, contrasting wedges397. Composite the FX after the background's black/white inversion treatment and before final title/subtitle finishing, so395–396 are not inverted twice. Use the planned existing Standard native actor/FX pass and preserve the frozen background bytes separately; no AgX compensation or new color pipeline is part of this asset.

Validation here is Python syntax only. No preview/render, scene integration, dispatcher change, production request, approval or freeze was performed. Actual final compositing must still verify the four exposures against the source.
