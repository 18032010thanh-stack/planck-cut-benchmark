# S16 incident source R17

AE restored density columns but the view-dependent clear-sky multiplication still limited clouds to grey/beige. This candidate replaces only the lower-cloud source socket with bounded neutral incident radiance.

The boundary2.1 is the existing daylight reference level, with the retained0.20 lower boundary. This is an explicit modelling assumption, not measured radiometry. The existing material light moment, density, seed, paths, time law, opacity, clear sky, cirrus, halo, actual lights, ground and camera are unchanged. Existing316–329 dusk interpolation is retained; no new frame keys.

`INTEGRATION.patch` adds the helper AFTER `_camera` construction and `view_layer.update()`, and clears its scene diagnostic on each new frame. The existing radiance build is earlier than camera construction and is not a valid hook position. Root caught this ordering defect before native dispatch and applied the corrected hook; the helper and strict camera guard are unchanged. Pure audit passes; actual GitHub Blender and source visual evaluation remain required. Native F309 is the next worst-case canary. F316 remains a holdout; do not infer motion from the still. The strict glare10 guard is retained, with conservative bound9.785089917607213. No density sweep.
