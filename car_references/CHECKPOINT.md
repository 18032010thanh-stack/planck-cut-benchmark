# CAR REFERENCES — R13H source checkpoint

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
