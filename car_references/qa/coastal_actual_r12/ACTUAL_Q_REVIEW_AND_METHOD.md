# S16 coastal sky — actual R12Q review and bounded next method

**Decision: retain the corrected glare isolation, the camera and physical
illumination, the two persistent world-space transport layers, and the verified
4K resource pipeline. Replace the camera-visible colour decomposition and the
regular high-cloud layout. Do not make another exposure, opacity, resolution,
or arbitrary HDR-rotation patch.**

Status: actual canary review, **not accepted**. This task writes only new QA
files in `qa/coastal_actual_r12`. It does not edit production, U camera/FX,
dirty helpers, `environment.py`, `render_job.py`, shared code, or asset locks.
No local Blender process, render, AI image, or source-video texture is used.

## 1. Evidence and provenance

Actual Q run `49183610489`, attempt 1, commit
`6682b411b5e07eb15c18cf05691506623e4081b4`; request
`v01_env_r12q_ui_mall_cloud_and_paint_component_canaries`; plan
`c2fc40ed395ab6a80d783174367fdab597f493ee018a116c71a6b401ede5e47f`.
All three images are **720×1280, Cycles CPU, 32 samples, 24 FPS**.

| Exact frame | Timestamp | Actual Q PNG SHA-256 |
| --- | ---: | --- |
| 300 | 12.500000 s | `c3ab20c86d026d391d2021682e948d0b91514378f3a457c7c131ed0580a1a3a2` |
| 309 | 12.875000 s | `828496cbc35e074dcfde0cc8fa41af89f901e943eeb809510f8ad2520d4f32ef` |
| 329 | 13.708333 s | `f5cd3f54dafdc7e63c5fedec82b88829a709b495ece137e681c4698ca5ed54ae` |

The probe rechecked SHA, size and CRC of all six local PNG/receipt archives,
compared extracted members to archive bytes and download integrity records,
and matched frame receipts to the actual PNGs. Source witnesses are the exact
private F300/309/329 PNGs already independently decoded in the R12F audit.
Both their PNG hashes and decoded RGB hashes match that earlier audit. The
reference MP4 SHA is
`f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`.
Reference pixels are not included as new public assets.

The source was inspected with VideoTool at these exact timestamps, and at
F316 / 13.166667 s as an independent transition witness. Existing exact pairs
`evidence/r12q/preview/PAIR_F000300.jpg`, `PAIR_F000309.jpg`, and
`PAIR_F000329.jpg` were visually reviewed; numeric measurements use original
PNGs rather than the JPEG boards. Audio was not inspected. Three native stills
do not establish continuous motion or final 1080 detail.

The actual receipt hashes match the current source:

| Production file, read only | SHA-256 |
| --- | --- |
| `video01/coastal_atmosphere.py` | `fb30e1cbdfa77d430b09549c8c2e949cd9e501b109a0157e481e1f04c6de13bb` |
| `video01/layered_cloud_refinement.py` | `e5af9f0f0216fff8c33c13ceda07bd0814d5d3faf8afa7ab0b0813b0a6711fa3` |
| `video01/coastal_palette.py` | `99cbd310397fc7b26be690181e16b6e7b6e960ddee21526f2cc91e18dc079298` |
| `video01/beach_camera_refinement.py` | `ca9782cd56d428b4ed9fba3641403c52b49a5585684b2ed368b4f6730a0b7117` |

All three receipts contain before/save/after-reopen equality for both generated
cloud images. High image: 4096×4096, packed SHA
`5c73b103715144e72d649671eaf986e8bc0ff9266a78f6f277145fbcece442b2`,
decoded float32 SHA
`f42e42cb2969a7857cb2bf885e4741f67088b273bfb6d3cf9572638fc8ee4228`.
Low image: 4096×2048, packed SHA
`1e27aa80a042ccffa5160d71cd568704f5b899a70c98f13420cd8e34b9da3369`,
decoded float32 SHA
`14bbf20eba56b6e9cf1317a46239e6d29dee74fb3da3e0edce09ca79357537a7`.
Both are RGBA8, Non-Color, straight alpha. These exact native images persist
at every tested frame. **There is no evidence of pack/reopen data loss or a
Non-Color conversion causing the current shapes.**

## 2. Preserve the actual improvement from earlier revisions

