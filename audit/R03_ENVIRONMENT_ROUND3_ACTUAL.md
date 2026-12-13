# R03 round3 — environment actual-image review

GitHub run `49091680447`, checkpoint `0f4a3a15b4caa5a8d93c88d8a16f4353bcce56ed`, variant `d8f283e4b7604ef07f6d08721b9da400a49bad81bddde78b0a837b8b24a8afc2`.

## Verdict

**Hold for physical correction: F0299 engine base hides the feet; F0314 stationary flywheel/stand crosses head, wrist and front-knee contours.** Hand/center-joint measurements did not detect the full silhouette failures. Root requested one coherent, bounded correction batch; no blind prop teleport is accepted.

14 verified actual frames reviewed, including every listed priority frame. S09 focus, F321 cast material and S20 car/chair composition pass their targeted changes. F0366 exposed a separate flash chroma defect, now corrected and checked from the identical native frame; see `audit/R03_FLASH_CHROMA_FIX.md`.

## Actual-image findings

### F0073 — PASS_S05_ENVIRONMENT_SAMPLE

Image SHA256: `005248d8564934b7570810c3c18b42f8129d502274f94beaa874e82875912242`.

The real building, tree and road layers show strong horizontal sweep blur while the foreground figure remains legible.

Residual differences: Existing architecture, glazing, sky and foliage-shadow differences remain.

Separate still sample of environment continuity; no full motion or actor-path pass asserted.

### F0076 — PASS_S05_ENVIRONMENT_SAMPLE

Image SHA256: `a3c67041a9fc4a941c48f5b3d589f8189104387becc64eaf63ffe210dbfd4669`.

Modern-house entry, road and sidewalk retain coherent depth during the blurred sweep.

Residual differences: Existing architecture, glazing, sky and foliage-shadow differences remain.

Separate still sample of environment continuity; no full motion or actor-path pass asserted.

### F0081 — PASS_S05_ENVIRONMENT_SAMPLE

Image SHA256: `342810b2a3874fdc91674463dea2b45504b00258d8b4bd35c29519f38e87e107`.

The house view is resolved after the sweep; facade, road and sidewalk remain coherent without a clipping hole.

Residual differences: Existing architecture, glazing, sky and foliage-shadow differences remain.

Separate still sample of environment continuity; no full motion or actor-path pass asserted.

### F0085 — PASS_ENVIRONMENT_CONTINUITY

Image SHA256: `5a7cfb4f7c033f8ad8a5fa23c30ce8cf75d1d619c18fbb1d50c112eabe7b4111`.

House, road and sidewalk remain separate coherent depth layers; no new empty gap, clipping hole or foreground obstruction.

Residual differences: Windows remain darker and more opaque than the source; foliage shadow pattern is weaker.

Environment-only still inspection; S05 trajectory and actor pose reviewed separately.

### F0185 — PASS_TARGETED_DOF_CORRECTION

Image SHA256: `bf6761367e646c89cc15e7ab44fcddfc06d7ec4b6bb9f5e4bd16174959f62f32`.

Background trees, houses and road are visibly softened while authored face and outlines remain crisp. Original entry view retains coherent road/sky depth without a new focus artifact.

Residual differences: Wider sky opening and simplified distant horizon remain reference-fidelity differences.

This passes the missing-focus correction, not an exact backdrop match.

### F0220 — PASS_NO_NEW_CONTEXT_FAILURE

Image SHA256: `fbc4e2b1fce175cfa37daadaf0100c66505d6b528f133f333c5339b0a3784103`.

Near wreck, layered rubble and stationary machinery retain a coherent ruin layout after the engine/base-material changes.

Residual differences: Engine is more tightly cropped than source; room is darker and less hazy.

No new physical failure found in this wide context. F299 is checked separately and does fail foot clearance.

### F0299 — FAIL_ENGINE_BASE_FOOT_OCCLUSION

Image SHA256: `8b9bb716fcb851f187d5e303c70fd4060ae492c30b67d8bac7fc149d0c7526bc`.

Hand-to-rib proximity improved, but engine plinth hides most lower shoe contours and splits the rear sole into a small disconnected visible fragment. Actual image makes the kneeling figure read as partly inside the machine.

Residual differences: Reference knees and sole sit outside the machine foot.

Native22.7/24.0mm wrist distances are not sufficient. Root requested a physically supported lower, narrower base candidate while preserving ribs, engine root and hand contacts; investigation pending.

### F0305 — LIMITED_PASS_PHYSICAL_CAR_STAGING_WITH_ARM_VISIBILITY_RESIDUAL

Image SHA256: `ba0cd1cd0bb2ded6bd456e78099efe305db850f51d83bdf28fcb2933ec0d24b5`.

Car and figure remain grounded; torso and both legs are visible.

Residual differences: Near forearm/hand is largely covered by the car edge; source exposes more diagonal forearm. Bowed-head expression remains less pronounced than source; character owner assesses the pose.

Native18/14mm wrist distances support contact only, not complete arm visibility. No unreviewed rigid car move recommended.

