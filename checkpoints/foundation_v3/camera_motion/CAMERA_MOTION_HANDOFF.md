# Reference camera motion: bounded handoff

No Blender render or scene/source modification was performed. The fixed title, captions, visible actors and monitor content were excluded. These referenceimages are analysis only. Coordinates are native1080×1920, Xright/Ydown; practical patch uncertainty is about1–2px, with additional blend uncertainty atF154.

**All seven shots move.** StaticS07/S19–22 remove observed source motion. S10 forward-only drift misses a large horizontal scan and changing vertical motion. The18m room scale is under review; do not lock metric translation against that assumption.

## Measured begin / middle / end

### S07 · F118–154

| Fixed landmark | Begin (x,y) | Mid (x,y) | End (x,y) | End minus begin |
|---|---:|---:|---:|---:|
|Main roof front corner|(630.6, 527.7)|(636.0, 550.0)|(638.6, 566.2)|(+8.0, +38.5)|
|Left facade base detail|(127.5, 1052.5)|(118.0, 1094.0)|(112.7, 1120.4)|(-14.8, +67.9)|

Forward dolly with upward aim change, slowing toward fade.

Keep F135 anchor; bake118/126/135/140/154. Fit facadebase and roofcorner jointly. F154 is blended and sparse: retain lower confidence, use clean140 trend. The two-view118 solution has camera back and aim down relative135. Hold anchor lens before considering any focal change.

### S10 · F200–248

| Fixed landmark | Begin (x,y) | Mid (x,y) | End (x,y) | End minus begin |
|---|---:|---:|---:|---:|
|Rear machinery flywheel hub|(459.4, 921.7)|(544.0, 914.0)|(611.9, 953.1)|(+152.5, +31.4)|
|Right window divider|(843.0, 789.9)|(954.0, 798.0)|(1042.0, 828.0)|(+199.0, +38.1)|
|Near-right engine corner|(847.3, 1546.9)|(904.0, 1590.0)|(1017.9, 1699.5)|(+170.7, +152.6)|

Horizontal scan and nonlinear vertical movement, with substantial depth parallax.

Use200/212/224/236/248, not forward-only creep. Far-window and near-engine shifts differ strongly. Late two-view pose favors aim sweeping left/up with lateral/down camera displacement. Early200 translation is unstable and has invalid cheirality for some focal hypotheses; do not assign it exact metres. Fixed lens first.

### S18 · F476–505

| Fixed landmark | Begin (x,y) | Mid (x,y) | End (x,y) | End minus begin |
|---|---:|---:|---:|---:|
|GT-R near rear-wheel detail|(612.0, 1394.3)|(604.0, 1414.0)|(594.2, 1436.8)|(-17.8, +42.6)|
|Distant rack upper detail|(688.8, 929.5)|(698.0, 914.0)|(709.6, 895.6)|(+20.8, -33.9)|
|Ceiling lamp end|(881.4, 668.0)|(896.0, 650.0)|(914.3, 627.9)|(+33.0, -40.1)|

Forward/right/up camera move with down-aim compensation.

Preserve F489. Beforemid direction left/down/back; aftermid right/up/forward. At assumed20.5mm, exploratory start/end yaw are+1.02/−1.34deg and downpitch−1.71/+2.24deg relative489. Direction survives±15% focal test; magnitude awaits metric layout. Native near-wheel and far-rack parallax rules out uniform zoom.

### S19 · F506–531

| Fixed landmark | Begin (x,y) | Mid (x,y) | End (x,y) | End minus begin |
|---|---:|---:|---:|---:|
|GT-R front bumper corner|(219.4, 1589.8)|(228.0, 1564.0)|(240.2, 1529.3)|(+20.7, -60.5)|
|Far left ceiling lamp end|(171.7, 605.6)|(174.0, 608.0)|(178.4, 611.9)|(+6.7, +6.3)|
|NSX front bumper detail|(857.0, 1424.2)|(846.0, 1408.0)|(831.1, 1386.2)|(-26.0, -38.0)|

Nearly axial backward dolly, negligible aim rotation.

Preserve F516. Move forward before516 and backward after; nearly linear. Relative translation direction remains axial under±15% focal. Hold21mm first; derive metric translation from actual car-front distance and bumper tracks.

### S20 · F532–548