The handoff specifies S16 F293–332 as one stationary physical environment with
continuous time-lapse light/sky and preserved car/seat contacts. The earlier
history matters:

1. R06B numerically inverted sparse observed RGB through pinned Blender 4.3.2
   AgX Medium High Contrast. These were unobstructed image samples, not a
   separation of clear atmosphere, cloud and circumsolar light.
2. R12F exposed additive Fog Glow on much of that already fitted palette.
   Raising this S16 scene's threshold from 1.7 to 10 removed that unintended
   second brightening. The old Belfast local-residual mask also had the wrong
   rounded morphology and an intentional 1K sampling limit.
3. R12P/Q replaced the old rotating/crossfading cloud fields with one persistent
   high field and a finite advected lower bank, using verified CloudLayers 4K.
   This addressed continuity/representation and portability, not all spectral
   colour or visual shape errors. Its candidate note explicitly retained those
   risks and did not grant visual acceptance.

Actual Q now verifies the earlier glare diagnosis in the tested low-sky rows:

| Frame | Source rectangle | Source median RGB8 | Actual Q median RGB8 |
| --- | --- | --- | --- |
| 300 | x500–580, y842–859 | 254 / 240 / 214 | 254 / 240 / 214 |
| 300 | x500–580, y892–909 | 253 / 239 / 213 | 253 / 240 / 214 |
| 309 | x500–580, y842–859 | 255 / 238 / 215 | 255 / 238 / 215 |
| 309 | x500–580, y892–909 | 252 / 235 / 210 | 253 / 236 / 211 |
| 329 | x500–580, y842–859 | 207 / 56 / 1 | 207 / 56 / 3 |
| 329 | x500–580, y892–909 | 175 / 0 / 64 | 176 / 0 / 64 |

This is local colour agreement, not approval of the entire low sky. It provides
a concrete reason to retain threshold 10 and these protected rows while
investigating the remaining regional errors. Returning to threshold 1.7 or
increasing exposure would undo a measured improvement.

## 3. P1 — the broad solar glow was partly baked into an altitude band

### Observation

The source has a broad, warm, locally concentrated glow around its moving sun.
Q has a compact bright disc on a much flatter, pale horizontal region. The
native disc's fitted centre is close to the measured source centre; this is
primarily a profile/decomposition problem rather than evidence for moving the
camera or changing the solar path.

The probe samples a nine-pixel-high horizontal strip through the observed sun,
using the original source coordinates for both images. It measures the blue
channel's excess above the median of the two same-row tails at offsets
150–200 pixels. Blue is useful here because the red channel is already close
to clipping. These are display statistics, **not optical depth, radiance or
physical solar-disc diameter**.

| Frame | Source / Q blue-tail level | Source / Q central blue peak | Source / Q half-excess width in 1080-source pixels |
| --- | --- | --- | --- |
| 300 | 205.00 / 220.00 | 250 / 255 | 98.42 / 29.33 |
| 309 | 202.00 / 232.99 | 253 / 255 | 83.92 / 28.27 |

The full measured curves are in `ACTUAL_Q_SOLAR_PROFILE.png` and the JSON.
Native resolution and the small centre-fit residual cannot explain a roughly
threefold width difference plus a 15–31 blue-code baseline error.

### Cause supported by source and actual pixels

`V01_COASTAL_COLOR_FIT.json` shows that the old palette was fitted from the
centre strip x500–580. At F309, its y692–709 sample is **253/248/233**, inside
the broad glow. The altitude ramp distributes that value around the sky at the
corresponding elevation. In actual Q, the same sun row at offsets ±150 pixels
remains approximately **253/248/233**, whereas the source is approximately
**253/231–233/200–204**. A local source effect has become an elevation-wide
band, leaving a small separately emissive disc on top.

`setup_coastal_atmosphere()` has an altitude palette, a scalar cloud multiplier,
and a separate emissive sphere. Its physical Nishita sky is only on the
non-camera branch. The camera branch has no independent sun-angle-dependent
atmospheric term to reconstruct the broad local glow. The current HIGH-quality,
size-7 Fog Glow has a finite kernel and is not an atmospheric circumsolar model.
The earlier isolated threshold change also reduced the disc's thresholded seed
from 58.3 to 50; that known coupled effect should be retained in the accounting,
but it does not explain an elevation-wide pale baseline.

