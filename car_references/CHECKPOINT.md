# Car reference videos — current production checkpoint

## Authority and required order

- Repository `18032010thanh-stack/planck-cut-benchmark`, isolated branch `car-references-v1v2-20261213`.
- Preserve Dream House branch `dream-house-dual-20261212`, baseline `36c87bd727e44c91f6d178616a97a6524497be0b`.
- All Blender builds, opening/reopening and renders occur on free GitHub Actions CPU runners. No local Blender execution. Local FFmpeg/Pillow/numerical work is analysis and postprocessing only.
- No AI imagery, reference pixels as textures or old character beauty frames as backgrounds. Use the locked manifest and public redistribution rights, separately from video-use rights.
- Required sequence: V1 specification → complete V1 environment and three QA rounds → V2 specification/environment/three QA rounds → lock both environments → V1 characters and difficult-pose validation → V2 characters → three final QA rounds for each → both finals and reusable Production Master.
- Previews are evidence, never approval pauses. Continue authorized work; do not claim passes from GitHub SUCCESS or numerical geometry alone.

## Actual acceptance state

| Gate | Actual status |
|---|---|
| V1 specification | Initial complete: 24 shots, 623 frames, 1080×1920, 24 FPS |
| V1 environment | **NOT PASS**; visual and interaction defects remain |
| V1 graphics QA | FAIL on observed canaries; repairs ongoing |
| V1 motion QA | Full 623-frame diagnostic running; 560 frames0–559 independently verified at20:31UTC, more crash frames received afterward; no motion pass |
| V1 full synchronized comparison QA | Not performed |
| V2 specification and environment | Not started; ordered gate |
| Character production | Not started |
| V1 / V2 final | Neither exists or passes |

The current work is still V1 environment. Missing actors and dialogue subtitles are excluded from environment image evaluation.

## Immediate next execution

1. Continue the already-dispatched coherent full 623-frame **432×768 / Cycles 16 / 4 CPU** motion diagnostic, all 24 shots at 24 FPS. New S23 resource lifecycle now passes; measured total time is about 67–71 seconds on its two canary frames. Update the provisional chunks from those actual totals.
2. Recover explicit source/run/attempt/plan-matched frames and receipts as jobs finish. Handle failed jobs independently; do not wait for an entire batch to discover deterministic errors.
3. Assemble with `infra/assemble_video.py`, retaining all original AAC packets. Produce native and synchronized side-by-side movies. This reduced-resolution diagnostic cannot satisfy the requested environment deliverable or be reused as 1080 production images.
4. Review the whole movie at real speed, then the actual risk intervals below. Group root-cause corrections; avoid another long sequence of isolated still-only edits.
5. Correct the environment, produce full 1080×1920 V1 environment, and complete graphics, motion and full-film QA before marking `VIDEO_01_ENVIRONMENT_PASS` or starting V2.

## Full-motion request frozen for dispatch

- Request `v01_env_motion_all623_432x768_s16_r01`: exactly frames0–622 once,64 ordered jobs,8parallel,432×768/Cycles16/4CPU.
- S23 has four chunks500–508,509–517,518–525,526–533;30min each,130s/frame reservation based on measured67–71s totals with headroom. Other ranges retain their scoped measured or explicitly unmeasured budgets.
- Source geometry/material/animation are unchanged from the verified E sidecar source; this commit changes only the request and evidence. The existing S16 and new phone candidates are not included.
- Timing model9.22–15.14 aggregate runner-hours /1.20–1.97h at eight ideal slots excludes queue/contention and preimpact uncertainties; it is not an ETA. See `qa/V01_FULL_ENV_MOTION_EXECUTION_BUDGET.json`.
- Dispatched source `5e8832ef0be79a2b26655c2430afa34e1ee4218c`, run `49155049712`, attempt1. Immutable plan `b27740dbb1c9cc816f0c1d969aecc80c060f0d67d8ca87e46cf60f7a6fcb084a`. Plan/assets plus58render jobs succeeded at20:33:52UTC;6render jobs active, no queued jobs or failures.560frames0–559 independently verified at20:31UTC; additional crash chunks received afterward, final23frames still awaited at the last retrieval. No image or motion acceptance follows from success.

## R08 integrated candidate and next native canary

