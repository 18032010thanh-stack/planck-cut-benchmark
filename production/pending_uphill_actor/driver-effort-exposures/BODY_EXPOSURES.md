# U18/U19 visible body exposures

**Five held poses are visible: U18 has two; U19 has three.** The additional body boundary is **F369**, even though the open-mouth face family remains unchanged from F363. No continuously interpolated body motion is visible between these exposures.

Source: `sediment://file_00000000d7ec82128de107385f917a98`, video SHA `83bf8e41a40a04378efabce14014fd713410a3f96b446dd6a15f9d14c9e589a8`. Video Tool inspection began every four frames, then covered **all35 frames F336–370 at24fps,540×960**, with pagination. No audio was inspected.

| Inclusive frames | Visible crown top Y | Visible neck center (X,Y) | Visible body behavior |
|---|---:|---:|---|
|336–358|≈748|≈(533,1052)|Held three-quarter head and red shoulder/chest patch. Crown partly behind mirror.|
|359–360|≈717|≈(500,1043)|Steps to more frontal head/changed shoulder contour. Chin height stays similar; not a rigid upward translation.|
|361–362|≈550|≈(467,1105)|Held low-angle clenched pose; gray leg lower-right.|
|363–368|≈512|≈(465,1100)|Steps to open mouth; head top rises, foreground leg jumps up/left and covers more chest.|
|369–370|≈454|≈(476,1055)|Steps again: head/shoulders rise, leg moves right/down, more torso becomes visible. Same open-mouth face family.|

Coordinates are approximate **1080×1920 source pixels**, top-left origin; allow roughly±20px. Crown values denote the visible contour only; neck centers denote visible skin, not anatomical or rig joints. Endpoint values reuse the existing `late-driver-landmarks` observations where applicable, checked against this dense source pass. The middle U19 pose was measured manually in this pass.

Adjacent frames confirm switches **358→359**, **362→363**, **368→369**. All frames inside each listed exposure were viewed; no intervening pose was visible. Minor compression/glass differences are not evidence of actor motion.

For later native staging, representatives **336,359,361,363,369** cover the five observed actor poses. Keep holds; do not interpolate new movement from endpoint positions. Crown displacement alone cannot drive the whole body: the jaw, neck, shoulder contour and foreground leg do not move as one rigid unit. The near bottom hand stays in approximately the same cropped region in U19, while the sleeve bend changes. Hands behind the wheel and hidden joints remain unmeasured.

This is a source timing note only. No drawings, head functions, actor adapters, scene objects, timeline code or renders changed. The five actor poses do not establish a final render count before future contact and occlusion authoring.
