# U currency construction recovery

U native run 49193019438 / source d72aa1185fa60848e5827e0f866268893887559b built six independent return/cabin frames. Seven active currency frames failed exact native geometry verification; clear frames401/402 failed receipt identity. No FX pixels were produced by this construction audit.

The existing money builder uses `Camera.view_frame(scene)` through `currency_motion._camera_gate`. Blender4.3.2 computes these corners in float32, then Python divides the returned components. The verifier used ideal double-precision18/lens instead. The pinned C arithmetic reproduced in PURE_REPRODUCTION changes the float32 vertex hash of every active note in the nine-frame recovery scope, while ordinary pose rounding remains inside the existing limits. This is a cause supported by source and a numeric reproduction; actual gate confirmation still requires GitHub Blender.

R02 measures the unchanged builder gate, independently checks it against the already-verified36mm vertical camera optics within four binary32 ULPs, then retains exact mesh SHA/face/UV and unchanged pose guards. This bound applies only to optical scalar roundoff. Geometry checks are not relaxed. Failure reports now identify the failed field and note.

The second error is reproduced directly: inherited location/target tuples become lists when the scene property is serialized to JSON. `source_optics` now returns canonical lists before storage; all20 source frames round-trip exactly.

The native recovery requests only383,387,390,392,393,394,400,401,402 and verifies retained U receipts for343,356,382,410,456,466. Capture, alpha/color, packed image/compositor persistence, visual quality and motion remain untested by this build-only run.

Primary source: https://github.com/blender/blender/blob/v4.3.2/source/blender/blenkernel/intern/camera.cc (`BKE_camera_view_frame_ex`, `BKE_camera_view_frame`).