- Request `v01_env_r08_physical_phone_paint_yaris_canary`:13frames66/67/68/69/82/94/95/96/101/114/210/329/530;720×1280/Cycles32/4CPU;7scopedjobs,3parallel. Dispatched source `3bb9c6d3498040c9a1e2294ca225a629f9142bdf`, run `49157279675`, attempt1. All9jobs succeeded. Immutable plan `349c74c75033b66d1c4b7e6a364adf43049edafee1b0669dacef84fd296de24c`; all13native images and source/run/attempt/profile/PNGhash receipts independently verified. This is TECHNICAL_FRAMES_PASS_ONLY, not VISUAL_PASS.
- Integrated shared20cm physicalphone;S04/S06 coupled camera/fixedworld context;S05nativeEXR rear-lens capture;S03upright pose switches at67;S05lowers95→96. No character art. S04end94 andS06registryaliases corrected beforedispatch.
- Integrated hiddenS16surface/ground guides, dirtyhoodregionalR03shader andCCBYGRYaris approachingcar candidate. ExistingfullR07run remains pinnedto5e8832e and does not contain these changes.
- Yaris codec retains7decodedimagepixel hashes andallgeometry/UV/normalbuffers. OfficialUbuntu systemPillow handlesWebP. Newcachekey includesconverter;no source-referencepixels. Native530 original mesh/UV/normal/wheel partitions and packed/reopened images verified. Its silver body/brown glass remain visually wrong; R09 material-only R02 is under test. ASSET_READY still not granted.
- Rootcaught/fixed newYaris`normals_set_custom` typo to Blender4.3`normals_split_custom_set`; guards unchanged.
- `qa/V01_R08_INTEGRATION_PREFLIGHT.json` pins exact integratedmodules. Candidates remainNOT_PASS. BaselineR07stillhasphone/paint/smoke/context defects; newsource must prove improvement.
- ActualR07S03–S06review confirms cuts70/95/108 andonset63, finds67/68pose lag; see`qa/V01_R07_S03_S06_ACTUAL_MOTION_QA.json`.
- S01/S02 coupled tracking/context and S09/S10 single-key physical lighting were included in R09. Read the newer actual-native findings below; no whole environment pass.

## R09 integrated native canary and actual findings

- Request `v01_env_r09_tracking_context_light_currency_canary`:18frames0/7/14/15/28/35/82/94/114/188/195/202/210/336/390/396/399/530,720×1280/Cycles32/4CPU,10jobs,3parallel. Dispatched source `61427098445c1b1edf5c399a6b5a7dce2482c44e`, run `49159417878`, attempt1; immutable plan `db502ba473311c451730f95a05e08925b32e5a9c0e32dca4b0f4e5c0d8c30fac`. Plan/assets and8render jobs successful at20:33:52UTC;2render jobs still active (396/399 and530). Exact25file frozen snapshot recorded separately. Fifteen actual images viewed; `qa/V01_R09_ACTUAL_NATIVE_REVIEW.json` records improvements and failures.
- S01 coupled rigidcar/camera motion preserves F0 and nativebody/pivots, with separate perwheel rolling/steering. Steering20–47degrees and groundtip residual31px require actualcanary/motion review.
- S02 groundedworld/camera/vehicle candidate replaces oldfixed35mm context;14.711mm is an inference. Nativepostfloor andtwo-viewdepth retained, secondarymodel/plate residuals and.358m lateraltravel unresolved until nativeproof.
- S04/S06 sharedroad now levelZ0 with layeredcurbs/verge; fixedphone/camera/sign/contact functions preserved. Actual82/94/114 confirm removal of the large gray ramp/wall. Far buildings, vegetation, signs, paving and lighting still differ.
- S09/S10 onephysicalkey branch removes redundant HDR/Nishitasuns, retains originalcamera sky and exposure. Actual188/195/202/210 reviewed: paint/optics less silver, shadow direction improved, but S10 is too neutral/dark and still lacks the source dirty edge detail and photographic poster. F188 display fade independently confirmed.
- Currency studio response andselectedtwofoldfamilies preserve38IDs, allsixholds, opacity, SOLD andsamebeautyCryptomatte. Originaltwo-sidedverifiedscans retained. Actual390 is a severe nearly-black-paper regression. Primary Blender4.3.2 source confirms a missing camera-axis conversion; R10 corrects that root cause. No image/motionpass.
- YarisR02changes only paint/glass/DRLsource-atlas materials; geometry/path/UV/wheels preserved. GeneratedlicensedatlasDRLmask addsonepackedimage,8expected; native530stillrequired.
- Montagefade correction: sourceS09fiveframe opening, S10immediate, S17eightframe opening. Nativebeautyexposurefade now1; GitHubdisplayRGBscalar precedes independenttitle.29nontrivialframes,15explicitblackframes unchanged. Pixelprobe on an existingnativePNG is exact tofloor(uint8*alpha), not a newBlender render. Actual188/202/336 now match the intended onset/fade schedule; no broad visual pass.
- CompleteR07F382–402 andF264–474 synchronizedexcerpts reviewed withVideoTool at12FPS/1FPS respectively; broader continuousmotionquality remainspending. Cabinmulti-frameaudit confirms an absentroundedoverheadhousing/arm plus separatevisor; identityasrearviewmirror remainsinference. The bounded cabin helper is frozen for R10, not included in R09.

