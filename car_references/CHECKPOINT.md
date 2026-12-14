# CAR REFERENCES — R13J production checkpoint

## Current authorization and acceptance

User confirmed Stage 2 on 2026-12-14 (Asia/Bangkok). Continue without intermediate approval. Required order remains **V01 environment → V02 environment → V01 true 2D A/A+B characters → V02 true 2D A/A+B characters → three complete QA rounds and both final videos**. Blender execution/rendering stays on GitHub. No AI-generated images, no 3D/NPR actor replacement, and no source-video pixels as render assets.

**V01_ENV_OPEN. Current complete-video QA rounds: 0. No final video, environment acceptance, motion acceptance or measured 90% similarity is claimed.** V01 has623 zero-based frames at24fps; V02 has1086. Original MP4/audio and source-containing comparisons remain private. Licensed assets, source, numerical measurements and native-only evidence may be public according to their recorded licenses.

## Actual native evidence retained

R13C commit40329f3 / run49223444001 completed ten stills:300,316,329,387,393,499,500,515,522,530. PNG and receipt hashes were verified. Native smoke/contact histories were active; these are stills, not full-speed motion acceptance.

R13D commit5868b5f / run49224353182 completed52,181,290, including26 same-render component EXRs at181. Both coat and base-dielectric changes leave the hood too pale; stop repeating those adjustments. See `qa/clean_paint_r13d` for actual image and light-group evidence. The earlier R13B dirty-paint improvement at195/210/226 is preserved as a partial improvement.

Historical R12H plus its recovery covers all623 frames at24fps in `qa/native_r12h/V01_R12H_HISTORICAL_FULL_623_DIAGNOSTIC.mp4`. It is an older source, lower-resolution silent diagnostic and cannot certify current output. The S24 camera, debris and post-impact atmosphere modules are byte-identical to the H source. Their old motion/FX findings remain open; do not describe inherited source as a new fix.

## Already-dispatched immutable requests

- **E2** commitb435b26 / run49225883349:386,387,388,393,394,395,396,401. Display-white finishing preserves the original native FX/alpha/mask proof, adds same-render base output and independently verifies the finished PNG. The plan has passed. At06:41UTC the three render jobs were queued. Original E run49224923005 failed only the explicit chunk-size plan guard; E2 corrects that request. Do not rerun E.
- **F** commit9071eb2 / run49226258338: S08 camera156/166/181, cabin401/410/422, and every frame492–536 at source24fps. S08 uses a continuous21.5009mm camera and fixed recalibrated context. Cabin S19 uses27.4997mm with optical-axis dolly. Pre-roll smoke samples the actual past launch rather than clamping births to future500. Existing trajectory, wheel/contact/volume guards remain active. At06:41UTC plan was queued.
- **G** commit5328090 / run49227830604: one181 canary with same-render components. Reuses the calibrated upper-sky RGB field for every ray family, leaves lower hemisphere/SUN/paint fixed, and performs no exposure or irradiance normalization. The whole frame must improve: reduced sky energy could make ground and car sides too dark. Native pending.
- Availability probe commitdd32d8d / run49227642834: Ubuntu22.04 completed its read-only diagnostic;24.04 was still queued. This is not a Blender compatibility pass. A separate hosted22/Noble24 container canary is included in this commit; original Noble/Python3.12/OpenVDB and source/asset/render guards must remain strict.

## R13H integrated source, not yet dispatched

### S16 finite lower-cloud representation

The actual R13C forward model matched native sampled RGB, but the old photographic saturation field had near-zero optical depth where the source showed dense white/amber cloud bodies. `coastal_cloud_masses_r13.py` replaces only that lower-field representation with fixed semantic world masses, licensed internal detail and continuous optical-depth weather evolution. It keeps high cirrus, physical illumination, camera, finite bank, transport, opacity ceiling and the existing radiance transfer. No reference raster is loaded by the renderer.

The integrated M/L/R hashes and six frozen pins are verified. Pure proof: rational R8 upper252, conservative radiance upper9.7850899176<10, world material-point transport error4.44e-16 and sampled horizon alpha0. Late329 sampled maximum lower alpha0.010974 protects the clear/cirrus portion. These are numerical bounds, not native visual evidence. Native graph guards verify actual decode, exp(-tau), weather, texture channels, finite bank and opacity binding. Request300/316/329 first; then all293–332 at24fps after review. See `qa/V01_R13_S16_FINITE_MASSES_HANDOFF.md` and its numeric proof.

