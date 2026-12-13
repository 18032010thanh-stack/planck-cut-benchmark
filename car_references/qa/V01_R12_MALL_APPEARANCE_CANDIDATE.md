# V01 R12 S09/S10 appearance candidate

Status: **frozen candidate awaiting GitHub F195/F210, then the complete F188–217 sequence at 24 FPS. No visual, motion or similarity PASS.** This change owns only the new `video01/mall_appearance_refinement.py` module and this QA package. No environment/common/dirty-paint/lighting source, camera, actor artwork, garage or bridge source was edited.

## Actual evidence and cause separation

The actual R11 F195 is from run **49163408282**, commit `63856e4cb6cdb0300d149caf0297a987094b41bc`. Its PNG SHA-256 is `6a415b9e92791d56d0acb0cb835f1034b8b6bf0d49c3a3964bbdc703ee0f5de6`, checked against the frame receipt. The reference is the supplied V01 with SHA-256 `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`.

Exact F195 and F210 plus temporal samples across F188–200 and F202–217 were inspected through Video Tool. The source shows a yellow/olive hazy sky, brighter warm paving through the centre, substantial darkening toward image edges, and sparse moving soft vertical photographic bands. Source F188 is a fade-in, and F201 is the cut; neither is treated as a lighting reference.

The inherited one-key fix already removes duplicated illumination and changes the physical key direction. Its original camera-sky branch was deliberately left unchanged. `common.mall()` still supplies the paving ramp `(0.24,0.21,0.135)` to `(0.42,0.36,0.23)`. The foreground radiometry therefore remains a separate quality item after the lighting fix.

Twelve supplied source/native ROIs make a global exposure-only correction untenable. At F195 the central road is source RGB **203/183/146**, native **149/140/119**. The lower-left corner is source **142/127/101**, native **145/136/115**. Brightening the first by the required amount without spatial falloff would ruin the second.

There is also an important colour-domain distinction. Across the six road samples, the source/native **display-RGB** ratios nearly separate into a fixed warm tint and a smooth scalar falloff. Forcing all of that difference through scene-linear material gain makes the centre appear to require about **2.84/2.30/1.29** times the native radiance, while the lower-left requires about **0.95/0.88/0.81**. These cannot all be one diffuse reflectance. The inference is that a substantial part of the source look is photographic finishing after tone mapping. It is an inference from the samples and moving bands, not a recovered source production graph.

The reused Blender 4.3.2 colour configuration and PyOpenColorIO cache supplied by the camera agent were used for numerical calibration. No Blender was executed locally. Inverting the target RGB through AgX is a calibration coordinate system; it does not claim that the source video was originally rendered with AgX.

## Candidate changes

### 1. Bounded native paving colour

Only the two existing base-colour ramp entries are multiplied by **(2.10, 1.64, 1.00)**. Their resulting RGB values are:

| Ramp end | Old scene-linear RGB | Candidate scene-linear RGB |
|---|---|---|
| Low | (0.24, 0.21, 0.135) | (0.504, 0.3444, 0.135) |
| High | (0.42, 0.36, 0.23) | (0.882, 0.5904, 0.23) |

The maximum diffuse channel is **0.882**, below the explicit **0.90** candidate bound. There is no floor emission. The licensed image mapping, roughness map, bump, surface geometry, parking markings and all support heights remain intact. The driver-side paint, regional dirt, optics and wheel materials are not changed to compensate for the road.

The floor response model assumes that the rough paving is predominantly diffuse. It does not reproduce every indirect/specular contribution from a full scene. The fitted, unrounded model reduces the 18 road-channel residuals to about **1.61 RGB8 levels RMS** on the fitted samples. This is a calibration residual only; native images must validate it.

### 2. Smooth fixed-world camera-sky correction

The existing camera-sky colour is multiplied by a bounded function of **world altitude** and angle to the **actual single SUN direction**. It retains the original HDR/cloud detail and the existing native haze. It does not use image coordinates, a reference frame, a screen-shaped scenery card or a stored pixel mask.

The smooth effective-gain model is a three-channel base plus an exponentially fading horizon term, multiplied by a Henyey–Greenstein-style angular term with `g = 0.20`. Its coefficients are:

- Base RGB: `(0.6284, 0.6881, 0.4402)`.
- Horizon amplitude RGB: `(2.0294, 1.8477, 1.1241)`.
- Altitude scale: `0.08982` in normalized world-direction Z.
- Native multiplier bound: **0.25–3.20**.

The directional correction warms/brightens the low sky and reduces the upper blue/neutral cast. The existing physical-world branch, SUN direction, power, colour and softness are preserved. This is explicitly an extension of the inherited camera/physical-world split, not a claim that the camera-sky branch has become a new physically measured light rig.

The native atmosphere adds scattered light. To map the observed post-volume colour to a world-background multiplier, the calibration uses an **85% background fraction proxy**. That fraction is not measured from an AOV. It is the main uncertainty for the sky candidate and must be checked at the native canary. The unrounded sky model has about **3.40 RGB8 levels RMS** on the six fitted sky ROIs, with the upper-right patch still about 8 levels low in red. The report keeps that residual rather than adding an arbitrary correction patch.

### 3. Explicit display-domain finishing

The finishing function operates on a fresh **main-beauty RGB8/RGBA8 PNG**, after native AgX conversion and before the existing display fade and independent title. It never consumes the reference video, a source-frame file, a phone EXR, an occlusion mask or a title layer.