## R10 scoped corrections frozen for native dispatch

- Request `v01_env_r10_day_cabin_smoke_currency_axis_canary`:15frames279/285/288/290/390/396/399/410/432/456/515/522/530/572/606;720×1280/Cycles32/4CPU;9jobs,4parallel. Commit/run/immutable plan are pending at this snapshot. No claim that this candidate has rendered.
- Currency: nativeR09F390 exposed black paper. Blender4.3.2 Cycles camera conversion flips camera Z. One explicit `(1,1,-1)` normal conversion now reconciles shader camera and the Blender camera-local key. No pose, UV, scans, ID, opacity, SOLD or masking changes. See `qa/V01_R09_CURRENCY_NATIVE_AXIS_ROOT_CAUSE.json`.
- S15: exactF285 camera retained; small source-supported drift replaces a static camera. The failed absolute refit is rejected; static windshield/model perspective remains unresolved.
- S15 and S19–24: one physical daylight key with unchanged camera sky/materials/geometry. Campus solar direction is inferred from source glow/shadow; city retains one shared world key. No copied mall azimuth or global grading.
- S19/S21: rounded native overhead housing/rim/recess/support replaces only the speculative thick rectangular header. Real source roof/glass/lining/seat/wheel/contact geometry and camera retained. Shape identity remains an inference; actual410/456 required.
- S23: density tails below1.0/m removed, transition to exact retained cores≥1.5/m; gain/lattice/tyre history unchanged. Native volume bounces1 is a bounded quality/cost candidate. **Known underfill risk:** some source-bright foreground witness rays lose almost all density; evaluate both gaps and bright coverage on515/522/530. No numerical-graph result counts as visual acceptance.
- Other ongoing independent work, excluded until frozen: S01/S02 context detail; S09 open-lot context; lawful photographic S10 poster assets. Do not commit another agent's unfinished work.

## Preserved sparse-smoke resource baseline

- Source `ceeb7f13b563901bc46c8c84c8707801beae0615`; run `49154469314`, attempt 1.
- Request `v01_env_r06e_vdb_relative_bundle_recovery`; immutable plan `e5000be2cc9afa73334f80e62e9bedc2ea50360569dac668ad2fe1d07e95df4e`.
- Both F515 and F530 succeeded and were independently checked for PNG decode/hash/size/profile and exact provenance. Profile 432×768, Cycles 16, 4 CPU.
- F515: total 71.044s, render 22.111s. F530: total 67.178s, render 22.975s. These are two measured frames, not a full-scene upper bound or final-quality timing.
- Both saved scenes reopened on GitHub with a loaded `density` grid and a hash-verified `//volumes/...vdb` sidecar. F530 scene ZIP was separately downloaded, CRC checked, and its actual .blend and relative .vdb bytes/hashes matched the receipt.
- F515 scene SHA `7d773ce97e6192e7b0499996dcbb91313ed7f5ddc1ad23fa272bbe4a43a3ea32`; sidecar SHA `ec7dab626b690a2140ddb6829878b01be4f83fabedd06c0b3ec06e45b25e068b`.
- F530 scene SHA `e30cbe6605e354770c22c8e34f3eeec7b83cc5aa7160bfb19c931bc9d4ecc12a`; sidecar SHA `feb6cfbb0798022b24b73daecfa6773f05ca960ae4645cde9638b6b06b0d2e27`.
- **Visual result is not a pass:** smoke is now visible but too gray and continuous, with broad low-detail bands. Reference has pale separated curls and gaps. Car orientation, palms, facade detail and road shading still differ. Inspect full motion before changing these again.
- Evidence: `qa/V01_R06E_SIDECAR_TECHNICAL_AUDIT.json`, `qa/V01_R06E_NATIVE_RESOURCE_PORTABILITY.json`; actual paired preview delivered as `V01_ENV_R06E_SMOKE_COMPARE.jpg`.
- Native helper SHA `f0f5f31dd20b0536bcefe7ecaee31ddf96a8fefc9320bbb4c4d5e06d31a42199`; converter SHA `57208f26e8432f557efcddaaa68a55cecf9885457c85aeeeeb97e0798bb0d534`.
- The fixed 0.040m world lattice, real two-tyre trajectories and explicit Density connection are frame independent. No fluid simulation or reference texture. Density gain 4.6 is a declared optical-target inference, not recovered author settings.
- Blender 4.3.2 requires a disk path to load this VDB grid. Packed bytes alone are not a portable load mechanism. Keep .blend plus its `volumes` directory; do not remove sidecars.
- Earlier source `2b99b7fe7d5d8b7d2a9341e452d0badf6b6486cc` / run49153788709 failed before images because the temporary VDB was removed. That source is superseded; no unchanged retry.