### Minimal warranted method change

Decompose the **camera-visible** sky into a clear-altitude baseline plus a
bounded circumsolar function of `dot(world_ray, existing_solar_direction)`.
Fit the baseline from sky samples away from the sun and the halo from the
remaining local profile through the same pinned OCIO transform. Refit the
affected sparse clear parameters together with that angular term; simply
adding a halo to the current band would double-count it again.

Use one low-parameter smooth angular profile with the existing sun direction
and continuous frame time. Do not enlarge the solid sphere to the measured
glow width, introduce a second sun, use a screen-facing Gaussian image, or
alter the real SUN/Nishita/ambient strengths to compensate. The current physical
camera and illumination stay unchanged. F316 is a required holdout because the
source glow approaches the car silhouette there. Any residual foreground veiling
or warm reflected light must remain explicit; matching a camera-background term
alone cannot certify those interactions.

## 4. P1 — scalar cloud transfer cannot produce the early gold structure

### Actual image comparison

At F300/309, source upper clouds have irregular masses, bright edges and saturated
gold/brown recesses. Q's lower-bank shapes appear as much weaker cream/grey
variation near the top; thin high wisps cannot replace those masses.

The following uses the same unobstructed upper rectangle [80,24,1000,250],
source resampled to the actual 720×1280 resolution, and the identical diagnostic
used in R12F: luma high-pass sigma16, then 1.2-pixel smoothing before gradients.

| Frame | Source / Q gradient energy | Source / Q detail RMS, RGB8 luma | Source / Q coherence |
| --- | --- | --- | --- |
| 300 | 3.4925 / 0.4025 | 8.5755 / 3.3359 | .3316 / .3314 |
| 309 | 7.4644 / 0.5266 | 11.2881 / 3.5312 | .2681 / .2185 |

The actual edge-energy deficit is about 9–14 times in this region. This describes
the tested pixels; it is not a similarity score or an instruction to multiply
contrast by those factors. Low coherence also makes a single dominant gradient
angle a poor basis for choosing another cloud yaw.

### Representation cause

`build_low_image()` turns the licensed HDR into two scalar channels: saturation
coverage and a locally filtered log-luminance fraction. `build_layer_nodes()`
then maps those into scalar source-function ratios and clamps the final multiplier
to [.65,1.35]. `coastal_atmosphere.py` multiplies all three palette channels by
that same scalar. It has no independent chromatic degree of freedom for cloud
ambient light, golden shadow or bright rim. Coverage/source clamps further
flatten the original photograph's amplitude range. Their exact individual
contributions are not measured native AOVs and should not be invented.

The prior candidate already quantified this representation limit with inspected
source patches at the same y. At F309, clear / bright cloud / dark cloud were
approximately **184/151/110**, **212/196/180**, and **178/103/4**. A bounded
scalar fit through the exact display transform still left maximum-channel
errors of about **14 / 18 / 110** respectively. Actual Q now confirms that the
known colour limitation is visually material. More texture resolution, a larger
global multiplier or another saturation threshold cannot add the missing colour
dimensions.

### Minimal warranted method change

Retain the verified **CloudLayers 4K** field, its fixed world registration,
finite support and continuous advection for the first radiance candidate.
Replace only the scalar cloud source functions with nonnegative **RGB source
functions** representing sky illumination and attenuated warm solar illumination.
Use the existing independent coverage and local licensed detail to mix those
functions. Derive sparse colour coefficients from inspected class observations,
not source pixel maps. Preserve the original photographic edge/detail signal
where the current clipping discards it; do not fill clear gaps with a global
brightness adjustment.

This can test whether the current bank shape becomes adequate once its visible
contrast and chromatic structure are restored. If its silhouette/placement is
still wrong in the native comparison, refine that world field from the observed
feature tracks and actual licensed sector. Do not infer a new rotation merely
from matching one global tensor angle. This order isolates a proven capability
limit before changing geometry again.

## 5. P1 — late cirrus has the right direction but a repetitive layout

F329's gradient and palm composition are closer to source. The high-cloud
direction is also improved over R12F: source/Q upper tangent is
**−16.70° / −17.03°**, with coherence **.7977 / .8280**. However, Q contains
repeated parallel groups across the sky. The source contains unevenly spaced
cloud bodies, broken tails, locally varied widths and genuine broad clear gaps.

