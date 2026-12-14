# Front flare and splitter: one fixed-track candidate

**Ready for root review and native canaries; not a visual or motion pass.** This is one camera-independent clean-car geometry candidate. The front wheel positions, track, steering, camber, radius, wheelbase and original licensed meshes are retained. The remaining tucked-wheel appearance and lateS08 outline residual are explicitly open.

## Why front geometry is separate from camera and optics

The exact licensed front fenders, source body components9/10, span1.750272m. Projection through the actual I273 camera gives a front-fender width / outer-halo-centre span of1.40176. Bounded source273 measurements give1.60676, with conservative endpoint uncertainty interval1.56162–1.65288. The source fog-centre / halo-centre span is1.09964 versus the native1.10996, a difference below1%. That supports additional lateral body shape rather than arbitrary movement of the optical assemblies. It does not recover wheel track or prove the existing camera.

The static source141 phone photograph shows the front-arch shoulder, while156/166/181 show the same area in motion. Their native cameras and actual front-wheel matrices were used directly, without another fit. Source141 display pixels are not silently equated with its360×640 auxiliary capture: the phone-panel mapping remains separate. Native roof/hood proportions, foreground framing, rim-face angle and source blur remain camera/asset questions. Root owns the separate fog diffuser and capture-camera work.

## Geometry decision

- Two57×10 radial overfender sheets attach to114 actual source paint triangle locations. The0.45m mounting radius avoids the front lamp cutout missed by the rear helper's0.47m circle. The inner opening radius is0.36m. The3.5mm shell is fully closed, including its ends and lip.
- The shell's maximum lateral coordinate is`|X| =0.95m`. A preliminary0.98m envelope widened the lateS08 far outline by about24px and was rejected numerically before any native run. The chosen0.95m envelope is a conservative compromise, **not** a perfect intersection of all measurement intervals: F181 still extends about15.7px beyond the lower-confidence source red-body bound. That uncertainty was not widened to obtain a pass.
- Nine7mm hex heads per side are a declared mechanical/scale inference. Small bright source141 spots do not establish exact fastener count or spacing.
- The existing closed splitter is replaced by a derivative with0.125m lateral wing extensions. Its complete inner rings, all Z coordinates, central deck, apron contacts, stay rods and stay mounts remain unchanged. Only the old authored splitter is hidden; its source mesh is preserved.
- No front hub was moved to fill the new arch. The source's exposed tire/tread appearance is therefore still open. This geometry does not pretend to solve that requirement.

The original CC BY4.0 E46 is by Márcio Meireles / MMC Works. Attribution and exact asset SHA are carried on the helper and new native objects. No source video pixels, generated images, textures, camera-dependent shape or frame-dependent deformation are used.

## Preflight evidence

`FRONT_CANDIDATE_NUMERIC_PREFLIGHT.json` contains21 closed parts with consistent winding and positive finite volume. Every outer-to-inner mounting segment intersects a retained source triangle; all114 mounts straddle the source surface, with the inner surface at least1.18mm inside its local plane. Native evaluated-face existence is checked again on GitHub.

The unchanged front tire's actual3D circumsphere gives a conservative clearance bound for **every rigid spin/steering rotation about the same hub**. Minimum flare clearance is14.84–14.93mm; minimum splitter clearance is49.64–73.52mm. This does not infer suspension travel. There is no need to relocate a wheel to avoid these intersections.

At273, the candidate flare/halo span is1.58507, inside the stated source interval. S08 far-outline residuals are−0.5px at156,−8.2px at166 and−15.7px at181 relative to the existing lower-confidence whole-red-body bounds. Whole-body bounds are not invented homologous fender vertices. No silhouette fit or native acceptance follows from these figures.

Private projection overlays exist for141/156/166/181/273. Cyan shows original fender boundaries, yellow the candidate shell, orange the splitter. They are unoccluded mathematical wireframes over actual old native PNGs, **not candidate beauty renders**. Occluded rear edges can appear through the car in a wireframe. The private source images are not committed.

## Integration

Only root should install the opt-in call after the current intake has been applied:

```python
from .front_widebody_r13 import apply_front_widebody_candidate
front_widebody = apply_front_widebody_candidate(vehicle)
```

Persist the returned receipt in builder metadata. The helper verifies the pinned current intake module/design, exact source asset, original front pivots, current native splitter topology/coordinates and actual evaluated mount faces before adding geometry. It preserves the fingerprints of all existing meshes/material slots/UVs/normals and the exact incoming matrices/radii of every wheel. The existing rear derivative may coexist: only original **front** pivots are required, and incoming rear state is preserved.

The helper reuses the current native paint/carbon/steel material objects. It introduces no new material, light, camera or exposure setting. Its native guards have not been executed locally; Python preflight never imports or runs Blender. Dirty/repair states are exact no-ops.

The shared geometry utilities are pinned by their individual function source SHAs, so a separate authorized rear-damper implementation change does not falsely invalidate this front profile. Source extraction, attachment, vertex-normal and mesh-fingerprint functions must still match exactly.

First native review should use141/156/166/181/273. Check front/body framing, front trim occlusion, tire exposure, attachment seams and the source-like broad shoulder before accepting this component. Source-matched real-speed motion remains required afterwards. The exact frozen file list and SHA256 values are in`FROZEN_FILES.json`.