## Preserved useful methods and latest evidence

- Clean car source geometry restored at `0f9cc5c1902d98e8c855ae29421b650fc06c6f0a`, run49145942010, frames69/101/270. Vehicle helper SHA `b0f30526f379da0edf2fec97cea082914913153e27fec705638c8c5c36e0c591`. Original bumper/intake, crease normals, no broad nonlinear warp. Usable structural baseline; front grille details still differ and whole-car ASSET_READY is not granted.
- R06D source `d5c20c51deb762e96aabc347892f0b8c17a3dff8`, run49150495294: 12 actual verified frames195/210/225/234/242/394/400/515/522/530/572/606. Three missing frames82/114/258 were recovered separately after their actual causes changed.
- Recovery source `7757f38eba92b1a630347ac69d67d968d616c9f5`, run49151403564: all four frames82/114/258/402 independently verified. Phone positive uniform optical scaling preserves source encoded normals; bridge camera guard evaluates before snapshots. Neither fix is a complete image pass.
- Direct city boxes retain all433 recipes;423 plain boxes use native cube-data copies,10 beveled calls unchanged. F402 native geometry/topology/UV/material/world-matrix equivalence verified. Total90.050s/render56.907s gives33.143s outside render versus105.952s previously. Image equivalence is scoped to F402 outside the changed title; not all-view approval.
- S12 repair rotor/brake geometry corrected against source, with original detached wheel geometry/path retained. Native234/242 improved; continuous rotation/contact still needs review.
- Money title uses same-beauty accurate16-layer Cryptomatte, selecting exact note IDs; removes false yellow holes without an extra beauty render. Preserve this mask fix while changing wrongly oriented individual notes.
- Van lining clips only existing window apertures, preserving original body/glass geometry. Camera-visible exterior through windows now requires full motion review.
- Native interaction registry is integrated in both normal and deliberate-black frame paths. IDs, axes, roles, ranges and unresolved contacts are persisted; actual E canary has the registry. Metadata presence is not a contact pass.

## Known defects grouped by root cause

### Shared phone / actor-space geometry

- R08actual66–69 establishes corrected upright switch67; phone at82 is now fully above the hood. Shared20cm nativecase is integrated once and all13canaryframes build/reopen/render technically.
- S05actual95/96/101 includes a physical frontscreen showing the same-frame rear-lens nativeEXR capture. No reference imagery is used in its display. Sole/contact guides remain structural, not character approval.
- R08 S04/S06 grayband regression was fixed in R09 while preserving phone/camera/sign anchors. Actual82/94/114 show level roadway. The rest of the surrounding detail is still below target.
- S16hiddencontact helper is integrated on exact originalbody triangle5479 and revisedgroundguide; hidden transforms do not certify future anatomy/handcontact.
- Other far trees/skyline/curb density and warmground/lighting still differ from source. Missing actors are excluded, but these environment defects are not.

### Materials, environment and action effects

