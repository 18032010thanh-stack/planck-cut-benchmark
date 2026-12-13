# V01 S15 — R12A campus appearance candidate

Status: **CANDIDATE; no visual or motion pass**. Source baseline is R11 commit
`63856e4cb6cdb0300d149caf0297a987094b41bc`. Only S15 frames 279–290 are affected.
No Blender rendering was performed locally.

## Evidence inspected

- All 12 source frames F279–290 via video-understanding at 24 FPS, plus the
  supplied `04_AUDIT/09_CAMPUS_R10.jpg` actual native comparison board.
- `location_campus.py`, `campus_relative_motion.py`, `day_light_refinement.py`,
  shared world construction and the S15 relative-motion candidate record.
- Source F279 is intentionally dim in the transition. F280–290 preserve a
  warm cream campus, a teal clear sky, cream cloud fragments and a broad warm
  sun glow at upper right. The same building and car landmarks drift slightly
  through the interval. The airborne character and shadow are excluded from
  the environment comparison.

The existing camera-only motion candidate remains unchanged. An earlier
absolute camera/car fit was rejected because the windshield mismatch did not
resolve coherently. This revision does not disguise that unresolved issue by
warping the car or sloping its ground.

## Root cause and change

`refine_day_light` gave S15 one physical directional key but intentionally
retained the original camera-background graph. That original graph still
mixed a differently oriented Nishita sun and the photographed HDR solar region.
Consequently the observed warm sun glow is absent and the camera sky remains
unrelated to the physical sun. The bounded non-solar ambient also remained
untuned for campus, while R11 corrected only the city profile.

`location_campus.refine_campus_appearance(frame)` runs **after**
`refine_day_light(15, frame)`. It:

1. Keeps the physical SUN direction, power, color and softness unchanged.
2. Adds a bounded warm multiplier to the solar-free ambient branch only.
3. Replaces the camera-visible sky color with a fixed-world altitude palette,
   the same licensed cloud HDR already in the asset manifest, and a soft halo
   aligned with the physical SUN. It adds no image resources or reference pixels.
4. Keeps camera, car, architecture, paint, ground, geometry, object visibility,
   exposure, title and transition timing unchanged.
5. Emits `campus_appearance_diagnostics_json` and returns a receipt including
   exact frame, profile, module hash, sun projection and explicit pending QA.

A pure numerical intersection check using the existing vertical building
footprints found no building blocking the current key at the sampled car/road
sites. This does not replace a native ray or shadow inspection, but it argues
against repeating the city occluder fix or relocating campus buildings.

## Parameter basis

Same-frame F285 board patches, at their supplied diagnostic resolution, showed:

| Visible patch | Source RGB median | R10 RGB median |
|---|---:|---:|
| Lower-right road | 187,147,107 | 144,137,127 |
| Upper-right road | 214,179,131 | 151,147,137 |
| Left cream wall | 177,143,111 | 103,105,99 |
| Central cream wall | 222.5,192,152 | 120,120,111 |

These are approximate JPEG-board observations, not reference-linear radiance or
a similarity score. The shaded facades require more warmth and fill than the
already directly lit road. The candidate ambient gain is 1.9 with RGB tint
1.30/1.00/0.64; native output decides acceptance. No exposure gain is used.
Sparse clear-sky patches measured approximately 49/83/92 and 68/105/114, with
warm core around 253/241/197. The sky palette/halo is an initial bounded
approximation; exact cloud morphology is not claimed.

## Validation and next gate

Static validation performed: Python syntax; finite and frame-scoped profile;
unchanged camera-pose values at all 12 frames; unchanged world/vehicle code;
no additional asset or image file. A runtime guard checks that the helper does
not alter the physical SUN, camera, exposure or scene object membership.

GitHub canary must include **279, 285, 290**, same profile. Compare the warm
road/facade, source sun-glow position, sky/crown silhouettes, car body and shadow,
and ensure no second visible sun or uniform wash. If clearly improved, render
all 12 frames **279–290** at 24 FPS and inspect the actual transition and drift.
If the same method fails twice, reassess the sky/ambient assumptions rather than
continuing arbitrary color gains. The static windshield/model difference is
still an open separate defect; appearance success does not clear it.
