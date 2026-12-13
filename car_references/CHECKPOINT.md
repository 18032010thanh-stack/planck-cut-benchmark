# Car reference videos — production checkpoint

## Authority and immutable stage order

- Public repository: `18032010thanh-stack/planck-cut-benchmark`; isolated production branch `car-references-v1v2-20261213`.
- Preserved Dream House branch `dream-house-dual-20261212`, baseline `36c87bd727e44c91f6d178616a97a6524497be0b`. No changes to its branch.
- All Blender builds, opening/reopening and renders run on free GitHub Actions. No local/workspace Blender execution has occurred. Local FFmpeg, Pillow and numerical analysis are postprocessing/research only.
- No AI imagery, reference frames as textures, or prior character beauty frames as replacement backgrounds. Licensed asset manifest separates video usage and public redistribution rights.
- V1 specification → V1 complete environment + graphics/motion/full-film QA → V2 specification/environment + QA → lock both → V1 A/A+B characters and difficult-pose proof → V2 characters → final QA separately → two finals and reusable Production Master.

## Actual acceptance state

VIDEO_01_SPECIFICATION: INITIAL_COMPLETE (24 shots, 623 frames, 1080x1920, 24 FPS).
VIDEO_01_ENVIRONMENT_PASS: FALSE.
VIDEO_01_ENV_QA_GRAPHICS: FAIL (actual canary defects, repairs under test).
VIDEO_01_ENV_QA_MOTION: FAIL (money clip exposed held-pose/transition defects; repaired code awaits continuous native proof).
VIDEO_01_ENV_QA_FULL_COMPARISON: NOT_STARTED.
VIDEO_02_SPECIFICATION: NOT_STARTED (ordered gate).
VIDEO_02_ENVIRONMENT_PASS: FALSE.
CHARACTER_STAGE: NOT_STARTED.
VIDEO_01_FINAL_PASS: FALSE.
VIDEO_02_FINAL_PASS: FALSE.

## Current execution focus

- Current stage remains Video1 environment only; no environment or final acceptance. Existing DreamHouse branch is preserved. Current remote source `2b99b7fe7d5d8b7d2a9341e452d0badf6b6486cc` failed the initial VDB resource-lifecycle canary before images; relative-sidecar recovery is prepared. Neither this nor the prior invisible-atlas proof is an accepted smoke baseline.
- Recovery run49151403564/source7757f38eba92b1a630347ac69d67d968d616c9f5 completed all4frames82/114/258/402 with exact artifact verification. Phone-normal and evaluated-camera guards now pass. Direct-city method has native423-box invariants and F402 image equivalence evidence; total90.050s/render56.907s, outside-render33.143s versus105.952s previously.
- Smoke sampling run49151740166/source9407aa445ae8f9a243faa97dcf6a8c598f6e3b08 completed F515 with actual384.773s render/423.655s total; still nearly invisible. More samples along the ray produced no useful visible gain. Do not expand this atlas method or claim its previous94s cost is usable. Rejection: `qa/V01_S23_SAMPLING_NATIVE_REJECTION.json`.
- A bounded sparse3D-density/OpenVDB replacement is being implemented in a separate helper. Native515/530 at432x768/Cycles16 will test actual appearance/runtime/packed reopen, matching the first full-motion diagnostic profile. Fixed world lattice, real tyre trajectories, explicit Density wiring, no fluid simulation or reference texture. Dependency preparation selects only S23 jobs; no system installation/Blender run occurred locally.
- First coherent full623-frame diagnostic proposal is prepared, not dispatched:24shots,24FPS,432x768/Cycles16,8parallel, currently94cost-bounded jobs before new smoke measurements. This is not the1080x1920 environment delivery. Complete-film motion review comes before further isolated note/paint adjustments.
- Native interaction registry is integrated locally for normal and deliberate-black frames, with IDs, world/parent axes, active ranges, real shutter-surface centre, explicit unknowns and scene persistence. Source-only/offline24-shot audit passed; live binding awaits next routine GitHub build. S07 outgoing hand interval correctly extends through151.
- Concrete open integration defects: S04 phone exists but is obscured by the hood; S05 source-visible phone is absent; S16 rear-quarter hand guide is too central. Numerical phone/camera/support proposals are under review, without changing S06. These must be resolved before environment readiness.
- D native reviews identify remaining graphics: smooth oval wear on hood; incorrect faces/footprints for money IDs12/10 and support26/36/24/35; late crash haze too clear; background/road/silhouette differences. No missing actors are counted against this environment stage. Continuous footage must validate phone transition, bridge, money holds, departure and debris events.

