# A+B joints to actual environment meshes

Status: **native geometry inspection, not visual or motion approval**. Official Blender4.3.2 built the current full S12 and S13 shots without rendering. All requested frames were evaluated after their native keys. Grips were compared with evaluated visible mesh triangles in world space using BVH nearest-surface queries and camera rays. This is not a comparison with hand-authored prop anchors or only a tabletop height.

Reproduction: `audit/inspect_r03_actor_contacts.py`. Evidence: `audit/evidence/r03/RISK01_ACTOR_ACTUAL_MESH_CONTACTS.json`, including exact source hashes, world joint coordinates, camera coordinates, nearest mesh points and projections. F335 belongs to S12 in the shot table, while its character state is named S13_BEAM.

| Frame | Intended contact | Measured result | Interpretation / next visual check |
|---|---|---|---|
|299|Near engine/base, despite historical state name near_wreck|Grip-to-mesh0.363/0.294 m; nearest-point image gaps23.2/13.9px. Both grip rays intersect engine, but mesh lies0.533/0.466 m farther from camera.|Correct interaction semantics are engine work. A depth separation is real; inspect whether actual hands visibly work in empty air. No car relocation should be inferred from the old state label.|
|300|Blue rear wreck|Grip gaps0.666/0.656 m; nearest-point image gaps12.4/9.7px. Both grip rays overlap car, but first car surfaces lie0.785/0.667 m beyond hands.|Screen overlap has not established physical pushing. Treat as contact risk when actual frame arrives; the source worker pushes the car from its screen-right rear end.|
|305|Rose near wreck|Grip gaps0.075/0.029 m; nearest-point image gaps22.8/9.2px. Both grip rays overlap car.|Much closer than F300; hand contour and cropping may account for part of remaining center-anchor gap. Check actual palms rather than moving the car based on landmark center alone.|
|311|Metal tub/cover|Grip gaps0.059/0.093 m; nearest-point image gaps0.5/1.4px. Tub surfaces precede hand anchors along ray by0.066/0.100 m.|Projected contact is close. Inspect actual hand occlusion and body/tub overlap; do not treat these hand-center distances as an automatic failure.|
|321|Slender window equipment base|Grip gaps2.192/2.157 m; nearest-point image gaps20.9/17.6px. Neither grip ray intersects machine.|Highest grounded interaction risk. Current equipment staging is too deep relative to the source's low base and fixed kneeling body. Correct physical staging before distorting anatomy.|
|335|Both hands on beamY9.25, topZ4.8|Support gap<0.001 mm; both hand gaps1.02/1.05 mm.|Actual restored beam contact established. Near damaged roof occludes sampled head ray by1.05 m; compare whether the source also hides that head at this instant.|
|338|Seat on beamY9.25|Seat gap<0.001 mm; head/chest/hip/wrist rays clear roof and beams.|Hands are0.33–0.35 m above beam, consistent with the authored seated action rather than hand-supported hanging. Actual silhouette still requires inspection.|
|341|Seat on beamY14.5|Seat gap<0.001 mm. Chest/hip/wrist rays clear; head ray hits newly installed front ceiling2.94 m before head.|Head occlusion is a specific risk in the real geometry. Inspect source and candidate silhouette before deciding whether roof extent, body scale or seat position needs adjustment.|
|343|Hanging support on beamY14.5|Grip/support gap<0.001 mm.|Physical support position established. Hand/beam occlusion and readability remain visual gates.|

## F321 exact evidence and correction priority

Current actor grips are `(1.814039,7.371623,.406243)` and `(1.916940,7.368293,.392374)`m. The sole anchor is `(1.726477,7.369372,.005)`m; the two construction feet are `(1.474595,7.377314,.021948)` and `(2.006440,7.361880,.094592)`m. These remain consistent with a low kneel on the floor.

The closest actual surface to both hands is the base corner of `V4 window_equipment sourced body.002` at `(2.643698,9.379217,.110529)`m, projecting to `(817.905,1114.313)`px at1080×1920. Grips project to `(803.804,1129.693)` and `(819.448,1131.851)`px. The measured nearest surface is the low base, not the table.

The candidate environment change moved the whole window-equipment root from R02 XY `(2.60960,8.17675)` to `(3.02,9.90)` and reduced its scale from1.097 to.88. Its current base is too far back for the retained source-space foot/knee placement. After first-image inspection, the least invasive physical correction is to move this equipment toward its prior source-aligned XY, then evaluate the true base contact while retaining the smaller machine scale if the silhouette supports it. The final XY/yaw must be validated against the real image; the prior XY is a starting hypothesis, not a numeric pass.

Preserve the grounded actor and uniform proportions. If the lower-base action still needs a different wrist height or reach, author that actual kneeling pose rather than stretching an arm or floating the figure. Keep equipment first-absent322 unchanged.

## Limits and reusable conclusions

All grounded samples retain a sole anchor atZ.005 m. This tests the designated contact point; it does not prove that every curved shoe or knee contour is clear of the floor. Beam placement names the original hidden beam, while its visible restored copy has identical geometry. The inspection explicitly tests the visible restored beam.

No source scene edits were made in response to this report. The contact risks are candidates for correction after inspecting the first actual GitHub images. Projected overlap alone is insufficient for physical support, and a nearest-surface gap from a palm center is not automatically the gap from the hand's visible outline.
