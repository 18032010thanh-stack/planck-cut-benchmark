# S24 camera: fixed pose and measured background zoom

**Candidate only. No native image, motion, environment, actor or final PASS.**

The inherited camera keeps a43mm lens while advancing0.55m. The source background instead shrinks steadily about the native principal point(540,960). A fixed pose with a changing focal length is the smallest well-supported correction. All existing world coordinates, supports, lighting, materials and effect state functions remain untouched by the camera helper.

## Direct source evidence

The complete F534–622 source window was inspected through VideoTool at3FPS, with all pages consumed. Exact native1080×1920 source frames534/546/558/578/590/606/609/622 then supplied structural patch measurements. The original video SHA256 is recorded in the JSON ledger; no source image becomes a render texture.

| Static feature | F534 native pixel | F622 native pixel | Interpretation |
|---|---:|---:|---|
| Black traffic-signal body |306,674|341.5,718|Shrinks toward principal point |
| Right sidewalk-light elbow |796,650|757.5,696.5|Independent strong structural match |
| Right sidewalk-light base |796,1049|758,1035.5|Late dust/occlusion lowers NCC; late matches excluded from fit |
| Right palm bark patch |822,951|779.5,952.5|Trunk, rather than moving foliage, supplies the match |

The accepted23 non-seed matches fit `p(f) = principal + (p534-principal)*(1 - .150090290948564*(f-534)/88)` with a0.347076px component RMS. Matching uses local normalized cross-correlation after removing a4px Gaussian low-frequency luminance field, with a bounded scale search. The minimum primary NCC is0.65. AtF578 the signal and light base are accepted; the occluded elbow and bark are rejected. Rejected matches remain in the ledger.

The mast cap and distant palm base have different residuals and are not used to force this camera. The distant white-tower edge moves176.5→240.5px, slightly more than the dominant zoom predicts. These remain concrete context/depth residuals for native review. A changing world scale or per-object frame fit is not introduced.

## Scoped implementation

`video01/reaction_context_refinement.py` is camera-only in this checkpoint. It provides `camera_pose`, `camera_basis`, `pixel_ray`, `project_native` and `camera_contract` without importing Blender.

- Static location: **(2.1,-3.55,1.59)m**.
- Static target: **(2.1,-.3,1.49)m**.
- Vertical36mm sensor, zero roll and shift.
- Lens: **49.0196719476mm atF534 → 41.6622951228mm atF622**.
- **F606 remains exactly43mm**, with the location/target equal to the existing production expression. All three anchor errors are zero.
- Absolute fractional frames are supported and the focal change is linear. Calls outsideF534–622 fail rather than silently applying the camera elsewhere.

The current F606 expression is the anchor; no previously unseen native F606 receipt is claimed. The actual GitHub R12A F534 matrix validates the inherited formula to1.0e−7 maximum component error. The upcoming F606 native result must confirm the anchor and effect compatibility.

The numeric audit compares inherited and corrected image motion at fixed inferred landmark depths. Its component RMS falls16.8518→0.3471px. Those depths illustrate the camera difference and are not recovered author geometry. The corrected scalar motion itself is independent of the inferred depths. Pure ray/project round-trip error is6.82e−13px. The camera translation and rotation remain identical across all89 frames.

## Preserved contracts and remaining risks

Seller stand(2.1,-.3,.14), crash origin(2.1,3.2,.14), hedge support(3.53,4.8,.89), all meshes/materials/lights and all effect state functions remain unchanged. Their screen projections change with the camera, except atF606. Preserving a locator is not proof of physical or anatomical contact.

The drawn source actor grows while the measured background shrinks. This candidate therefore solves the3D background from structural evidence, not from the actor silhouette. Later A/A+B staging must reconcile reference acting, body proportions and actual foot/support projection without mechanical stretching or unsupported floating. No actor acceptance is implied here.

Native canaries must review534/546/558/560/578/606/622, including preimpact haze, flash, dust/debris coverage, border coverage, and existing supports. Then inspect all89 frames at24FPS. Static numerical fitting and a successful GitHub render are insufficient for acceptance. Context details are being developed independently in `reaction_world_details.py`; they are not active in this camera checkpoint.

## Reproduction and ledgers

- `V01_R12_S24_CAMERA_SOURCE_TRACKS.json`: all source matches, hashes, decisions and fit.
- `track_v01_s24_source_camera.py`: exact-source FFmpeg extraction and bounded NCC measurement. Requires the original reference file, NumPy, SciPy and Pillow. Takes explicit `--source` and `--output`; no Blender.
- `audit_v01_s24_camera_numeric.py`: frozen helper/anchor/ray checks and legacy-versus-candidate motion comparison.
- `V01_R12_S24_CAMERA_NUMERIC.json`: generated numerical receipt and unresolved conditions.