## Completed R06B evidence

- Source `ea5cc7c1586baa4715459dcd297b5446faf51124`, run `49143039566`, attempt1; request `v01_env_r06b_joint_context_material_canary`.
- Plan `4fac67edd68a31e8f3ac99c25cc903f27cede73069f312e4c2bc79f6c6af87f4`.
- All27 planned PNGs and all9 job receipts recovered and independently verified: source/plan/run/attempt, SHA256, byte count, full PNG decode, dimensions and quality profile. All33 asset hashes verified during preparation.
- `qa/ENV_R06B_PARTIAL_TECHNICAL_AUDIT.json` retains its historical filename but NOW records all27frames with `TECHNICAL_FRAMES_PASS_ONLY`. Packed-scene save/reopen is receipt evidence; scene ZIP bytes were not separately downloaded/rehashed.
- `qa/V01_R06B_PARTIAL_VISUAL_AUDIT.json` records actual failures; the historical filename does not indicate pending artifact download. Actor absence and dialogue subtitles are excluded from environment scoring.
- B timing exposes a concrete S23 bottleneck: F515375.935s, F522535.436s, F530750.518s, versus F56026.327s at720x1280/Cycles32/4CPU. The smooth gray smoke blanket also fails visually. Do not launch a full-resolution batch with the old method/unchanged chunk timing.

## Clean front baseline recovered separately

- Failed source `b03b2dcbdef5e7b4ccc21e8310ec105dd20f1861`, run49145458509/attempt1: all3 builds failed before rendering on a stale lower-bumper anchor guard. No unchanged retry.
- Exactsourcevertex719 was16.9mm from the abandoned warped target. Correction uses11 exact original sourcevertex IDs with25micrometre provenance checks.
- Corrected source `0f9cc5c1902d98e8c855ae29421b650fc06c6f0a`, run49145942010/attempt1: all3 frames69/101/270 successfully rendered and independently verified; no failed-source images reused.
- Vehicle module SHA256 `b0f30526f379da0edf2fec97cea082914913153e27fec705638c8c5c36e0c591`. Original553vertex/771triangle bumper and9752vertex intake geometry restored, connected crease-aware bumper normals repaired. No broad nonlinear deformation remains. Glass, halos, splitter, rims and unrelated panels retained.
- Root inspected69/101/270; independent reviewer inspected101/270. Severe folds removed: usable structural baseline. Source U-mouth versus reference rounded rectangle and minor washer/fog/spill differences remain. This is not whole-car ASSET_READY or environment VISUAL_PASS.
- Evidence: `qa/V01_FRONT_ANCHOR_RECOVERY_TECHNICAL_AUDIT.json`, `qa/V01_FRONT_ANCHOR_INDEPENDENT_VISUAL_QA.json`.
- Actual three-way front comparison and R06B coast comparison delivered to user. Preview does not wait for approval.

## Completed R06C diagnostic and clean-source recovery

Request `v01_env_r06c_integrated_environment_canary`: 27 explicit frames
0,52,82,114,150,166,195,210,225,234,242,255,258,270,329,386,387,388,394,400,402,438,483,515,572,598,606.
Profile720x1280,CyclesCPU32,4threads,3frames/chunk,9parallel,40min timeout,save/reopen scene files.
Source `3699e66953e790006829b849b8142f12b10d9008`, run `49147731439`, attempt1. At dispatch no C image existed; recover exact source/run artifacts as jobs finish. Source candidate hashes and notes are in `qa/V01_R06C_CANDIDATE_SNAPSHOT.json`.

