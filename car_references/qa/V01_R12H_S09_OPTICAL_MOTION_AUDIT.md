# S09: separate optical motion from photographic finishing

**Frozen isolated camera candidate. No native image or motion PASS.**

## Finding

The source188–200 has a coherent, continuous enlargement of the static scene. It is not explained by changing film scratches or compression noise. Near car features and distant fixed landmarks follow the same scale closely enough that a dolly, moving car or changing body shape is not supported. The stationary title supplies an independent control.

The most economical reconstruction is a fixed world camera with changing focal length and a small vertical sensor shift. It exactly preserves the existing F195 camera/layout anchor. It does not determine whether the source author used an optical zoom or an editorial image zoom; both can produce this projective behavior. The implementation uses a real Blender camera and no image warp.

H's held193–200 images have two separate causes: its camera is fixed, and its producer predates the L photographic finishing candidate. L already owns the observed moving band194–199. Do not add a second band or random grain to disguise the camera hold.

## Evidence and native identity

The locked source is1080×1920,24FPS, SHA256 `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`. Source188–201 was inspected through VideoTool at the24FPS source sampling grid. Frame201 is the existing black/title cut and is excluded from the camera fit. The early188–191 fade is treated separately from geometry.

H evidence comes from run49174104829, commit `32db8c57e7504fdb5ba210d3fb77ad794262f3d9`. Native files/receipts in chunks176–191 and192–207 were checked directly, as well as `evidence/r12h/preview/PAIR_000191.jpg`. The48-frame comparison package is `evidence/r12h/preview/R12H_F0160_F0207_NATIVE_24FPS_COMPARISON.mp4`; this audit does not claim real-time acceptance of that package.

H193–200 are PNG-byte-identical, SHA256 `8c47d8725f9050a55d9764ad380baf04b5c0c101ab71001a8de96faaaaae9013`. Their decoded pixels are identical too. H192 differs from193 in only111pixels, by at most one RGB8 level; that tiny difference is not evidence of camera movement. All active S09 receipts retain the same location, world matrix,38mm lens, zero shift, stationary car transform and mall light state. The output is540×960 Cycles CPU,24samples,24FPS.

The actual H camera is the Blender realization of location `(3.992,-6.973,1.463)`, target `(.205,-1.122,.508)`, vertical36mm sensor, lens38mm and zero roll/shift. The one-key mall lighting receipt is `ce5fced3124e625da8c0e156e760382f5c744ae032ad041310582e1792bbe03d`. H does not contain `mall_appearance_refinement`. No inference about the pending L appearance result is made from H's older sky/paving.

## Measurement method and uncertainty

`qa/probes/audit_s09_optical_motion.py` decodes the locked source at its full1080×1920 resolution. It measures33 predeclared patches:13 distant fixed landmarks,13 car features,5 ground markings/textures and2 title controls. Examples include lamp junctions, statue/dome/roof corners, the right sign, grille/headlights, both wheel hubs, windshield corners, the side mirror, a parking-line corner and a ground paint chip.

Each patch uses normalized cross-correlation with three patch sizes plus a highpass variant; a quadratic peak fit estimates subpixel displacement. Search radius is up to25pixels. Tracks require at least three nonboundary variants above0.80 correlation and at most0.75pixel variant spread. Their tiny self-registration offsets are removed at anchor195. The normalized measurement handles global fade without mistaking brightness for translation; early low-exposure frames remain less precise.

The final two-parameter model uses204 accepted background/car observations at192–200, excluding the exact195 anchor. Low-texture ground and fade frames are independent validation groups. Robust weighting limits the influence of discrepant features. The JSON retains raw patch centers, every variant, quality failures, all displacement vectors and per-frame unconstrained fits.

|Model/validation|Component RMS, source-native pixels|Interpretation|
|---|---:|---|
|Static scene|4.124|Fails to explain coherent motion.|
|Translation only|2.542|Fails to explain opposite horizontal changes across the frame.|
|Uniform scale + vertical displacement|0.152|Selected model.|
|Scale + vertical/horizontal displacement + roll|0.150|Only0.002pixel improvement; extra motion is unjustified.|
|Full affine rate|0.150|No meaningful improvement from shear/unequal axis scale.|
|Withheld landmark identities|0.133|64 measurements, absent from that fit.|
|Withheld whole frames193/197/199|0.146|77 measurements, absent from that fit.|
|Ground, outside primary fit|0.421|38 measurements; low texture and changing photographic band increase uncertainty.|
|Fade188–191, outside primary fit|0.515|101 measurements; does not drive motion calibration.|

The model fitted only to distant landmarks predicts the car with0.169pixel RMS. The car-only model predicts the distant landmarks with0.138pixel RMS. The two title controls move by at most0.0051pixel relative to their self-registration baselines. These controls distinguish scene enlargement from a moving title or a few locally changing scratches.

Four hundred cluster bootstraps resample entire landmark tracks, not individual pixels, with seed913200. The conditional95% interval is `[0.00338929,0.00342880]` per frame for scale rate, and `[-0.968405,-0.948509]` native pixels/frame for vertical displacement. These are registration/model uncertainty intervals, not certainty about original camera mechanics or scene dimensions.

## Reconstructed camera

For absolute source frame `f`, with anchor195:

```text
scale(f) = 1 + 0.0034055944242314903 * (f - 195)
dy(f)    = -0.9594757701939277 * (f - 195)  [pixels at1080x1920]
lens(f)  = 38 * scale(f)                  [mm]
shift_y  = dy(f) / 1920
```