| Fixed landmark | Begin (x,y) | Mid (x,y) | End (x,y) | End minus begin |
|---|---:|---:|---:|---:|
|Near GT-R bumper detail|(309.8, 1436.4)|(272.0, 1476.0)|(227.7, 1520.4)|(-82.1, +84.0)|
|Rack upper-right corner|(910.4, 638.2)|(910.0, 622.0)|(909.6, 605.7)|(-0.8, -32.5)|
|Dumbbell stand left foot|(128.8, 1136.0)|(116.0, 1128.0)|(102.6, 1120.4)|(-26.2, -15.7)|

Forward/right/up with down-aim compensation; large near-car parallax.

Preserve F540. End direction approximately(+.38right,+.40up,+.83forward); start reverse. Exploratory downpitch before/aftermid−.79/+.82deg at27mm, yaw+.09/−.10deg. Scale by corrected known car/rack depth. Gym-only similarity hides much larger foreground movement.

### S21 · F549–564

| Fixed landmark | Begin (x,y) | Mid (x,y) | End (x,y) | End minus begin |
|---|---:|---:|---:|---:|
|Near bed platform corner|(749.6, 1340.1)|(732.0, 1340.0)|(705.8, 1339.2)|(-43.9, -0.8)|
|Headboard left inner corner|(188.2, 863.4)|(186.0, 862.0)|(183.8, 860.0)|(-4.4, -3.5)|
|Headboard upper-right corner|(617.6, 776.2)|(620.0, 776.0)|(623.5, 775.9)|(+5.9, -0.3)|
|Back wall plaster spot|(356.0, 580.0)|(356.0, 580.0)|(356.2, 580.0)|(+0.2, +0.0)|

Truck/orbit right while panning left, holding headboard/backwall nearly still.

Preserve F555. Nearly lateral displacement; start/end yaw approximately+.75/−1.04deg at24mm. Near bedfoot slides−43.8px, backwall practically0. Use known1.98×2.25m platform to scale. Do not translate dominant2D similarity roll into physical camera roll.

### S22 · F565–581

| Fixed landmark | Begin (x,y) | Mid (x,y) | End (x,y) | End minus begin |
|---|---:|---:|---:|---:|
|Near desk T-foot end|(443.5, 1496.1)|(456.0, 1492.0)|(468.0, 1487.9)|(+24.5, -8.2)|
|High window mullion junction|(910.0, 79.7)|(872.0, 86.0)|(841.7, 90.3)|(-68.3, +10.6)|
|Lower window mullion junction|(784.0, 743.6)|(756.0, 742.0)|(734.5, 740.1)|(-49.6, -3.5)|
|Left speaker upper corner|(110.4, 840.8)|(112.0, 842.0)|(114.4, 843.1)|(+4.0, +2.3)|

Truck/orbit left while panning right; opposite near/far horizontal shifts.

Preserve F574. Start/end yaw approximately−2.47/+1.84deg at33mm. Direction survives±15% focal, exact angle depends on lens. Fit near deskfoot and distant window jointly; keep physical desk/wall dimensions. Do not use one uniform zoom or apparent2Droll.

## Implementation and evidence limits

Use native camera location/rotation keys, fixed focal length initially, and preserve each accepted anchorframe composition. Match at least two depth layers jointly. The apparent scale/roll in dominant2D similarities is not proof of optical zoom or physical camera roll. S10early and S07blendedend poses are explicitly weaker.

Exploratory poses use view axes Xright,Ydown,Zforward and focal multipliers0.85/1.0/1.15 of current reconstruction lenses. Their rotation matrix is new world-to-camera-view rotation relative to the anchor, not Blender Euler axes. At metric anchor median depth D, the exploratory baseline magnitude is D / triangulated_positive_median_depth_in_baseline_units. D must refer to the same landmarks, not an arbitrary18m room. Prefer a known-size car or bed anchor for scale.

Files: `CAMERA_MOTION_MEASUREMENTS.json` contains all five keyframe targets and proposals. `AUTOMATED_LANDMARK_TRACKS.json` preserves correlation/round-trip errors and inputframe hashes. `EXPLORATORY_TWO_VIEW_POSE.json` and the twoPython measurement scripts reproduce the analysis. `S##_NAMED_LANDMARKS_BEGIN_MID_END.jpg` labels selected points on actual sourceimages. Exact camera/layout inputs read are preserved under `snapshots/`.

No original renderer, focal value, physical path or full-shot visualPASS is claimed.