Integrated candidates, all needing native visual/motion confirmation:
- S01/S03 finite terraces, descending lower city, exact pole anchor,3transformers, barrier/curb/canopy; bounded world ground markings. S01 coherent sun direction and scoped warm sky/haze without unsupported SUN attenuation.
- S04/S06 palm behind PARK, darker world-scale ridge/gullies, correct physical MILK/backing planes with numeric ray clearance.
- S08 clear teal sky/orange clouds from licensed HDR structure and sparse colors; unsupported sun disc hidden. Same-frame phone crossfade144..151,clean152,shutter.35retained. Native facade materials/bands/balconies preserve prior massing and motion.
- Clean door crease normals only (not roof/body deformation). Dirtycar multiscale red wear/dust/scuff shader; original geometry/UVs preserved.
- S10six-person native poster layout improved; photographic detail and qualified matching photo remain unresolved.
- S11/S12 physical garage details, actual drill-tip contact, original-tire stepped holds and grounded motion, exact hand anchors; jointly fitted34.026869mm camera/shift.002399380 avoids sourcebody/tire intersections in numeric checks.
- Bridge low two-rear-tire world-history wake; native continuous proof later. Neon smallerlight patches,5m/f2camera and warm scoped road illumination.
- Coast late329cloud contrast corrected from near-flat HDR mask. Early300/309cloud layout still unresolved; no coast pass.
- Money38persistent noteIDs/UVs, allobserved holds, variedflat/folded profiles;F387partialbleach,SOLDclearsby398,notesclear401. Full382..402motion proof remains required.
- Van inner lining clipped only at window apertures, source interior retained. Fixed distant city masses/trees/road continuation added without moving near scene.
- S24 originalhood+kidney fragment only, unchanged originalpivot and plate/wheel tracks; revised598..622poses avoid ground andplate ray overlap numerically. New bounded onefield dust method replaces21..45overlapping volumes; speed/appearance unproven until C render.

## Immediate R06C setup recovery

- Run49147731439 reached the scoped door helper and failed clean-car builds on `Expected one original E46 paintbody source object`. The original mesh and derived roof lining inherited identical `sourcePart` via Object.copy(). This was a selector ambiguity, not an asset-download failure.
- The repair retains exact sourcePart and now additionally requires locked original GLB mesh4 topology5889vertices/8117triangles/24351corners. Derived lining145vertices/176triangles/528corners is explicitly rejected. All exact door-island, coordinate, normal and preservation guards remain intact. No geometry altered and no unchanged-source retry.
- Fixed module SHA256 `6e6e95fdbcd3918687e26f7a8ab777914f17fd695d5e68720c112817fd67c620`; evidence `qa/V01_R06C_DOOR_SOURCE_SELECTION_FIX.json`.
- Valid originalC frames114,234,242 are independently verified from partial receipts; their jobs remain FAILED. OriginalCdirty195/210/225 and crash572/598/606 jobs completed successfully and all6PNG/receipt identities were independently verified. Clean recovery also completed: all17frames verified. Total26diagnostic samples exist across the two explicit sources; F515 was deferred. These sources are not mixed into a production movie.
- This recovery renders only17missing clean frames0,52,82,150,166,255,258,270,329,386,387,388,394,400,402,438,483, same720x1280/Cycles32/4CPU profile,6parallel. F515 is explicitly deferred to the S23smoke-method repair rather than re-render a known failing and expensive old wake. Previously valid114/234/242 are not re-rendered here.
- Recovery source`56e7c9543baf963e7cc35ccf628ad23ab07add82`,run49148254448/attempt1; preserve originalC and recovery provenance separately. No wholefilm assembly or quality approval follows from combining these diagnostic samples.

