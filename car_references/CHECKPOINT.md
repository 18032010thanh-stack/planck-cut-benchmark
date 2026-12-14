# CAR REFERENCES — R13K production checkpoint

## Authorization and acceptance

User confirmed Stage2 on14December2026 (Asia/Bangkok). Continue without intermediate approvals in the required order: **V01 environment → V02 environment → V01 true2D A/A+B characters → V02 true2D characters → at least three complete QA rounds and both finals**. Blender execution/rendering stays on GitHub; no AI images or3D/NPR actor replacement. No source-video raster is a production render asset.

**V01_ENV_OPEN. Complete current-video QA rounds:0. No final, environment acceptance, whole-shot motion acceptance or measured90% similarity is claimed.** V01 is623 frames0–622; V02 is1086 frames0–1085,24fps. Original MP4/audio and source-containing comparisons remain private; public source/assets follow their license records. See `qa/V01_CURRENT_SHOT_STATUS.json` for all24 current shot scopes.

## Current production source

K replaces only the rejected G S08 world hook with `sunset_observed_field_r13.py`. The new world uses one radiance function for every ray family. Ten existing numeric RGB observations are reanchored once through the retained F166 camera. Support is five fixed world frusta, with a3° inward feather that preserves all ten measured directions at unit support. The complete physical prior is unchanged outside support. The native graph adds53 nodes; source/data/runtime guards remain active. SUN, paint, road, camera, compositor and exposure are unchanged. No normalization is applied.

The request is156/166/181 at720×1280,32samples,4threads,3parallel single-frame jobs, with the existing26-pass component probe at181. Native images, AOVs, packed reopen and full-frame appearance must decide. Full144–185 motion remains open. See `qa/observed_sky_r13/HANDOFF.md` and numeric audit; these numerical checks are not native acceptance.

The G helper remains preserved as rejected evidence. Its actual181 reduced the pale hood but made ground and facades substantially too dark. Private source/D/G comparison was inspected. D→G also changes the camera, so those images are not an isolated world delta. Same-camera original F181 is still awaited. See `qa/shared_sky_r13/ACTUAL_G181_*`.

The rear-glass helper and its source-island audit are preserved **inactive**. Its inferred transmission applies only to132 original rear windscreen/quarter-pane faces; it is not hooked or rendered in K. The coherent city-junction/traffic candidate is still being prepared and is not active in K.

## Immutable requests still in progress

- **I** source`e0bfda64cf1045d5a2969fd14c1e51c300e56ae8`, run49232095757:16 stills258/273/300/316/329/356/401/466/475/515/530/559/560/576/594/622. This covers finite coastal clouds, existing H city surface/context, S24 onset and supplemental clean-car scenes. At the last check, plan queued; no new native result claimed.
- **J** source`8a4525e4763db861b9c345f9777b1dfe5676beaa`, run49232568446:386/387/388/390/393/394/395/398. This is the corrected OCIO directory resolution plus two semantic note tracks. Plan queued at last check; no successful active white exporter yet.
- **Original F** source`9071eb2e8446868e9f75761c3f078b081e809a13`, run49226258338:156/166/181,401/410/422 and every492–536. Actual156/166/401/508–511 are now verified. Other requested frames remain pending.
- **F exact-source replay** child`a3659887810811dc433ad6544cf2b2666910b6ab`, run49232113702:attempt1 failed during asset preparation because two unchanged USD100 scan downloads returned HTTP429;35 other asset hashes passed. No Blender execution in that failed attempt. Failed-jobs-only retry was accepted; attempt2 remains pending. The original run keeps progressing and replay dedupe must skip successful/active originals.
- **G exact-source replay** child`c76329792c97a6b1aa525db95a4d6fbc67b95656`, run49232110720:actual181 completed and verified. Its visual result is rejected as described above.

Replay children add only their one transport workflow to the exact old parent tree. They do not relabel source/event SHA or relax the native guards. Any future mixed-plan clip needs explicit provenance joining; existing one-plan assemblers still reject mixed source identities.

## Actual evidence and retained improvements

H2 run49230601521/source`950d1c4de586c3c38f8cf5af14f69d5bba840e8f` produced native500 on hostedUbuntu22 with the pinned Noble24 container, Blender4.3.2 build32f5fdce0a0a/Python3.12/OpenVDB. PNG/ZIP/receipt hashes,9431 active voxels, zero roundtrip error and packed reopen passed. It proves runtime compatibility, not pixel equality across runtimes or visual acceptance. New asphalt detail and facade registration improve; curb topology, traffic, ground palms, glass and smoke still differ.