### F0314 — FAIL_STAND_AND_WHEEL_OCCLUSION

Image SHA256: `b7e51910385d21f4926c784d677a3af36bb4c0cf91b5779472ba0b9d9a2a47ae`.

Actual stand covers near wrist and front knee; enlarged view also shows the wheel crossing part of the head contour.

Residual differences: Source figure is more clearly separated left of the machine, hands low over the debris/work area.

Native near wrist is about0.538m from stand and column is about0.72m closer to camera. Do not infer contact from image overlap. A grounded actor placement candidate is being investigated without moving the stationary flywheel or changing308/309.

### F0321 — PASS_TARGETED_CAST_BASE_AND_CONTACT_READING

Image SHA256: `72eaec4ac3787daf965f84fa0c8f7c7dfaf9b521a6a8aa5ef9008cbd68207954`.

New housing reads dark cast metal with sparse rust rather than a brown cabinet. Rightward kneel, lower hands at casing and distinct feet remain readable.

Residual differences: Base is broader/blockier than reference; room finish remains cleaner/cooler.

Native19/16mm true-mesh wrist proximity supports the actual working-pose reading. No exact all-shoe-floor claim.

### F0366 — PASS_ENVIRONMENT_OCCLUSION_WITH_GESTURE_LIMIT

Image SHA256: `255bbcf218614a77f96cacc39925a5bbf8ff9e24565634ba40337b5223328324`.

Restored foreground engine is visible at right without a new overlap across the actor. Rightward front knee and trailing left shin are legible; raised near hand and head contours remain visible.

Residual differences: Room materials and machinery silhouettes remain simpler than reference.

Raised hand is reviewed as a visible gesture, not asserted machine contact. The source frame is under flash fade; raw PNG lacks post-production flash and title, so finished-frame validation remains separate. No claim of exact shoe-floor contact.

Finished flash: Original finish lost red/yellow chroma. Corrected same-native-frame diagnostic preserves pale hoodie/title under measured wash; full flash sequence still requires final review.

### F0423 — PASS_NO_NEW_ENVIRONMENT_FAILURE

Image SHA256: `e22171a5874bd07c054ebf740c745854c246a73812624974f3b196106ce74a6c`.

Doorway and paving structure remain coherent and both figures are visible.

Residual differences: Simplified green horizon, less reflective road and foreground rail remain inherited source differences.

No new environment changes were introduced for this corrective frame; actor and effects checks are separate.

### F0540 — PASS_TARGETED_FOREGROUND_COMPOSITION

Image SHA256: `92e589fba301a729d934c48e8c6cce4a146e2e20d0a5d64b7235c8aa9cde5fe7`.

Existing gray car nose and wheel now enter the lower-left foreground. Grounded office chair occupies the right edge while gym rack, bench and dumbbell stand remain readable. Camera and movable-chair correction restore layered room composition without floating objects or visible intersections.

Residual differences: Car crop remains slightly narrower than source. Back-wall light hotspot is stronger and wall/ceiling finish cleaner than source.

Actual single-frame composition check; endpoint continuity is supported by separate native checks but full motion still needs rendered sequence.

### F0599 — PASS_ENVIRONMENT_OCCLUSION_ONLY

Image SHA256: `a2f94804fa8b26c4efceed644f111ed0d4be3633f45143f713b1b19dc0721a8c`.

Intact glazing; no tall gym-rack post through either figure. Foreground bench reaches the hero trailing-heel region without a new large obstruction across shoe contours.

Residual differences: Inherited room/furniture material and arrangement differences remain.

This does not establish final-step motion or exact shoe-floor contact; those require adjacent frames and character QA.

## Scope and limitations

Every listed PNG was independently rehashed against the verified index. Source comparison uses the exact frame. No still-image report certifies full motion, sound or final599-frame completion. Construction floor anchors are not proof of exact shoe contact. Native contour samples and true-mesh contacts support diagnosis; actual GitHub pictures decide visual acceptance.

## Supplement: corrected F141–161 finished dissolve

**Scoped PASS for dissolve compositing and lighting continuity.** All21 finished frames were viewed at the native24FPS time grid; no interpolation. Finished clip SHA256 `88e7913f24185da630308c04498cccfbc22e441c4bd2c3191a33116bc4b3a51b`. Full review and exact input/auxiliary hashes: `qa/r03/dissolve_141_161_environment_review.json`.

The hero fades in over the warehouse during141–149, becomes fully opaque by150, then remains cleanly in front while the warehouse dissolves to the park during152–160. Frame161 contains the resolved park. Both authored hands remain complete. No duplicate actor, alpha hole, visible camera jump or lighting/chroma pulse was found. The title remains stable. Raw beauties155/156 and selected isolated/background plates were also inspected; all29 auxiliary hashes match their verified index.

The inherited blue-green park/sky palette differs from the purple-tinted reference transition. This silent0.875-second excerpt does not certify final audio, whole-film motion or599-frame completion. Earlier failures299/305/314 remain historical findings and require the corrected production actuals.