- Dirty paint R03actual210 improves blankoval and directionalregions; gray/cream belt is still too narrow/uniform and panel-edge wear weak. Global salmon/orange body and bright optics remain. Test frozenmallphysical-light helper at195/210 before repainting to compensate.
- Money: completeR07F382–402comparison confirms pale/warm/flat paper and wrong largeWashington inupperleft. R09candidate changes native normal-based studio shading and onlytwohero families12/10+their existingdescendants; no globalside swap, originalscans/IDs/holds/clear401/SOLD/samebeautyCryptomatte preserved. Numericguards pass, native390/396/399pending.
- Bridge: camera guard fixed; face/backlight/fog improved, moon still too hard and roof reflection too bright. Review249–261.
- S23: sparse VDB is a usable technical path but visual smoke, curb/road shading, palms/facades, approaching-car silhouette and red-car orientation remain deficient.
- S24: D572 white blowout reduced, but late606 haze too clear/neutral, shadows hard, paving/curb too clean, right glow too dim. Preserve original debris IDs/trajectories until whole movement evidence shows necessary change.
- Early wide-shot cloud/sky structure and selected city background details remain different. A few good close-up frames do not establish whole environment quality.
- Reviews: `qa/V01_R06D_DIRTY_NATIVE_REVIEW.json`, `qa/V01_R06D_MONEY_MASK_NATIVE_REVIEW.json`, `qa/V01_R06D_MONEY_FACE_TAIL_DIAGNOSIS.json`, `qa/V01_R06D_CRASH_NATIVE_REVIEW.json`, `qa/V01_R06D_RECOVERY_NATIVE_REVIEW.json`.

### Rejected methods — do not repeat

- Original overlapping S23 puffs were slow and formed a gray blanket.
- Atlas/mesh-volume smoke was effectively invisible. Correcting its sampling to0.040m increased F515 render from94.129s to384.773s without useful visual gain; total423.655s. Source9407aa445ae8f9a243faa97dcf6a8c598f6e3b08/run49151740166. `qa/V01_S23_SAMPLING_NATIVE_REJECTION.json` records the rejection.
- Do not continue tuning those old methods, swap all currency faces, use face-forward art for new angles, or call numerical projection validation visual acceptance.

## Timeline and full-motion review

- Reference SHA `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`. Actual Blender frame = reference zero-based frame0..622; no +1 offset.
- 608 nonblack frames and15 intentional black frames:186,187,201,218,233,247,248,262,263,277,278,291,292,333,334.
- Review uninterrupted first, then143–152,202–217,234–246,249–261,354–359,382–402,499–533,558–606,614–622.
- Crossfade144–151 incoming weights.10,.24,.43,.64,.80,.90,.96,.99;152 clean. Outgoing phone hand remains active through151.
- Money holds385→384,388→387,391→390,394→393,397→396,400→399. SOLD383–397; opacity transition400.3; clear401.
- Crash impact560,door564,plate568,wheel574,foreground wheel578–590,hood590,hood ground602,plate ground590,airborne wheel ground594. Verify wheel entrance576–582 and hood settling598–606.
- Frame independence is code-reviewed, no unbaked physics. `qa/V01_FULL_ENV_RENDER_INDEPENDENCE_REVIEW.json` records limits; continuous images are still required.

## Render, artifact and audio contract

- Explicit ordered chunk partition, finite per-frame reservations, timeout headroom and ≤256 matrix jobs. Deadline starts before checkout; upload reserve300s. Process-group watchdog terminates descendants; atomic frame records preserve valid completed work.
- `infra/assemble_video.py` accepts one immutable complete623-frame plan and only successful matching receipts. No automatic source/profile/frame mixing. Recovery requires explicit provenance and reviewed selection.
- Retrieve separate frames, receipts, scenes and asset receipts. Scene archives include license credits. Verify run attempt, plan/source SHA, actual PNG identity and saved-resource receipts.
- Poll at useful intervals; never busy-poll or download entire logs without a concrete failure question. Work on independent V1 problems during rendering.
- Original video25.958333s; AAC26.006349s. Preserve the48.016ms tail, no `-shortest` or arbitrary resampling. All1120AAC packets, exact PTS/DTS/duration/data hashes passed a local remux preflight. Repeat on assembled outputs.
- AAC payload SHA `842cf7fb1bdc1569ea8880195a5fdddb858bbf12a4e46ae8b81ccb1c34af92f7`; packet-grid SHA `3678be7099e0cfb50e6e90332f7cb826281d1354dce668ed98d034c0ac51bca7`.
- Available video tool reported audio but did not expose audible content to this model. Do not claim listening/transcription verification from packet checks.
- Generated user media is delivered immediately when useful. Current cache is reproducible from GitHub artifacts; do not delete other projects or upload restricted reference media to public GitHub.

## Required final handoff still outstanding

Both environment MP4s, both final MP4s, synchronized final comparisons, large paired image boards, three-round QA evidence and reusable source/assets/scenes. Split video/boards, source and assets into separately downloadable packages. Integrate only tested capabilities into Production Master and preserve its prior baseline. No fabricated90% similarity score.
