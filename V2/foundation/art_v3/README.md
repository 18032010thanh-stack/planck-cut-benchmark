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

These are foundation probes, **not a complete599-frame replacement animation**. The old environment in the probe images is explicitly `ENVIRONMENT_FAIL`; it is preserved only to isolate the character comparison. A technical render success is not a scene-final pass.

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

`expressions.py` contains the observed185–199 sequence. Source measurements at185/186/190/194/196/199 retain image hashes. Actual replay exposed two additional requirements:192/193 hold a medium head before the larger194 pose, and their fully visible fingers cannot use a cropped194 hand drawing. Dedicated complete hands and matching sleeve keys implement that transition. The latest source fix still needs its targeted replay; the earlierC clip is preserved as diagnostic evidence rather than marked final.

`poses.py` expands only film-required poses in the same authored language. Actual360×640 Cycles16 probes for60,105,170,255 are in `evidence/pose_grid_a/`. The corresponding comparison sheet shows dismissing, shrugging, happy hanging arms and kneeling with hands touching temples. The medium-pose closed arm-attachment ink was identified in actual output and removed in source; this narrow contour change is pending the next render. These images retain the rejected baseline environment to isolate artwork, so they do not pass background, lighting, staging or full-scene quality.