First, a bounded monotone curve lifts midtones:

`c_out = c + 0.35*c*(1-c)`.

Black and white remain exactly fixed. The maximum lift is 0.0875, or about 22.3 RGB8 levels, at an input of 0.5. This avoids clipping a globally multiplied image or turning every bright rim/glass detail into flat white.

Second, a content-independent smooth vignette uses normalized coordinates centred at `(0.5,0.5)`:

`T = exp(-0.036*nx² - 0.039*ny² - 0.158*(nx²+ny²)²)`.

There are three falloff coefficients, not a fitted pixel map. Transmission is **1.0 at the centre** and **0.4931213 at the exact corners**. The sampled lower road corners receive approximately 0.68–0.69, while the central-road ROI receives about 0.97. The same function is used for both shots and all output resolutions.

Finally, three sparse soft vertical bands reproduce the observed photographic streak events. Their timing, width and paths are explicit functions of absolute frame, with no sequential simulation or random frame seed. The first band moves left over F194–199; its measured upper-sky column positions are **283, 242, 198, 168, 128, 94** at 1080-wide coordinates. The candidate path has **3.23 px RMS** error against those observations. A later S10 band has **1.14 px RMS** against F210–213 columns **341, 328, 307, 280**. A weaker early S10 band is retained over F203–205. Peak band opacity is bounded at **0.06**; widths are soft, roughly 13–16 px FWHM at 1080-wide output. The subpixel vertical bend and gentle strength variation are bounded reconstruction choices.

Column detection over the S10 facade is confounded by printed graphics, so the late-band measurements use a source road strip and direct temporal inspection. Other detector peaks are recorded as candidates, not all declared to be film scratches.

## Preserved contracts and integration

The scene hook exits before importing Blender outside F188–200/F202–217. During an active call it checks the original paving ramp, the one-key direction, existing camera/physical-world split, other materials, object transforms/bindings, mesh/UV layer structure and light settings. It changes no object or contact position. The dirty-paint material node parameters and links remain equal in the inspected node-state receipt.

The parent owns both integration points:

```python
# environment.py: after the S09/S10 context builder and mall light refinement
from .mall_appearance_refinement import refine_mall_appearance
receipt['mall_appearance_refinement'] = refine_mall_appearance(cam, frame, shot)
```

```python
# Generated render driver: after fresh main beauty, BEFORE display fade/title
from car_references.video01.mall_appearance_refinement import finish_mall_display
appearance = (native.get('builder_metadata') or {}).get('mall_appearance_refinement') or {}
mall_finish = None
if appearance.get('applied'):
    mall_finish = finish_mall_display(png, frame, pass_role='main_beauty')
# Retain mall_finish in the final frame record; final PNG SHA is computed later.
```

Use the current builder receipt/frame scope rather than a scene custom property from a previous frame: Blender scene ID properties can survive scene rebuilding. The function itself also checks absolute frame and pass role before touching any file. The `.blend` snapshot must be described as still requiring this display finish, just as it requires the independent title; its scene properties include the full finishing recipe and version.

FFmpeg handles RGB/RGBA decoding and atomic PNG encoding, matching the existing runner finishing dependency. NumPy handles the bounded arithmetic. The implementation does not add Pillow to Blender's bundled Python. Alpha bytes are copied unchanged. A sidecar SHA receipt returns an identical existing finished output without applying the operation again, and rejects an unknown downstream-processing stage. Regrading a different source requires a fresh native beauty/output path; title-composited or already faded output must never be fed back as raw beauty.

## Verification and next gate

- Python syntax compilation completed.
- Exact scope: **29 active frames**; black F201 and all other shots exit without file/scene access.
- Dense input checks establish finite bounded sky gain, monotone tone mapping, positive smooth vignette and reflectance below the declared bound.
- Film states evaluated in forward and reverse frame order are identical.
- A synthetic RGBA calibration image preserves alpha SHA exactly, preserves black and centre white, and produces an identical file on a second finish request. A deliberately altered downstream image is rejected. No actual R11/native/reference image was locally regraded or presented as a new render.
- Native Blender scene/node execution remains untested until GitHub. Arithmetic and file tests do not approve the look.

First canaries: **F195 and F210**. F195 must check all twelve sky/road ROIs, full-car paint/optics/rims, shadow contrast, distant haze and the faint moving band together. F210 must check the close hood, cracked glass, facade contrast, floor/marking brightness and the stronger band without treating the provisional poster as complete. F198 is an optional stronger S09 band witness if the first canaries leave its morphology uncertain.

After those checks, compare **all F188–217 at 24 FPS**, including the F201 cut, entrance/holds, film-band births/fades, and title/fade ordering. Only those 29 active frames need native re-rendering for this candidate; unaffected production stays intact.

**The billboard photograph with six people is unresolved.** Existing native print shapes are provisional layout evidence. This appearance work does not turn them into an accepted photographic asset. Final actors and the final ordering/calibration of their artwork relative to photographic finishing also remain deferred to the authorized actor phase.

Complete source/native measurements, calibration assumptions, camera basis, fit residuals, film observations and numerical verification are in [V01_R12_MALL_APPEARANCE_CANDIDATE.json](V01_R12_MALL_APPEARANCE_CANDIDATE.json). Neither report claims a percentage similarity or a finished video.