### City fixed context and shared surface

The S23 facade was still registered under an old32mm camera. The new fixed closed world matches two observed F515 base corners and has max coordinate residual4.69px at500 and5.38px at530 (manual uncertainty about5px). It updates the main facade, cream window strips, distant grid, diagonal palms and wall treatment; it does not move the frozen car/camera/smoke.

Shared city asphalt restores the locked diffuse map's linear luminance std/mean0.168608→0.168592, where the old ramp reduced it to0.033765. Two complete licensed PWA palms at fixed grounded sidewalk coordinates cast ordinary visible shadows in every S19–S24 city frame. Geometry for the existing road/walk/curbs, original palm calls and traffic is preserved.14/14 pure checks pass; actual shading, occlusion and appearance remain untested. Native holdouts401/475/500/515/530 are mandatory.

Opposite ground-level palm feet support a second street axis, tangent approximately(+0.413,−0.911), rather than a constant-X far curb. A coherent junction/parking edge and van path remain OPEN. Do not tilt walls, bury roots, or shift only the curb to hide that conflict. See `qa/departure_r13/CITY_R13_CANDIDATE_HANDOFF.md`.

The environment receipt now carries `city_surface_r13`; its Scene property is reset per frame. The existing `coastal_finishing_json` writer was also added to that reset registry after a complete module assignment scan found it missing. The numerical reset check preserves caller-owned metadata. These changes do not weaken in-frame producer guards.

## Active remaining work

Two dominant currency-note identities are being measured across neighboring source frames. Preserve existing hero IDs2/16 and the native metric/UV optical gate; do not certify ambiguous SIFT correspondences or four-corner fits as identity. No currency trajectory candidate is integrated in H yet.

S24 current native stills are needed for actual dust/flash/debris/background evidence; original frames534/553/559/560/568/576/594/606/622 have been reopened privately. Both H and current flash opacity begin560, but the legacy dust density interpolation already reaches0.15 at559 while the post-impact replacement starts560. That is an actual one-frame warm-dust onset mechanism, not proof of a timestamp error. A one-line physical onset gate now suppresses that legacy density before560, including fractional samples.209 pre-impact samples are0 and497 post-impact samples are exactly unchanged. Native559/560 comparison remains required. Actor absence is intentional only during this environment stage.

Next: execute the alternative-runner native compatibility canary, obtain E2/F/G actual output, dispatch bounded H coast/city/S24 frames, compare at identical n/24 timestamps, then render continuous affected spans. Retain every verified source and native result. Change method when two corrections do not materially improve the remaining cause; successful rendering alone is never acceptance.

Audio packet preservation and exact timing are specified in `spec/VIDEO_01_AUDIO_CAPTION_REGISTRY.json`. Subjective audio perception was previously unavailable and is not certified by metadata. Preserve all source AAC packets including the container tail; no silent trimming, normalization or made-up transcript.

The proposed H holdout request is saved at `qa/r13h_integration/NATIVE_REQUEST.json`; it is not the production trigger. The unchanged standard render_request still points to G. This commit only triggers the isolated container F500 compatibility job. H native frames300/316/329/401/475/515/530/559/560/576/594/622 wait for that result; F500 may be retained from the compatibility job after its actual evidence is checked.

## Container runtime recovery H2

Initial H canary run49229662421 bootstrapped Noble and completed checkout, but the planner failed at git rev-parse HEAD because the root container did not retain checkout's temporary-HOME safe.directory setting. No Blender invocation or frame was produced. H2 trusts only the exact GITHUB_WORKSPACE repository after checkout and immediately checks HEAD equals the untouched GITHUB_SHA. No wildcard trust, source/plan verifier change, quality change or renderer change is made. The F500 request identity changes only to trigger this bounded recovery.

## Currency C/E source integration, native pending