This is a direct limitation of the current construction. Its 58 filament
centres have strictly increasing V coordinates; their consecutive spacing is
0.1028–0.2152 layer-height units, median **0.1677**, coefficient of variation
**0.2034**. Every parent has the same two-side-branch structure, including the
same **.025** base separation, and all share one main slope. Longitudinal sine
density and slight bends soften the strokes but do not remove that repeated
hierarchy. The visible repetition is therefore consistent with the recipe,
not a loss of texture information during packing.

The matched orientation/coherence descriptor had failed to predict this visual
defect. It must no longer act as a morphology gate by itself. Equally, the new
profile test does **not** support a blanket assertion that all Q wisps are too
thin: nine common-resolution cross-streak profiles give median signed-luma
half-prominence widths **15.07 px source / 16.30 px Q**. Q has fewer above-threshold
features (51 versus 75 across these profiles), larger median same-sign spacing
(62 versus 35.5 px), and different width tails. These are descriptive profile
statistics, not cloud segmentation or physical thickness. They support examining
hierarchy, spacing and gaps rather than blindly increasing every width.

### Minimal warranted method change

Keep the fixed high-layer world coordinates and measured/inferred time-lapse
transport. Replace the regularly enumerated parent-plus-two-branch population
with a small set of **irregular cloud groups**: distinct broad/tapered bodies,
unequal branching, broken tails and varying clear-gap sizes. All detail must
belong to a fixed advected field, without per-frame reseeding, arbitrary
birth/death fades or camera compensation. Natural small-scale licensed detail
can modulate those bodies, but a blurred puff photograph or an anisotropically
stretched panorama is not evidence for the required high-cloud shape.

This is a morphology-method proposal, not a frozen new filament recipe. The
actual source/asset inspection supports abandoning the repeated layout; it
does not uniquely determine a new set of 58 constants. Freeze a replacement
only after its projected groups and clear gaps are explicitly inspected, then
use the native canary. A numeric coherence match alone is insufficient.

## 6. Reuse the right existing resources

**Reuse CloudLayers 4K for the lower bank and licensed detail.** Its actual
native source is already verified: 4096×2048, 27,763,254 bytes, SHA-256
`1c2433a73ea245e376f0f57471938c3f2a713c3a6101ef962fa6022389ee7e6f`,
official MD5 `c93c30e5984e723157c411f32fc9c3e5`. Run `49179572027`
established the asset receipt, and Q proves actual use and persistence.

The original licensed sector board
`qa/evidence/V01_S16_LICENSED_CLOUDLAYERS_SECTORS.jpg` was re-inspected.
It contains genuine broken cloud masses and clear gaps suitable for a lower
bank. The current problem is not a lack of a licensed, resolved source image.
Keep the 4K source and its rights/identity chain instead of downloading another
copy or switching to the old 2K fallback.

