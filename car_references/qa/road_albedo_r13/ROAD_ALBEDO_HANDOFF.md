# S08 road: one material change for native review

**Candidate ready for F166/F181; appearance and motion remain open.** The existing licensed diffuse image now supplies the S08 deck's Base Color directly. The authored dark orange ramp is bypassed. This is a single material-input change with no new asset, gain, exposure adjustment or source-video texture.

## Evidence and decision

The fixed foreground patch is `(200,1000)..(420,1180)` in the720×1280 native image. All39,600 K181 Position-pass hits lie on the recorded deck's top face. Its display-coded luminance is38.60 versus reference93.52. The following results use the same native mask, rather than substituting statistics from a wider ground region:

| Native K181 quantity | Result | Consequence |
|---|---:|---|
| Normal tilt from vertical | Median0.140°, P950.324°, maximum0.715° | No evidence of a gross normal or geometry error in this patch |
| View-normal cosine | Median0.516 | Moderate viewing angle; this is not the far-road grazing region |
| BSDF energy split | Diffuse61.59%; glossy38.41% | The earlier broader-ground glossy fraction does not describe this patch |
| Light-group energy split | WORLD99.836%; SUN0.0054% | Keep this decomposition separate from the BSDF split |
| Diffuse Color pass luminance | Median0.05041; mean0.05232 | The authored ramp yields a very dark orange diffuse component |
| Diffuse direct pass, colour excluded | Mean linearY0.45481 | Incident transport is present; the diffuse colour attenuates its visible result |
| Existing roughness remap |0.82..0.94 | A low-roughness map bug is not supported |
| Ideal road reflections at full K weight |38,750/39,600 | Most already sample the calibrated angular field |
| Ideal road reflections at full outward weight |39,600/39,600 | The outward field repairs borders; it is not a road-brightness compensation |

The locked `concrete_floor_02_diff_2k.jpg` has scene-linear whole-texture mean RGB `(0.20549,0.17423,0.11858)` and median luminance0.14043. These are not the same filtered texels as the native patch and are not a calibrated measurement of the source road. They establish a bounded, existing material prior that is substantially less attenuated than the current authored ramp. The candidate restores that texture's colour directly and retains all its surface variation. No claimed multiplier predicts final pixel brightness.

The licensed image and roughness/displacement companions are already in the repository asset manifest, attributed to [Poly Haven](https://polyhaven.com/a/concrete_floor_02), CC0-1.0. The helper verifies their exact SHA256 values at native construction time. No additional asset download or image generation is needed.

## Integration and guards

Call only for the completed S08 component, preferably after the sky helper so the whole final world is protected by the snapshot:

```python
from .sunset_road_albedo_r13 import refine_sunset_road_albedo
receipt['sunset_road_albedo_r13'] = refine_sunset_road_albedo(frame)
```

The helper requires material `S08 worn warm roadway` to have exactly one object owner, `S08 static asphalt bridge deck`, in one material slot. It checks the actual K181 ramp, original diffuse/roughness/displacement texture links, box projection,3.8m mapping through the retained coordinate object, colour spaces, roughness remap, bump settings and dielectric shader properties. It changes only:

```text
Before: Image Texture Color → Color Ramp Fac → Principled Base Color
After:  Image Texture Color → Principled Base Color
```

All old nodes and their values remain unchanged, and the replaced link is the only permitted material-graph change. Other materials, world, geometry/object transforms, lights, image/mesh/material resources, compositor and view settings are preserved. Markings, walkway, neighbouring ground and all other shots retain their own materials. A repeated call fails because the expected baseline ramp is no longer the active input.

## Review scope

Use actual F166/F181 against source and the same outward-sky baseline. Check road colour, brightness, visible texture, car-ground contact and any changed bounce illumination. The native material graph and immutable frame receipt must confirm that only this albedo connection changed. A component capture at181 can separate diffuse improvement from unexpected glossy or indirect changes, but successful rendering alone is not acceptance.

The reproducible read-only numeric audit is `audit_native_road.py`; its JSON records native source commit, decoded-pass hashes, exact material graph, exclusive owner and original map hashes. No Blender process was run locally. The candidate is not yet a visual or motion pass, and the licensed texture is a material inference rather than recovered source-road reflectance.
