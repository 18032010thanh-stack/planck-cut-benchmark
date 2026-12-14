# S24 front shell: two trajectory hypotheses rejected before native rendering

The two bounded numerical methods did not establish a usable trajectory. The source F573 lower-right strip and the large shell that re-enters at F587 remain a same-object hypothesis. Original source pixels, private annotation boards and numerical scratch plots are not production assets.

Both methods retain the exact extracted native geometry (3,331 vertices, 6,105 triangles), current fixed S24 camera and physical scale. They use one ballistic centre of mass with gravity 9.81 m/s² and the working assumption that screen time equals physical time. No old authored late velocity was treated as measured truth. Method1 uses principal-axis constant spin; method2 uses four C1 orientation controls. Both ran once. The normalized objectives differ and cannot be compared as a quality score.

| Check | Method2 evidence | Result |
|---|---|---|
|F573 observed lower-right tip|Nearest-edge RMS15.75 px, but the wrong projected edge/corner enters much too high. Minimum forward vertex depth is only0.0476 m.|Reject semantic correspondence; require actual tip plus incident edges and near-plane-aware geometry.|
|F578 independent temporal holdout|A large upper V-shaped outline is exposed where the source contains no corresponding red shell.|Reject gap visibility.|
|F590 vent/hood orientation|A similar envelope does not place actual vent and kidney semantics on the observed sides.|Outer contour is insufficient.|
|F594/F596|F594 edge RMS63.97 px; clear-region coverage too large. F596 shell projects much too far left.|Reject whole-flight candidate.|

Method2 has a minimum geometry worldZ of0.261 m over568–596 and maximum measured SO(3) angular speed930.3°/s. These numbers describe its inferred path; they do not override the visible failures or prove physical dynamics. Its C1 Euler spline is not a torque-free rigid-body solution. The centre of mass assumes a uniform surface density; actual material masses and thickness are unknown.

The useful change is correspondence, followed by dynamics: identify the physical rear corners, the actual rear-vent boundary and central kidney components; preserve their front/back identity; then derive a shared initial state. Whole-mesh occupancy, rather than a convex envelope, must respect the clear-source gaps. The convex envelope fills real holes and concavities, and a nearest-line distance can be small while the actual corner is wrong. No third run of either rejected objective is justified.

Source F598/606 shows a BMW emblem that is not a discrete exact vertex/asset feature in the locked model. The older `fit_hood_nose.py` BADGE coordinate is a hand-authored proxy, so it can establish a semantic front-side cue but must not be described as a measured native-mesh landmark. A later authored finite-size emblem is a separate detail, with its own provenance.

No candidate was hooked, published or rendered in this check. Existing production, late authored baseline, plate candidate and exact native evidence remain intact. Native appearance and24fps motion acceptance remain open.
