# Collected environment correction batch after actual Risk02

Status at creation: **unapplied draft**, based on source variant `3a07c16e80d2eeb1827d35e294e84c25bfec0a873adffc66d371868ba07ea6cd`. Production modules were kept frozen during review. Both patch files passed `git apply --check`. Root will integrate this batch alongside the separately reviewed character corrections.

## Exact changes and dependency scope

| Change | Cause proven by actual/source | Proposed correction | Potentially affected images |
|---|---|---|---|
| S09 focus | Actual F185 `d694365ae964…` has sharp distant houses/road; source185/188/194/199 retains sharp authored actor with blurred foliage, pole, road and entering header. S09 currently never enables camera DOF. | Add `focus=1.85`, `aperture=1.4` to S09 camera spec. Actor placement already uses `depth_m=1.85`. Preserve path, lens, aim and drawings. | Every S09 frame185–199, including background/foreground bokeh. No claim that these old native images are reusable. |
| Window-machine authored base | Actual F321 `ce22770df94a…` proves restored low working contact, but new cabinet/support material reads predominantly brown rust rather than source black cast metal. | Remap only the newly created material's four color-ramp stops to charcoal cast iron with sparse oxide. Keep every mesh, dimension, parent, transform, contact surface, roughness/bump network and removal event. Imported head/column and all other rusty equipment are unchanged. | Conservatively **all cleanup frames185–321**: base can contribute directly, in shadow, bounce or reflection even when partly hidden/out of camera. Do not reuse those earlier native PNGs solely because the base is invisible in one crop. All base/support meshes belong to `window_equipment`, first absent322. It never returns at366. Hidden-render state removes all ray contribution after322. |
| S20 missing foreground depth | Source532/540/548 consistently contains a large gray car front/wheel at lower-left and an office chair at right. Actual F540 `20cf5921093e…` and archived R02 both omit them; this is a previously inherited composition gap. | Camera inside right wall: position `(3.82,8.4330848160,2.30)`, target `(-1.7957607436,16.5663185421,.7789015718)`, lens37.3352486645, roll.02612607215. Roll the **intact wheeled chair** worldX−.55m only in S20. Its children follow one parent matrix; preserve floor height and every asset shape/scale. All other room assets stay at shared locations. | All S20 frames532–548: camera changes every pixel, chair can affect direct visibility/shadows/reflections. Other finished-room cuts do not call the conditional S20 helper. |

The two diff files are `R03_ENVIRONMENT_BATCH.patch` and `R03_CAMERA_BATCH.patch`. No reference pixels are used as textures or render content. No new assets are introduced. The native checks below build real Blender geometry and **never render**.

## Why S20 combines camera and a grounded chair move

At the existing camera, the GT-R rightmost sampled vertex projects to−67.7px, entirely off the left side; the chair's leftmost vertex is1264px, entirely beyond the1080px right edge. A bounded camera-only family could recover the car while retaining rack anchors within6px, but the chair remained outside frame. Even a camera-only fit with53px rack drift yielded only a19px chair sliver. A camera-only correction therefore did not solve the observed composition.

The selected combined draft retains the physical gym and car, keeps the camera inside the room, and rolls a movable office chair back from its desk. The cage's eight native corner constraints move23.63px RMS from the previous fit (about12px on a540px review board). This is a quantified compromise for substantially better full-scene composition, not an exact source-fit claim. GitHub images are still required.

## Native endpoint and collision evidence

`audit/inspect_r03_s20_batch.py` ran in official Blender4.3.2 in9.53s, with no rendering. It uses full visible mesh vertices for endpoint bounds. All17 camera keys532–548 are inside the actual room, with X3.786–3.855m. The chair keeps its original floor contact (minimumZ−0.000012m, asset numerical tolerance). Conservative AABB separation proves no intersection with car, desk, bed, cage or bench.

| Check | Result |
|---|---|
| Chair to GT-R | Disjoint;1.200m gap alongY (also.455m alongX) |
| Chair to desk excluding chair children | Disjoint;.725m gap alongX |
| Chair to bed | Disjoint;1.862m gap alongY |
| Chair to cage/bench | Disjoint;3.215m /2.582m separating axes |
| F532 existing car visible bounds | X0–357;Y1348–1920 |
| F540 existing car visible bounds | X0–318;Y1387–1920 |
| F548 existing car visible bounds | X0–277;Y1440–1920 |
| F532 chair visible left edge / vertical span | X931;Y1064–1575 |
| F540 chair visible left edge / vertical span | X918;Y1074–1603 |
| F548 chair visible left edge / vertical span | X903;Y1086–1634 |

Full evidence: `audit/evidence/r03/S20_FOREGROUND_CAMERA_CANDIDATES.json` and `audit/evidence/r03/S20_BATCH_NATIVE_ENDPOINTS.json`. The first includes unsuccessful camera-only candidates to preserve the reasoning and avoid repeating the failed route.

## Actual recheck required

Use F185/194 for focus/path continuity; F220 and F321 for the scoped casting material; F532/540/548 for the camera/foreground composition. Reuse untouched shots only with the documented conditional scope and source/state evidence. Actual images must prove that the proposed S20 foreground reads well and that near-window camera placement introduces no unexpected reflection/occlusion. Existing successful F255/F338/F341/F461/F489/F574/F588 changes should remain preserved.
