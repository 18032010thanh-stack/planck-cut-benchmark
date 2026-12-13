# V01 R12D — independent native still review

Status: **All eleven requested native frames received and technically verified. No shot, motion, environment-lock or final-video PASS.** This report concerns the actual GitHub candidate, not a local reconstruction of the expected output. Production source was not modified during review.

## Evidence and scope

- GitHub run [49171029282](https://github.com/18032010thanh-stack/planck-cut-benchmark/actions/runs/49171029282), attempt 1; source commit `d9c3174f09a5155bc0b7c9efccef4510b1c3b2be`.
- Requested zero-based frames: **15, 24, 35, 219, 226, 232, 242, 253, 256, 258, 343**. Native candidate settings are **720 × 1280, 24 FPS, Cycles CPU, 32 samples**. These are environment-phase diagnostic images, not the required 1080 × 1920 final videos.
- Reference SHA-256: `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`. Each corresponding reference frame was inspected through Video Tool at its exact `frame / 24` timestamp. Audio was not requested for this still review.
- All received frame and receipt ZIPs match GitHub archive SHA-256 and byte size, pass ZIP CRC and member-path checks, and contain no downloaded `.blend`. Each native PNG decodes correctly, matches its receipt SHA/dimensions/frame, and carries the intended source revision and reference identity. The machine-readable detail is [V01_R12D_NATIVE_RECEIPT_AUDIT.json](V01_R12D_NATIVE_RECEIPT_AUDIT.json).
- R07 comparison evidence is the previously recovered native diagnostic, run 49155049712, source `5e8832ef0be79a2b26655c2430afa34e1ee4218c`, at 432 × 768 and 16 samples. It helps distinguish inherited defects from this candidate's changes; differences in sampling/resolution prevent pixel-quality equivalence claims.

The delivered boards use exact decoded source-frame indices for the requested comparison only. No reference pixels enter production geometry, textures or rendering. The source column is downsampled from 1080 × 1920 to match the 720 × 1280 native column; neither image is warped or colour-corrected. Frame selection, image hashes and layout provenance are in `evidence/r12d/native_review/COMPARISON_BOARD_RECEIPT.json`.

## 1. S02 rear parking view — F15/F24/F35

**Native improvement observed:** the near front wheel now exposes a steered face instead of the inherited nearly edge-on appearance. The car and contact shadows remain grounded in these three sampled images; no obvious wheel/fender penetration or detached wheel is visible. F24/F35 overall car placement is closer to the matching source than the recovered R07 composition.

The actual receipts confirm that the per-wheel physical hook executed. They identify the locked E46 source asset and module SHA `b40b1b446bcf5bfc1a639c4944bd6f9f9faa22fa65fd75986d80f96091c4626d`, with separate Ackermann steer angles and separate rolling distances. Reported native tire-vertex minima across the three frames span **0–1.8793 mm** above the original ground plane. Rear-axle distances are **0, 0.5985656 and 0.8229118 m**; speeds are **1.8746223, 1.1201199 and 0.1003661 m/s**. These receipts demonstrate use of the intended mechanism, not visible no-slip motion across the unsampled intervals.

**Open composition residual:** F15 still presents a noticeably more oblique rear face/plate than the source. This agrees with the previously disclosed physical-fit compromise; it should not be hidden by claiming that the numeric kinematics passed the shot. F24/F35 reduce the framing error but do not eliminate differences in rear body shape, lamp/plate detail or reflections.

**Open inherited appearance residual:** the source's strong localized sunset reflections on the rear glass/deck, restrained small clouds and warm road are not reproduced by the broader pale native sky and flatter reflection pattern. These are material/light/world issues. Altering wheel steering or restoring independent body sliding to compensate would address the wrong cause.

**Decision:** retain the coupled physical mechanism provisionally, with the F15 view residual disclosed. Inspect the complete F15–35 interval at 24 FPS for body yaw versus displacement, visible wheel phase, braking, contact shadows, world parallax and both cuts. Three selected frames cannot pass those tests.

Board: `evidence/r12d/native_review/R12D_S02_REAR_NATIVE_COMPARE.jpg`.

## 2. S11 garage — F219/F226/F232

**Native improvement observed across the three frames:** the nearest clipped ceiling fixture is now a smooth diagonal diffuser, consistent with the source direction and construction. The previous nearly horizontal bar with unsupported repeated louvres is gone. The car remains stationary in the room while the camera receipt records the intended bounded movement from the exact F226 anchor; all three lenses remain 35 mm. The car and fixed ceiling features shift in the source-consistent direction across the sampled endpoints. This does not establish the intermediate timing or smoothness.

**Open P1 visual finding:** the windshield still carries a conspicuous white reflected strip that is not present with comparable strength in the exact source frames. It remains strongly visible at full-strength F226/F232, together with an overly bright hood reflection; it is not explained by F219's fade-in. Changing fixture position improved the visible ceiling geometry but did not completely resolve the reflection. This requires a source-triangle/reflection and light-contribution investigation; the evidence does not justify disabling glass reflections globally. The inherited dirty-paint coverage is also much less pale and broadly abraded than the source.

The F226 authored camera receipt exactly preserves location `(-5.1, -6.1, 1.52)`, target `(0.2, -0.15, 0.92)`, lens 35 mm, roll 0 and shift Y 0. F232 records the intended F231 hold. Both actual receipts report zero fixture-housing ceiling crossings and a horizontal bounce emitter at Z = 2.05 m. These construction checks support the intended fix; they do not validate all surfaces from a still.

**Decision:** preserve the corrected fixture geometry and F226 anchor, but keep the reflection P1 open. The full F219–232, 14-frame sequence at 24 FPS remains necessary for the camera/actor separation, source holds, perceived weight and cut timing.

Board: `evidence/r12d/native_review/R12D_S11_GARAGE_NATIVE_COMPARE.jpg`.

## 3. S12 garage fixture and detached wheel — F242

The nearest fixture now has the source-observed bright diffuser on one side and a separate ribbed side channel. Its angle and visible bounds are substantially closer to the reference. The detached wheel has a clear floor contact and contact shadow in this native image; no obvious gap below the tire is visible.

The wheel receipt records the distance-derived spin `−1.9242376658 rad`, tangent yaw `−0.1844416746 rad`, ground minimum **0 m**, and valid near/far/top original-tire surface hits. The reported ideal planar rolling residual is approximately `1.4e−17 m`. This is a kinematic construction result, not motion or actor-contact acceptance. The receipt honestly leaves native slip verification and collision clearance pending.

The actor is deliberately absent at this environment stage. Therefore no claim is made about hand pressure, knee/foot support, anatomy or tire occlusion by final 2D artwork. F234–246 at real speed must still establish whether the preserved holds, revised wheel phase and tangent yaw look coherent before actor integration.

Board: `evidence/r12d/native_review/R12D_S12_WHEEL_FIXTURE_NATIVE_COMPARE.jpg`.

## 4. S13 bridge — F253/F256/F258

### Observed improvements

The moon now retains surface detail and a warmer tone instead of the R07 clipped white disc. The large white windshield/roof reflection is substantially reduced. F253 does not show a substantial premature smoke curtain. At F256/F258, a lighter veil overlaps the side/cabin, and a denser rear wake remains on the right. This confirms a visible improvement in smoke depth ordering compared with rear-only R07 smoke.

The actual native receipts identify the new rigid pose helper, three real tire histories, one visible volume and MAX-envelope aggregation. There is no need to infer implementation solely from the final pixels. The helper and receipts still explicitly report `visual_pass: false` and `motion_pass: false`.

### P1: road illumination is now substantially too low

At F253, before a large plume develops, the unoccluded foreground is much darker than the source. The same problem persists at F256/F258. This is separate from smoke density and cannot be solved by weakening the plume. The F253 display fade receipt is **1.0**, so the candidate is not simply being reviewed during a planned fade.

The following median display-sRGB8 values use 2% × 2% unwarped patches at normalized image coordinates. They describe the visible difference only; they are not linear radiance, inferred albedo or a similarity score.

| F253 patch centre (x, y) | Source RGB | R07 RGB | R12D RGB |
|---|---|---|---|
| (0.20, 0.62) | (101, 101, 92) | (99, 103, 110) | (34, 32, 28) |
| (0.50, 0.70) | (75, 75, 68) | (81, 85, 93) | (25, 24, 23) |
| (0.50, 0.82) | (60, 62, 57) | (66, 70, 77) | (21, 21, 20) |

R07 was too blue and often too bright toward the right, but it retained the source's readable road plane. R12D removes too much of that visibility. The evidence points to the changed lighting contribution/direction as the next bounded investigation because the candidate declares the deck, camera and global exposure unchanged. It does not determine the exact replacement light parameters. Preserve the successful reflection correction while recovering a plausible diffuse road contribution; do not increase global exposure without reviewing the moon, lamps, car, smoke and sky together.

All 36 sampled road patches per version/frame set are preserved in `evidence/r12d/native_review/R12D_S13_ROAD_PATCHES.json` and embedded in the public receipt audit.

### Other open visual limits

The inherited left wall and bridge portal have visibly different projected height/beam composition from the source. In particular, the native left parapet/roof outline occupies a much lower portion of the sky and has become a nearly black block under the new lighting. The exact fog-lamp fit does not validate these background silhouettes.

Likewise, the source and retained licensed car have different bumper/wheel/body proportions. At F256 the rear-side extent is shorter in the native view, while the foreground lamp positions are closer. At F258 the front silhouette remains different despite the lamp fit. These need full-car review; fitting two lamp points cannot certify a whole rigid vehicle pose.

The new smoke is softer and correctly layered, but the right wake still reads as a broad continuous veil with less obvious broken internal structure than the source. This is a residual morphology concern, not a reason to rebuild the tire history. Evaluate the complete 13-frame sequence before deciding whether it is a persistent curtain or a short-lived phase of the plume. Do not use its opacity to conceal the independently dark road or wall.

**Decision:** S13 is not ready to lock. The road illumination P1 is definite from actual images. Preserve the corrected reflection/depth mechanism while investigating the road response. Inspect F249–261 at 24 FPS for the continued turn, front-wheel sliding, onset around F254, rising veil, rear-wake breakup, fade and final pose.

Board: `evidence/r12d/native_review/R12D_S13_BRIDGE_NATIVE_COMPARE.jpg`.

## 5. S17 ground/context — F343

No obvious car-floating defect is visible in the native F343. The wheel contact/shadow and near parking mark appear attached to the ground. The actual context receipt reports the corrected palm locator at depth 26 m, complete native trunk-base extent **25.1633524–26.1765564 m**, zero locator/surface gap, and parking-paint cutoff depth **17.82 m** before the curb. These are the intended corrections from the independent ground audit.

The far palm base is small and near the right image boundary, so this single view does not independently validate every concealed base-ring vertex. The native receipt, prior geometry audit and visible image must remain separate evidence types.

The skyline still reads as repeated simplified dark towers; the reference has more varied roofs, facades and an urban midground. The left tree and right palm/foliage silhouettes differ markedly from the reference, and the native warm light/reflection distribution differs. These are open visual-context issues even though the definite floating-locator and painting-across-the-drop errors have been corrected in source.

**Decision:** keep the ground-contact correction; do not call the environment locked. F354/F356/F360 and the continuous F335–392 span are required to check camera stop, ground parallax, phone rise and same-frame screen capture.

Board: `evidence/r12d/native_review/R12D_S17_GROUND_NATIVE_COMPARE.jpg`.

## Next actions and acceptance limits

1. Investigate the remaining S11 windshield/hood reflection with the complete F219/F226/F232 native evidence; preserve the improved fixture geometry and exact F226 camera anchor.
2. Investigate S13 road illumination without altering tire histories or undoing the corrected windshield response. Review the inherited portal/wall silhouettes as a separate context problem.
3. Use the current complete diagnostic sequence when available to inspect S02 F15–35, S11 F219–232, S12 F234–246 and S13 F249–261 at 24 FPS. Keep all known residuals open until that review.
4. Preserve already corrected native contact mechanisms while resolving appearance and camera/world residuals. Final actors, their support/contact/occlusion, full-resolution rendering, audio and comprehensive final QA are outside this sparse environment-canary evidence.

No source edit, Git commit, workflow dispatch, local Blender render or `.blend` download was performed by this reviewer. Runner scene-reopen receipts are recorded as runner evidence only; they are not described as an independent local reopening. No 90% similarity claim or final-video acceptance follows from this report.