[Poly Haven's Cloud Layers page](https://polyhaven.com/a/cloud_layers) identifies
Greg Zaal and the CC0 asset license. Its [license page](https://polyhaven.com/license)
permits use and redistribution of the assets, including commercial work.
These official pages were rechecked for this audit. Asset pixels are distinct
from website/gallery content; only the actual licensed asset is proposed for
reuse.

Existing Belfast, Qwantani, Kloofendal, Evening Road and Industrial Sunset
sources have already undergone the bounded sector scan documented in
`data/V01_S16_EXISTING_HDR_SECTOR_SCAN.json`. The original HDR boards were also
re-inspected here. Belfast remains broad/soft stratus, Qwantani mainly clear
sky, Kloofendal rounded masses, and the inspected Evening Road regions broad
or weakly defined layers. None is newly accepted as a direct substitute for
the late thin structures. Do not repeat the same random-rotation search or
claim that using a different licensed name fixes morphology. No new download
is needed for the next isolated radiance experiment.

## 7. Bounded implementation contract and next native evidence

The evidence supports a camera-background method change. It does not justify
silently editing the existing frozen palette or its scalar-only glare guard
inside this read-only task. No production helper is written here: the next
helper must expose the newly required RGB/bound contract and be integrated as
one explicit S16 candidate, not leave the old scalar branch contributing too.

Suggested new-helper contract:

- Inputs: existing world ray, existing solar direction, absolute frame,
  independently fitted clear-altitude RGB, licensed lower coverage/detail,
  persistent high optical field, and the existing camera-origin/world axes.
- Outputs: camera-visible RGB, separate nonnegative clear/cloud/circumsolar
  diagnostics, exact resource metadata and a conservative radiance bound.
- The camera sky only uses those outputs. Physical Nishita, SUN trajectory,
  light strengths/colour, ambient branch, camera optics/basis, geometry,
  ground and actor contacts remain byte/AST protected as appropriate.
- Replace the existing camera-cloud transfer once. Retain both generated-image
  identity/reopen guards and exclude the old Belfast/crossfade path.
- Do not reuse the existing `[.65,1.35]` scalar bound for a new RGB method.
  Compute the clear/cloud maximum from all coefficient keys/interpolants.
  Any intentionally bright circumsolar term needs its own bounded peak and
  angular support accounting. Preserve the successful clear-sky glare isolation;
  do not raise exposure or lower the global threshold to conceal missing glow.
- First freeze the radiance/decomposition candidate with the existing cloud
  positions, then compare actual native colour/glow. Keep the high-layout change
  as a separately attributable revision unless root deliberately combines both
  and records that loss of isolation.

Use **four native witnesses**, followed by the full 40-frame S16 only after
stills show clear progress:

| Frame | Role | Required comparison |
| --- | --- | --- |
| 300 | Early candidate | Broad local glow, off-sun warmth, broken masses; protect the already matched low-sky patches |
| 309 | Main candidate | Gold/white/shadow separation, retained clear gaps, local halo rather than a pale altitude band |
| 316 | Holdout | Lower-bank motion/exit and glow beside the car silhouette; no new silhouette spill or sun jump |
| 329 | Protected late case / later morphology canary | Preserve dusk gradient and world anchors; remove repeated high groups with natural body/tail/gap structure |

For the final thin-cloud acceptance use **1080×1920** stills. A lower-resolution
diagnostic is useful for direction and timing but cannot certify final detail.
Then compare all F293–332 at **24 FPS**, including the F324 bank-exit interval,
in exact frame alignment and normal playback. Require feature persistence,
no texture shimmer/atlas edges/popping, no post-transition reset, one sun and
unchanged interaction anchors. Intentional absent actors in the environment
pass are not classified as sky failures.

## 8. Reproduce this audit

```bash
python car_references/qa/coastal_actual_r12/audit_q_coastal_actual.py \
  --repo /workspace/scratch/59542b6d7087/production \
  --evidence /workspace/scratch/59542b6d7087/evidence/r12q \
  --output /workspace/scratch/59542b6d7087/production/car_references/qa/coastal_actual_r12/ACTUAL_Q_AUDIT.json \
  --chart /workspace/scratch/59542b6d7087/production/car_references/qa/coastal_actual_r12/ACTUAL_Q_SOLAR_PROFILE.png
```

The probe imports only pure analysis helpers, reads existing image/receipt
bytes, checks their identities, and computes statistics. It produces no sky
mask or candidate beauty image. The profile chart is a scientific plot of
measurements, not a replacement render.

Related project evidence: `V01_COASTAL_COLOR_FIT.json`,
`V01_R12F_S16_SKY_PIPELINE_AUDIT.md/.json`,
`V01_R12_S16_LAYERED_CLOUD_CANDIDATE.md/.json`,
`V01_R12P_CLOUD_ROOT_INTEGRATION.json`, and the actual Q frame/resource receipts.
The inherited compositor interpretation is grounded in pinned Blender 4.3.2
[threshold](https://github.com/blender/blender/blob/v4.3.2/source/blender/compositor/operations/COM_GlareThresholdOperation.cc),
[mix](https://github.com/blender/blender/blob/v4.3.2/source/blender/compositor/operations/COM_MixOperation.cc),
[Fog Glow](https://github.com/blender/blender/blob/v4.3.2/source/blender/compositor/operations/COM_GlareFogGlowOperation.cc),
and [OCIO configuration](https://github.com/blender/blender/blob/v4.3.2/release/datafiles/colormanagement/config.ocio)
sources already audited in R12F. No new shader behavior is asserted to have
passed native QA.
