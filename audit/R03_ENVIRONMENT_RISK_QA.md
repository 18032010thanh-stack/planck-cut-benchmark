# R03 environment risk-frame review

Status: planned visual checks; **not a visual pass**. Inspect the actual GitHub beauty frames against the matching source frame, at equal size. Timestamps use `(frame-1)/24`. Geometry/state evidence cannot establish shading, silhouette, occlusion or perceived quality.

| Frame / time | Required source cues and concrete rejection conditions |
|---|---|
| F220 / 9.125 s | Ruined wide interior: faded rose wreck reads oblique side view at left; darker second wreck farther back. Pale layered plaster rubble mixed with timber/metal, dirt concentrated at perimeter, warm dusty roof aperture. Reject hood-facing near car, pink granite rust, uniform copper scrap, or a flat grey floor. S10 has a measured pan/parallax trajectory; compare at F220, not the F224 camera anchor. |
| F255 / 10.583 s | Downward reverse view into front-left corner: closed dark shutter behind kneeling actor, wreck behind/right, physical rubble contact. Reject sky hole, foreground vines through face/body, or car/actor overlap without action logic. Candidate camera: `(1.5,8,3.5)` toward `(-3.7,.5,.8)`, 25 mm; seven sampled actor rays clear, final silhouette still requires inspection. |
| F300 / 12.458 s | Rose car departs through left foreground; blue car is transverse left of center, worker at its screen-right rear end. Right-side engine/tub/window machinery remain. Reject either hood aimed at camera, actor pushing air, or a full car vanishing before its cut. Follow-up states: rose absent306; blue foreground306–307, absent308. |
| F321 / 13.333 s | Lathe already absent320; actor works at slender equipment under the right windows. Flywheel, left low pipe bank and riser remain according to their individual cuts. Reject the old huge/end-on lathe, missing drill before322, or grip in empty space. |
| F335 / 13.917 s | Old near roof remains while rear roof is open; new beams support the worker whose legs hang below beam. Dirty floor still visible. Reject floating hands, standing atop a beam where the action hangs, or complete roof removal one frame early. Actual beam-top Z is4.8 m; root targets beamY9.25. |
| F338 / 14.042 s | Roof fully open; worker crouches/seats on beam with plausible hand/seat support and readable silhouette. Reject gap below seat, beam through head, or tiny unsupported figure. Root targets beamY9.25. Source glare is evaluated separately from native geometry. |
| F341 / 14.167 s | New front ceiling installed, bright open strip still at rear; worker remains readable by rear beam/opening. Reject full closure before343 or ceiling occluding the entire worker. Root targets beamY14.5; ceiling ends atY12.6 during339–342. |
| F461 / 19.167 s | Low shutter reveal: partial opening shows lower bumpers/wheels of both cars, actor grounded at right. Concrete apron and long directional shadows occupy foreground. Reject asphalt/double-yellow road taking lower half, cropped opening, or abrupt camera/door jump. Candidate F461 camera `(-1.2,-5.4276,.65)` toward `(-1.2,1,.65)`, 27 mm. Review446–475 motion. |
| F489 / 20.333 s | Silver GT-R rear three-quarter dominates left foreground; wing, lamps and diffuser readable; gym, bed, desk create spatial depth behind. Pale finished ceiling with dark conduit and slim white lights. Reject dark empty room, clipped chrome-white car, oversized broad reflection patches, or undersized car. Preserve real car dimensions; any reframing is camera work. |
| F574 / 23.875 s | Desk/monitor/speakers/keyboard/stationery near window wall; chair at right, pale clean floor, grid and outdoor context through glazing. Reject giant chair, featureless wall, green empty horizon, clipped monitor/metal highlights. Judge frame size/placement before replacing any accepted desk assets. |
| F588 / 24.458 s | High-five approach, **contact is589**: two profile actors readable at center, cars in middle distance, gym bench and loose weights in foreground. Reject foreground rack masking feet/hand, ungrounded soles, or giant plates substituted for loose weights. Inspect588→589→recoil rather than requiring contact at588. |

## Shared source-camera cues

- S12/S13 use the accepted warehouse-corner fit: position `(-.092986,1.920840,1.584876)`, target `(.213858,11.915374,1.461845)`, lens15.736170 mm. Architectural landmarks were previously fitted; first correct actor/prop contact and native state before disturbing this camera.
- S18 F489 anchor: position `(2.05,4.5,1.75)`, target `(-2.8,18.5,2.10)`, lens20.5 mm. Measured motion moves the near rear-wheel feature roughly(-18,+43)px from476→505 while distant rack/ceiling cues move up/right. A static preview does not validate that motion.
- S22 F574 anchor: position `(1.375831,15.950439,1.375826)`, target `(3.668828,12.768955,.58822)`, lens33 mm. From565→581 the desk foot moves about(+25,-8)px while high window mullion moves(-68,+11)px; opposing depth motion is a useful check.
- S23 uses the prior inside-room correction: position `(-2.599,16.801,1.199)`, target `(3.053183,8.552160,1.296289)`, lens19.071837 mm. Do not revert to the earlier outside-room camera, which exposed floor edges and created rack occlusion.

Source files: `V2/foundation/cameras_v3.py`, `V2/foundation/camera_motion_measurements.json`, `shared/measurements/warehouse_layout.json`, `V2/foundation/film_environment.py`, `V2/foundation/art_v3/film_actors.py`. Reference evidence was inspected from all48 R02 pairs and eight progress boards in the supplied private handoff; reference pixels are not used in native output.

## Review order

1. Confirm exact frame, shot state, camera and intended object before interpreting the image.
2. Check anatomy/contact/occlusion at100% and whole-frame composition at fit-to-view.
3. Compare material values, light hierarchy and depth with source; keep global Standard / Medium High Contrast exposure fixed.
4. Return only concrete differences tied to named objects/source modules. Distinguish a correction from a new hypothesis; do not mark motion validated from a still.
