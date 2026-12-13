# R03 consolidated cleanup/environment repair — frozen native draft

Status: native geometry/event checks passed their stated scope. Actual GitHub production images remain required. No local render was performed. Parent applies this two-file environment patch with the independent character and S08 camera patches.

## Frozen handoff

- Base: `c36f150f014a56ed7bd548e7a18297b5f68877e3`.
- Environment patch: `audit/patches/R03_ENVIRONMENT_CONSOLIDATED.patch`.
- Native report: `qa/r03/consolidated_cleanup_native.json`.
- Reproducible non-render inspector: `audit/inspect_consolidated_cleanup_draft.py`.
- Official Blender4.3.2, two threads; source hashes unchanged throughout the67-second final check.
- The patch includes only `V2/foundation/ruin_v3.py` and the cleanup sections of `V2/foundation/film_environment.py`. S08 camera worktree edits separate build_park sections; merge deliberately.
- Character integration used new `floorworkkneel`, `tubkneel`, and `floorcrouch`, the fixed placement-bbox fallback, and exterior binding for both S12_PUSH_NEAR_WRECK and S12_KNEEL_TUB. These character files are not included in the environment patch.

## 1. Retained local work target

Exact source282–285 clears the bulk floor layer at283 while retaining a low dark rubble mound before the flywheel. The source311–315 context shows bent forward/down arms working at this mound312–314; the mound disappears315 while the flywheel remains. Current c00 actual312–314 solved stand/body silhouette clearance but still showed empty floor and resting-looking hands. All debris was hidden together at283; no independent local group existed.

The patch adds one small native procedural group, `local_mound`, with three actual meshes: dark bed, angular aggregate, and a grounded exposed fragment. It reuses the current rubble/damaged/plaster/brick materials and existing maps. Its independent Random(314315) does not consume the established debris RNG. The visible group exists283–314, is absent315 onward, and returns only at the source's old-equipment flashback366. Existing flywheel/engine/tub scale and placement are unchanged.

The main footprint is centered(1.02,10.86), radii(.68,.58), with a small left tongue centered(.63,10.26), radii(.22,.31). This keeps the mound behind the already accepted308–309 planted-foot area. The rejected first ellipse that blocked existing shoes is preserved separately in `local_mound_draft_initial_foot_overlap.json`; it is not the chosen geometry.

Fresh floorwork hands use two exposed fragment surfaces, in meters:

| Surface | World XYZ | Native pixel target | Final hand-to-actual-mesh gap |
| --- | --- | --- | --- |
| A, far |(.540000,10.023804,.263000)|(579.226,1086.195)|0.669mm|
| B, near |(.670000,10.019592,.289000)|(592.658,1083.564)|0.122mm|

The actor's accepted planted lower contours and body-fit box remain fixed. All sampled312–314 hand/head/torso/leg/shoe contours clear the new mound; it adds zero sampled occlusions to308–309. The actual render must still show a believable low cleanup action and material integration. This is not a claim of exact floor contact or a high flywheel-shaft grip.

## 2. Intact tub, fresh visible rim arms

Actual310–311's low wrists were inside the recess; the near wall hid both hands. The tub remains intact and dimensionally unchanged. The character patch independently draws connected bent sleeves and palms aimed at the evaluated folded rim, then uses the existing exterior-depth method. This preserves the new 2D artwork's screen projection while locating its flat arm groups before the real surface.

Both310/311 have nearest actual-mesh wrist distances1.610/1.977mm and camera-ray clearancesapproximately2mm. All1950 sampled vertices from the new sleeve/palm/finger/outer-ink curves have zero blockers against the tub, mound, flywheel and lathe. The native report records actual surface names and world coordinates. These are geometry checks; actual GitHub pictures decide the action's readability.

## 3. Source-aligned fixture installation

Exact source353 introduces the black conduits. Lamps install rear-left355, rear-right357, middle-left358 and middle-right359. Current c00 had conduit354; all lamp geometry356; area-light energy interpolated from0@354 to70@356. Therefore355 lit an invisible fixture. The current middle row contained only a left lamp, leaving three visible bars instead of the source's four.

The patch changes only installation events and reuses one existing assembly for this cut. In S13, the complete off-crop front-right housing, two diffusers, two suspension rods and their matching area light move rigidly by(−.5,+6.85,0) to(1.4,10.35). No dimensions/materials/energy values change. Later finished-room shots use their original accepted layout. All physical and area-light parts install together; energy keys are CONSTANT and synchronized to visibility.

| Frame | Restored conduits | On-screen installed lamps | Energized existing lights | Pre-install energy violations |
| --- | --- | --- | --- | --- |
|352|0|0|0|0|
|353–354|5|0|0|0|
|355–356|5|1|1|0|
|357|5|2|2|0|
|358|5|3|3|0|
|359–366|5|4|5|0|

The fifth light at359 is the retained off-screen front-left fixture. The moved housing projects near(663.49,701.92)native pixels. This is a source-supported cut-specific staging adjustment, not a change to accepted later-room appearance.

Actual evaluated fixture-related transforms, materials, visibility and light shape/size/energy were compared with the frozen base environment module: all50 selected S12/F321 objects and41 S18/F489 objects match exactly. This assertion concerns fixtures, not the intentionally new mound. The S13-only guard prevents the relocation from executing in other shots.

## 4. Dirty-floor flashback366

Reference357–363 retains the old mottled floor.364–365 are fully white;366 exposes old machinery and dirty floor for one frame;367 cuts outside. Current c00 uses a clean floor at366. The patch restores only the existing dirty slab366 and hides only its matching clean copy.364–365 and367 retain their prior clean state. Native checks confirm exactly one floor visible at each boundary; mound/old machinery return366 does not obscure sampled actor contours.

## Affected native frames and reuse

Environment-only conservative scope: **283–314,353,355–366**. The moved light changes native364–365 even though finishing makes both white, so these raw frames are regenerated. Fresh character scopes310–314 and352–353 are managed by the character patch. Unchanged current frames are reused only under the parent's complete dependency proof; no historical c00 output is relabeled as a new render.

The115 preservation-manifest binary/support members are unchanged: this is procedural native geometry and existing-assembly/material reuse, with no new texture or downloaded asset. V1, existing accepted assets, global view transform/exposure and post flash timing/alpha are untouched.

## Required actual production gate

Review continuous cleanup283–315 and installation352–366 at24FPS, especially: no new mound/sole occlusion308–309; visible and connected rim hands310–311; low target/reach312–314; source floor crouch352–353; pipes353; one/two/three/four visible lamps355/357/358/359; no light before its fixture; no ceiling/beam break; correct366 dirty-floor/old-machine flash and preserved chroma. Full final-film QA and audio gates remain open.

## File hashes

- `V2/foundation/film_environment.py`: `82d0be0047fdae1ae8eaed8c311ba88f0cfadcffb163db2d56b2b333d1268cb5`
- `V2/foundation/ruin_v3.py`: `f0f89601a714f5c37386268cd630bf458dd77df50e641797573ad1695bf90f06`
- `qa/r03/consolidated_cleanup_native.json`: `292aee6226d5fb92a54e7b628952de1f6014dd49784b09b28142eae7ef1fd105`
- `audit/patches/R03_ENVIRONMENT_CONSOLIDATED.patch`: `31e3aa4d1704fecc098f0346bc5ea62558ce207b98f7440e3c3a39ade510479c`
