# R13C departure: bounded history correction and motion request

## Status

**Diagnostic candidate; no visual, motion, or ordinary-road physics acceptance.** R13C run `49223444001`, attempt `1`, used commit `40329f3cf9b72c92e68cf6056b5bc34881186468` and plan SHA256 `aaacc029445bc745f2352efb22fdc68d4ad1b72bd66780568a83f2511342888f`. Actual F499/500/515/522/530 PNGs and their native receipts were reviewed against the corresponding source frames. They are 720×1280, 32 samples; none uses the S23 static-pose opt-out.

The native car, four independently phased wheels, original tire surfaces, rear-contact history, road support, and VDB save/reopen checks executed. Maximum reported road support gap at the inspected S23 frames is 2.9802322387695312e−8 m; actual rear tire minimum Z stays between approximately 0.0000159 and 0.0002456 m. These prove the checked geometric/runtime constraints, not photographic or dynamic similarity. Actual source/native pairs and complete receipts remain in the private R13C evidence bundle; reference images are not copied into this repository.

## One known error corrected before the motion clip

The F494.72 smoke seed was clamped to the **future F500** rear-contact positions. Its two world positions were wrong by 0.815767642 and 0.711424813 m. Once the path clamp was removed, the eddy consumer's `max(500, birth − 0.75)` would also have measured a future position as its previous position and reversed the inferred wake direction.

The bounded correction now resolves negative phase through the same S22 launch used by the native car. It retains F495–499 as absolute history samples, without adding releases. Velocity differences use the available past interval with the actual elapsed time. The first finite seed keeps an explicit zero-speed bootstrap because it has no previous stored sample; vehicle speed at that early seed is only about 0.111 m/s. This is a stated initialization approximation, not a reconstructed fluid velocity.

`PREROLL_HISTORY_PROOF.json` records 14 passing pure checks. The whole S22/S23 kinematic path, S23 camera numeric values, and complete S23 deposit vertices/UVs/contact samples are exactly equal to the actual R13C source. Release IDs/times/counts are unchanged. Existing eddy births from F501.65 onward retain their original geometry, tangent, speed and phase. The VDB, native contact, and wheel modules are byte-identical to R13C, including every guard. Global gain remains 3.2; voxel size, release interval, support functions, noise, and dilution formulas are unchanged.

No front emitter was added. The inferred pre-roll near-front tire slides sideways only 0.014264 m, compared with approximately 0.230303 m at each rear tire. This rig does not justify a dense front burnout. A small road-scrub or dust contribution remains a separate hypothesis, requiring source/contact evidence and a fixed smoke budget.

## Required next output: contiguous F492–536

Render **45 distinct native frames, F492 through F536 inclusive, at 24 fps**, using the same 720×1280/32-sample diagnostic profile. Duration is 1.875 seconds. Keep the native wheel, contact, world-volume and packed-resource/reopen checks active. Do not enable static-pose diagnostic flags, duplicate frames, interpolate frames, or skip the camera/crash boundaries.

Suggested independent runner chunks:

| Chunk | Inclusive frames | Count |
|---|---:|---:|
| A | 492–499 | 8 |
| B | 500–508 | 9 |
| C | 509–517 | 9 |
| D | 518–526 | 9 |
| E | 527–536 | 10 |

Assemble in source-frame order with 1/24-second frame spacing. Compare against original frames 492–536 side by side at the same timestamps. This window includes the stationary lead-in, F495 motion onset, F499→500 launch/camera boundary, the complete departure, and the F534 crash boundary.

The first motion review must determine whether the ground contact, wheel travel, rear deposits, finite smoke births and camera cut remain continuous. Separately inspect the timing of the late car/parked-car occlusion and the crash cut. Stop further static-only curve fitting until that motion evidence is available.

## Open quality and physical issues

The native city has the wrong building distribution/heights, white-wall treatment and surface detail. Road asphalt and large palm shadows differ visibly from source. F515/F522 smoke remains broader and softer than the reference's separated wisps. F500 puffs were too faint in R13C. F522 still has measured car-landmark residuals, and late occlusion depends on incorrect parked vehicles/background registration as well as the moving car path. The corrected history alone does not claim to resolve these appearance issues.

Peak launch acceleration remains approximately **53.02 m/s²**, and S23 peak acceleration remains **45.00 m/s²**. Both exceed an ordinary road coupe's plausible acceleration. Lateral tire drift is present, so longitudinal wheel-roll consistency is not a no-slip claim. Joint camera/depth calibration remains uncertain. These risks stay explicit; a successful native render is not acceptance.
