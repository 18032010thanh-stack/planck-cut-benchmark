# V2 art_v3 — authored 2D character foundation

This is the active character module after the user's scope change to one final V2 with custom/hybrid work permitted. The first new Bézier portrait was authored under V1R23 and migrated explicitly; its V1 source, scene and image remain archived unchanged. `MIGRATION_PROVENANCE.json` identifies that source. No old `Cartoon`/`poly` character geometry or V2 casual-walker geometry is part of the replacement artwork.

## Representation

`drawing.py` contains intentional cubic Bézier fill contours and separate ink strokes. The torso, sleeve, hand, head, hair, eyelid, brow, mouth and flat shadow shapes are authored from direct observation. The code does not load reference images, trace pixels, use AI images, or smooth the old polygon puppet. Angular hair and pointed facial tension are retained where the reference drawing calls for them; soft fabric, jaw, hands and elbows are designed with continuous curves.

All visible replacement parts are native editable Blender `CURVE` objects. Control groups carry meaningful drawing pivots for the head, hood, torso and each arm. Ink is a separate flattened curve stroke so its thickness is independent of fill topology. A final outline is placed above the near crossed-arm shadow, correcting the firstF24 probe's layering defect.

The540×960 coordinate system is a reusable drawing canvas. It does not depend on any baseline world camera position. `Drawing(scene, name, depth, frame)` maps that canvas to the current camera at a supplied world depth. The probe runner defaults to the existing camera focus distance, preserving focus and unchanged camera matrix/lens. The parent architecture system can supply new staging depths and normalized screen anchors without changing the character drawings.

## Actual gate poses

| Function | Actual film pose | Current evidence |
|---|---|---|
|`hero_cross24`|Three-quarter portrait, closed lids, relaxed grin, high crossed forearms and biceps grip.|First actual Blender result archived under V1R23; V2 source includes the final-ink repair.|
|`hero_grimace194`|Front squeezed grimace, authored teeth opening and pinched brows, relaxed hanging arms/hands.|`evidence/f194_b/frame_0194.png`,540×960 Cycles16; exact source/render hashes and timing in its receipt.|
|`hero_profile588`|Right profile, hand cocked beside own head, bent near knee.|Purpose-drawn profile; no front-plate rotation. Red lower legs beneath the source bench are explicitly labelled continuity extrapolation.|
|`friend_profile588`|Left profile, connected neck/collar, near arm relaxed, far palm extended before contact.|Purpose-drawn face, short sleeve, continuous hand/forearm and shaped trousers.|

These were the initial foundation probes. The module now authors the full599-frame actor-state/visibility schedule and persists it as native Blender data; that coverage is **not an integrated final-animation quality pass**. The old environment in the first probe images is explicitly `ENVIRONMENT_FAIL`; it is preserved only to isolate the character comparison. A technical render success is not a scene-final pass.

## Probe runner

`render_probe.py` opens a packed environment with script auto-execution disabled. It never runs the baseline builder. It hides the baseline actor objects, creates only the requested new drawing, preserves camera matrix/lens and renders the actual frame. It can save the scene with the new curve data and embedded source for review.

```bash
blender -b -t 4 --disable-autoexec -P project/V2/foundation/art_v3/render_probe.py -- \
  --scene path/to/packed_environment.blend --output output/art194 \
  --frame 194 --width 540 --height 960 --samples 16 --save-blend
```

## Required next evidence

The actual three-view drawings must pass direct reference review before expanding to other film-required states. Subsequent animation must preserve hand/prop contact, connected neck and limbs, meaningful elbow/knee deformation, and the source's expression changes. For example, contact-sheet observations show S02 changes from disapproval to grin and back through speech shapes; S06 remains crossed through88 and opens the shrug at89; grimace begins185, lasts through195 and changes to a worried/downturned state196–199. These observations require native detail checks when those states are implemented.

Existing correct timeline/contact data can be reused as controls, with drawings and deformation authored to meet those targets. Contact589 and recoil must be verified in clean beauty clips; impact flashes cannot conceal defects. Ground-contact shadows and full production occlusion remain pending integration with the parent's new architecture. The initial art curves are camera-visible flat artwork; they do not yet provide a validated physical shadow system.

Exact receipts, source snapshots, rejected-attempt notes and comparison images live in `evidence/`. Reference images appear only in clearly labelled analysis/comparison panels. They never become render assets.

## Native motion and required-pose expansion