Location and target remain exactly the baseline inputs above; roll and horizontal shift remain zero. This is equivalent to image enlargement about approximately `(540,1241.74)` for the purpose of projection, but that pixel pivot is **not** a world object, render mask or postproduction warp. The physical change is only focal length plus sensor shift. Total scene enlargement188→200 is about4.19%.

|Frame|Lens,mm|Vertical sensor shift|Native vertical displacement from195,px|
|---|---:|---:|---:|
|188|37.09411188|+0.0034980887|+6.716330|
|189|37.22352447|+0.0029983618|+5.756855|
|190|37.35293706|+0.0024986348|+4.797379|
|191|37.48234965|+0.0019989079|+3.837903|
|192|37.61176224|+0.0014991809|+2.878427|
|193|37.74117482|+0.0009994539|+1.918952|
|194|37.87058741|+0.0004997270|+0.959476|
|195|38.00000000|0|0|
|196|38.12941259|−0.0004997270|−0.959476|
|197|38.25882518|−0.0009994539|−1.918952|
|198|38.38823776|−0.0014991809|−2.878427|
|199|38.51765035|−0.0019989079|−3.837903|
|200|38.64706294|−0.0024986348|−4.797379|

The maximum physical sensor offset is about0.126mm on the36mm gate. This is a small, plausible optical framing correction. A different camera translation/rotation is not needed to reproduce the measured motion. The F195 native hook skips camera assignments entirely, preserving the anchor's existing stored values.

## Photographic bands and deformation

The upper-sky strip atY40–250 independently detects the moving dark band near X276/238/203/166/128/92 at194–199. These estimates differ by a few pixels from the earlier L measurements because the strip/filter definition differs. The band travels about36–38pixels/frame, far faster than the geometric displacement of local landmarks. It is a display/photographic feature, not a pole, moving shadow or camera track.

L's existing `film_streak_state` remains the sole owner of this event. This audit does not change its path, strength, timing, sky calibration, paving tint, display lift or vignette. Fine residual texture in a compressed video cannot establish a separate deliberate stochastic grain layer, so no new random grain is proposed.

Car and background residuals do not establish coherent nonrigid deformation at this resolution. Do not animate body dents, hood geometry, wheels or regional dirt to reproduce a uniform image zoom. Existing discrepancies in the static native car silhouette/material remain separate appearance/asset work.

## Isolated module and integration order

New production module: `video01/mall_camera_motion_refinement.py`.

- `camera_pose(frame)` returns location, target, lens, roll, shift and sensor settings. Fractional188–200 frames are continuous and deterministic; outside scope raises a clear error.
- `camera_basis(frame)` and `project_native(point, frame)` provide pure numeric QA only.
- `camera_contract(frame)` returns provenance, model parameters and explicitly unaccepted native image/motion status.
- `apply_camera_motion(camera, frame)` is the native hook. Outside188–200 it exits before importing Blender. Inside scope it requires the original active H perspective camera, fixed pose,38mm lens and zero shift, then changes only lens/vertical shift. It checks native readback and preservation of matrix, clips, DOF and sensor settings. At195 it performs no camera assignment.

**Call the hook after `refine_mall_open_lot` and before final camera receipt/title handling.** The existing context builder deliberately asserts the fixed38mm/zero-shift anchor, reconstructs fixed world geometry from195, and leaves that geometry stationary. Applying motion after that construction preserves its contract without editing its guard. Applying this helper before the context builder would correctly trigger its guard and is the wrong integration order.

Suggested root-owned hook:

```python
if shot == 9:
    from .mall_open_lot_refinement import refine_mall_open_lot
    receipt['mall_open_lot_refinement'] = refine_mall_open_lot(cam, frame, shot=9)
    from .mall_camera_motion_refinement import apply_camera_motion
    receipt['mall_camera_motion'] = apply_camera_motion(cam, frame)
```

The L appearance hook can remain in its existing later position. The driver renders the title with its independent orthographic overlay; do not apply this motion to that title or to finished pixels. The main-camera motion should be present in the saved scene and final camera receipt.

This task did not edit `environment.py`, `common.py`, the open-lot context, L appearance, world, materials, vehicle or other shots. Root owns integration, commits, native execution and all rendering.

## Verification and native gate

The pure proof checks syntax/import, exact195 source-pose values, all610 out-of-scope V01 frames returning before Blender access, and4,365 fixed-world projections across five depths and97 fractional times. Maximum error against the intended scale/vertical-displacement projection is approximately`5.12e-13`pixels. This is mathematical equivalence, not rendered fidelity.

Native canaries:188/195/200, followed by **all13 frames188–200 at24FPS**, plus preserved black/title201. Frame188 is dim because of the already specified fade; use camera receipt and the bright192–200 sequence to assess the motion without changing that fade. Verify unchanged195 composition, a stationary title, continuous zoom, fixed physical support geometry, absence of duplicate photographic finishing, and proper201 cut.

The camera change should not be advertised as fixing the pending L sky/paving or the known static asset residuals. No local Blender construction/render, AI image, production image warp, reference texture, commit or dispatch was used. No native candidate image or motion has passed yet.

## Reproduction and outputs

```bash
python car_references/qa/probes/audit_s09_optical_motion.py \
  --reference /workspace/scratch/59542b6d7087/handoff/05_PRIVATE_INPUT/VIDEO_01_REFERENCE.mp4 \
  --evidence /workspace/scratch/59542b6d7087/evidence/r12h \
  --output car_references/qa/V01_R12H_S09_OPTICAL_MOTION_AUDIT.json
```

The command writes the full numeric audit plus `V01_R12_S09_OPTICAL_CAMERA_PURE_PROOF.json`. It transiently reads source pixels for feature/brightness measurements and exports no source image into production. The complete data retains rejected tracks and weaker early/ground validation instead of converting them into acceptance claims.