## Current candidate: R06D observed root-cause repairs

- Prepared request `v01_env_r06d_observed_root_cause_repairs`:15frames82,114,195,210,225,234,242,258,394,400,515,522,530,572,606,720x1280/Cycles32/4CPU.9explicit cost-bounded chunks,8parallel; expensiveS23frames are separate jobs.35min maximum,5min upload reserve. Dispatched source`d5c20c51deb762e96aabc347892f0b8c17a3dff8`,run49150495294/attempt1. Plan`0c9c8aca31eea839a54c5241be29d1617f9152df4ac9464f4d3039b8a5c056f2`; five actualframes234/242/515/522/530 are independently verified. Twojobs failed before PNG:82/114 phone-normal setter and258 stale initial camera matrix. OtherDjobs continue.
- Clean bumper and clean-door geometry/normal baseline remain intact. S12repair-only source brake/shock/lining now fits the observed unloaded low rotor, preserving detached tire/rim/material/path and outerbody geometry. Contact anchor updated.
- S04/S06phone rear bronze/optical proportions repaired; fixed-world camera-visible blue sky retains physical scene lighting/reflections. Dirtypaint mask now has sparse true-red gaps and a localized hood film; numerical coverage is not visual acceptance.
- S23new single bounded world wake uses the actual two rear-tire contact histories and packed authored float data, replacing the expensive overlapping gray puffs. Approaching oversizedSUV replaced with pinnedCC0hatchback, one uniform world scale, grounded path and original wheel pivots. Native scene import/reopen/motion remain pending.
- S23facade/wall/palm refinement is frozen and integrated. It is scoped to the actual visible world geometry under the existing camera; world dimensions are inferred, not recovered ground truth.
- S13back-light/dark steel/fogbeams/moonhalo repair and S24lower albedo/scatter repair are grounded in actualCcomparisons. C572wasoverwhite; Cthree-frame dust render cost522.823s versusB670.289s, but572alone became slower. No blanket performance or quality pass.
- Money’s observed coarse schedule remains; actualC394 exposed stochastic holes in ObjectIndex mask through the translucent whitefield. Same-beauty accurate16-layer Cryptomatte selects only exact real note IDs. No extra scene render or silhouette post-filter. Native394/400 required. Dominant currency pose/face/occlusion differences remain for full-film motion review.
- Shared native title ink bounds adjusted from measuredC159..920/291..361 toward source157..922/292..359. Licensedfont retained; no raster trace/reference texture.
- Adaptive chunks now enforce exact ordered frame partition, finite time reservations, and≤256jobs. Independent watchdog review fixed an exited-parent/live-child stdout hang; now PGID termination covers descendants. Atomic frame records retain completed evidence on timeout. Proof is in`qa/V01_ADAPTIVE_INFRA_INDEPENDENT_REVIEW.json`.
- Audio remux preflight preserved all1120AACpackets, exactPTS/DTS/durations and data hashes,26.006349sduration,zero start offset. Actual listening/transcription was not available; noheard-content claim. Full delivery must repeat these checks.

## Scoped R06D recovery being dispatched

- Only82/114phone and258bridge are re-rendered after their causes changed. Additionalactual402 verifies a local exact-geometry city-build optimization. Source/run will be recorded after dispatch. Allfour720x1280/Cycles32; threeindependentchunks.
- Phone normal setter re-encoded untouched source loops in Blender; removed it and used positive uniform optical-group scaling that preserves normal directions/original encoded normals. Protectedgeometry, sharpedges, bounds and .001normal guard remain. Hidden backing inset≤.396mm is explicit; visible optical front planes remain unchanged.
- Bridge guard now evaluates the dependency graph before both camera matrix snapshots and also verifies raw transforms/lens/shifts unchanged. No looser tolerance or camera change.
- Citydistance creates423plainboxes through native unit-cube data copies, preserving433totalboxrecipes and10originalbeveled calls. No geometry or quality reduction. F402will measure actual timing/equivalence; no speedup claimed yet.
- Corrected two stale specification descriptions: actualBlenderframe=referenceframe0..622, notreference+1. Nativecode/timing already usedzero-based; no animation retimed.
- ActualD234/242 repairrotor position improved and oversizedhub removed; innerarchshading/detail still needs full-motion review. ActualD515/522/530 has effectively invisible smoke: this is GRAPHICS_FAIL regardless of faster94.129/92.860/90.462srenders. Shader/optical-depth diagnosis is active. Do not markwakePASS or launch finalqualitybatch on this result.