`motion.py` authors the18-frame582–599 high-five with native Bézier shape keys, native part transforms and visibility actions. The cleanC replay opens its saved `.blend` with auto-execution disabled and never calls the builder. Direct clip review sees the held wind-up through588, contact589, the forward step and recovered/bent legs by598. The geometry is still layered2.5D artwork; hand layering is not a claim of volumetric anatomical contact. Infra independently verified83 authored curves,50 shape-key objects,78 visible curves in each film state, correct hand replacement through599 and zero visibility at600. Its sole load handler is Blender's built-in pose-library callback; frame-change and dependency-graph handlers are empty.

`expressions.py` contains the observed185–199 sequence. Source measurements at185/186/190/194/196/199 retain image hashes. Actual replay exposed two additional requirements:192/193 hold a medium head before the larger194 pose, and their fully visible fingers cannot use a cropped194 hand drawing. Dedicated complete hands and matching sleeve keys implement that transition. The final15-frame native replay in `evidence/film_library_c/native_replay_clips/FRONT_185_199_NATIVE_REPLAY.mp4` was reviewed at all15 frames against the source: connected complete hands at192/193, the larger grimace194/195 and the worried state196 are visible at the required times. The earlier disconnected-hand attemptD remains rejected evidence; the selected hand repair was first seen in `front_states_e/frame_0192.png`.

`poses.py` expands only film-required poses in the same authored language. Actual360×640 Cycles16 probes for60,105,170,255 are in `evidence/pose_grid_a/`. The corresponding comparison sheet shows dismissing, shrugging, happy hanging arms and kneeling with hands touching temples. The follow-up actual540×960 images in `evidence/pose_grid_b/` verify the narrower contour repair at arm attachments, asymmetric F60 weighted/pinched black eyes and curved F105 fingers/knuckles. These images retain the rejected baseline environment to isolate artwork, so they do not pass background, lighting, staging or full-scene quality.

The C neutral library was independently reopened with script auto-execution disabled. Its32 drawing roots retain all required per-frame transform keys;1,231 authored curves,95 shape-key objects and2,462 visibility channels persisted. Required state visibility passed at24/192/196/293/423/589; no actor curves were visible at220/555/574/600. The only load callback was Blender's built-in pose-library callback, with no frame-change/dependency-graph handlers. This is a serialization and coverage result, not a visual or contact score.

The73-frame cleanup replay263–335 was reviewed at13 matching source action keys, then277–294 was checked densely at24fps in the source. That review found a real C error: upright front sweeping was reused at281 and the left-side jump anticipation284/285 was absent. RevisionD separates upright279/280, bent low-broom281–283, anticipation284/285, airborne286–289 and rear landing290–294 with the broom retained. The observed step from rear278 to foreground279 is keyed as a one-frame move, rather than a premature smooth return. All whole-body placement boxes remain artist estimates; the occluded lower body284/285 is explicitly an inference. Environment occlusion, machine contact and shadows require the integrated scene.

`evidence/film_library_d/native_replay_277_294/CLEANUP_277_294_NATIVE_REPLAY.mp4` reopens the savedD scene without the builder. All18 frames were viewed at24fps; the corrected state order, broom retention and two airborne heights persist. Its measured render total is21.373 seconds at216×384/8 samples; that is a diagnostic render cost, not an estimate of native final production time. The companion comparison is `CLEANUP_D_POSE_COMPARE.jpg`. D was independently audited without rendering or resaving:34 native drawing roots,1,328 authored curves,103 shape-key objects and599 coverage rows persist, with correct state visibility279/281/284/286/290. Actor identity count remains two; drawing states are not counted as separate models.

The stableD snapshot is recorded in `evidence/film_library_d/CHARACTER_FREEZE.json`. It is ready for integrated camera, occlusion and contact review, **not a blanket visual pass**. Specific remaining differences include fine face/cloth contour differences, approximate small-actor body extents and the anticipation broom dimensions; the rear kneel's full depth and machine-facing grips cannot be validated on a neutral stage. The final camera/architecture integration must preserve the source-scale placements while giving the artwork appropriate3D depth.

## Film shot API and integration contract

Add this directory to Blender Python's import path, then import `film_actors`.

```python
from film_actors import install_actor_for_frame, bake_film_actors, save_art_library

# After the root builder has created/keyed all shot cameras:
records = install_actor_for_frame(scene, 255, camera=scene.camera)

# Optional placement corrections supplied by the environment owner:
records = install_actor_for_frame(
    scene, 310, camera=scene.camera,
    placement={"hero": {"depth_m": 5.2, "screen_offset": [0.01, -0.02]}}
)

# Build-time native baking, never a frame-change callback:
ledger = bake_film_actors(scene, range(1, 600), camera=scene.camera)
save_art_library(scene, "V2_AUTHORED_CHARACTERS.blend")
```