The bounded semantic stage now executes after all existing parent/support generation and the pair2/16 stage. It changes only note IDs9/10; every other36 evaluated world XYZ, UV, topology and projection is exact. Source association is strong for C390/392/393, partial for E392/393 and uncertain at later exits. Actual native386/390/393/398 is required after E2 white proof, then383–402 contiguous24fps. C/E are authored cards in the separate FX camera, with uniform scale and preserved unit aspect; physical dollar size or 3D flight is explicitly not recovered. The nearest notes can alter coverage of preserved2/16. Fixed studio key and materials are unchanged, and E lighting remains open. No native gate is passed by the numerical fit.

## R13I — actual Noble runtime proven, scoped world holdouts dispatched

H2 run49230601521/source950d1c4 completed actual native F500:720x1280/CyclesCPU32, Blender4.3.2 build32f5fdce0a0a, UbuntuNoble/Python3.12/OpenVDB. Both downloaded ZIP digests and CRC pass; PNG0d205f74… matches frame/job/runtime records. Native VDB has9431 active voxels, exact round-trip0 and contact gap0; volume-bundled scene was saved/reopened. Render64.349s and job134.853s do not include every external queue delay. This is compatibility, not container pixel equality or visual/motion acceptance. Reference/C/current500 imagery shows improved road detail and revised architecture but remaining street/palm/traffic and lighting/composition errors.

The production workflow now uses hosted22 plus the exact pinned Noble container in both plan/render. The original renderer, request/schema, all source/asset/native/reopen guards, caches, artifact contract, CPU/settings and deadline clock remain. Only exact workspace Git trust is added; runtime metadata is separately bound to unchanged native receipts. H2 initial failure remains documented. No remaining current image is accepted because a workflow succeeds.

The new explicit native request contains258/273/300/316/329/356/401/466/475/515/530/559/560/576/594/622:16 single-frame jobs,720x1280/32samples, max12parallel. Additional258/273/356/466 cover changed clean paint in bridge/neon/photo-return/S21. Active currency frames are excluded until E2 white proof; candidate C/E stays unaccepted. All current623 frames still require complete24fps coverage before V01 environment lock.

E2/F/G immutable replay templates are preserved under qa/noble_replay. A replay child may only add its one workflow on a temporary branch; all old tree blobs/modes and raw source/event SHA guards stay intact. Dedupe defers active or partial old jobs and skips completed native work. Mixed-plan assembly still requires explicit provenance validation; no old receipt is relabeled. See qa/noble_migration for actual runtime proof and workflow migration checks.

## Actual E2 failure and bounded OCIO path correction

E2 completed with native386/396/401 retained;387 and393 stopped before white rendering because the OCIO identity guard received no config file. Blender system_resource path denotes a subdirectory, while the old call incorrectly supplied colormanagement/config.ocio as that directory. The correction resolves colormanagement first, requires a nonempty directory and then joins config.ocio. Exact config SHA6a072a5e… and AgX/exposure/gamma/export guards stay unchanged. This is not a changed color transform. White/currency native recovery remains pending; failed old E2 chunks must not be blindly replayed.

## R13J — bounded active-FX recovery in parallel with world holdouts

I world run49232095757 stays on immutable sourcee0bfda64 with its16 frames. G replay49232110720 (childc7632979 of5328090) and F replay49232113702 (childa3659887 of9071eb2) only add one workflow to their old trees. Original F156/F166 now have actual PNG/receipt evidence; they will be deduplicated, not called pending. Their early road registration is reasonable but road/skyline/hood remain visually different. Road patch in the displayed images is substantially darker than reference; G must be judged across the whole frame. See qa/s08_r13f.

The current request contains386/387/388/390/393/394/395/398 in four2-frame chunks, max4parallel,720x1280/32samples/4threads. It validates the corrected directory lookup for the same pinned OCIO file, actual display-white exporter/composition, pair2/16 coverage under the two-note candidate, strong white393, falling white394 and clear395. No color/config/source guard is relaxed. F386/396/401 from E2 remain preserved under their exact old source; active386 is rerendered because its semantic geometry changed. Fifteen pure OCIO regression checks pass, but white exporter had not yet executed in the failed E2 runs.

Only after these eight actual native samples are reviewed should383–402 be rendered as a complete24fps FX sequence. Full current-video QA remains0; V01_ENV_OPEN. All later production stages remain in the user-defined order.
