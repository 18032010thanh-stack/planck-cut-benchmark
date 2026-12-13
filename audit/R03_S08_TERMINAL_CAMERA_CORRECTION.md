# R03 — S08 terminal camera correction

Status: build-only draft. Aesthetic and motion acceptance requires the consolidated GitHub production render.

## Actual evidence and root cause

Direct exact-frame comparison of source180–184 and the current GitHub finished S08 shows a held frontal character while a nearby gray crossing post sweeps right and a distant wooden pole moves left over181–184. The current S08 camera is static throughout this phase. The inherited traffic signal is too close in depth to the distant pole for the observed opposing parallax. Reference positions are observations; metric camera values below are reconstruction hypotheses, not recovered source camera data.

## Bounded implementation

Keep the accepted155–180 camera, character artwork, lens42, focus3.15m, aperture1.4 and all other shots. Add a held camera/actor guard at180.5 and four lateral/yaw camera keys at181–184. Use the existing far utility pole and a newly authored static close crossing post at4m camera depth, behind the existing3.15m character plane. Its grounded curb/road corner joins the retained road. The new crossing assembly is hidden outside the terminal phase so it cannot change previously accepted frames or auxiliary plates. No reference-image pixels or new third-party assets enter the render.

Near-post projected x at1080width is approximately -120,15,114,255,363 for180–184; far-pole displacement is0,-15,-33,-66,-99px. The character retains its accepted screen anchors. The source's original exact post model, absolute camera pose and lens are not claimed.

## Preservation and verification

Build-only baseline versus draft checks establish unchanged visible geometry, camera matrices and actor projections for155–180, including180.225. All29 actual auxiliary setup contexts are unchanged: hero141–161, cleanpark155, warehouse155–161. All four rendered integer camera keys preserve character projections within0.000576px and no sampled actor contour is hidden by new geometry. S08 motion blur is disabled in both sources. Small subframe interpolation differences are explicitly diagnostic and are not passed off as rendered frames.

The remaining actual GitHub check must judge181–184 at speed: no screen-bound actor drift; coherent near/far parallax; post remains behind the character; road/curb does not pop implausibly; cut184→185 stays synchronized. If the actual clip fails these visible criteria, it remains a material issue despite the native measurements.

## Source and reuse

Changes are limited to camera_spec/install_camera, the S08 actor guard in build_v3, and build_s08_terminal_crossing/build_park in film_environment. Character and environment agents edit separate portions of the latter two files; integrate deliberately. No dependency is added. Only181–184 are in this camera repair render scope. Reports and reproduction helpers are underqa/r03; raw build results are retained with hash manifests.
