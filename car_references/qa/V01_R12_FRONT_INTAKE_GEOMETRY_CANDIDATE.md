# R12 static clean front derivative — bounded native candidate

## Decision and status

**Ready for GitHub canaries; not a visual or motion pass.** The clean E46 has two separate defects: incorrect supplied normals on several painted trim islands, and a lower bumper/intake/splitter contour that differs from the reference. The frozen E normal-only helper addresses the first defect. This new helper addresses a bounded portion of the second. It does not change an absolute camera, distort a frame, change the body scale, or claim to resolve the remaining S15 camera/model discrepancy.

Production API:

```python
from .front_intake_geometry import refine_front_intake_geometry
receipt['front_intake_geometry'] = refine_front_intake_geometry(vehicle)
```

Run after source-dependent contacts, all source-normal helpers (including E), and cabin/upper-frame derivations. Run before final receipt serialization. `vehicle` must be the built clean car; dirty/repair states return an exact no-op. The helper has no frame or camera argument. It cannot generate a different car for different views.

Frozen candidate files:

| File | SHA256 |
|---|---|
| `video01/front_intake_geometry.py` | `50a9836de8bb128c865a9879e3600ebc7f4a6443231503f8557d663eb7613973` |
| `video01/data/clean_front_intake_r12.json` | `da2a15efa1464aff5272d111d6689801de231b3245ecaf42ae831014c85bcb68` |
| Licensed E46 GLB | `8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e` |

## Evidence and limits of the measurements

Reference F52, F69, F181, F258, F270 and F290 were reviewed through Video Tool at exact F/24. Native comparisons include E F52/F69 (run49171571580, source53cba86), B F181 (run49169402157, source585bdff), D F258 (run49171029282, sourced9c3174), and A F290 (run49168579622, source2ca505e). These runs are different source revisions; only the known component states are used for attribution. Their exact camera/vehicle receipts and PNG hashes are preserved in `front_intake_r12/native_camera_receipt_extracts.json`.

The central mouth is too high and too U-shaped in the native F181 comparison, and the plate provides almost no visible forward deck in F52/F69. The source plate has a broad visible deck and two physically attached stays. Source F181 is also evidence against fixing the very thin apparent F290 mouth by raising the entire floor sharply: at720-wide reference F181, the observed mouth is approximately y816–851, compared with native B y805–844. These are bounded manual observations, not exact optical correspondences or a similarity score.

The original visible central lip vertices are z0.410877 and z0.214281m. The candidate puts the top at0.383 and floor at0.205m. Thus it lowers the mouth, reduces its central height by18.6mm, broadens its lower part, and retains enough depth to read as a physical intake. At the **unchanged native B F181 pose**, the center lip top/floor move approximately +10.74/+3.65pixels at1080×1920. The new four-edge projection has different corner positions as well; only the native image can determine the actual visible black aperture after tunnel occlusion and light.

The much larger F290 absolute perspective residual remains explicitly unresolved. Geometry is not selected by minimizing F290 alone. Rejected camera fits and their uncertainty are preserved in `V01_R12_S15_REJECTED_ABSOLUTE_CAMERA_FITS.md`.

## What is actually changed

| Component | Candidate |
|---|---|
| Source painted body | Remove exactly182 source triangles only in evaluated geometry. The original mesh remains5,889vertices /8,117triangles /24,351loops. |
| Central front panel | New580vertex /966triangle constrained surface, with27exact source seam points and a source tangent collar. No original triangle is warped. |
| Opening | Top0.383m, floor0.205m, top half-width0.345m, lower half-width0.300m,18mm corner radius. |
| Rolled lip/tunnel | Native3.5mm radius and110mm physical depth. Front+lip+tunnel totals1,248vertices /2,302triangles. |
| Grille | Remove only5,644 original central grille faces; all other grille faces remain. Add native diamond wire geometry1.15mm wide at11mm spacing,9mm behind the tunnel. |
| Lower apron | Joins15exact vertices along the source lower boundary to the new splitter top. Each lower point is proved to lie on the plate triangles. |
| Splitter | Native closed plate,12mm thick,2mm edge chamfer,0.131m root-space ground clearance. Width1.701m; central front reachesY−2.33486m. |
| Stays | Two6mm diameter rods; upper pads intersect named new front triangles, lower9mm radius pads lie completely within the native deck. Contact anchors are added to the vehicle. |
| Superseded authored parts | Only the old authored plate and its two stays are hidden after the new geometry and source-preservation guards succeed. No original full-car object is hidden. |

The selected annulus initially contained180triangles. Faces486 and507 were added because the lower target crossed a narrow original boundary at the center-right. The resulting182triangle patch retains the same27-point seam count. Uniformly growing the patch to202faces was rejected because that traversed a wrapped source lip and no longer supplied a valid planar parameter boundary.

The earlier top0.383/floor0.230 proposal was rejected after F181 comparison: it raised the floor in the wrong direction. A lower0.198floor combined with0.318half-width produced strong local curvature at the source seam and was also rejected. The frozen0.205floor /0.300half-width is a bounded compromise for multi-angle native evaluation. Those rejected parameters are not hidden variants in production.

