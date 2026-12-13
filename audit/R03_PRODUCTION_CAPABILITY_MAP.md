# Dream House V2 R03 — reusable production capabilities

## Stable production entry points

| Capability | Authoritative source | Reuse rule |
|---|---|---|
| Native2D fill/ink, palette, source paths | V2/foundation/art_v3/drawing.py and character_bible.json | Preserve contour/ink conventions and native curves; choose a coherent authored view |
| Main pose library and distinct rear view69 | poses.py, especially _rear_think_head69 and rear_hero | Reuse the same view/action at a compatible camera; author a new drawing for another view |
| Action-specific knees, push, repair and work poses | poses_ab.py:authored_pose | Preserve uniformly drawn proportions and sole/contact anchors; never fit an unrelated pose with separate width/height scaling |
| Head views and coordinated facial axes | views.py:hero_turn and poses.py:head/face | Eye, brow, nose, mouth, chin and ear must agree on yaw/pitch |
| Expressions and dialogue | expressions.py and expressions_dialogue.py | Keep measured visibility/timing and coherent head volume; expressions are not independent floating facial parts |
| Hand silhouettes | hands.py plus action-specific paths in poses_ab.py | Select open, relaxed, supporting, gripping or pressed-palm drawings according to real contact |
| Hidden B construction/support | pose_support.json and pose_support.py | Use joints/contact/depth to inform2D art; guides stay hidden; metadata checks do not establish visible aesthetic quality |
| Exterior car interaction | pose_support.py:bind_exterior_push_arms | Fresh2D sleeves/palms can be uniformly depth-bound to a real visible panel; do not confuse a hidden recess with visible contact |
| Whole-shot state cache and baked animation | film_actors.py:actor_state,install_actor_for_frame,bake_film_actors | Bake complete shot intervals before chunking so neighboring render jobs reproduce the same animation state |
| High-five and final step | motion.py:highfive_582_599 and highfive_final_step.py | Preserve shared contact and root/sole anchors; final599state is separately authored, never reuse598as filler |
| Camera fitting and motion | cameras_v3.py,camera_motion_v3.py,opening_motion_v3.py and measured JSON | Keep source frames/time and full-scene composition; verify both projected positions and environmental depth |
| Reused3D environment | architecture_v3.py,interiors_v3.py,exteriors_v3.py,street_v3.py,ruin_v3.py,film_environment.py | Preserve passing asset staging/material/visibility; independently adjust only the scene that requires it |
| Lighting and materials | scene_lighting.py,materials/materials.py plus source manifests | Evaluate actual depth/contrast/atmosphere; do not approve solely from coordinate or energy numbers |
| Scene construction and source embedding | build_v3.py | Real production scene is authoritative; all geometry is native and assets are source-locked |
| Asset imports and rights provenance | infra/foundation_v3_assets.json,foundation_v3_model_locks.json and material/sky/source manifests | Reuse locked assets with their actual license scope and preparation receipts; do not silently replace models |
| Measured typography/effects/audio | shared/finish_video.py,tools/post_effects.py,reference_effects.json,audio/SOURCE_AUDIO.json | Use own rendered images and procedural effects; supplied reference contributes its permitted original soundtrack only |
| Source-bound GitHub rendering | infra/plan.py,render_job.py,reuse_policy.py,fetch_prior.py,assemble.py,finish_delivery.py | Exact frame source/quality/PNG hashes and original receipts are required; selectively reuse only declared unaffected ranges |
| Private full-video comparison | qa/r03/make_synced_video_comparison.py | Both videos begin at frame1/time0; no interpolation; preserve one copy of original audio; never use comparison images as production |

All art paths in the table are relative to V2/foundation/art_v3 unless otherwise stated. Prior film_library_e Blender files remain historical; newR03source and final artifact manifests identify the current construction. A reusable native archive must include the highfive_final_step module and hidden support data as well as the older drawing modules.

## Reusable lessons from actual failures

- A correct wrist distance can coexist with a hidden forearm, severed-looking sole or head edge behind a wheel. Inspect the complete visible silhouette and actual motion.
- Three-quarter face changes must be authored coherently; isolated nose/eye edits caused the earlier extra-eye appearance and direction conflicts.
- Separate cached states when the source has distinct gestures. F0069thinking andF0070–0085rear stance cannot share a frozen hand state.
- Prefer one physically plausible prop root and grounded dimensions. Do not move a wheel each frame to avoid the actor; preserve contact across neighboring actions.
- Viewport-hidden guide transforms can be stale after frame changes. Read the saved native F-curves for guide evidence while preserving visible artwork.
- Preserve the auxiliary pass source independently from beauty pictures. A changed hand can affect the hero alpha sequence even while warehouse main frames remain unchanged.
- Repeated YUV flash blending can destroy color. Blend measured white wash in RGB and document subsequent color-conversion differences.
- Source commit changes alone neither require a whole-film rerender nor justify frame reuse. Use the complete native dependency diff, actual visibility scope, immutable render profile and original leaf receipts.
- Native checks support the render, they cannot replace it. Three final reviews are performed on the finished599-frame film, not inferred from previous risk-frame passes.

## Final preservation record

The final acceptance/checkpoint report will bind the approved movie checksum, source commit, all original frame runs, current source identity, postproduction hashes, native library archive and three final QA reports. Until that report is issued, this map describes available capabilities and reviewed methods, not final-film acceptance.