## Remaining major risks / next work

1. CompleteDsource freeze, commit and dispatch; record exact source/run/attempt. Recover/inspect each actual canary as available. Do not infer quality from numeric projection orGitHubSUCCESS.
2. After the new methods build/render/reopen, produce one coherent623-frame motion diagnostic at432x768/Cycles16. It is explicitly a diagnostic, cannot satisfy near-final image quality or be reused as1080production frames. This avoids continuing a long sparse-still loop while whole-film movement is unreviewed.
3. Inspect full movie at real speed and the actual risk windows. Group fixes by root cause, preserve native pose cadence/camera/contacts, and render only affected frames/scenes. Important remaining visual differences include wide-shot sky/cloud structure, near cityfacade/palms, dirtysurface coverage, S23wake, S24dust/paving and selectedmoneyposes.
4. Produce the actual complete1080x1920 V1environment and perform graphics, motion and synchronizedwholefilmQA. Onlythen mayV1ENV_PASS be recorded andVideo2research begin. Finalcharacters remain after both environments are accepted/locked.
5. Preserve source/scene/asset manifest, interaction data and actual evidence; no referenceframes/textures or diagnostic-quality frame reuse in finalassembly.

## Prior reusable evidence

- R04 sourcec5622a0fa78ade473f697b9baf5f7dd24d5ff054/run49133805885:28sampleframes. Same-frame native crossfade was pixel-exact, but timing later found early; not retained as timing approval.
- R05 source1ebc4badcd81b0b4366c2b117ac2fb22b752d05f/run49137133288:27frames. Sevenmoneyframes separately recovered atba119a6f6272d67d518888e336118db7063e1cd0/run49138342207 after deterministictessellation fix. No mixed-source acceptance.
- R06component97bc8f4cb307b4e305076a850ddb0c1ee5f7125d/run49139974291:16verifiedframes,GRAPHICS_FAIL.
- R06money5acc037468141c48304367ee7d4a50d50cfe545a/run49140844298:21frames382..402,24FPS,.875s,intentionallysilent. Native/comparisonMP4s delivered; actual hold/bleach/SOLD defects recorded. Repairs above require new proof.

## Durable operation, audio and delivery

- GitHub is official project memory. Preserve source, manifest/license records, scene files, interaction data, QA and actual evidence. Do not commit referenceMP4s/extracted frames/audio, unrelated logs/cache or assets lacking public redistribution permission.
- Recover only affected jobs; match sourceID/runID/attempt. No deterministic retry without cause repaired. Poll at useful intervals and work independently while rendering.
- Only this task's reproducible render cache lives at `/tmp/car_reference_3b41a2ea166a_renders`, with original workspace `renders` symlink. No source/reference/otherproject content removed. Artifacts can recover caches.
- Source623frames/24FPS=25.958333s; audio26.006349s. Preserve non-silent48.016ms audio tail, no shortest-trim or arbitrary resampling. Signal/packet audit is not listening/transcript verification. Available video tool reported audio present but omitted audible content for this model; spoken words/music/SFX are not claimed heard. Visiblecaption registry can be completed independently.
- Required outputs remain both environmentMP4s, both finalMP4s, synchronized finalcomparisons, large paired boards, QA and reusable production source/assets. Package media, scenes/source and assets separately; preserve old DreamHouse master.
- No fabricated similarity percentage. GitHubSUCCESS/completeframes/numericchecks do not establish VISUAL_PASS,MOTION_PASS orFINAL_PASS.