## Preservation design and Blender gate

Source mesh data are never deleted or reindexed. A Boolean face mask and integer source-face identity attribute are added. A Geometry Nodes Delete Geometry node uses FACE / ONLY_FACE. This keeps all original point and edge indices while removing the selected evaluated faces. The body therefore evaluates to7,935faces; original contact triangle5479 survives with its exact original vertices and positions. The grille evaluates to10,484faces, while its original16,128face data remain intact.

Blender's custom loop normals are not ordinary named attributes. We therefore do **not** assume Delete Geometry preserves them. Each source mesh receives a hidden computational normal-reference mesh containing exactly the surviving face topology and original corner directions. A Data Transfer modifier uses **TOPOLOGY**, not a nearest-surface lookup. The reference is separately tagged, has `hide_render=True`, and is never an additional visible car.

Before rendering, the helper obtains the actual evaluated mesh and verifies all of the following:

- Original source geometry, topology, UVs, material assignments, smooth flags and original custom normals have not changed.
- Every surviving face has its original ID, winding, vertices, UVs, material and smoothing state.
- All source vertices and edges remain in their original order and position.
- Each evaluated unselected custom corner normal differs by at most0.001vector length.
- Protected triangle5479 survives exactly.

If any gate fails, the helper raises an error. No guard is weakened to get a render. This API/encoding gate remains **pending the first GitHub execution**.

Primary Blender4.3.2 source checked for this design:

- [Delete Geometry mode and domain](https://github.com/blender/blender/blob/v4.3.2/source/blender/nodes/geometry/nodes/node_geo_delete_geometry.cc), blob`7eaf32b93ceef2266683324262c4217d01fda275`.
- [Face selection with preserved edges/vertices and gathered corner attributes](https://github.com/blender/blender/blob/v4.3.2/source/blender/geometry/intern/mesh_copy_selection.cc), blob`e105c28a8a1c9118b77d89446f209c299c8afa93`.
- [Native custom loop normal storage/encoding](https://github.com/blender/blender/blob/v4.3.2/source/blender/blenkernel/intern/mesh_normals.cc), blob`46d461c30e6bc4d69a8b517a13becf90474b6b89`.
- [Data Transfer RNA: object transform, custom corner normals and topology mapping](https://github.com/blender/blender/blob/v4.3.2/source/blender/makesrna/intern/rna_modifier.cc).

## Completed numeric verification

`audit_v01_front_intake_geometry.py` writes `V01_R12_FRONT_INTAKE_GEOMETRY_NUMERIC.json`. This is a meaningful source/topology/contact audit, not a render acceptance substitute.

- Exact selected-face/source-coordinate match; outer seam gap0.
- No collapsed triangle, nonmanifold edge, or winding disagreement in any new component.
- All closed components have outward winding and positive signed volume.
- All front-panel geometric normals face forward; no folded front graph.
- Front panel maximum interior dihedral48.68°,P95=9.70°. Its native smooth-fan crease threshold is55°; exact source seam corner directions are retained.
- The largest source/new seam angle58.19° corresponds to an original58.05° physical crease. The largest introduced seam angle increase is11.77°; the seam still meets exactly. All27seam measurements are in `front_intake_r12/SEAM_NUMERIC.json`.
- The combined bumper retains an original142.52° folded-back source edge outside the changed annulus. This is not a new front-panel fold; the numeric report preserves the value rather than deleting it from the report.
- Every apron bottom and stay pad contacts the authored native surface; no anchor is a convenient floating approximation.
- All authored custom-normal targets have0opposed corners before Blender encoding. Actual encoded/evaluated normals are still a native gate.
- Frozen design reproduces exactly as JSON values using the preserved source generator and SciPy1.17.0. The production helper needs NumPy, not SciPy.

## Canary and acceptance requirements

Render only F52, F69, F181, F258 and F290 first, using their current scene/camera/light states. Inspect actual PNGs against the source at the same frame. Confirm: full plate/apron contact, source seam visibility, specular smoothness, black-aperture contour, fog/lamp preservation, source triangle5479, and that E's corrected under-headlamp/washer normals survive.

If a native API or normal gate fails, repair that cause before another visual trial. If the images reveal a geometry regression, change only this static derived model and repeat affected views. Do not retune a camera or exposure to hide the model. Once multi-angle canaries improve, inspect the connected clean shots at actual speed; a few good stills cannot authorize an environment lock.

## License

BMW M3 E46 by Márcio Meireles / MMC Works, [source](https://sketchfab.com/3d-models/bmw-m3-e46-f1b00ff37d504629b10031da32bc7497), CC-BY-4.0. The original source asset remains unchanged and attributed in the existing manifest. The new patch includes original seam/tangent data and is a clearly marked derivative under the same attribution. It contains no reference imagery, video frame texture, AI image, paid asset or externally scraped model.