`placement` is keyed by `hero` and `friend`. Supported values are `depth_m`, `ground_z`, `source_bbox`/`canvas_bbox`, `offset_px`, normalized `screen_offset`, and `scale_xy`. Canvas coordinates use540×960; the default artist-designed placement is independent of the scene's world axes. Returned records identify actor/state/root/curve count, source and target work bounds, and the native drawing's grip anchors in both canvas and world coordinates. An environment prop can be staged to those hand anchors without changing the drawing style.

The lazy state library covers rear house views, crossed arms, dismissing, shrugging, happy front,185–199 front expressions, kneeling, sweep/jump/push/hang/run, outside dialogue, reverse shot, remote, wide reveal, small car-showcase pair and high-five. The states532–581 deliberately contain no actors, including the gym, bed and desk inserts; likewise200–248 is the empty ruin reveal. `actor_state` and `NO_ACTOR_RANGES` expose the exact schedule. This is authored-state coverage, not a claim that every action has passed its integrated motion review.

S23 is special: create/key the new S23 camera before the first S23 call. `highfive_582_599` recalculates every frame's world placement using that camera and the validated source-scale sole anchors. The API preserves those matrices and the native palm ordering unless an explicit S23 placement override is supplied. A generic override would replace that calibration, so it should only be used for a deliberate restaging with renewed contact review. S09 preserves all head, hood, sleeve, complete-hand and face actions while rekeying its root to the current camera.

For141–161 hero-isolation auxiliary plates, use a copied diagnostic scene and `force_stage="S08_PERFECT"`; isolate/mute its native visibility in that dedicated pass. Main-film visibility remains155–184, with185 belonging to the grimace state. No auxiliary pass should overwrite the saved film's actions. The root post process owns the warehouse/park/hero dissolves.

`render_actor_grid.py` provides a small neutral scene for native curve/pose validation. It never opens an environment or a reference raster. Its output is explicitly labelled `ACTOR_ONLY_DIAGNOSTIC_ENVIRONMENT_NOT_INCLUDED`. `save_art_library` writes only authored collections, materials, curves, shape keys, actions and embedded source; the old environment and HDRI are not dependencies of that library.

Ground shadows, scene-specific prop contacts, camera staging and the complete source gesture cadence remain integrated QA responsibilities. The default work-motion boxes are derived from measured red-shirt trajectory bounds plus the designed body proportions; their full-body extents are inferences and must not be described as exact source segmentation.

### Observed dialogue pass E — native freeze, integrated review pending

`expressions_dialogue.py` is a new explicit dependency of `film_actors.py`. It is called after the broad shot-visibility keys, so its individual mouth/gesture intervals survive native replay. The library embeds all six character source modules. The stable D snapshot remains unchanged in `evidence/film_library_d`.

The observation record is `measurements/DIALOGUE_SOURCE_STATES.json`. Every native face crop was inspected for162–184,367–413,414–432 and433–445; the source-only crop sheets and hashes are under `evidence/dialogue_reference`. The implementation loads no raster from those files. Source mouth changes are keyed as deliberate drawings, without generated lip-sync or an invented blinking cycle.

The happy hero has a closed mouth at165–166, pinched teeth171–173, open oval174–176, smaller opening177–178 and the observed teeth grin in the other inspected intervals. Its small upward head movement is an explicitly labelled visual estimate around the170 drawing. The green friend has the observed speech-mouth changes, a low hand at367–370, waist gesture371–392, rising far palm393–394, two open palms/upper-body lean395–412 and profile turn413. The reverse question faces left in414–427, then becomes frontal with both hands raised428–432. The listening hero's face is held; the remote shot also holds its face and only adds the thumb press440–443/release444–445. S19 replaces the friend with a frontal, arms-down, closed-eye grin drawing while preserving its measured root/sole anchors and the hero.

The artwork and actions for24,185–199,582–599, and the work sequence D are not edited by this pass. Root motion, environment lighting, occlusion and final shot composition remain outside this helper. Neutral clips establish the authored state and gesture cadence only; they do not establish physical prop contact or complete-film quality.

The stable E record is `evidence/film_library_e/CHARACTER_FREEZE.json`. Fifteen actual360×640 keyframes took8.923s of reported render time; four native replay clips cover57frames at216×384 and took45.763s. The perfect/intro clips were inspected at12fps, and391–399 plus411–432 at the full24fps. The saved scene was opened with automatic script execution disabled and rendered without the builder. All mouth/gesture transitions in that review persisted, including profile413 and frontal two-handed question428; the held listening face was not given invented speech. The small art-only library is843,646bytes and the neutral replay scene889,759bytes. These are foundation artifacts, not the final video. Remote440/444 was inspected as actual stills. The scene-specific camera/occlusion/contact/audio checks remain pending integration.