Original F156/F166 confirm the21.5009mm S08 camera matrix and15 exact packed images. Early road-line registration is reasonable within source blur, while paint/road/skyline/cloud appearance remains open. F401 confirms the27.4997mm cabin camera and31 exact packed images; rim/gear layout improves, but cabin brightness, housing/pillar/background remain open and410/422 are needed.

Original F508–511 PNGs and receipts match the immutable F plan. The four-frame native and private comparison clips encode exact24fps with no missing frames, duration0.166667s. Their adjacent poses were inspected, but they are too short for whole-scene movement acceptance. Current old curb/street placement, front/right smoke and bright rear glazing remain obvious differences. See `qa/departure_r13/ACTUAL_F508_F511_PARTIAL_MOTION_RECEIPT.json`.

R13C ten actual stills300/316/329/387/393/499/500/515/522/530 remain preserved. R13D actual52/181/290 and181 components show that two paint-lobe reductions did not resolve the broad pale hood; do not repeat coat/IOR changes without a new cause. Earlier B195/210/226 dirty-paint improvement is retained as a partial improvement.

Historical R12H has all623 frames in `qa/native_r12h/V01_R12H_HISTORICAL_FULL_623_DIAGNOSTIC.mp4`, an older low-resolution silent diagnostic. It does not certify current output. No full shot currently has established complete current production equivalence and motion acceptance.

## Source changes awaiting their native gates

**S16 coast:** fixed semantic lower-cloud masses with licensed internal detail and continuous optical-depth weather. High cirrus, physical illumination, camera, finite bank, transport, opacity ceiling and radiance transfer are preserved. RationalR8 encoding/decode guards and conservative radiance ceiling<10 are active. I300/316/329 first, then all293–332 at24fps. Details: `qa/V01_R13_S16_FINITE_MASSES_HANDOFF.md`.

**City:** H facade correction and textured surface are active, but street topology/traffic still use the older model. The new finite-junction candidate must jointly ground both curb/walks, palms, van and Yaris with sensible dimensions. Do not bend road to preserve a wrong vehicle path or shrink the van to1.2m height. Keep ego/camera/smoke F while reviewing the actual continuous492–536 clip. Current ego acceleration/slip is not certified as ordinary real driving.

**S24:** current camera/debris/post-impact atmosphere modules are byte-identical to historical H. Legacy warm dust interpolation incorrectly became nonzero at559; the new gate holds its density at0 before560 while preserving post560 values exactly. I559/560/576/594/622 must determine actual appearance. Flash already began560 before this fix; do not call it a new flash-timing correction.

**Currency:** source now changes only note IDs9/10 after the existing parent/support and2/16 stages. Other36 evaluated tracks/UVs/topology are exact. Source identity and pose remain partly ambiguous at exits; these are uniform-aspect cards in an independent FX camera, not recovered physical bill size/3D flight. E2 preserved386/396/401 but failed387/393 before active white export because `system_resource` incorrectly treated a file path as a directory. Directory-first OCIO lookup is corrected; exact6a072a5e… config and color/view/native composition guards stay unchanged. J must validate the real exporter, then383–402 contiguous24fps. No white or note visual pass is claimed.

**S15 diagnosis:** historical Q290 AOV separates a SUN-dominated small glint from the broad WORLD-dominated pale hood. D290 has no new component probe, so Q percentages are not D measurements. Sparse camera-sky/physical-world mismatch also exists, but a whole-upper-sky replacement risks severe side-light changes. Keep SUN/paint/IOR while checking directional support before a bounded candidate; no S15 production lighting edit in K.

## Completion path

Review actual K/I/J and remaining F outputs at identical reference n/24 timestamps, fix causes and render continuous affected spans. Preserve achieved components and rerender only affected scope with explicit source/finishing provenance. Establish complete current623-frame environment coverage before locking V01 environment; then continue the remaining user-defined stages. Successful rendering is never the acceptance criterion.

Audio timing and packet-preserving assembly are specified in `spec/VIDEO_01_AUDIO_CAPTION_REGISTRY.json`. Preserve all original AAC packets and their tail; do not silently trim/normalize or invent a transcript. Subjective audio perception is not yet certified. Source-containing media stays private.
