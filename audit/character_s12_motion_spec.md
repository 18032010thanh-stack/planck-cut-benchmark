# S12 exact character and prop choreography repair

Source: handoff REFERENCE.mp4, decoded indices262–333 (F263–334), 24FPS. The three source-only pose sheets in `qa/takeover/character_s12_pose_sheet_*.jpg` preserve the evidence. No reference pixels are used as rendered actor assets.

## Root cause

The inherited WORK_BOXES table approximates long transitions with linear position changes, although the source cuts between discrete work positions every2–3 frames. Several pose labels also cover the wrong action: e.g. inherited PUSH_BACK315–320 crosses a rear stand, right lathe kneel and near-right kneel. ExactF318 is not sufficient to validate this interval. Source geometry/prop timing must be synchronized with the same discrete event table.

Boxes below are directly measured dominant bright-red **torso/arm bounds**, not claimed full-body segmentation. Coordinates are(x0,y0,x1,y1) on the540×960 analysis canvas. They are used to constrain native draw placement. Bounds in fog or behind props can be partial; those states require direct head/sole observations instead of blindly fitting this box.

| Frame interval | Authored pose/view | Prop interaction | Source red box at start |
|---|---|---|---|
|263–265|frontsweep|Broom, upright two grips|[311, 497, 380, 563]|
|266–267|lowsweep|Broom, diagonal lower sweep|[310, 501, 410, 592]|
|268–270|sweep|Broom, rear upright|[376, 486, 432, 546]|
|271–272|backsweeplow|Broom, rear lowered|[357, 483, 416, 545]|
|273–275|frontsweep|Broom, distant front|Fog/occluded; no reliable red component|
|276–278|lowsweep|Broom, distant lower sweep|[304, 487, 306, 500]|
|279–280|frontsweep|Broom, front right close|[424, 491, 493, 573]|
|281–283|lowsweep|Broom, front right close|[436, 487, 509, 578]|
|284–285|jumpready|Broom overhead; wreck occludes lower body|[77, 460, 126, 508]|
|286–289|jump|Broom overhead jump|[246, 397, 268, 436]|
|290–293|land|Broom retained overhead; knee landing near wreck|[244, 462, 298, 551]|
|294–295|rearraise|Wreck, raised hands behind|[58, 476, 116, 509]|
|296–297|wallpush|Wreck, distant behind|[264, 488, 272, 499]|
|298–299|kneelwork|Wreck, near right rear view|[438, 529, 480, 582]|
|300–302|sidepush|Wreck, profile pushing from mid-left|[238, 481, 272, 520]|
|303–305|pushstand|Wreck, large leaning push left edge|[12, 502, 134, 597]|
|306–307|sidework|Tall pipe equipment at left|[184, 478, 212, 504]|
|308–309|sidepush|Flywheel machine at center|[292, 481, 328, 518]|
|310–311|frontkneel|Metal tub in foreground|[338, 512, 364, 543]|
|312–314|kneelwork|Small center-floor equipment/debris|[256, 505, 279, 531]|
|315–316|beam|Rear standing transition at left|[128, 491, 170, 550]|
|317–319|kneelwork|Lathe at right|[320, 504, 340, 530]|
|320–321|kneelwork|Near-right tall equipment|[388, 522, 420, 566]|
|322–324|sidework|Left pipe equipment|[178, 480, 194, 504]|
|325–326|sidework|Center pipe equipment|[224, 479, 238, 499]|
|327–329|wallleft|Left wall|[22, 485, 62, 526]|
|330–331|wallright|Right wall, actor cropped|[497, 515, 540, 611]|
|332–334|sidelean|Left wall, standing lean|[50, 483, 70, 521]|

## Implementation

Keep the successful broom/jump/lowsweep curves and the newly corrected downward head on the large push. Add only missing stance silhouettes: rear lower sweep, profile work/push, front kneel, side wall lean and back kneel with forward grips. Use separate scene states for observed cuts; stop synthesizing travel between unrelated work points. Keep actual camera transforms baked and publish native world grip anchors for the environment's held props. Source animation has held drawings; artificial sinusoidal gait on stationary work poses is removed.

Verification requires the full263–334 clip at24FPS plus exact anchors263,266,268,271,274,277,279,281,284,288,291,294,296,299,301,305,307,309,311,313,316,318,321,323,326,329,331,334. Head/cuff/hand silhouette checks and floor/prop contacts are separate from the trajectory fit. A coordinate or data check is not visual approval.

Status: exact source audit complete; motion candidate in implementation after R01 commit ee402e5b524739af9952c3147e2deb5ede2c3a23.
