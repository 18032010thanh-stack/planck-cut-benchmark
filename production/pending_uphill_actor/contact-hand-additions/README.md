# Missing U03 / POV hand views — inactive candidates

Only exact original **F60 (2.458333s), F63 (2.583333s), F167 (6.916667s)** were newly viewed through Video Tool at1080×1920. Source pointer and exact windows are in `SOURCE_BINDING.json`. No source raster or image is stored or used by these functions.

## API and bounds

Pass the existing `ink` recorder. Each function invokes only `ink.push`, `ink.p`, and `ink.pop`; no scene, Cel, binding, dispatcher, interpolation, control-parenting or rendering code. Origin is the hand/wrist drawing join, +X screen right, +Y down; **1 normalized unit =200 authored units**. Placement/rotation/uniform scale remain external.

| API | Intended source view | Conservative normalized bounds [xmin,ymin,xmax,ymax] |
| --- | --- | --- |
|`passenger_stop_60(ink)`|Small raised hand atF59–60; four visible digit projections; body hides thumb side|[−.17225,−.31725,.08725,.01725]|
|`passenger_stop_63(ink)`|Larger cross-console open fan atF61–65; four long digits and opposed thumb|[−.293,−.443,.103,.023]|
|`driver_wheel_167(ink, part='far')`|Broad visible skin patch behind the native rim|[−.20825,−.20825,.07825,−.01675]|
|`driver_wheel_167(ink, part='near')`|Small visible inner-side skin fragment adjoining rim/cuff|[.09675,−.08825,.24825,.07825]|

Bounds enclose path control points plus half stroke width, not rendered silhouettes or actor/world bounds. They are deliberately conservative. The two driver calls share one origin and must remain separate around the native rim. Neither call paints a wheel, full fist or hidden fingers.

## Reuse and palettes

The existing U03 rear functions provide heads/clothing only. U02 drawings concern gear views. `ink.hand` spread/gesture/grip and the girl's wraps have different silhouettes, hidden-digit treatment or identity palettes. These additions reuse the existing path/stroke construction, while leaving every previous function unchanged.

Driver skin is existing Uphill `dca286`; passenger is the existing U03 light skin `d69e90`; outline is `080505`. No extra shades, nails or palm creases are invented. No color-management compensation or appearance approval is included.

## Placement, timing and occlusion limits

Approximate source wrist-join guides are F60(700,1390), F63(520,1262), F167(510,1140), at roughly2source pixels per authored unit. These are manual drawing guides, not measured hidden joints or calibrated scene placements. Uncertainty is about±12px forF60,±15–20px forF63 and±10–15px forF167; the F63 caption partly hides the actual wrist join.

The previously inspected exact U03 timing remains authoritative: no raised passenger hand atF57–58, smaller viewF59–60, larger cross-console viewF61–65. F167 is one observed POV key; this task makes no new hold claim throughF193.

- Passenger hands are open gestures: no contact with driver, lever or dashboard is established. F60's right/lower support edge remains under the passenger/body/forearm overlap; hidden thumb anatomy is absent.
- AtF63 the passenger forearm passes in front of the driver's console-side hand/sleeve. Preserve that order later; the final Stop caption covers part of the wrist/forearm.
- F167 shows rim contact but hides most grasp anatomy. The large patch belongs behind the rim; preserve the small inner-side patch and cuff/rim boundaries. Do not expose the closed support seams or turn the two fragments into a complete grip. A tiny source-edge detail remains too occluded to identify as another digit and is not invented.

`PATH_CHECK.json` covers Python syntax, four recording-only invocations, path command arities, balanced transforms, palette values and conservative bounds. No image, scene or native mesh was created. Status remains **CANDIDATE_UNRENDERED_NOT_INTEGRATED**, with no visual approval. Environment and Dream/Character Master gates still govern later integration.
