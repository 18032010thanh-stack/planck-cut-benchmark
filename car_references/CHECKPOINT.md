# Car reference videos — production checkpoint

## Authority and ordered gates

- Repository: `18032010thanh-stack/planck-cut-benchmark`; independent branch `car-references-v1v2-20261213`.
- Preserved Dream House baseline: `36c87bd727e44c91f6d178616a97a6524497be0b` on `dream-house-dual-20261212`.
- All Blender builds/renders use free GitHub Actions. No local/cloud-workspace Blender execution has occurred. Local FFmpeg, image inspection and numerical geometry/colour analysis are postprocessing only.
- No AI imagery, reference footage as materials, or old character beauty frames as new backgrounds. Asset rights distinguish rendered use from public redistribution.
- Required order: V1 environment graphics/motion/full-film QA → V2 environment QA → lock both → V1 A/A+B character foundation → V2 characters → final QA per film → two finals and functional Production Master.

## Actual stage

VIDEO_01_SPECIFICATION: INITIAL_COMPLETE —24shots,623frames,1080x1920,24FPS.
VIDEO_01_ENVIRONMENT_PASS: FALSE.
VIDEO_01_ENV_QA_GRAPHICS: FAIL —actual native canaries still show material/context/vehicle defects.
VIDEO_01_ENV_QA_MOTION: FAIL —first contiguous money clip exposed specific held-pose and transition defects; repairs pending native proof.
VIDEO_01_ENV_QA_FULL_COMPARISON: NOT_STARTED.
VIDEO_02_SPECIFICATION: NOT_STARTED, required ordered gate.
VIDEO_02_ENVIRONMENT_PASS: FALSE.
CHARACTER_STAGE: NOT_STARTED.
VIDEO_01_FINAL_PASS: FALSE.
VIDEO_02_FINAL_PASS: FALSE.

## Current R06B evidence

- Frozen source `ea5cc7c1586baa4715459dcd297b5446faf51124`, run49143039566/attempt1.
- Plan `4fac67edd68a31e8f3ac99c25cc903f27cede73069f312e4c2bc79f6c6af87f4`; request `v01_env_r06b_joint_context_material_canary`.
-27explicitframes,720x1280,CyclesCPU32,3frames/chunk,9parallel,4threads,save/reopen scenes. All33asset hashes verified in preparation.
- At this checkpoint,12PNGs69/82/101/114/150/166/181/210/258/270/300/309 and4job receipts are independently recovered and verified. Jobs for0/28/52 and329/410/438 have since finished; their artifacts still await recovery. Remaining late-film chunks are running. Consult the exact run, not stale counts here.
- `qa/ENV_R06B_PARTIAL_TECHNICAL_AUDIT.json` verifies source/plan/run/attempt,PNG byte/hash/decode/dimensions. Packed-scene save/reopen is receipt evidence; scene ZIP bytes have not been independently downloaded/rehashed.
- Actual native comparisons fail: wrinkled/folded front bumper; palm covers PARK; ridge too bright/featureless; S03 curb/barrier/foliage context; S08 brown sky/white sun disc and early crossfade; bridge smoke forms a high jet; neon window lights/road; coast cloud structure; garage detail; S22 van opaque internal linings.
- Character absence and later dialogue subtitles are excluded from environment quality assessment. These failures do not imply final-character work has begun.

## Isolated front-geometry recovery in this commit

- Actual69/101/150/166 revealed true folded triangles and bad smooth-normal continuity. Edge400–401 changed from6.60deg to148.07deg under the broad nonlinear map. A positive sampled Jacobian had not guaranteed a valid triangulated surface.
- Bounded adaptive refinement was rejected after failing on extreme source sliver triangles. No additional render was spent on that rejected method.
- This commit restores exact licensed source bumper/intake-grille geometry and rebuilds only connected crease-aware bumper normals. B glass, halos, splitter, rims and unrelated panels remain unchanged.
- Vehicle module SHA256 `b0f30526f379da0edf2fec97cea082914913153e27fec705638c8c5c36e0c591`.
- `qa/V01_R06B_FRONT_RECOVERY_CANDIDATE.json` records exact geometry preservation and normal statistics. The source U-shaped mouth/reference rectangular mouth difference remains PENDING; no visual approval follows from numeric proof.
- Request `v01_env_r06b_front_profile_anchor_recovery`: only69/101/270 at the same720x1280/CyclesCPU32 profile,oneframe/chunk,3parallel,20min timeout. Other scene source in this isolated commit is the original R06B baseline, enabling direct before/after comparison. Discover its exact Actions run by this immutable commit and record it next.

### Immediate deterministic setup recovery

