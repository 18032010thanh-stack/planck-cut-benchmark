# Front-intake candidate research inputs

All source-derived geometry in this directory comes from the pinned BMW M3 E46 by Márcio Meireles / MMC Works, CC-BY-4.0. Original asset SHA256: `8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e`. Source URL and attribution remain in the asset manifest and production design JSON. No video pixels are used to generate meshes or materials.

- `bumper_welded.npz`: exact-position weld for numeric analysis of the source553vertex /771triangle bumper island. It stores original face IDs and mappings; it is not imported as an additional vehicle.
- `annulus_loops_exact.json`: measured source patch boundaries, including rejected uniform202/229face scopes. The selected `rings=8.1` entry is the182face region, built from ring8 plus sourcefaces486 and507.
- `build_front_patch_candidate.py`: reproducible native front-panel authoring from constrained2D triangulation, smoothYfield, measured source tangent collar and bounded interior fairing. SciPy1.17.0 was used. It requires `--output` and never writes production by default.
- `native_camera_receipt_extracts.json`: exact camera/vehicle poses from actual E52/69, B181, D258 and A290. Their source commits and PNG hashes are retained. These extracts do not turn those scenes into accepted scenes.
- `SEAM_NUMERIC.json`: all27original/replacement seam edges, with old/new adjacent dihedrals and exact source face IDs.

Reproduce design to a temporary output:

```bash
python car_references/qa/front_intake_r12/build_front_patch_candidate.py --output /tmp/reproduced_front_intake.json
```

Run the meaningful source/topology/contact/projection audit:

```bash
python car_references/qa/audit_v01_front_intake_geometry.py --output car_references/qa/V01_R12_FRONT_INTAKE_GEOMETRY_NUMERIC.json
```

Neither command renders Blender. The production helper's actual evaluated-mesh and custom-normal gates must run on GitHub. Canaries, source comparisons and real-speed motion still decide whether this model improves the film.
