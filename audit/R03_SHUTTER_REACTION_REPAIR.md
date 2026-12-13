# S16/S17 shutter reaction — bounded incremental correction

## Evidence and cause

The source shutter begins rising at441 after the remote press and keeps moving through445. Its first wide reveal frame446 already exposes lower tire arcs;452 exposes tires and lower car bodies. Static pillar/hero positions show that this is a real shutter lift, and the cut does not reset the opening to zero. The actual c00 S16 clip held the door closed through445; verified native446 was essentially closed and452 showed an empty floor slit. The previous source curve explicitly keyed0m at445 and.02m at446.

Actual reviewed S16 clip SHA: `ea6675dafac52a0adc6337aa6ed0e141f2869b2b0d08e6981b06240acebd6236`. Native446 SHA: `9eaa21b20e925ba8ce0ac1cfc7a736749afc3557f75b8cb58922b7b8f7bc0162`; native452 SHA: `57fdd5e66b4b8c1e58540e7edd8be9e08109def36bd9a89a09b312184d9a1ebb`.

## Minimal curve change

| Frame | Old lift m | Candidate lift m |
|---:|---:|---:|
|440|0|0|
|445|0|.25|
|446|.02|.30|
|452|.20|.44|
|461|.70|.70|
|475|1.10|1.10|
|599|1.10|1.10|

All interpolation remains LINEAR. The door uses the same complete backing/ribs/root, camera, vehicle transforms, material and light. Changed integer scope is **441–460**. Frames≤440 and≥461 remain physically identical. There is no hidden hold or teleport across the cut.

## One native check

Official Blender4.3.2 built S16/S17 environment/camera and evaluated both native old/candidate curves. It did not render. Report: `qa/r03/shutter_reaction_native.json`, SHA `3701cbf89b954d305391e76cbb5f0bf02126c1190a98e79e6ef584dcaf1648cd`. Source bytes remained stable throughout22.7seconds.

Every one of599integer frames plus quarter-frame samples around the transition was checked. Both scenes report zero outside-scope curve differences; only integer441–460 differ. Thus461 and all later accepted reveal keys and geometry are preserved exactly.

Candidate native center lip y values are1053.79at446,1016.38at452,946.54at461. Relative to the retained461calibration, the differences are107.25/69.84native pixels, matching the manually read source differences approximately106/70pixels (measurement uncertainty±6native pixels). The inherited absolute perspective/framing offset remains. S16 left-edge rise440→445 is64.61native pixels; the source closeup amplitude differs modestly with its perspective, but the missing causal action is restored.

Sparse first-surface camera rays in the actual scene expose NSX/GTR surfaces at446 (6/27sample rays; old0/0) and452 (48/86; old0/0). At461 both versions retain125/183car hits. These counts establish physical exposure only; they are **not pixel area or a visual PASS**. Actual repaired GitHub footage remains mandatory.

## Incremental handoff

Apply `audit/patches/R03_SHUTTER_REACTION_INCREMENTAL.patch` **after** the frozen consolidated environment patch31e3aa4d1704fecc098f0346bc5ea62558ce207b98f7440e3c3a39ade510479c. The incremental patch touches only `shutter_animation` in `film_environment.py`.

- Baseline file SHA: `82d0be0047fdae1ae8eaed8c311ba88f0cfadcffb163db2d56b2b333d1268cb5`.
- Candidate file SHA: `195c7b27af907c39ae8c2522bb6a75e73c74540aaa6879a4640e74bd4d9712bc`.
- Incremental patch SHA: `70675ceb246ac63923541dcce15b4574270d288007862abbbe3b8fe9f0cc001e`.
- Conservative native scope:441–460 only.
- Used asset binaries/support files: all115members unchanged.

No main production file was edited by this environment agent. No additional micro-render was dispatched.