- Initial front-only source`b03b2dcbdef5e7b4ccc21e8310ec105dd20f1861`,run49145458509/attempt1 failed all three scene builds before rendering. All three retained logs identify the same lower-bumper-profile guard. No image/scene was produced and no unchanged-source retry was attempted.
- A stale sample target still referred to the abandoned deformed bumper; locked sourcevertex719 was16.9mm from it. The repaired profile now uses11 exact original sourcevertex IDs and a25micrometre provenance check. The original geometry and recovered normals remain unchanged.
- This new source runs only the same69/101/270 proof. Discover its exact run from this commit; do not reuse the failed source identity.

## Prepared next corrections — not included in this isolated recovery

The shared workspace contains pending R06C source, deliberately excluded from the vehicle-only native comparison. Do not attribute it to this commit's images.

- S01/S03 finite terraces/descending city, source-pole anchor and observed transformer layout, lower street barriers/canopies; physical paint/seam geometry clipped to actual terrace bounds; S01 cut-specific warm city haze and coherent sun direction.
- SharedS04/S06 palm moved behind PARK with world-depth clearance; darker metre-scale soil/ridge variation, native erosion channels and roadside wear. MILK disc/backing occlusion correction is in progress.
- S08 separate teal clear sky/orange cloud shader using licensed HDR structure and sparse measured colours; no hard visible solar disc. Crossfade corrected to144..151,clean152; candidate weights from visible phone/UI remnants. Shutter remains.35frame.
- S10six-person poster layout refinement remains a provisional native print; photographicdetail/license-qualified matching asset unresolved.
- S11/S12 garage window/ceiling/door detail, true drill-tip contact, grounded original-wheel held increments, exact tire-surface hand anchors. Joint camera34.026869mm/shift.002399380 avoids body/tire intersections; complete native scene and motion still require review.
- S14 smaller native tower-light patches, balanced5m/f2 depth of field, scoped road material and warm spill.
- S22 van original linings clipped only at observed glass apertures; source interior preserved. Native479/483proof pending.
- Money38persistent notes/UVs with observed holds, varied flat/folded shapes, earlierF387partialbleach and SOLDclearby398. Continuous382..402proof pending.
- Bridge low two-track smoke repair is in progress; no new physical simulation.

## Previous completed technical evidence

- R04:c5622a0fa78ade473f697b9baf5f7dd24d5ff054/run49133805885,28sampleframes. F144same-frame native crossfade recomposition was pixel-exact; that old timing was later found too early. Seeqa/ENV_R04_TECHNICAL_AUDIT.json andENV_R04_FINDINGS.json.
- R05:1ebc4badcd81b0b4366c2b117ac2fb22b752d05f/run49137133288,27frames. Seven money frames recovered separately atba119a6f6272d67d518888e336118db7063e1cd0/run49138342207 after deterministic tessellation-index repair. Sources remain distinct; no mixed-source film acceptance.
- R06component:97bc8f4cb307b4e305076a850ddb0c1ee5f7125d/run49139974291,16frames,allverified. GRAPHICS_FAIL; seeqa/ENV_R06_COMPONENT_TECHNICAL_AUDIT.json.
- R06money:5acc037468141c48304367ee7d4a50d50cfe545a/run49140844298,all21frames382..402,24FPS,.875s,intentionallysilent. Native and reference-left comparison MP4s delivered. Missingholds387→388/393→394/399→400, bleachstart and SOLDtail were actual visual failures. Seeqa/ENV_R06_MONEY_MOTION_TECHNICAL_AUDIT.json andV01_R06_MONEY_MOTION_VISUAL_AUDIT.json.

## Operation, durable state and delivery

- Recover only completed affected artifacts. Match source,plan,run andattempt. Avoid deterministic retries without repair. Poll at meaningful intervals; continue independent authorized work during render.
- A transient shared-workspace capacity error was resolved by moving only this task's reproducible render cache to`/tmp/car_reference_3b41a2ea166a_renders` with the original`renders`path retained as a symlink. No source/reference/other-project files were removed. GitHub artifacts remain authoritative for cache recovery.
- Source video623frames/24FPS=25.958333s; audio26.006349s. Preserve the non-silent48.016ms tail when muxing; no shortest-trim or arbitrary resampling. Signal audit is not a claim of auditory transcript verification.
- GitHub is project memory. Never commit original referenceMP4s, extracted reference images/audio, unrelated cache/logs or unlicensed binaries. Asset downloads use hashed manifest/source/license records.
- Remaining deliverables: both environment MP4s, both finalMP4s, synchronized final comparisonMP4s, large paired-frame boards, QA evidence and functional reusable production assets/source. Split media,scene/source andasset packages; preserve previous DreamHouse master.
- No fabricated similarity percentage. WorkflowSUCCESS,completeframes andnumericgeometrychecks do not establish VISUAL_PASS/MOTION_PASS/FINAL_PASS. Preview delivery does not wait for approval.
