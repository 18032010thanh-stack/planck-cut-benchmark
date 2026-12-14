# R13 currency diagnosis and native diffuse-fill candidate

## Actual observed failure

Actual GitHub R13 run `49221066081`, source commit `2e08be8296743076966b79fed4ead8dcd316d611`, renders F387 and F393 with broad near-black currency faces and a materially different arrangement of notes from the source. The fixed optical node names, exact saved image payloads and native compositor binding now pass technical gates. Those gates do not accept paper appearance or motion.

The source reference was extracted at exact zero-based frames383–400, 24FPS, with MP4 SHA-256 `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`. The original video, crops, feature-flow diagnostics and comparisons remain private. No reference pixels are used in production.

## Confirmed radiance cause

The native currency material uses a shared authored matte studio response:

`illumination = ambient + 1.8 * max(0, dot(face_forward_normal, fixed_key))`

The historical ambient was0.018. The camera-axis correction from R10 is already present and correct. R13 receipts record both facts. The surface is an opaque native emissive matte response, so scene daylight changes are not the cause of these black note faces.

Actual retained EXR samples were decoded with the existing audited null-TRC float32 FFmpeg path. Numerical ray/triangle intersections use the exact source mesh hashes and native receipt matrices, restricted to flat surfaces where shading interpolation does not introduce an unmodelled normal. This confirms331 F387 and359 F393 sampled opaque flat-surface points with key cosine below−0.05, alpha exactly1 and illumination exactly0.018. In other words, the tiny radiance already exists inside the paper before AlphaOver. It is not an alpha edge, missing opacity, black background behind a transparent sheet, or a stale optical-camera axis.

Example F387 pixel720-coordinate(40,20), native note12: raw EXR RGBA approximately(0.0117501,0.0119063,0.00982389,1); actual final PNG RGB(13,13,10). A second sample at(60,20) has RGBA(0.0126484,0.0128670,0.0104477,1), final RGB(15,15,11).

The source F393 dark upper-left paper border ROI(30,285)–(230,302), in1080×1920 coordinates, has display-luma median46.702/255 and10th/90th percentiles32.702/49.1364. Its nearby printed region(45,315)–(240,398) has median36.8464/255. These are observed display pixels, not a claimed inverse lighting calibration.

## Implemented candidate

Only `car_references/video01/currency_studio.py` changes. Ambient becomes0.065; studio schema becomes`V01_CURRENCY_NATIVE_STUDIO_RESPONSE_R03_DIFFUSE_FILL`. The native receipt records the R13 evidence and explicitly remains pending visual/motion QA.

The directional key vector and gain, actual face-forward normals, existing camera-axis correction, verified scan bytes, tint/desaturation, opacity, all trajectories, paper topology/UVs, SOLD, world/exposure and the technically verified optical compositor are unchanged. This is uniform diffuse fill shared by every paper surface. It does not assign brightness per bill or repaint a shadow in screen space. The maximum illumination changes from1.818 to1.865; directional fold shading remains active.

The candidate value is supported by59 actually observed opaque unlit border samples across F387/F393. Applying only the numerical illumination ratio and the existing actual EXR-to-PNG luminance correspondence predicts median border luma46.68 atF387 and46.26 atF393. The earlier considered0.075 predicts51.89/51.55 and is not the chosen value. This is a numerical prior, not a new rendered image or acceptance.

## Bounded validation completed

- Syntax compile and diff whitespace checks pass.
- The existing independent-optics audit passes20 frames F383–402 and12 retained camera checks; maximum camera matrix error3.0198961e−7, projected source roundtrip error1.1937e−11px, and F401/F402 remain clear.
- Exact studio SHA-256: `22c3aa2ce81055c36ebdfc3c149aff69a562d46ee0b35804d6a02ec7a0d331f8`.
- Optical helper SHA remains `c1580369c0223e09386b037290dcc098bc4bba7d057ed9b5da464d1d790f8bd8`.
- Motion SHA remains `fc679164207a8031d7cd041ec6738c32e7af07f352bdb8cf23941b0c0b30417d`; hero-pair SHA remains `327fc80ecf1cb5f3678462eb2d59d91b9dc8c5fb9e8e181b76dde300569c9cf5`.
- No local Blender, render, workflow dispatch, commit or push was performed by this subtask.

## Layout diagnosis and next reconstruction scope

The current native pass preserves the existing authored38-note reconstruction, including24 procedurally perturbed support tracks and the separately fitted physical A/B sheets on IDs2/16. It was designed as a candidate and never demonstrated an exact recovered particle count. Native F387 has37 on-screen mesh objects; F393 has30. These counts are not reference bill-count measurements.

F393's different note locations/coverage are therefore a trajectory, shape and occlusion reconstruction problem, rather than a failure to preserve those tracks in the independent camera. Brightness also changes perceived density, so keep the old geometry for the two lighting canaries and inspect those before combining a pose change.

An independent source-only measurement confirms a dark ONE paper upper-left with visible corners(296,291)±4px and(371,450)±5px; its lower border crosses the left image edge at(0,440)±4px. The last point is a crop intersection, not a physical corner. A dark ONE note below SOLD has visible corners(552,1268)±6px,(616,1381)±6px,(866,1242)±8px; its upper corner is occluded and must not be invented.

Forward/backward feature flow plus homography consensus supports the same latter printed patch atF392→F393:29/36 accepted flow matches, independently24 SIFT inliers, and an actual contour review places it below the F392 SOLD stamp. Longer jumps toF390/F395 yield weak, projectively invalid or repeated-artwork matches and are rejected as identity proof. The bright/eagle folded cluster contains overlapping sheets; a single bbox fit would repeat the earlier A/B identity error. No production trajectory was changed from those uncertain matches.

A useful next motion change needs explicit source-edge/printed-patch continuity for selected note IDs across the12 distinct observed poses, then one persistent physical paper trajectory through F383–400 with the six established holds. Keep the existing A/B physical metric and preserve other notes unless their own visible evidence is being replaced. Do not globally move the cluster, add a compensating overlay, or claim random support-note positions were measured.

## Required native review

First compare F387/F393 lighting canaries with unchanged trajectories. Then review a continuous20-frame F383–402 clip at24FPS against the original at exact timestamps. Check dark ink remains legible, bright paper is not washed out, fold transitions retain form, and F400 fractional alpha/F401 clear remain correct. F383 compact edges and F400 transparency deserve close inspection because the existing separated denoiser can retain small nonzero RGB values at alpha0; the current fix does not alter that native edge path.

No visual, motion, complete QA-round, or90percent similarity pass is claimed.
