# Environment changes after actual R03 risk01 images

Status: current implementation candidate; actual second-risk render is required. No local image rendering was used. Official Blender4.3.2 evaluated native geometry, materials, keys and contacts.

## Evidence and implemented changes

| Actual frame / cause | Targeted correction | Native verification / remaining gate |
|---|---|---|
|F36: right cottage plot becomes an empty pale-green horizon; no foliage shadows on visible road. S03 reuses the mansion's context while still showing the smaller cottage.|Retain accepted houses and animation. Add the old side driveway and rear property fence behind both houses; move existing right neighbor/birch into the visible lot. Reuse one previously off-screen birch at the near pavement edge. Opening-only sun direction becomes(-4,+5,-10) with.09rad angular softness; residential asphalt keeps its photographic aggregate with lighter weathered grey values.|Three sampled empty-horizon pixels now hit the rear fence; lower samples hit the driveway, bounded lawn or sidewalk.12/16 sampled visible ground rays meet real shadow-casting geometry. Alpha/soft shadow quality remains an image gate.|
|F321: actor works in front of a narrow pillar drill whose11cm foot cannot represent the reference's tall cast base and low drive housing.|Restore equipment XY near the prior layout, preserve the licensed head/column, author the missing stepped cast cabinet, low cylindrical drive housing and open upright bracing. Parent every new part to the existing equipment root and its removal group.|Current unchanged grips are1.00/2.45mm from actual drive-casing mesh, projected gaps.055/.178px. All window-equipment mesh parts disappear at322. Character's separate new kneeling-leg drawing still needs its final placement/contact check.|
|F338/F341: near beam too thin; F341 front ceiling incorrectly extends through the middle bay and hides the head.|Only theY9.25 cross-beam changes from.30 to.55m vertical depth; topZ4.8, centerY and.30m fore/aft depth remain. Front ceiling ends at the actualY9.25 beam during339–342, then closes343.|Center beam section projects77.6px, compared with roughly80px in the private source. Old12.6m slab edge projectedy696px and intercepted the head ray; corrected9.25m edge projectsy579px and clears it. Root authored a separate rear-beam sitting pose.|
|F461: near wide camera made cars too small and exposed road/red curb/white stripes.|Root restored the prior telephoto camera. Extend the real existing concrete approach to17.5m and move the actual road, markings, curb and opposite verge behind that camera. Keep one narrow concrete expansion seam; retain a real edge tree for directional shadow.|All seven sampled foreground rays hit the continuous concrete approach with the restored80mm camera. Actual car scale/composition and shadow appearance require the second render.|
|F574: intact panes show bright white geometric shapes.|Exclude nonphysical area-light sky/daylight/fill proxies from camera, glossy and transmission rays. Keep their illumination and all physical pendant lights. Do not cut or replace the intact glass.|Official4.3.2 supports these object ray flags. Native visibility records confirm the setting; the new image must establish whether the white shapes were caused by these proxies.|
|F588: near loaded dumbbell-rack post hides feet.|Integrate root's `stage_highfive_foreground(gym)` only forS23 after the shared room contents are built.|The helper moves the intact loaded rack and existing loose floor weights. Root owns its measured clearance evidence; other finished-room shots keep their layout.|
|F255: shutter and actor occlusion fixed, but the car remained in the lower foreground and the new closed shutter made the front corner too dark.|Separate S11 reverse staging only: pink car(-2.3,2.8,.12), yaw3.1; camera(1.5,8,4.45) toward(-1.5,.5,-1.15),25mm, coordinated with root. Add local incident sky light at the nearest real window aperture, keeping exposure fixed.|Actual car mesh projects to[561,663,1193,1223]px, in the source's upper-right region, and six sampled actor rays remain clear. The actor still binds to the actual rubble. S10/S12 initial car positions stay unchanged.|
|F300/F305: the correct new profile hands did not meet the existing car staging.|Solve rigid whole-car XY/yaw against the actual two grip points, leaving both drawings and floor height intact. Blue car during300–305 becomes(-1.45,8.55,.025),yaw-.75; near rose car becomes(-2.25,2.8,.025),yaw-.025.|Blue rear-quarter gaps6.0/8.8mm, entire carX[-3.917,.548]m within the walls and heading diagonally toward the front-left exit. Rose rear-body gaps18.5/14.5mm. No collapsed arms or stretched car geometry.|

## Preserved

F220's improved near-car angle and restrained rust remain unchanged. Global Standard / Medium High Contrast, exposure and the accepted F489/F574 diffuse lighting levels remain fixed. Cleanup-removal frames, main house geometry, warehouse camera corner fit, source asset topology/UVs and V1 are retained.

## Evidence files

- `audit/evidence/r03/RISK02_ENVIRONMENT_GEOMETRY.json`: evaluated F321 work-surface contact/removal, F36 physical background/shadow-ray evidence, initial S11 staging hypotheses and F461 concrete-foreground rays.
- `audit/evidence/r03/STAGING_CANDIDATES_F321_F341.json`: prior-XY machine comparison, ceiling-boundary projection and near-beam section alternatives.
- `audit/evidence/r03/ACTOR_ACTUAL_MESH_CONTACTS.json`: most recent joint-to-mesh inspection; this filename follows the current candidate.
- `audit/evidence/r03/RISK01_ACTOR_ACTUAL_MESH_CONTACTS.json`: preserved first-candidate measurements, including the old2.19m F321 gap.
- `audit/evidence/r03/CAR_STAGING_NATIVE_CANDIDATES.json`: rigid whole-car staging solutions for F300/F305 and the separate S11 reverse-view hypothesis.

These reports establish geometry and state facts. They do not label stills or motion as visually approved.

## Final native check before the second-risk freeze

The last official Blender run completed in36.28seconds after the solved car staging and the new `kneelright` drawing were integrated. Every embedded source hash still matched the working files after the run.

| Frame | Actual current grip/support gaps |
|---|---|
|300|6.03 /8.82mm to the blue car rear-quarter surface.|
|305|18.48 /14.48mm to the rose car rear body; both independently drawn hand positions retained.|
|308|4.64 /5.27mm to the real flywheel spoke.|
|321|19.18 /15.66mm to the source-observed drive casing after the new grounded kneeling-leg variant changed the drawing bounds slightly. The earlier unchanged-leg candidate was1.00 /2.45mm; use the current figures when reviewing the second render.|
|341|Seat support0.77mm; hands13.68 /15.59mm to the actual rear beam. Head, chest, hip and both wrist rays are clear of roof/beam occlusion.|

No shape stretching or local renders were used to obtain these checks. Remaining approval is visual and temporal comparison of the actual GitHub output.
