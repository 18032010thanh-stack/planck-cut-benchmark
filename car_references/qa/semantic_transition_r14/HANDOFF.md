# S07 to S08 native semantic editor R14

The previous uniform dissolve left two car silhouettes. The later dense optical-flow experiment was rejected for tearing and weak correspondence. This candidate changes representation: eight actual native car landmarks register the two same-frame GitHub renders into one intermediate image. The companion read-only capture helper projects those landmarks through the real phone screen UV plane for S07 and the actual road camera for S08. It reads no reference pixels.

The renderer explicitly opts in with `s07_semantic_transition_frames`, restricted to frames 144 through 151. Both components retain their normal scene construction, asset checks, saved/reopened scene evidence and SHA-bound PNG receipts. Titles are omitted from the components and applied once after the edit. Existing ordinary uniform transitions remain available outside this explicit request.

The editor interpolates the shared projected landmark positions using the existing transition weights. It solves two boundary-zero thin-plate inverse displacement maps, then resamples only the two native RGB images. A compact analytic spatial dissolve reveals upper and outer areas before the central photographed car. Its centre, radii and delay values are declared editing inferences; they are not recovered source alpha, physical deformation or an image-derived mask.

Every output is a convex bilinear combination of the native component RGB values. Actual map samples must remain inside the image, retain positive Jacobian and avoid extreme compression. These sampled checks are not a continuous injectivity theorem or proof of a good-looking transition. Central-frame landmarks do not integrate the shutter or establish visibility. The phone border, horizon and UI can still warp or dissolve incorrectly despite exact car landmark alignment.

`audit_editor.py` preserves the independent analytic displacement, boundary, RGB, endpoint, monotonic-alpha and invalid-input checks. It also compiles the embedded GitHub driver without running Blender. `PREFLIGHT.json` binds the tested module hashes. No local render or production-image edit is performed by this audit.

The first native request is 145, 147 and 149. Review all three against their exact reference timestamps and the old actual transition; then render 143 through 152 continuously if the still evidence supports the method. A successful render or pure preflight is not visual or motion acceptance. If the actual deformation folds, inspect the observed correspondence and change the representation rather than loosening the guard blindly.

Distribution: the source code and numerical observations can be retained publicly with existing asset attribution. Source-video frames, reference-containing comparison boards and original audio remain private. Only the project's own GitHub Blender images are inputs to the production editor.