## R06D recovery and material-specific smoke sampling proof

- D run49150495294 finished:12 actual frames195,210,225,234,242,394,400,515,522,530,572,606 have exact source/run/attempt/plan/hash verification. Three frames82,114,258 failed before image creation; no whole-stage pass. `qa/V01_R06D_TECHNICAL_AUDIT.json` records12valid and3missing.
- Recovery source`7757f38eba92b1a630347ac69d67d968d616c9f5`,run49151403564,frames82/114/258/402 is running; uniform phone optical scaling preserves encoded normals; bridge guard now snapshots evaluated camera; city direct-box candidate retains all433 box recipes.
- D S23 atlas pixels and packed EXRs are valid but visible smoke is nearly absent in all3 actual frames. Pinned Cycles4.3.2 procedural-volume fallback step was0.584/0.975/1.474m at515/522/530, coarser than the thin density field. A material-specific0.040m step candidate preserves all34field hashes, density,color,geometry,camera and global renderer. Actual nativeF515 is required to determine whether sampling explains the loss; no quality/speedup claim.
- Request`v01_env_r06d_smoke_sampling_native_proof` renders onlyF515 at720x1280/32samples on GitHub; no unchanged deterministic retry. Frozen helperSHA`ab75422f1b04605ab5ed6f3a82fdce0f7f649de4f46a16bc79bb2f5b6caeeb4d`,QA`V01_DEPARTURE_SMOKE_D_SAMPLING_REPAIR.json`.
- Next production action after runtime guards pass: coherent623-frame432x768/Cycles16 full-motion diagnostic, all24shots at24fps with exact original audio. This diagnostic is not the near-final1080x1920 environment deliverable. Full-motion review precedes more isolated detail patches.

## R06E sparse-density proof prepared

- Request`v01_env_r06e_native_sparse_vdb_515_530` uses actualframes515/530,432x768/Cycles16/4CPU,2parallel,25min timeout and900s frame reservation. Dispatched source`2b99b7fe7d5d8b7d2a9341e452d0badf6b6486cc`,run49153788709/attempt1. This matches the planned full-motion diagnostic profile, not final deliverable quality.
- New helperSHA`43a8d68123644c80c0ae9f4a315b75bc228cb2423331b9599061df3bfc93107a`; converterSHA`57208f26e8432f557efcddaaa68a55cecf9885457c85aeeeeb97e0798bb0d534`. All34tyre histories unchanged,0.040m world-fixed voxel phase. Field gain4.6 is a declared optical target inference; actual visual/performance approval remains pending.
- Updated driver checks packed Volume bytes and source hash, actual grid load and exact density grid before saving and after reopening. New registry is read-only scene metadata; actual scene binding is included in this canary.

## R06E resource-lifecycle recovery

- Both515/530 jobs in run49153788709 failed before images on `Packed VDB cannot load after the temporary source is removed`. Import/conversion and initial pack had succeeded; no render or image-quality evidence exists. No unchanged-source retry.
- Pinned4.3.2 BKE_volume_load requires a disk VDB path. A portable scene bundle may legitimately include a relative sidecar; the earlier memory-only requirement was an assistant implementation assumption, not a user requirement.
- Recovery helperSHA`f0f5f31dd20b0536bcefe7ecaee31ddf96a8fefc9320bbb4c4d5e06d31a42199` preserves density/noise/grid/material byte identities and writes `scenes/volumes/<frame-and-VDB-sha>.vdb`. Driver validates canonical/source/packed hashes, writes `//volumes/...` before saving, verifies actual reopen, and hashes sidecar files in the final job receipt. ZIP scene artifacts retain the complete relative directory.
- Recovery request`v01_env_r06e_vdb_relative_bundle_recovery` keeps exactly515/530,432x768/16/4CPU,2jobs. Native image/reopen/runtime still pending.
